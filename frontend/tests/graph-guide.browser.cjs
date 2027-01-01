// Guest-only check: node frontend/tests/graph-guide.browser.cjs https://dev.figurecheck.app
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const origin=process.argv[2] || process.env.FIGURECHECK_PREVIEW;
assert.match(origin,/^(http:\/\/(localhost|127\.0\.0\.1):\d+|https:\/\/dev\.figurecheck\.app)$/);
fs.mkdirSync('output/demo',{recursive:true});

async function run() {
  const browser=await chromium.launch({channel:'chrome'});
  const page=await browser.newPage({viewport:{width:1376,height:860},colorScheme:'light'});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const screen=name=>page.screenshot({path:'output/demo/series-'+name+'.png'});
  const btn=name=>page.getByRole('button',{name,exact:true});
  const wait=()=>page.waitForFunction(()=>window.figurecheckStudio && !window.figurecheckStudio.pending());
  const open=async data=>{
    await page.goto(origin+'/app',{timeout:60000});
    await page.locator('#paste-open').click();
    await page.locator('#paste-values').fill(data);
    await page.locator('#paste-plot').click();
    await page.locator('.gs-toggle').waitFor();
    await wait();
  };
  try {
    await open('1\n3\n5\n3\n6');
    await page.locator('.gs-toggle').click();
    assert.equal(await page.locator('#gs-steps button[data-step]').count(),8);
    assert.equal(await page.locator('#gs-steps [data-step=x], #gs-steps [data-step=fit], #gs-steps [data-step=errors]').count(),0);
    await page.locator('#gs-steps [data-step=bins]').click();
    await btn('Step 4 of 8: Group values').waitFor();
    await page.locator('#histogram-bins').waitFor();
    await open('Time\tHeight\n1\t8\n2\t9\n3\t10\n4\t7\n5\t14');
    await page.locator('.gs-toggle').click();
    await screen('guide-light');
    await page.locator('#gs-steps [data-step=x]').click();
    await btn('Next: Choose Y and series').click();
    await btn('Skip to Label the graph').click();
    await btn('Step 7 of 10: Label the graph').waitFor();
    await page.locator('[data-menu=View]').click();
    await page.locator('[data-command=code]').click();
    const editor=page.getByRole('dialog',{name:'Code editor'});
    await editor.getByLabel('Add example').selectOption({label:'Second axis: running total'});
    await editor.getByText('Preview ready',{exact:true}).waitFor();
    assert.equal(await page.locator('.gs-toggle').getAttribute('aria-label'),'Step 7 of 10: Label the graph');
    const code=await editor.getByLabel('Graph code',{exact:true}).inputValue();
    await screen('editor-light');
    await editor.getByRole('button',{name:'Apply',exact:true}).click();
    await editor.waitFor({state:'hidden'});
    await wait();
    await page.reload();
    await page.locator('.gs-toggle').waitFor();
    await wait();
    assert.equal(await page.locator('[name=plot_code]').inputValue(),code);
    await page.setViewportSize({width:390,height:844});
    await page.locator('.gs-toggle').click();
    await page.locator('#gs-steps .gs-code').click();
    await editor.getByText('Current graph',{exact:true}).waitFor();
    assert.equal(await editor.getByLabel('Graph code',{exact:true}).inputValue(),code);
    assert.ok(await editor.locator('img').evaluate(el=>el.naturalWidth>0));
    assert.deepEqual(errors,[]);
    console.log('Verified histogram steps, guided axes and labels, second axis, reload, and mobile preview:',origin);
  } catch(e) {
    await screen('guide-error');
    console.log(errors);
    throw e;
  } finally {
    await browser.close();
  }
}
run().catch(e=>{console.error(e.message.slice(0,450));process.exitCode=1;});
