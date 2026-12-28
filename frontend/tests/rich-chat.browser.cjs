// Use a disposable local server with AI enabled. No live account, uploads or model calls.
const assert = require('node:assert/strict');
const {chromium} = require('playwright');
const fs = require('node:fs');
const base = process.env.FIGURECHECK_PREVIEW || 'http://127.0.0.1:8820';
if (!['localhost','127.0.0.1'].includes(new URL(base).hostname)) throw Error('Local test only');
fs.mkdirSync('output/demo',{recursive:true});

const answer = [
  '### Comparing two rates',
  'The **second** measurement is larger. See the observations [1].',
  '', '\\[ v = \\frac{\\Delta x}{\\Delta t} \\qquad E = mc^2 \\]', '',
  '| Run | Distance (m) | Time (s) |',
  '| --- | ---: | ---: |', '| 1 | 8 | 4 |', '| 2 | 18 | 3 |', '',
  '```mermaid', 'flowchart TD','A[Measure distance] --> C[Calculate speed]',
  'B[Measure time] --> C','C --> D[Compare runs]','```','',
  'Use \\(v_2\\) for the second run.',
  '```python','speed = distance / time','```',
  '<img src="/not-allowed" onerror="alert(1)">',
].join('\n');
async function check(browser,width) {
  const page=await browser.newPage({viewport:{width,height:890},colorScheme:width<500?'dark':'light',hasTouch:width<500});
  const errors=[], calls=[];
  page.setDefaultTimeout(8500);
  page.on('pageerror',e=>errors.push(e.message));
  page.on('console',e=>{if(e.type()==='error') console.log(e.text().slice(0,140));});
  await page.route('**/*',r=>{
    const url=new URL(r.request().url());
    if(url.origin!==base)return r.abort();
    if(url.pathname==='/not-allowed')errors.push('Loaded model HTML');
    if(url.pathname!=='/help/ask')return r.continue();
    calls.push(r.request().postDataJSON());
    const data={answer,mode:'sol_xhigh',sources:[{title:'Observations',url:'https://example.org/data'}]};
    return r.fulfill({json:data});
  });
  await page.goto(base+'/app?build=ai');
  await page.locator('.model-toggle').waitFor();
  await page.evaluate(()=>{window.figurecheckAiIdentity=undefined;});
  const input=page.locator('textarea[aria-label="Ask FigureCheck"]');
  await input.fill('Compare annual observations in a table and explain the rates with a diagram');
  await input.press('Enter');
  const block=page.locator('.answer-rich').last();
  await block.locator('math').first().waitFor();
  assert.equal(await block.locator('math').count(),2);
  assert.equal(await block.locator('mfrac').count(),1);
  assert.equal(await block.locator('svg.answer-diagram rect').count(),4);
  assert.equal(await block.locator('tbody tr').count(),2);
  assert.equal(await block.locator('a.help-cite').count(),1);
  assert.equal(await block.locator('[aria-label="Copy table"]').count(),1);
  assert.equal(await block.locator('[aria-label="Copy code"]').count(),1);
  assert.equal(await block.locator('img').count(),0);
  assert.ok(await page.locator('.help-log').evaluate(el=>el.scrollWidth<=el.clientWidth+2));
  await block.locator('table').scrollIntoViewIfNeeded();
  await page.screenshot({path:'output/demo/rich-'+width+'.png'});
  await input.fill('can you graph how many 気象特別警報 has been reeleased in Japan from 2013 to 2026');
  await input.press('Enter');
  await page.waitForFunction(()=>document.querySelectorAll('.answer-rich').length===2);
  assert.equal(calls.at(-1).intent,'research');
  assert.ok(!calls.at(-1).table);
  assert.deepEqual(errors,[]);
  await page.close();
  console.log('Rich answers and research routing passed',width);
}
(async()=>{
  const browser=await chromium.launch({channel:process.env.FIGURECHECK_BROWSER || 'chrome'});
  try {for(const width of [1280,390]) await check(browser,width);}
  finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
