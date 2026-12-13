import assert from 'node:assert/strict';
import test from 'node:test';
import { build } from 'esbuild';

const bundle = await build({ entryPoints: ['src/help.ts'], bundle: true, write: false, format: 'esm' });
const { helpAnswer, lessonLink } = await import('data:text/javascript;base64,' +
  Buffer.from(bundle.outputFiles[0].contents).toString('base64'));

const assistant = await build({ entryPoints: ['src/assistant.ts'], bundle: true, write: false, format: 'esm' });
const { route, pastedFile, conversation, askAssistant, replyText, conversationText } = await import('data:text/javascript;base64,' +
  Buffer.from(assistant.outputFiles[0].contents).toString('base64'));

test('copy includes results and citations, not workspace links or internal settings', () => {
  const reply = {answer:'Results', generated:true, graph:{url:'private'}, outcome:'hidden',
    agent:{steps:[{name:'Calculate', detail:'401 rows'}], scores:[{label:'Line',rmse:1.2}],
      points:[{position:7, x:'2', y:'4'}]}, sources:[{title:'Paper', url:'https://example.org/'}]};
  const copy = conversationText([{question:'First\nsecond', reply, mode:'sol'}]);
  assert.ok(copy.includes('First\nsecond'));
  assert.ok(copy.includes(replyText(reply)));
  assert.match(copy, /OpenAI \(sol\)/);
  assert.match(copy, /401 rows/);
  assert.match(copy, /Line RMSE/);
  assert.match(copy, /Row 7: x = 2, y = 4/);
  assert.ok(copy.includes('https://example.org/'));
  assert.doesNotMatch(copy, /private|hidden/);
});

test('agent only confirms all series after the preview verifies both curves', async t => {
  const original = globalThis.window;
  t.after(() => { if (original === undefined) delete globalThis.window; else globalThis.window = original; });
  const expected = ['y','100-x^2'];
  let plotted = ['y'];
  globalThis.window = {figurecheckPlot: {
    prepare: async () => ({stamp:'ok', state:'x_col=x',settings:{}}),
    stamp: () => 'ok', apply: async (edits, revision, signal, exclude, requested) => {
      assert.deepEqual(requested, expected);
      assert.deepEqual(edits.y_cols, expected.slice(1));
      return {plotted};
    },
  }};
  t.mock.method(globalThis, 'fetch', async () => Response.json({answer:'Promised', mode:'local',
    agent:{steps:[], edits:{y_cols:expected.slice(1)}, plotted:expected}}));
  const ask = () => askAssistant('luna','Show both',[],{},null,true,'current','agent',new AbortController().signal,undefined,undefined,async () => true);
  const first = await ask();
  assert.match(first.warning, /verify all series/);
  assert.ok(!first.applied);
  plotted = expected;
  const second = await ask();
  assert.equal(second.applied,true);
  assert.match(second.answer,/Plotted 2 series/);
  assert.equal(route('i wanted both though',{},null),'plot');
});

test('an explanation about a table is not permission to edit it', async t => {
  const prompt = 'Use my table to explain the slope and intercept. Do not edit my graph.';
  assert.equal(route(prompt, {}, null), 'ask');
  assert.equal(route('Use my table to explain the slope.', {}, null), 'ask');
  assert.equal(route('Use my table to plot height against time.', {}, null), 'plot');
  const original = globalThis.window;
  t.after(() => { if (original === undefined) delete globalThis.window; else globalThis.window = original; });
  globalThis.window = {figurecheckPlot: {
    prepare:async()=>({stamp:'ok',state:'x_col=x',settings:{}}), stamp:()=> 'ok',
    apply:()=>assert.fail('Read-only request must not apply edits'),
  }};
  t.mock.method(globalThis, 'fetch', async () => Response.json({answer:'Result', agent:{
    steps:[], edits:{title:'Bad'}, cells:{B1:'999'}, column:{request:{name:'New'}}}}));
  const result = await askAssistant('luna',prompt,[],{},null,true,'current','agent',new AbortController().signal);
  assert.equal(result.agent.readOnly,true);
  assert.equal(result.agent.cells,undefined);
  assert.equal(result.agent.column,undefined);
});

