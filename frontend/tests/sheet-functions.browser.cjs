// Opt-in integration test. Only synthetic data, always in a fresh guest browser.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const root = process.argv[2] || 'http://127.0.0.1:8820';
assert.match(root, /^(http:\/\/127\.0\.0\.1:\d+|https:\/\/(?:dev\.)?figurecheck\.app)$/);
const columns = ['Rank','Code','Theory','DataAnalysis','Observation','PracticalTotal','GrandTotal','Award'];
const scores = Array.from({length:285}, (_,i) =>
  [i+1,'Test-'+i,300-i,100+i,40,140+i,440,['Gold','Silver','Bronze','HM',''][i%5]]);
const tabular = rows => rows.map(r=>r.join('\t')).join('\n');

(async () => {
  const browser = await chromium.launch({channel:'chrome',headless:true});
  const page = await browser.newPage({viewport:{width:1440,height:900}});
  page.setDefaultTimeout(root.startsWith("https") ? 45000 : 20000);
  const errors = [];
  const refreshes = [];
  page.on('pageerror',e=>errors.push(e.message));
  page.on('request', req=>{
    if (new URL(req.url()).pathname==='/refresh') refreshes.push(Date.now());
  });
  await page.route('**/*',r=>new URL(r.request().url()).origin===root?r.continue():r.abort());
  const cell = (r,c)=>page.locator('input[data-sheet-row="'+r+'"][data-sheet-column="'+c+'"]');
  const headings = n=>page.locator('.table-header-input').evaluateAll((els,n)=>els.slice(0,n).map(e=>e.value),n);
  const state = ()=>page.evaluate(()=>Object.fromEntries(window.figurecheckStudio.values()));
  const ready = async()=> {
    await page.waitForFunction(()=>!!window.figurecheckStudio && !!window.figurecheckSheet);
    await page.waitForFunction(()=>!window.figurecheckStudio.pending() && !document.querySelector('.table-editor:is(.dirty,.saving,[inert])'));
  };
  const open = async (workspace='data')=>{
    const res = await page.request.post(root+'/new',{multipart:{workspace_mode:'Pro'},maxRedirects:0});
    assert.ok(res.headers().location,'No new sheet: '+res.status());
    const url = new URL(res.headers().location,root);
    url.searchParams.set('workspace',workspace);
    await page.goto(url.href);
    await ready();
  };
  const paste = async (target, text)=>{
    await target.click();
    await target.evaluate((el,str)=>{
      const clipboardData = new DataTransfer();
      clipboardData.setData('text/plain',str);
      el.dispatchEvent(new ClipboardEvent('paste',{bubbles:true,cancelable:true,clipboardData}));
    },text);
  };
  const save = async()=>{
    assert.equal(await page.evaluate(()=>window.figurecheckSaveTableOnly()),true);
    await ready();
  };
  const editSetting = (name,value)=>page.evaluate(([name,value])=>{
    const field=document.getElementById('figure-form').elements.namedItem(name);
    field.value=value;
    field.dispatchEvent(new Event('change',{bubbles:true}));
  },[name,value]);
  const rename = page.locator('#rename-category');
  const label = rename.locator('input');
  const blank = page.getByRole('button',{name:'Rename (blank)',exact:true});
  const showCategories = async()=>{
    await page.locator('.tab-button[data-tab=data]').click();
    const section = page.locator('details:has(> #merge-series)');
    if (await section.getAttribute('open')===null) await section.locator('summary').click();
    await blank.scrollIntoViewIfNeeded();
  };
  const action = async fn=>{
    const [res] = await Promise.all([
      page.waitForResponse(r=>new URL(r.url()).pathname==='/analysis' && r.request().method()==='POST'),
      fn()
    ]);
    assert.ok(res.ok(),(await res.text()).slice(0,180));
    await ready();
  };
  const menu = async name=>{
    await page.locator('[data-sheet-menu]').click();
    await action(()=>page.getByRole('button',{name,exact:true}).click());
  };
  const random = async ()=>{
    const number=Number(await cell(0,1).inputValue());
    assert.ok(number>=0 && number<1 && await cell(0,1).inputValue()!=='');
    assert.ok(Math.abs(number*2-Number(await cell(0,2).inputValue()))<1e-8);
    return number;
  };
  try {
    fs.mkdirSync('output/demo',{recursive:true});
    await open();
    await page.locator('[data-toggle-navbar]').click();
    await page.locator('.table-toolbar [data-restore-navbar]').waitFor({state:'visible'});
    await paste(cell(0,0),tabular([columns,...scores]));
    console.log('First paste:',await headings(8),await cell(0,0).inputValue());
    await ready();
    await page.locator('.workspace-toolbar [data-restore-navbar]').click();
    assert.deepEqual(await headings(8),columns);
    assert.equal(await cell(0,0).inputValue(),'1');
    assert.equal((await state()).x_col,'Rank');
    assert.equal((await state()).y_col,'Theory');
    await page.evaluate(()=>window.figurecheckStudio.selectWorkspace('figure'));
    await ready();
    for (const [name,value] of [['group_col','Award'],['title','Scores by rank'],['title','Theory by rank']]) {
      refreshes.length=0;
      const start=Date.now();
      await editSetting(name,value);
      await ready();
      console.log(name,'request after',refreshes[0]-start,'ms, complete in',Date.now()-start,'ms');
      assert.equal(refreshes.length,1);
      assert.equal(await page.locator('#preview-state').textContent(),'');
    }
    const preview = page.locator('#plot-preview');
    const priorImage = await preview.getAttribute('src');
    let release;
    const held = new Promise(resolve=>release=resolve);
    await page.route('**/refresh', async route=>{
      const response=await route.fetch();
      await held;
      await route.fulfill({response});
    }, {times:1});
    await page.evaluate(()=>{
      window.appliedCharts = 0;
      document.addEventListener('figurecheck-rendered',()=>window.appliedCharts++);
    });
    refreshes.length=0;
    const firstRequest = page.waitForRequest(req=>new URL(req.url()).pathname==='/refresh');
    await editSetting('title','Painting old title');
    await firstRequest;
    await page.locator('.tab-button[data-tab=graph]').click();
    const title = page.locator('#chart-editor input[name=title]');
    await title.fill('Latest title');
    await title.press('Enter');
    assert.equal(await preview.getAttribute('src'),priorImage);
    release();
    await ready();
    assert.equal(await page.evaluate(()=>window.appliedCharts),1);
    assert.equal(refreshes.length,2);
    assert.equal((await state()).title,'Latest title');
    assert.notEqual(await preview.getAttribute('src'),priorImage);
    console.log('Editing during a slow render kept the old image until the latest one was ready.');
    await showCategories();
    await blank.click();
    await label.fill('Gold');
    await rename.getByRole('button',{name:'Apply'}).click();
    assert.equal(await label.evaluate(el=>el.validity.valid),false);
    await label.fill('No award');
    await rename.getByRole('button',{name:'Apply'}).click();
    await ready();
    assert.deepEqual(JSON.parse((await state()).group_names),[['(blank)','No award']]);
    assert.match(await page.locator('#fit-series').textContent(),/No award/);
    await showCategories();
    await page.screenshot({path:'output/demo/category-rename.png'});
    await page.reload();
    await ready();
    assert.deepEqual(JSON.parse((await state()).group_names),[['(blank)','No award']]);
    await showCategories();
    await blank.click();
    await rename.locator('[data-original]').click();
    await ready();
    assert.equal((await state()).group_names,undefined);
    assert.match(await page.locator('#fit-series').textContent(),/\(blank\)/);
    await page.locator('.workspace-tab[data-workspace-tab=data]').click();
    assert.equal(await cell(4,7).inputValue(),'');
    console.log('Rename blank group, validation, reload, original name and raw table passed.');
    await open();
    await paste(cell(0,0),'1\t2\t3\n4\t5\t6');
    await save();
    await page.locator('.table-editor [data-icon=undo]').click();
    await save();
    await paste(cell(0,0),tabular([columns,...scores.slice(0,10)]));
    assert.deepEqual(await headings(8),columns);
    assert.equal(await cell(0,0).inputValue(),'1');
    await save();
    await open();
    await paste(cell(0,0),'1\t=RAND()\t=B1*2\n2\t=RANDBETWEEN(1,6)\t=COMBIN(5,2)');
    await ready();
    const original = await random();
    assert.equal(Number(await cell(1,2).inputValue()),10);
    const roll = Number(await cell(1,1).inputValue());
    assert.ok(Number.isInteger(roll) && roll>=1 && roll<=6);
    await cell(0,0).click();
    await action(()=>page.keyboard.press('F9'));
    const next=await random();
    assert.notEqual(next,original);
    await action(()=>page.locator('.table-editor [data-icon=undo]').click());
    assert.equal(await random(),original);
    await menu('Recalculate formulas');
    const third=await random();
    assert.notEqual(third,original);
    await editSetting('title','Random test');
    await ready();
    assert.equal(await random(),third);
    await page.reload();
    await ready();
    assert.equal(await random(),third);
    await cell(2,0).click();
    await page.keyboard.type('=RAN');
    await page.locator('.formula-option').filter({hasText:/^RAND$/}).click();
    await page.keyboard.press('Enter');
    await ready();
    assert.equal(await cell(2,0).getAttribute('data-cell-formula'),'=RAND()');
    console.log('Random, dependent formulas, F9, Undo, menu, view-only refresh, reload and autocomplete passed.');
    await open();
    await paste(cell(0,0),'Name\tGroup\nJane\tAlpha\nLeo\tBeta');
    await ready();
    assert.equal(await cell(0,0).inputValue(),'Name');
    await menu('Use first row as headers');
    assert.deepEqual(await headings(2),['Name','Group']);
    assert.equal(await cell(0,0).inputValue(),'Jane');
    await action(()=>page.locator('.table-editor [data-icon=undo]').click());
    assert.deepEqual(await headings(2),['X','Y']);
    assert.equal(await cell(0,0).inputValue(),'Name');
    console.log('Manual header promotion and undo passed.');
    await page.goto(root+'/app');
    await page.locator('#paste-open').click();
    await page.locator('#paste-values').fill('North\t12\nSouth\t27\nEast\t31');
    await page.locator('#paste-plot').click();
    await ready();
    assert.equal(await cell(0,0).inputValue(),'North');
    assert.equal(Number(await cell(0,1).inputValue()),12);
    console.log('Start screen keeps the first text and number pair.');
    assert.deepEqual(errors,[]);
    console.log('Sheet checks passed.');
  } finally {
    if (errors.length) console.error(errors);
    await browser.close();
  }
})().catch(e=>{console.error(e); process.exitCode=1;});
