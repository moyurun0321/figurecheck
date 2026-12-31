import assert from 'node:assert/strict';
import test from 'node:test';
import { build } from 'esbuild';

const bundle = await build({ entryPoints: ['src/help.ts'], bundle: true, write: false, format: 'esm' });
const { helpAnswer, lessonLink } = await import('data:text/javascript;base64,' +
  Buffer.from(bundle.outputFiles[0].contents).toString('base64'));

const assistant = await build({ entryPoints: ['src/assistant.ts'], bundle: true, write: false, format: 'esm' });
const { route, pastedFile, conversation, askAssistant, replyText, conversationText, readOnlyQuestion, workspaceIntent } = await import('data:text/javascript;base64,' +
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
  const ask = (share, prompt='Apply a straight line fit') => askAssistant('luna', prompt, [], {}, null, share, 'current', 'agent',
    new AbortController().signal,undefined,undefined,async () => true);
  assert.match((await ask(false)).answer, /Use current table/);
  assert.equal(requests.mock.callCount(), 0);
  assert.equal((await ask(true, 'Check it')).agent.cells, undefined);
  assert.equal((await ask(true, 'Correct B3 to 94 please')).agent.cells.B3, '94');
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
  const connection='What about the lost connection?';
  assert.equal(workspaceIntent(connection,route(connection,{},null,first),true,null),'ask');
  const research = {intent: 'research', reply: {generated: true, sources: [{title: 'Study'}]}};
  assert.equal(route('What about at higher temperatures?', {}, null, research), 'research');
  assert.equal(route('What about my data?', {}, null, research), 'ask');
  assert.equal(route('How do I change the legend?', helpAnswer('legend'), null), 'local');
});