test('agent respects opt-out and stale revisions, and only applies the graph edits', async t => {
  const original = globalThis.window;
  t.after(() => { if (original === undefined) delete globalThis.window; else globalThis.window = original; });
  const applied = [];
  let stamp = '2:1';
  globalThis.window = { figurecheckPlot: {
    prepare: async () => ({revision: 2, stamp: '2:1', state: 'x_col=Time', settings: {}}),
    stamp: () => stamp,
    apply: async (edits, revision) => applied.push([edits, revision]),
  }};
  let agent = {steps: [], cells: {B3: '94'}};
  const requests = t.mock.method(globalThis, 'fetch', async (_, init) => {
    const payload = JSON.parse(init.body);
    assert.equal(payload.table, 'current');
    assert.equal(payload.state, 'x_col=Time');
    return Response.json({answer: 'Results', agent});
  });
  const ask = share => askAssistant('luna', 'Check it', [], {}, null, share, 'current', 'agent',
    new AbortController().signal,undefined,undefined,async () => true);
  assert.match((await ask(false)).answer, /Use current table/);
  assert.equal(requests.mock.callCount(), 0);
  assert.equal((await ask(true)).agent.cells.B3, '94');
  assert.equal(applied.length, 0);
  agent = {steps: [], edits: {fit_model: 'Linear'}};
  stamp = '2:2';
  assert.match((await ask(true)).answer, /workspace changed/);
  assert.equal(applied.length, 0);
  stamp = '2:1';
  assert.equal((await ask(true)).applied, true);
  assert.deepEqual(applied, [[agent.edits, 2]]);
});

test('agent opens a standalone curve in the same tab without applying edits to the source', async t => {
  const original = globalThis.window;
  t.after(() => { if (original === undefined) delete globalThis.window; else globalThis.window = original; });
  const graph = {url: '/?sid=' + 'c'.repeat(32) + '&workspace=figure', title: 'y = x²',
    source: 'Theoretical curve', rows: 401, domain: [0, 10]};
  globalThis.window = {figurecheckPlot: {
    prepare: async () => ({stamp: 'original', settings: {}, state: 'x_col=X'}),
    stamp: () => 'original',
    apply: () => assert.fail('The source project must not be modified'),
  }};
  t.mock.method(globalThis, 'fetch', async () => Response.json({answer: 'Created', mode: 'local', graph}));
  const ask = () => askAssistant('luna', 'Create a graph of y=x^2 from 0 to 10', [], {}, null, true, 'current',
    'agent', new AbortController().signal,undefined,undefined,async () => true);
  const reply = await ask();
  assert.deepEqual(reply.graph, graph);
  assert.equal(reply.generated, false);
  assert.equal(route('From -3 to 5', {}, null, {intent:'agent', reply}), 'plot');
  globalThis.window.figurecheckPlot.stamp = () => 'changed';
  assert.equal((await ask()).graph, undefined);
  graph.url = 'https://example.com/';
  globalThis.window.figurecheckPlot.stamp = () => 'original';
  assert.equal((await ask()).graph, undefined);
});

test('clarifications stay in the active chat instead of matching generic tutorials', () => {
  const initial = 'I want a quadratic figure';
  const first = {question: initial, intent: 'plot', mode: 'luna',
    reply: {generated: true, answer: 'Please provide the paired X and Y values.'}};
  assert.equal(route(initial, helpAnswer(initial), null), 'plot');
  for (const question of ['A theoretical graph of y=x2', 'y = x²', 'Theoretical', 'From -3 to 5', 'blue']) {
    assert.equal(route(question, helpAnswer(question), null, first), 'plot', question);
  }
  assert.equal(route('Why that fit?', helpAnswer('Why that fit?'), null, first), 'ask');
  const research = {intent: 'research', reply: {generated: true, sources: [{title: 'Study'}]}};
  assert.equal(route('What about at higher temperatures?', {}, null, research), 'research');
  assert.equal(route('What about my data?', {}, null, research), 'ask');
  assert.equal(route('How do I change the legend?', helpAnswer('legend'), null), 'local');
});

test('the text transcript retains every turn and isolates web-only follow-ups', () => {
  const turns = Array.from({length: 40}, (_, i) => ({
    question: 'Turn ' + i, intent: 'plot', mode: i % 2 ? 'luna' : 'terra',
    reply: {answer: 'Answer ' + i, outcome: 'Applied settings: red', graph: {url:'private'}},
  }));
  turns.push({question:'Science question', intent:'research', reply:{answer:'Study [1]', sources:[{title:'Study'}]}});
  const history = conversation(turns, false);
  assert.equal(history.length, 41);
  assert.equal(history[0].answer, 'Answer 0\nApplied settings: red');
  assert.equal(history[39].question, 'Turn 39');
  assert.ok(!JSON.stringify(history).includes('private'));
  assert.deepEqual(conversation(turns, true), [{question:'Science question', answer:'Study [1]', web:true}]);
});

test('route questions, research, plot changes and undo independently', () => {
  for (const [question, intent] of [
    ['How do I set my plot color?', 'local'],
    ['How do I show standard deviation?', 'local'],
    ['Can you please fit a quadratic to this graph?', 'plot'],
    ['Make the data blue instead', 'plot'],
    ['Change my legend', 'plot'],
    ['undo that', 'undo'],
    ['redo', 'redo'],
    ['What is gravity?', 'research'],
    ['What is the Arrhenius equation?', 'research'],
    ['Research the link between mass and temperature', 'research'],
    ['Explain the residuals in my dataset', 'ask'],
    ['That still didn’t help', 'ask'],
    ['Some unknown topic', 'ask'],
  ]) assert.equal(route(question, helpAnswer(question), null), intent, question);
  assert.equal(route('Explain gravity', helpAnswer('Explain gravity'), {}), 'ask');
});

