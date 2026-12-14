// Opt-in localhost test. Run after starting the web app: node tests/series.browser.cjs http://127.0.0.1:8765
const {chromium}=require('playwright');const assert=require('node:assert/strict');const root=process.argv[2]||'http://127.0.0.1:8820';
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true}); let page;const errors=[];
 const start=async(mobile=false,theme='light',width=1376,height=860)=>{
  page=await browser.newPage({viewport:mobile?{width:390,height:844}:{width,height},colorScheme:theme,hasTouch:mobile,isMobile:mobile});
  page.setDefaultTimeout(10000);
  await page.route("**/*",r=>new URL(r.request().url()).origin===root?r.continue():r.abort());
  page.on('pageerror',e=>errors.push(e.message.slice(0,120)));
  page.on('response',r=>{if(r.status()>=400)errors.push([new URL(r.url()).pathname,r.status()])});
 }
 const pause=ms=>page.waitForTimeout(ms);
 const sel=s=>page.locator(s).first();const btn=name=>page.getByRole("button",{name,exact:true}).last();
 const go=async url=>{await page.goto(url);await page.waitForFunction(()=>!!window.figurecheckStudio);await pause(450)};
 const open=async(data,mode='Simple',params={})=>{
   const init=await page.request.post(root+(data?'/upload':'/new'),{multipart:{workspace_mode:mode,...(data?{datafile:{name:'Ramp experiment.csv',mimeType:'text/csv',buffer:Buffer.from(data)}}:{})},maxRedirects:0});
   const url=new URL(init.headers().location,root);for (const [k,v] of Object.entries(params))url.searchParams.set(k,v);
   await go(url.href);
 };
 const cell=(r,c)=>page.locator('input[data-sheet-row="'+r+'"][data-sheet-column="'+c+'"]');
 const tap=async s=>sel(s).click();
 const paste=async (el,text)=>el.evaluate((item,str)=>{const clipboardData=new DataTransfer();clipboardData.setData('text/plain',str);item.dispatchEvent(new ClipboardEvent('paste',{bubbles:true,cancelable:true,clipboardData}))},text);
 const settled=async()=>{await page.waitForFunction(()=>!window.figurecheckStudio.pending() && !document.querySelector('.table-editor.dirty'));await page.waitForTimeout(180)};
 const state=()=>page.evaluate(()=>Object.fromEntries(window.figurecheckStudio.values()));
 try {
 assert.match(root, /^http:\/\/(?:127\.0\.0\.1|localhost):\d+$/);

 await start(false,'light',1680,940);
 page.setDefaultTimeout(20000);
 const ramp='X,Y,Y err,Y2,unc Y2\n1,2,0.1,1,0.05\n2,4,0.2,4,0.1\n3,6,0.3,9,0.12\n4,8,0.4,16,0.2';
 await open(ramp);
 assert.equal((await state()).graph_type,'Error bar');
 assert.equal((await state()).yerr_col,'Y err');
 await tap('#add-series');
 await sel('input[name=y_cols][value=Y2]').check();
 await pause(650);await settled();
 assert.equal((await state())['yerr_for:Y2'],'unc Y2');
 await tap('.tab-button[data-tab=graph]');
 await page.getByText('Colors and visible series',{exact:true}).click();
 const swatch=(label)=>page.getByLabel(label,{exact:true});
 const setColor=async (field,color)=>{await field.evaluate((el,c)=>{el.value=c;el.dispatchEvent(new Event('change',{bubbles:true}))},color);await pause(700);await settled()};
 const colorY=await swatch("Data color: Y").inputValue();
 await setColor(swatch('Data color: Y2'),'#ae4567');

 assert.equal(await swatch('Fit color: Y2').inputValue(),'#ae4567');
 assert.equal(await swatch('Data color: Y').inputValue(),colorY);
 await setColor(swatch('Fit color: Y2'),'#dc8631');
 await setColor(swatch('Data color: Y2'),'#722098');
 assert.equal(await swatch('Fit color: Y2').inputValue(),'#dc8631');
 await swatch('Match fit to data: Y2').click();await pause(500);await settled();
 assert.equal(await swatch('Fit color: Y2').inputValue(),'#722098');
 const addPane=async name=>{await tap('#workspace-add-pane');await tap('[data-add-workspace-pane='+name+']');await pause(460)};
 await addPane('chat');
 const divider=sel('.pane-divider[role=separator]');
 await divider.waitFor();
 const frame=await divider.boundingBox();
 const before=await divider.getAttribute('aria-valuenow');
 const x=frame.x+frame.width/2,y=frame.y+frame.height/2;
 await page.mouse.move(x,y);await page.mouse.down();await page.mouse.move(x+80,y,{steps:12});await page.mouse.up();
 const after=await divider.getAttribute('aria-valuenow');
 assert.ok(+after>+before);
 await divider.press('ArrowLeft');assert.ok(+(await divider.getAttribute('aria-valuenow'))<+after);
 await divider.press('Enter');assert.equal(await divider.getAttribute('aria-valuenow'),'50');
 await addPane('data');
 assert.equal(await page.locator('.pane-divider[role=separator]').count(),2);
 await addPane('figure');
 assert.equal(await page.locator('.pane-divider[role=separator]').count(),2);
 await open(null,'Simple',{workspace:'data'});
 await paste(cell(0,0),ramp.replaceAll(',','\t'));
 await pause(3300);await settled();

 assert.equal((await state()).yerr_col,'Y err');

 assert.deepEqual(errors,[]);
 console.log('Pasted errors, independent series colors and split panes passed');
 } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
