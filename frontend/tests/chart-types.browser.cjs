// Opt-in local browser regression: node tests/chart-types.browser.cjs http://127.0.0.1:8820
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
 const pick=async (kind,style=false,touch=false)=>{
   const trigger=sel((style?'[data-page="graph"]':'.chart-type-picker')+' button[role=combobox]');
   if (touch) await trigger.tap(); else await trigger.click();
   const opt=page.getByRole('option',{name:kind,exact:true});
   if(touch) await opt.tap(); else await opt.click();
   await pause(690);await settled();
   assert.equal((await state()).graph_type,kind==='Horizontal bar'?'Bar':kind);
   assert.equal(await sel('#preview-state').textContent(),'');
 };
 const change=async (action, preview=false)=>page.evaluate(async({action,preview})=>{
   const plot=window.figurecheckPlot;
   const {revision}=await plot.prepare(true);
   const result=await plot.apply(action,revision,new AbortController().signal,[],[],null,preview);
   return preview ? result.preview.startsWith('data:image/png;') : result.plotted;
 },{action,preview});
 const roundTrip=async()=>{
   const snapshot=await page.request.get(root+'/project.json'+new URL(page.url()).search);
   assert.equal(snapshot.status(),200);
   const restored=await page.request.post(root+'/project/import',{data:await snapshot.json()});
   assert.equal(restored.status(),200);
   await go(root+(await restored.json()).location);
 };
 const block=async text=>{
   await open(null,'Simple',{workspace:'data'});
   await cell(0,0).click();await paste(cell(0,0),text);
   await page.waitForFunction(()=>!document.querySelector('.table-editor.dirty'));
   await pause(630);await settled();
   await tap('[data-sheet-role=chart]');await pause(650);await settled();
 };
 const inspect=async (u,v)=>{
   const img=sel('#plot-preview');
   const {x,y}=await img.evaluate((el,{u,v})=>{
     const r=el.getBoundingClientRect();
     const scale=Math.min(r.width/el.naturalWidth,r.height/el.naturalHeight);
     return {x:r.left+r.width/2+(u-.5)*el.naturalWidth*scale,y:r.top+r.height/2+(v-.5)*el.naturalHeight*scale};
   },{u,v});
   await page.mouse.click(x,y);await sel('#reading[open]').waitFor();
   return sel('#reading-content').innerText();
 };
 await start();
 await page.goto(root+'/app');await tap('#paste-open');
 await sel('#paste-values').fill("8\n10\n12\n14\n16");
 await tap('#paste-plot');await page.waitForFunction(()=>!!window.figurecheckStudio);
 await settled();
 assert.equal((await state()).graph_type,'Histogram');
 assert.equal((await cell(0,0).inputValue()),'8');
 await open('Time,Height\n'+Array.from({length:501},(_,i)=>i+','+(3*i+2)).join('\n'));
 await sel('.chart-type-picker button[role=combobox]').click();
 await page.getByRole('option',{name:'Column',exact:true}).click();
 await sel('#preview-state[data-error]').waitFor();
 assert.match(await sel('#preview-state').textContent(),/500/);
 assert.equal(await page.evaluate(()=>window.figurecheckPlot.download('PNG').then(()=>true,()=>false)),false);
 await pick('Histogram');
 assert.match(await sel('[data-part=overview]').textContent(),/501/);
 console.log('Start-screen paste and large-chart recovery passed');
 await block('Room\tDistance (m)\tError\nWest\t23.1\t0.9\nSouth\t25.4\t0.5\nEast\t26.5\t0.3\nNorth\t24.0\t0.6');
 assert.equal((await state()).graph_type,'Column');
 assert.equal((await state()).yerr_col,'Error');
 assert.match(await inspect(.19,.5),/West: 23.1/);
 await btn('Show row').click();
 assert.equal(await cell(0,1).inputValue(),'23.1');
 await tap('[data-workspace-tab=figure]');await pause(400);
 await pick('Horizontal bar');
 assert.equal((await state()).x_label,'Distance (m)');
 await roundTrip();
 assert.equal((await state()).graph_type,'Bar');
 assert.equal((await state()).y_label,'Room');
 await pick('Histogram');
 const bins=sel('#histogram-bins');
 await bins.fill('2');await bins.press('Enter');await pause(700);await settled();
 await page.getByRole('checkbox',{name:'Show percent instead of count'}).click();await pause(700);await settled();
 await roundTrip();
 assert.equal((await state()).histogram_bins,'2');
 assert.equal((await state()).histogram_percent,'1');
 assert.match(await inspect(.25,.7),/2 of 4 measurements/);
 await btn('View summary').click();
 assert.match(await sel('[data-part=overview]').innerText(),/2 equal intervals/);
 await tap('.tab-button[data-tab=graph]');await pick('Box plot',true);
 console.log('Categories, error bars, inspectors, portable saves, bin counts and percentages passed');
 await block('Mass (g)\n12\n13\n14.5\n15\n17');
 assert.equal((await state()).graph_type,'Histogram');
 assert.equal((await state()).y_col,'Mass (g)');
 await open('Room,X,Y\nHall,1,3\nLobby,2,6\nBasement,3,9\nRoof,4,12');
 const action={graph_type:'Bar',x_col:'Room',y_col:'Y',title:'Y by Room',x_label:'Y',y_label:'Room'};
 assert(await change(action,true));
 assert.equal((await state()).graph_type,'Scatter');
 assert.deepEqual(await change(action),['Y']);
 assert.equal((await state()).x_col,'Room');
 await change('undo');
 assert.equal((await state()).x_col,'X');
 assert.equal((await state()).graph_type,'Scatter');
 await change('redo');
 assert.equal((await state()).x_col,'Room');
 await change({graph_type:'Histogram',histogram_bins:'3',histogram_percent:'true',title:'Distribution of Y',x_label:'Y',y_label:'Percent'});
 assert.equal((await state()).histogram_percent,'1');
 await change('undo');
 assert.equal((await state()).y_label,'Room');
 console.log('Single-column paste and preview/apply/undo/redo passed');
 await page.close();await start(true,'dark');
 await open('Mass (g)\n3.5\n4.0\n5.2\n5.6\n5.9\n6.3');
 assert.equal((await state()).graph_type,'Histogram');
 await btn('Tools').tap();await pick('Box plot',false,true);await btn('Figure').tap();
 await page.waitForFunction(()=>document.querySelector('#plot-preview').naturalWidth>300);
 assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 console.log('Mobile touch picker passed');
 assert.deepEqual(errors,[]);
 } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