test('paste prioritizes cell data, preserves the first numeric row and leaves ordinary text alone', async () => {
  const file = {type:'image/png'};
  assert.equal(pastedFile({ files:[file], getData: () => '' }), file);
  assert.equal(pastedFile({ files:[], getData: () => 'What should I plot?' }), null);
  const cells = pastedFile({ files:[file], getData: () => '1\t2\n3\t4\n' });
  assert.equal(cells.name, 'Pasted cells.tsv');
  assert.equal(await cells.text(), 'Column 1\tColumn 2\n1\t2\n3\t4');
  const pdf = {type:'application/pdf'};
  assert.equal(pastedFile({files:[], items:[{kind:'file', getAsFile: () => pdf}]}), pdf);
});

test('common questions prioritize the action over a generic noun', () => {
  for (const [question, expected] of [
    ['How do I import my Excel spreadsheet?', /XLSX/],
    ['What does R² mean?', /Pearson/],
    ['Copy my spline equation', /Copy fitted function/],
    ['Fit a cubic spline', /boundaries/],
    ['What is overfitting?', /validation/],
    ['Can I show residuals?', /smaller plot/],
    ['Show min and max gradients', /Automatic limits/],
    ['Export statistics as CSV', /Export stat data/],
    ['Download Python code', /Export Python code/],
    ['Change the fit color', /Series style/],
    ['Rename my fitted line', /Fitted line label/],
    ['How can I plot error bars?', /Y > Error bars/],
    ['Compare two groups', /Series A/],
  ]) assert.match(helpAnswer(question).answer, expected, question);
});

test('follow-ups have context and only point to valid video steps', () => {
  const first = helpAnswer('check for outliers');
  const next = helpAnswer('What’s next?', first);
  assert.equal(lessonLink(next).url, '/tutorial/outliers-and-data-cleaning?step=3#watch');
  const exclude = helpAnswer('Can I exclude it?', next);
  assert.match(exclude.answer, /Exclude checked from fit/);
  assert.match(helpAnswer('undo that', exclude).answer, /Restore checked/);
  assert.match(helpAnswer('remove the legend', next).answer, /Graph > Legend/);
  assert.match(helpAnswer('next', exclude).answer, /last step/);
  assert.equal(helpAnswer('Export a PDF', next).lesson, 'exporting');
  const unknown = helpAnswer('unrelated question', next);
  assert.match(unknown.answer, /couldn.t match/);
  assert.equal(lessonLink(unknown), null);
  assert.equal(lessonLink(helpAnswer('Next step')), null);
});

test('approval is explicit, single use and tied to the reviewed workspace', async t => {
  const old = globalThis.window;
  t.after(() => { if (old === undefined) delete globalThis.window; else globalThis.window = old; });
  let stamp = 'current';
  const applied = [];
  globalThis.window = { figurecheckPlot: {
    prepare: async () => ({revision: 1, stamp, state:'x_col=Time', settings:{}}),
    stamp: () => stamp,
    apply: async edits => applied.push(edits),
  }};
  const edits = {fit_model:'Linear'};
  t.mock.method(globalThis, 'fetch', async (_, init) => {
    const data = JSON.parse(init.body);
    if (data.intent === 'plot') {
      assert.equal(data.state,undefined);
      assert.equal(data.table,undefined);
      return Response.json({answer:'Change fit',edits});
    }
    return Response.json({answer:'Plan',agent:{steps:[],edits,column:{
      request:{source:'Time',expression:'x^2',name:'Squared'},stamp:'ok'
    }}});
  });
  for (const intent of ['plot','agent']) {
    const ask = approve => askAssistant('luna', 'Change fit', [], {}, null, intent === 'agent',
      'current', intent, new AbortController().signal, undefined, undefined, approve);
    assert.match((await ask()).answer,/No changes/);
    assert.match((await ask(async proposal=>{
      assert.deepEqual(proposal.changes.at(-1),['Fit','Linear']);
      if (intent==='agent') assert.equal(proposal.changes[0][1],'Squared = x^2 (x = Time)');
      return false;
    })).answer,/No changes/);
    assert.match((await ask(async()=>{ stamp+='+'; return true; })).answer,/workspace changed/);
    assert.equal(applied.length,0);
    assert.ok((await ask(async()=>true)).applied);
    assert.deepEqual(applied.splice(0),[edits]);
  }
});