test('a new public time series and a scope clarification stay on the web route', () => {
  const prompt = 'Plot ferry passengers every year in British Columbia';
  const intent = route(prompt, helpAnswer(prompt), null);
  assert.equal(intent, 'research');
  const prior = {intent, question:prompt, reply:{generated:true, clarify:true, answer:'Which routes?'}};
  assert.equal(route('Just passenger ferries to the islands', {}, null, prior), 'research');
  assert.notEqual(route('Graph my measurements every year', {}, null, prior), 'research');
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

test('research stays public and diagrams stay in conversation', () => {
  const prior={intent:'research',reply:{generated:true,answer:'A complex function.',sources:[{title:'Study'}]}};
  for(const topic of ['Explain the zeta function','Can you explain the gamma function?','What is a mathematical proof?'])
    assert.equal(route(topic,helpAnswer(topic),null),'research');
  assert.notEqual(route('Explain the Excel function',helpAnswer('function'),null),'research');
  for(const q of ['Plot zeta','2015年から2021年までの観測をグラフ化','Can you graph how many events from 2013 to 2026?'])
    assert.equal(route(q,{},null,prior),'research');
  for(const q of ['Draw a flowchart of the water cycle','Make a diagram of an atom','Use LaTeX please']) {
    assert.equal(route(q,{},null,prior),'ask');
    assert.equal(workspaceIntent(q,'ask',true,null),'ask');
  }
  assert.notEqual(route('自分の表を2013年から2026年までグラフ化',{},null,prior),'research');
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
  const withBlanks = pastedFile({ files:[], getData: () => 'Time\tValue\n0\t1\n2\t\n' });
  assert.equal(await withBlanks.text(), 'Time\tValue\n0\t1\n2\t');
  const quoted = '"Time, s","Distance, m"\n0,0\n1,2';
  assert.equal(await pastedFile({ files:[], getData:()=>quoted }).text(),quoted);
  assert.equal(pastedFile({ files:[], getData:()=>'=IF(A1>0,1,0)' }),null);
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
    ['Change the fit color', /Colors and visible series/],
    ['Rename my fitted line', /Fitted line label/],
    ['How can I plot error bars?', /Setup > Error bars/],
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
  assert.match(helpAnswer('remove the legend', next).answer, /Style > Legend/);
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

test('questions do not edit plots; only a request to act can produce a change', () => {
  for (const question of ['Analyze my data','Compare these fits','Check my table','Is this a good fit?',
      'Calculate the slope of this line', 'Review this image', 'Explain without making changes']) {
    assert.equal(readOnlyQuestion(question),true,question);
    assert.equal(route(question,helpAnswer(question),{}),'ask',question);
  }
  assert.equal(readOnlyQuestion('Compare fits and apply the best'),false);
  assert.equal(workspaceIntent('Add a linear fit','plot',true,null),'agent');
  assert.equal(workspaceIntent('Change title to Light','plot',true,null),'plot');
  assert.equal(workspaceIntent('How do I show residuals?','local',true,null),'local');
});

test('offline/local changes do not leak into requests without table consent', () => {
  const turns = [
    {question:'Explain fit',reply:{answer:'A line'}},
    {question:'Set B12 to 4321', reply:{answer:'Applied'}},
    {question:'Analyze the photo', tableContext:true, reply:{answer:'Reading: 46'}},
    {question:'What was my slope?',reply:{answer:'Slope',outcome:'22.3',agent:{steps:[]}}},
    {question:'How do I export?',reply:{answer:'Export tab'}},
  ];
  assert.deepEqual(conversation(turns,false).map(t=>t.question),['Explain fit','How do I export?']);
  assert.equal(conversation(turns,false,true).length,5);
  assert.equal(conversation(turns,true,true).length,0);
});

test('specific edits and row previews stay local, can be cancelled and cannot silently invent blanks', async t => {
  const src = await build({entryPoints:['src/projectActions.ts'],bundle:true,write:false,format:'esm'});
  const {typedCell,typedRows,appendIntent,newFigureIntent,readingLines}=await import('data:text/javascript;base64,'+
    Buffer.from(src.outputFiles[0].contents).toString('base64'));
  assert.deepEqual(typedRows('append rows (1, 2), (3e-2, -4)').rows,[[1,2],[.03,-4]]);
  for (const command of ['append row (1, ,2)','add rows (1, 2) (3)','add points (1, =SUM(A2))','append row 1,2e340'])
    assert.equal(typedRows(command),null);
  assert.deepEqual(typedCell('please set cell C13 to -4.6'), {C13:'-4.6'});
  assert.deepEqual(typedCell('set D1057 to 47'), {D1057:'47'});
  for (const command of ['set B1 to =1+2','update B1 to NaN','set B1 to 9007199254740993'])
    assert.equal(typedCell(command),null);
  assert.equal(appendIntent('Transcribe this into my current table'),true);
  assert.equal(newFigureIntent('Add a second figure'),true);
  assert.equal(newFigureIntent('Change this without creating a new chart'),false);
  const lines=readingLines({headers:['A','B'],rows:[[1,3]],source:'chart'},9);
  assert.match(lines[0][1],/Approximate/);
  assert.deepEqual(lines.at(-1),['Row 9','1 · 3']);
  const old = globalThis.window;
  t.after(()=>{if (old === undefined)delete globalThis.window;else globalThis.window=old;});
  const applied = [];
  globalThis.window={figurecheckPlot:{prepare:async()=>({stamp:'initial'}),stamp:()=>'initial'},
    figurecheckCells:{
      commit:async change=>{applied.push(change);return 'receipt';},
      preview:change=>[{address:'C13',before:'3',after:change.C13}],
      undo:async id=>{assert.equal(id,'receipt');applied.pop();},
    }};
  t.mock.method(globalThis,'fetch',()=>assert.fail('local cell edits must not use an online service'));
  const edit = ok=>askAssistant('luna','Set C13 to 42',[],{},null,false,'mine','plot',new AbortController().signal,
    undefined,undefined,async review=>{assert.deepEqual(review.changes,[['C13','3 → 42']]);return ok;});
  assert.ok(!(await edit(false)).applied);
  assert.equal(applied.length,0);
  const result = await edit(true);
  assert.equal(applied.length,1);
  await askAssistant('luna','Undo',[{reply:result}],{},null,false,'mine','undo',new AbortController().signal,
    undefined,undefined,async()=>true);
  assert.equal(applied.length,0);
});

test('first-time users can find project, analysis and connection controls offline',()=>{
  for (const [question,expected] of [
    ['How do I add a second figure?',/New figure starts/],
    ['Can I make another plot?',/Duplicate current/],
    ['How do I fit different series separately?',/Switch Series/],
    ['Why weight the points?',/Ordinary/],
    ['How do I show errors on X and Y using Monte Carlo?',/Monte Carlo/],
    ['Where do I add rows?',/empty row/],
    ['Where do I get a pairing code?',/one-time code/]
  ]) assert.match(helpAnswer(question).answer,expected,question);
});

const tasks = await build({entryPoints:['src/figureRequests.ts'], bundle:true, write:false, format:'esm'});
const {figureTask,doFigureTask,errorChoice} = await import('data:text/javascript;base64,' +
  Buffer.from(tasks.outputFiles[0].contents).toString('base64'));

test('interpretation stays read-only; publication, clarification and correction use figure tools', () => {
  const prior={question:'make a graph based on this please',intent:'plot',reply:{generated:true,answer:'Read 15 rows.'}};
  const text='how can this be interpreted as';
  assert.equal(readOnlyQuestion(text),true);
  assert.equal(workspaceIntent(text,route(text,helpAnswer(text),null,prior),true,null),'agent');
  assert.equal(figureTask('prepare a publication pdf',prior),'publish');
  assert.equal(figureTask('show uncertainty bars'),'errors');
  assert.equal(figureTask('add angle uncertainty'),'errors');
  assert.equal(figureTask('add small-angle period error bars'),'errors');
  assert.equal(figureTask('Please export the current graph as a PDF.'),'pdf');
  assert.equal(figureTask('Make a publication-ready PDF with error bars'),'publish-errors');
  assert.equal(figureTask('How do I save this as a PDF?'),undefined);
  assert.equal(figureTask('Explain my uncertainty without making changes'),undefined);
  assert.equal(figureTask('How can I calculate the uncertainty?'),undefined);
  assert.equal(figureTask('Can you do that?',{question:'prepare a publication pdf',
    reply:{answer:'I can add the measured uncertainties first and export as a PDF.'}}),'clarify');
  assert.equal(figureTask('no, as in the uncertainty',prior),'errors');
  assert.equal(figureTask('why did nothing change',prior),'status');
  assert.equal(figureTask('can you do that',{question:text,
    reply:{answer:'Add uncertainty bars to compare the differences.'}}),'errors');
});

test('use a matching uncertainty, never silently pick another measurement or guess an ambiguous name', () => {
  const columns=['Angle uncertainty (deg)','Small-angle period uncertainty (s)','Measured period uncertainty (s)'];
  assert.equal(errorChoice('Measured period (s)',columns,'',''),columns[2]);
  assert.equal(errorChoice('Angle (deg)',columns,'',''),columns[0]);
  assert.equal(errorChoice('Measured period (s)',columns.slice(0,2),'',''), '');
  assert.equal(errorChoice('Measured period (s)',['Measured period uncertainty (ms)'],'',''), '');
  assert.equal(errorChoice('Angle (deg)',['Y error'],'','','x'), '');
  assert.equal(errorChoice('Angle (deg)',['X error'],'','','x'), 'X error');
  assert.equal(errorChoice('Measured period (s)',[...columns,'Measured period SD (s)'],'',''), '');
  assert.equal(errorChoice('Measured period (s)',['Trial 1','Predicted period (s)'],'',''), '');
});

test('publication, error bars and a second PDF only affect the reviewed graph and need no model', async t=>{
  const old=globalThis.window;
  t.after(()=>{if(old===undefined) delete globalThis.window; else globalThis.window=old;});
  t.mock.method(globalThis,'fetch',()=>assert.fail('local command attempted network access'));
  const calls=[];
  const publication={width_px:'2000',height_px:'1250',font_size:'18',legend_location:'best'};
  const y='Measured period (s)', error='Measured period uncertainty (s)';
  const state=new URLSearchParams({x_col:'Angle',y_col:'Theory',y_cols:y,analysis_series:JSON.stringify([y,null])});
  let stamp='fresh';
  globalThis.window={figurecheckPlot:{
    stamp:()=>stamp,
    prepare:async share=>{
      assert.equal(share,false);
      return {state:state.toString(),stamp,revision:5,publication,series:['Theory',y],
        columns:['Theory',y,'Angle','Angle uncertainty',error,'Theory uncertainty']};
    },
    apply:async edits=>calls.push(edits),
    download:async format=>calls.push(format),
  }};
  const run=(task,ok)=>doFigureTask(task,'no, as in the uncertainty',undefined,new AbortController().signal,ok,true);
  await run('publish',async()=>false);
  await run('publish',async()=>{stamp='changed';return true;});
  assert.equal(calls.length,0);
  assert.ok((await run('publish',async()=>true)).downloaded);
  assert.deepEqual(calls,[publication,'PDF']);
  const reply=await run('errors',async change=>{
    assert.equal(change.choice.value,error);
    return true;
  });
  assert.deepEqual(calls.at(-1),{graph_type:'Error bar',['yerr_for:'+y]:error});
  assert.equal(reply.agent.export,'PDF');
  globalThis.window.figurecheckPlot.download=async()=>{throw Error('failed');};
  const failed=await run('publish',async()=>true);
  assert.equal(failed.applied,true);
  assert.match(failed.answer,/retry/);
  assert.equal(failed.agent.export,'PDF');
});


test('a matching help topic does not intercept an open-ended request or correction', () => {
  const dispatch = (question, prior) => workspaceIntent(question,route(question,helpAnswer(question),null,prior),true,null);
  assert.equal(dispatch('Get this comparison series ready for the exhibition'),'agent');
  assert.equal(dispatch('A version for the lab wall, please'),'agent');
  assert.equal(dispatch('Actually, the other one please',{intent:'agent',reply:{generated:true,answer:'Which run?'}}),'agent');
  assert.equal(dispatch('How do I compare series?'),'local');
  assert.equal(dispatch('Look up the latest papers on diffusion'),'research');
  assert.equal(dispatch('Help with the lost connection'),'ask');
  assert.equal(dispatch('Thanks!'),'ask');
});

test('a named target is shown in the single proposal and history records only the outcome', async t => {
  const old = globalThis.window;
  t.after(()=>{ if (old === undefined) delete globalThis.window; else globalThis.window = old; });
  const edits = {analysis_series:'["Pressure","Run B"]',fit_model:'Linear',xerr_col:'Clock error'};
  const writes = [];
  globalThis.window = {figurecheckPlot:{
    prepare:async()=>({stamp:'same',state:'x_col=Time',settings:{},revision:1}),
    stamp:()=>'same', apply:async edit=>writes.push(edit)
  }};
  t.mock.method(globalThis,'fetch',async()=>Response.json({mode:'luna',answer:'Review this fit.',
    agent:{steps:[],edits,export:'PDF'}}));
  const ask = ok => askAssistant('luna','Use the other run',[],{},null,true,'current','agent',
    new AbortController().signal,undefined,undefined,async proposal=>{
      assert.deepEqual(proposal.changes[0],['Active series','Pressure / Run B']);
      assert.deepEqual(proposal.changes.at(-1),['Download option','PDF after applying']);
      return ok;
    });
  const rejected=await ask(false);
  assert.deepEqual(writes,[]);
  const accepted=await ask(true);
  assert.deepEqual(writes,[edits]);
  const turns=[rejected,accepted].map(reply=>({question:'Other run',tableContext:true,reply}));
  assert.deepEqual(conversation(turns,false,false),[]);
  const history=conversation(turns,false,true);
  assert.doesNotMatch(history[0].answer,/verified: applied/);
  assert.match(history[1].answer,/verified: applied/);
  assert.match(history[1].answer,/Offered download: PDF/);
});

test('a public time-series request keeps the matching clarification but no private spreadsheet',()=>{
  const asked='gemerate a graph of tsunami warning issuances over the years';
  assert.equal(route(asked,{},null),'research');
  const research={intent:'research',question:asked,reply:{clarify:true,generated:true,answer:'Which agency?'}};
  assert.equal(route('Japan JMA',{},null,research),'research');
  assert.equal(route('I meant Japan JMA',{},null,research),'research');
  assert.equal(route('Can you do that?',{},null,research),'research');
  const opened={...research,reply:{...research.reply,openedGraph:true}};
  assert.equal(route('Can you do that?',{},null,opened),'agent');
  assert.equal(route('Please research',{},null,research),'research');
  assert.equal(route('Fit my data',{},null,research),'plot');
  assert.equal(route('How do I change the legend?',helpAnswer('legend'),null,research),'ask');
  const history=conversation([research,
    {question:'about cells',intent:'research',tableContext:true,reply:{answer:'secret'}},
    {question:'Append row (2, 4)',intent:'research',reply:{answer:'private'}}],true,true);
  assert.deepEqual(history,[{question:asked,answer:'Which agency?',web:true}]);
  assert.equal(route('graph my data from 2010 to 2020',{},null),'plot');
});

test('an attached measurement file and its follow-ups do not turn into tutorials',()=>{
  const file={name:'observations.tsv'};
  const previous={question:'Plot it',intent:'plot',reply:{generated:true,clarify:true,answer:'Which trial?'}};
  assert.equal(route('Trial 2',{},file,previous),'plot');
  assert.equal(route('Pressure vs time',{},file),'plot');
  assert.equal(route('Explain these columns',{},file),'ask');
  for(const q of ['How should I interpret these results?', 'How can I read the residuals?', 'What do my points show?']) {
    assert.equal(workspaceIntent(q, route(q,helpAnswer(q),null,previous),true,null),'agent', q);
  }
  assert.equal(workspaceIntent('Where is Export?', 'local', true, null),'local');
  assert.match(helpAnswer('what is Combine with?').answer,/Calculate Y/);
  assert.match(helpAnswer('What are the different tabs?').answer,/Style/);
});

test('streamed chat reassembles split UTF-8, handles failures and previews a private graph', async t => {
  const original = globalThis.window;
  t.after(() => { if (original === undefined) delete globalThis.window; else globalThis.window = original; });
  globalThis.window = {};
  const progress = [];
  const graph = {source:'Web research', url:'/app?view='+'a'.repeat(20), workspace:'1'.repeat(32),
    title:'Test', x:'Year', y:'Count', rows:2, calculation:'Calculated from public records using Python.'};
  let result = {status:200, result:{answer:'Table', graph, mode:'sol',
    sources:[{title:'Table',url:'https://example.org/source'}],
    readings:{headers:['Year','Count'],source:'table',rows:[[2019,1],[2020,2]]}}};
  t.mock.method(globalThis, 'fetch', async (_, options) => {
    assert.equal(options.headers.Accept, 'application/x-ndjson');
    const encoded = new TextEncoder().encode('{"progress":"Searching","detail":"日本"}\n' +
      (result ? JSON.stringify(result)+'\n' : ''));
    const body = new ReadableStream({start(controller) {
      for (const byte of encoded) controller.enqueue(Uint8Array.of(byte));
      controller.close();
    }});
    return new Response(body, {headers:{'Content-Type':'application/x-ndjson; charset=utf-8'}});
  });
  const ask = () => askAssistant('sol','Graph annual counts',[],{},null,false,undefined,
    'research',new AbortController().signal,(...args)=>progress.push(args),undefined,async proposal=>{
      assert.deepEqual(progress[0], ['Searching','日本']);
      assert.equal(proposal.preview,graph.url.replace('/app?', '/plot?'));
      assert.ok(proposal.changes.some(([name,val])=>name==='Calculation' && val===graph.calculation));
      assert.doesNotMatch(JSON.stringify(proposal.changes), /AI-transcribed/);
      return true;
    });
  const accepted = await ask();
  assert.deepEqual(accepted.graph, graph);
  assert.equal(accepted.usedModel, 'sol');
  assert.equal(accepted.generated, true);
  result = {status:429, result:{error:'FigureCheck is busy.'}};
  assert.deepEqual(await ask(), {answer:'FigureCheck is busy.', warning:'No changes made.', clarify:true});
  result = {status:503, result:{error:'No verified sources.'}};
  assert.equal((await ask()).answer, 'No verified sources.');
  result = {status:503, result:{error:'No cited answer.',attemptedModel:'sol_xhigh'}};
  const failure=await ask();
  assert.equal(failure.attemptedModel,'sol_xhigh');
  assert.ok(!failure.generated && !failure.graph);
  result = null;
  await assert.rejects(ask(), /connection ended/);
});

test('an interrupted graph retains its cited answer but never opens a project', async t=>{
  const original=globalThis.window;
  t.after(()=>{if(original===undefined)delete globalThis.window;else globalThis.window=original;});
  globalThis.window={};
  const research={answer:'Findings [1]',sources:[{title:'Record',url:'https://example.org/a'}],usedModel:'sol_xhigh'};
  t.mock.method(globalThis,'fetch',async()=>new Response(
    JSON.stringify({progress:'Checking the numbers',research})+'\n',
    {headers:{'Content-Type':'application/x-ndjson'}}));
  const seen=[];
  const reply=await askAssistant('luna','Graph annual observations',[],{},null,false,undefined,
    'research',new AbortController().signal,(_,__,answer)=>seen.push(answer),undefined,()=>assert.fail());
  assert.equal(seen[0].answer,research.answer);
  assert.equal(reply.answer,research.answer);
  assert.equal(reply.graph,undefined);
  assert.equal(reply.usedModel,'sol_xhigh');
  assert.match(reply.warning,/No changes/);
});

test('a sourced dataset opens only after preview and consent; research payload omits session info',async t=>{
  const original=globalThis.window;
  t.after(()=>{if(original===undefined)delete globalThis.window;else globalThis.window=original;});
  const graph={source:'Web research',url:'/app?sid='+'1'.repeat(32)+'&workspace=figure',
    title:'Test',x:'Year',y:'A',ys:['A','B'],rows:2,kind:'Line',fit:'None'};
  const reply={answer:'Public series [1]',sources:[{url:'https://example.org/public',title:'Dataset'}],
    readings:{headers:['Year','A','B'],source:'table',rows:[[2001,2,3],[2002,4,5]]},graph};
  globalThis.window={figurecheckPlot:{prepare:async share=>{assert.equal(share,false);return {stamp:'rev'};},stamp:()=>'rev'}};
  t.mock.method(globalThis,'fetch',async (path,options)=>{
    const body=JSON.parse(options.body);
    assert.deepEqual(Object.keys(body).sort(),['history','intent','mode','question']);
    return Response.json(reply);
  });
  const ask=approve=>askAssistant('luna','Research and graph annual observations',[],{},null,true,'private',
    'research',new AbortController().signal,undefined,undefined,approve);
  assert.equal((await ask(async()=>false)).graph,undefined);
  const approved=await ask(async proposal=>{
    assert.match(proposal.preview,/^\/plot\?sid=/);
    assert.ok(proposal.changes.some(([name,val])=>name==='Vertical (Y)' && val==='A, B'));
    assert.equal(proposal.sources.length,1);
    assert.equal(proposal.research.answer,reply.answer);
    return true;
  });
  assert.deepEqual(approved.graph,graph);
  delete reply.sources;
  assert.equal((await ask(()=>assert.fail())).graph,undefined);
});

test('newcomer questions stay local and measurements stay in the workspace', () => {
  const prior = {intent:'agent',reply:{generated:true,answer:'Done.'}};
  for (const q of ['What is combine with?', 'What are all of the different tabs??', 'How do I start?', 'How do I use autocomplete?']) {
    const help = helpAnswer(q);
    assert.ok(!help.unmatched,q);
    assert.equal(route(q,help,null,prior),'local',q);
  }
  for (const q of ["What's the slope?", "What is the standard deviation of Y?", "Compare these series"]) {
    assert.equal(workspaceIntent(q,route(q,helpAnswer(q),null),true,null),'agent',q);
  }
  for (const q of ["What is a standard deviation?", "Research standard deviation", "Compare published papers about these samples"]) {
    assert.equal(workspaceIntent(q,'research',true,null),'research',q);
  }
});

test('distribution and category questions get offline help and plotting requests reach the editor', () => {
  for (const kind of ['histogram','bar chart','column chart','box plot']) {
    const q = 'How do I make a ' + kind + '?';
    const local = helpAnswer(q);
    assert.match(local.answer, /Setup/);
    assert.equal(route(q,local,null),'local');
    const request = kind + ' of Mass';
    const base = route(request, helpAnswer(request), null);
    assert.equal(base, 'plot');
    assert.equal(workspaceIntent(request,base,true,null), 'agent');
  }
});
