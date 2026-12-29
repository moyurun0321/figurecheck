// Run with: python tests/run_web_series_browser.py. Public answers are fixtures, not measurements.
const assert = require('node:assert/strict');
const {chromium} = require('playwright');
const fs = require('node:fs');
const base = process.env.FIGURECHECK_PREVIEW || 'http://127.0.0.1:8820';
if (!['localhost','127.0.0.1'].includes(new URL(base).hostname)) throw Error('Local test only');
fs.mkdirSync('output/demo',{recursive:true});

async function check(browser) {
  const errors=[], calls=[];
  const page=await browser.newPage({viewport:{width:1440,height:925},colorScheme:'dark'});
  page.setDefaultTimeout(12000);
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>{
    const url=new URL(r.request().url());
    if(url.origin!==base)return r.abort();
    if(url.pathname==='/help/ask') {
      const request=r.request().postDataJSON();
      calls.push(request);
      if(request.question.startsWith('Change the graph title')) return r.fulfill({json:{answer:'Ready for edits.',mode:'luna'}});
      if(request.question.startsWith('Show a table')) return r.fulfill({json:{
        mode:'sol', sources:[{title:'Observations',url:'https://example.org/data'}],
        answer:['## Comparing annual totals [1]','','| Year | Trips (your data) | Flights (public [1]) |',
          '|---|---:|---:|','| 2020 | 35 | 9 |','| 2021 | 43 | 15 |','| 2022 | 58 | 12 (preliminary) |','',
          '\\(x^2\\)', '', '\x60\x60\x60tex', 'r=\\frac{a}{b}', '\x60\x60\x60',
          '\x60\x60\x60mermaid','flowchart LR','A[Count] --> B[Compare]','\x60\x60\x60',
        ].join('\n')
      }});
    }
    return r.continue();
  });
  const btn=name=>page.getByRole('button',{name,exact:true});
  const dialog=page.locator('.help-chat');
  const input=dialog.locator('textarea[aria-label="Ask FigureCheck"]');
  const send=async text=>{await input.fill(text);await input.press('Enter');};
  const pressed=async on=>assert.equal(await btn('Web search').getAttribute('aria-pressed'),String(on));
  const screen=async name=>page.screenshot({path:'output/demo/series-'+name+'.png'});
  const full=async()=>assert.ok(await dialog.evaluate(d=>d.clientWidth>=innerWidth-2 && d.clientHeight>=innerHeight-2));
  const checkRich=async()=>{
    const rich=dialog.locator('.answer-rich').last();
    await rich.locator('mfrac').waitFor();
    assert.equal(await rich.locator('math').count(),2);
    assert.equal(await rich.locator('table tbody tr').count(),3);
    assert.equal(await rich.locator('thead a.help-cite').count(),1);
    assert.equal(await rich.locator('svg.answer-diagram rect').count(),2);
    assert.match(await rich.locator('td').last().textContent(),/preliminary/);
    await rich.locator('table').scrollIntoViewIfNeeded();
    assert.ok(await dialog.locator('.help-log').evaluate(e=>e.scrollWidth<=e.clientWidth+2));
    assert.ok(await dialog.locator('header').evaluate(e=>e.scrollWidth<=e.clientWidth+2));
    assert.ok(await dialog.locator('#help-title').evaluate(e=>e.scrollWidth<=e.clientWidth+2));
  };
  try {
    await page.goto(base+'/app?build=ai');
    await input.waitFor();
    await page.evaluate(()=>{window.figurecheckAiIdentity=undefined;});
    await send('Graph annual trips from 2020 to 2022');
    await btn('Apply').click();
    await btn('Restore chat').click();
    await page.evaluate(()=>{window.figurecheckAiIdentity=undefined;});
    await pressed(true);
    const sheet=page.locator('#figure-form [name=sid]');
    const workspace=await sheet.inputValue();
    await send('On the same graph, plot the number of flights');
    await btn('Share and send').click();
    await dialog.getByText('Local or all flights?',{exact:true}).waitFor();
    await send('all flights');
    await dialog.getByText('Add this series to the current graph?').waitFor();
    assert.equal(calls.at(-1).intent,'research_table');
    assert.ok(calls.at(-1).history.some(t=>t.question.startsWith('On the same graph')));
    await dialog.locator('img[alt="Proposed graph"]').waitFor();
    await btn('Expand chat to full screen').click();
    await full();
    await dialog.locator('img[alt="Proposed graph"]').waitFor();
    await btn('Return to sidebar').click();
    await screen('preview');
    await btn('Apply').click();
    await dialog.locator('.help-applied').waitFor();
    await dialog.locator('.help-turn').last().locator('table').waitFor();
    assert.equal(await sheet.inputValue(),workspace);
    assert.equal(await page.evaluate(()=>window.figurecheckPlot.history().undoColumn),'Flights');
    await pressed(true);
    await btn('Undo graph change').click();
    await btn('Apply').click();
    await page.waitForFunction(()=>window.figurecheckPlot.history().redoColumn==='Flights');
    await pressed(true);
    await send('Show a table with the measurements');
    await checkRich();
    assert.match(calls.at(-1).history.at(-1).answer,/Added series/);
    assert.match(calls.at(-1).history.at(-1).answer,/Flight counts/);
    assert.doesNotMatch(calls.at(-1).history.at(-1).answer,/settings|Match by|Trips/);
    await input.fill('keep this draft');
    await screen('floating');
    await btn('Expand chat to full screen').click();
    await full();
    await checkRich();
    await page.keyboard.press('Escape');
    await btn('Expand chat to full screen').waitFor();
    assert.equal(await input.inputValue(),'keep this draft');
    await btn('Dock chat').click();
    await btn('Undock chat').waitFor();
    await checkRich();
    await screen('docked');
    const width=(await dialog.boundingBox()).width;
    await btn('Expand chat to full screen').click();
    await full();
    await checkRich();
    await screen('expanded');
    await btn('Return to chat pane').click();
    await btn('Undock chat').waitFor();
    assert.equal((await dialog.boundingBox()).width,width);
    assert.equal(await input.inputValue(),'keep this draft');
    await btn('Undock chat').click();
    await btn('Minimize chat').click();
    await btn('Restore chat').click();
    await pressed(true);
    await send('Change the graph title to Observations');
    await dialog.getByText('Ready for edits.',{exact:true}).waitFor();
    assert.equal(calls.at(-1).intent,'plot');
    await pressed(true);
    await dialog.locator('input[type=file]').setInputFiles({name:'sample.csv',mimeType:'text/csv',buffer:Buffer.from('a,b\n1,2')});
    await pressed(true);
    await dialog.getByText('sample.csv',{exact:true}).click();
    await pressed(true);
    await btn('Clear chat').click();
    await pressed(true);
    await btn('Web search').click();
    await pressed(false);
    await page.setViewportSize({width:390,height:844});
    await full();
    assert.equal(await btn('Expand chat to full screen').isVisible(),false);
    await page.setViewportSize({width:1440,height:925});
    await page.reload();
    await page.locator('.doc-assist').click();
    await pressed(false);
    await page.evaluate(()=>{window.figurecheckAiIdentity=undefined;});
    const before = calls.length;
    const compare = 'Compare days /year across the most populous regions and plot a graph';
    await send(compare);
    await dialog.getByText('May I access the internet?',{exact:true}).waitFor();
    assert.equal(calls.length,before);
    await btn('No').click();
    await dialog.getByText(/didn’t search/).waitFor();
    await pressed(false);
    assert.equal(calls.length,before);
    await page.setViewportSize({width:390,height:844});
    await send(compare);
    await btn('Yes').waitFor();
    await screen('permission');
    await btn('Yes').click();
    await dialog.locator('.help-sites').filter({hasText:'example.org'}).waitFor();
    await dialog.getByRole('timer').filter({hasText:'1s'}).waitFor();
    await screen('working');
    await btn('Apply').waitFor();
    assert.equal(calls.length,before+1);
    assert.equal(calls.at(-1).intent,'research');
    assert.equal(calls.at(-1).question,compare);
    assert.ok(!calls.at(-1).table && !calls.at(-1).state);
    await btn('Cancel').click();
    await pressed(true);
    await dialog.getByText(/Worked for/).last().waitFor();
    await btn('Web search').click();
    await page.goto(base+'/app?build=ai');
    await input.waitFor();
    await page.evaluate(()=>{window.figurecheckAiIdentity=undefined;});
    await send('Find population figures for the two regions');
    await btn('Yes').click();
    await dialog.getByText('Data',{exact:false}).last().waitFor();
    await dialog.getByText(/Worked for/).last().waitFor();
    assert.deepEqual(calls.slice(-2).map(c=>c.intent),['ask','research']);
    await pressed(true);
    assert.deepEqual(errors,[]);
    console.log('Verified graph navigation, clarification, overlay, undo, rich sidebar, fullscreen and sticky web search.');
  } catch(e) {
    await screen('failure');
    console.log((await dialog.innerText().catch(()=>'' )).slice(-690),errors,calls.map(c=>c.intent));
    throw e;
  } finally {await page.close();}
}
(async()=>{
  const browser=await chromium.launch({channel:process.env.FIGURECHECK_BROWSER || 'chrome'});
  try {await check(browser);} finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
