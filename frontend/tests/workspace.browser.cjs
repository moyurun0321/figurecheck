// Opt-in, local integration check: real table, formula engine and plot; simulated AI transport.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');

const root = new URL(process.argv[2] || 'http://127.0.0.1:8765').origin;
assert.match(root, /^http:\/\/(?:127\.0\.0\.1|localhost):\d+$/);
const raw = 'Time,Trial 1,Trial 2\n0,0,0\n1,2,3\n2,4,5\n3,6,7';

async function check(browser, mobile) {
  const page = await browser.newPage({
    viewport: mobile ? {width:390,height:844} : {width:1280,height:800},
    isMobile:mobile, hasTouch:mobile, colorScheme:mobile?'dark':'light'
  });
  const errors = [], asks = [];
  page.on('pageerror',e=>errors.push(e.message));
  page.on('response',r=>{if(r.status()>=400)errors.push(new URL(r.url()).pathname);});
  page.setDefaultTimeout(15000);
  const cell = (row,col) => page.locator('input[data-sheet-row="'+row+'"][data-sheet-column="'+col+'"]');
  const btn = name => page.getByRole('button',{name,exact:true}).last();
  const key = k => page.keyboard.press(k);
  const settled = () => page.waitForFunction(() => !window.figurecheckStudio.pending() &&
      !document.querySelector('.table-editor.dirty,.table-editor.saving'));
  const value = (row,col,expected) => page.waitForFunction(([r,c,v]) => {
    const el=document.querySelector('input[data-sheet-row="'+r+'"][data-sheet-column="'+c+'"]');
    return el && el.value!=='' && +el.value===v;
  },[row,col,expected]);

  // Page-only fixture. No server credentials, provider requests or persistent browser profile.
  await page.route('**/*', async route => {
    const url = new URL(route.request().url());
    if (url.origin!==root) return route.abort();
    if (url.pathname!=='/help/ask') return route.continue();
    const question = route.request().postDataJSON();
    asks.push(question);
    const table = Buffer.from(question.file.base64,'base64');
    assert.equal(table.toString(),raw);
    const start = await page.request.post(root+'/upload',{multipart:{
      workspace_mode:'Simple', datafile:{name:'trials.csv',mimeType:'text/csv',buffer:table}
    },maxRedirects:0});
    const initial = await page.request.get(new URL(start.headers().location,root).href);
    const sid = (await initial.text()).match(/<input type="hidden" name="sid" value="([a-f0-9]{32})"/)[1];
    const saved = await page.request.post(root+'/app',{form:{
      sid,x_col:'Time',y_col:'Trial 1',...(asks.length>1?{y_cols:'Trial 2'}:{})
    },maxRedirects:0});
    const project = new URL(saved.headers().location,root);
    assert.match(project.search,/^\?view=[a-zA-Z0-9_-]{20}$/);
    return route.fulfill({json:{mode:'luna',answer:'The trials are ready.',graph:{
      url:project.pathname+project.search,workspace:sid,source:'Spreadsheet',title:'Trials',rows:4,x:'Time',
      y:'Trial 1',ys:asks.length>1?['Trial 1','Trial 2']:['Trial 1'],fit:'None'
    }}});
  });
  await page.goto(root+'/app');
  await page.evaluate(()=>{
    document.body.setAttribute('data-ai-help','');
    Object.defineProperty(window,'figurecheckAiIdentity',{value:undefined,configurable:true});
  });
  await page.locator('[data-help-chat]:visible').first().click();
  await page.locator('.help-chat input[type=file]').setInputFiles({
    name:'trials.csv',mimeType:'text/csv',buffer:Buffer.from(raw)
  });
  await btn('Preview an editable graph').click();
  await page.waitForFunction(()=>document.querySelector('.help-preview img')?.naturalWidth>100);
  await btn('Revise').click();
  await page.getByText('Preview not applied. What would you like to change?').waitFor();
  await page.locator('.help-compose textarea').fill('Both trials please');
  await btn('Send question').click();
  await btn('Apply').click();
  await page.locator('.help-restore').waitFor();
  assert.equal(asks.length,2);
  assert.match(asks[1].history[0].answer,/Unapplied proposal/);
  assert.ok(!asks.some(q=>q.workspace || q.table || q.state));
  assert.equal(await page.evaluate(()=>window.figurecheckStudio.values().get('y_cols')),'Trial 2');

  await page.locator(mobile?'[data-phone-view=data]':'[data-workspace-tab=data]').click();
  await cell(0,3).click();
  await page.keyboard.type('=av');
  if(mobile) await page.locator('.formula-option').first().tap();
  else await key('Tab');
  assert.equal(await cell(0,3).inputValue(),'=AVERAGE(');
  await page.keyboard.type('B1:C1)');
  await key('Enter');
  await value(0,3,0);
  await cell(0,3).click();
  await key('Shift+ArrowDown');
  await key('Control+d');
  await value(1,3,2.5);
  await settled();
  await cell(1,2).click();
  await key('8');
  await key('Enter');
  await value(1,3,5);
  await settled();
  await cell(0,0).click();
  if(mobile) await btn('Sheet actions').tap();
  else await cell(0,0).click({button:'right'});
  await btn('Sort descending').click();
  await value(0,0,3);
  await value(2,3,5);
  await settled();
  await btn('Undo').click();
  await value(0,0,0);
  await settled();
  await page.reload();
  await page.waitForFunction(()=>!!window.figurecheckStudio);
  await value(1,3,5);
  assert.equal(await cell(1,3).getAttribute('data-cell-formula'),'=AVERAGE(B2:C2)');
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  assert.deepEqual(errors,[]);
  await page.close();
  console.log(mobile?'Phone passed':'Desktop passed');
}

(async()=>{
  const browser=await chromium.launch({channel:process.env.PLAYWRIGHT_CHANNEL||'chrome',headless:true});
  try { await check(browser,false); await check(browser,true); }
  finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
