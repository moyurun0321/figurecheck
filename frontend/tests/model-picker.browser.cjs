// Run against a disposable, local server with AI enabled. All AI replies are intercepted.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const base = process.env.FIGURECHECK_PREVIEW || 'http://127.0.0.1:8820';
if (!['localhost','127.0.0.1'].includes(new URL(base).hostname)) throw Error('Local test only');
fs.mkdirSync('output/demo',{recursive:true});
async function check(browser,width) {
  const page = await browser.newPage({viewport:{width,height:850},colorScheme:'dark',hasTouch:width<500});
  page.setDefaultTimeout(6500);
  const calls = [], errors = [];
  let release;
  const first = new Promise(resolve=>{release=resolve;});
  page.on('pageerror', e=>errors.push(e.message));
  await page.route('**/*', async r=>{
    const url = new URL(r.request().url());
    if (url.origin !== base) return r.abort();
    if (url.pathname !== '/help/ask') return r.continue();
    calls.push(r.request().postDataJSON());
    if(calls.length===1) await first;
    return r.fulfill({json:{mode:'sol_xhigh',answer:'Response '+calls.length,tier:calls.length===1?'fast':'default'}});
  });
  await page.goto(base+'/app?build=ai');
  const button=page.locator('.model-toggle');
  await button.click();
  const menu=page.locator('.model-menu');
  const rail=menu.locator('.model-rail');
  const fast=menu.locator('.fast-toggle');
  const input=menu.locator('input[type=range]');
  await page.waitForTimeout(340);
  assert.equal(await menu.locator('.fc-range-thumb').count(),0);
  assert.equal(await menu.locator('.model-fill i').count(),0);
  assert.equal(await rail.locator(':scope > i').count(),5);
  assert.ok(await rail.locator(':scope > i').evaluateAll(nodes=>nodes.every(n=>{
    const style=getComputedStyle(n);
    return n.offsetWidth===4 && n.offsetHeight===4 && style.borderRadius==='50%';
  })));
  const box=await rail.boundingBox(), y=box.y+box.height/2;
  await page.mouse.move(box.x,y);
  await page.mouse.down();
  await page.mouse.move(box.x+box.width*.71,y,{steps:8});
  await page.waitForTimeout(140);
  const knob=await rail.locator('b').boundingBox();
  assert.ok(knob.width>28 && Math.abs(knob.x+knob.width/2-box.x-box.width*.71)<2);
  await page.mouse.up();
  await page.waitForTimeout(280);
  assert.equal(await input.inputValue(),'3');
  const cost = menu.getByRole('tooltip');
  if(width<500) await fast.tap();
  else {
    await fast.hover();
    await cost.waitFor();
    await fast.click();
  }
  await cost.waitFor();
  assert.match(await cost.textContent(),/2× usage/);
  const tip=await cost.boundingBox();
  assert.ok(tip.x>=0 && tip.x+tip.width<=width && tip.y>=0);
  await page.screenshot({path:'output/demo/fast-cost-'+width+'.png'});
  await page.waitForTimeout(220);
  assert.match(await menu.textContent(),/Extra High/);
  assert.ok(await menu.locator('.model-fill i').count()>0);
  await menu.screenshot({path:'output/demo/selector-'+width+'.png'});
  for(const key of ['Home','ArrowRight','ArrowRight','ArrowRight','End']) {
    await input.press(key);
    assert.equal(await fast.getAttribute('aria-pressed'),'true');
  }
  assert.match(await button.textContent(),/Astra/);
  await input.press('ArrowLeft');
  await input.press('Escape');
  await page.reload();
  await button.waitFor();
  assert.match(await button.textContent(),/Sol/);
  await page.evaluate(()=>{window.figurecheckAiIdentity=undefined;});
  const field=page.locator('textarea[aria-label="Ask FigureCheck"]');
  const ask=async text=>{await field.fill(text);await field.press('Enter');};
  await ask('Explain how to select my vertical axis');
  await page.waitForFunction(()=>document.querySelector('.help-turn [role=status]') || document.querySelector('.help-turn .help-question'));
  await ask('What about a second line?');
  await ask('And a third line?');
  await field.fill('Unsent draft');
  await page.locator('.help-queue button[aria-label="Remove queued message 2"]').waitFor();
  assert.equal(calls.length,1);
  assert.equal(calls[0].mode,'sol_xhigh');
  assert.equal(calls[0].fast,true);
  release();
  await page.getByText('Response 3',{exact:true}).first().waitFor();
  assert.equal(await field.inputValue(),'Unsent draft');
  assert.equal(calls.length,3);
  assert.deepEqual(calls.map(c=>c.history.length),[0,1,2]);
  assert.equal(calls[2].history[1].answer,'Response 2');
  const meta=await page.locator('.reply-meta').allTextContents();
  assert.match(meta[0],/Sol Extra High.*Fast/);
  assert.match(meta[2],/Sol Extra High.*Standard/);
  assert.deepEqual(errors,[]);
  console.log('Passed: '+width+'px, model slider, Fast, reload, queue, draft and attribution.');
  await page.close();
}
(async()=>{
  const browser=await chromium.launch({channel:process.env.FIGURECHECK_BROWSER || 'chrome'});
  try { for(const width of [1440,390]) await check(browser,width); }
  finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
