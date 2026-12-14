// Capture the public lessons in a disposable browser using only practice data.
const {chromium} = require("playwright");
const path = require("node:path");
const fs = require("node:fs");
const assert = require("node:assert/strict");
const base = process.env.FIGURECHECK_PREVIEW || "http://127.0.0.1:8820";
if (!["127.0.0.1", "localhost"].includes(new URL(base).hostname)) throw Error("Use a local preview");
const output = path.resolve(__dirname, "../output/walkthroughs");
const catalog = require("../src/figurecheck/web/static/lessons/index.json");
const W = 1376, H = 860, ratio = 1.5;
const samples = "1\t2.2\n2\t4.1\n3\t5.8\n4\t8.2\n5\t10.1\n6\t12.0\n7\t14.3\n8\t15.9";

async function record(browser, slug, scenario) {
  const folder = path.join(output,slug);
  fs.mkdirSync(folder,{recursive:true});
  const page = await browser.newPage({
    viewport:{width:W,height:H}, deviceScaleFactor:ratio, reducedMotion:"reduce",
    colorScheme:"light", acceptDownloads:true, locale:"en-US"
  });
  const errors = [], frames = [];
  await page.route("**/*", r=>new URL(r.request().url()).origin===base ? r.continue() : r.abort());
  page.on("pageerror", e=>errors.push(e.message));
  page.on("response", r=>{
    const file = new URL(r.url()).pathname;
    // When bootstrapping a new set, poster rendering follows the UI recording.
    if (r.status()>=400 && !(process.env.FIGURECHECK_BOOTSTRAP && file.match(/^\/static\/lessons\/[\w-]+\.jpg$/))) {
      errors.push([file,r.status()]);
    }
  });
  page.setDefaultTimeout(9000);
  const wait = ms=>page.waitForTimeout(ms);
  const el = s=>typeof s==="string"?page.locator(s).first():s;
  const click = async s=>{await el(s).click(); await wait(130);};
  const press = key=>page.keyboard.press(key);
  const cell = (row,col)=>el('[data-sheet-row="'+(row-1)+'"][data-sheet-column="'+(col-1)+'"]');
  const header = col=>page.locator('input.table-header-input').nth(col-1);
  const button = name=>page.getByRole("button",{name,exact:true}).last();
  const settle = async ()=>{
    await wait(320);
    await page.waitForFunction(()=>!!window.figurecheckStudio && !window.figurecheckStudio.pending() &&
      !document.querySelector(".table-editor.dirty") && [...document.querySelectorAll("#plot-preview")].every(e=>!e.src||e.complete));
    await wait(240);
  };
  const practice = async ()=>{
    const response = await page.request.post(base+"/tutorial/start",{form:{slug},maxRedirects:0});
    const url = new URL(response.headers().location,base);
    await page.addInitScript(id=>sessionStorage.setItem("figurecheck-tour-seen:"+id,"1"),url.searchParams.get("sid"));
    await page.goto(url.href);
    await settle();
  };
  const startup = async ()=>{await page.goto(base+"/app");await wait(340);};
  const box = async s=>{
    if (!s || Array.isArray(s)) return s;
    const control = el(s);
    const node = await control.evaluate(e=>e.matches(".fc-native-control")) ? control.locator("..") : control;
    await node.waitFor({state:"visible"});
    let {x,y,width,height} = await node.boundingBox();
    if (s==="#plot-preview") {
      const shape = await node.evaluate(img=>img.naturalWidth/img.naturalHeight);
      const w=Math.min(width,height*shape), h=w/shape;
      return [x+(width-w)/2,y+(height-h)/2,w,h];
    }
    return [x,y,width,height];
  };
  const center = ([x,y,w,h])=>[x+w/2,y+h/2];
  const drag = async (start,end)=>{
    await page.mouse.move(...center(await box(start)));
    await page.mouse.down();
    await page.mouse.move(...center(await box(end)),{steps:10});
    await page.mouse.up();
    await wait(140);
  };
  // step and second are a location in the same timeline as the chapter and caption files.
  async function take(step,second,area,target,action="click",note="") {
    await page.evaluate(()=>document.fonts.ready);
    const n = frames.length;
    const focus = await box(area), mark = await box(target);
    const file = String(n).padStart(2,"0")+".png";
    await page.screenshot({path:path.join(folder,file),animations:"disabled",caret:"hide"});
    frames.push({at:7*(step-1)+second,file,focus,mark,action,note});
  }
  async function type(s,text) {
    await el(s).fill(text);
    await press("Enter");
    await wait(200);
  }
  const glass = s=>el(s).locator("..").locator("button[role=combobox]").first();
  const opt = name=>page.getByRole("option",{name,exact:true}).first();
  async function choose(s,text) {
    const popup = glass(s);
    if (await popup.count() && await popup.isVisible()) {
      if (await popup.getAttribute("aria-expanded")!=="true") await click(popup);
      await click(opt(text));
    } else await el(s).selectOption({label:text},{force:true});
    await settle();
  }
  const view = async name=>{await click('[data-workspace-tab="'+name+'"]');await settle();};
  const tab = async name=>{await click('[data-tab="'+name+'"]');await wait(170);};
  const menu = async name=>click('[data-menu="'+name+'"]');
  const command = name=>'[data-command="'+name+'"]';
  const range = async address=>type("#sheet-cell-reference",address);
  const paste = (s,text)=>el(s).evaluate((item,text)=>{
    const clipboardData=new DataTransfer();
    clipboardData.setData("text/plain",text);
    item.dispatchEvent(new ClipboardEvent("paste",{bubbles:true,cancelable:true,clipboardData}));
  },text);
  const plot = "#plot-preview", chart = "[data-sheet-role=chart]";
  const control = [968,84,404,412], sheet = [0,126,560,414], bar = [0,65,635,335];
  try {
    if (!["getting-started","csv-to-scatter-plot"].includes(slug)) await practice();
    await scenario(new Director({page,wait,el,button,press,box,click,type,cell,header,drag,settle,take,choose,glass,opt,
      tab,view,menu,command,range,paste,startup,plot,chart,control,sheet,bar}));
    assert.equal(frames[0].at,0);
    for (let i=1;i<frames.length;i++) assert(frames[i].at > frames[i-1].at);
    assert(frames.at(-1).at < 28);
    assert.deepEqual(errors,[]);
    fs.writeFileSync(path.join(folder,"story.json"),JSON.stringify({slug,ratio,frames},null,2));
    console.log(slug,frames.length,"shots");
  } catch (error) {
    await page.screenshot({path:path.join(folder,"failure.png")}).catch(()=>{});
    console.error(slug, "after",frames.length,"shots:", String(error).slice(0,370),error.stack?.split("\n").filter(s=>s.includes("record-lessons")).slice(0,2));
    process.exitCode = 1;
  } finally {await page.close();}
}

async function recordFormula(across,{page,take,cell,click,el,drag,settle,press,chart,plot,sheet,header,type,wait}) {
    const e1=cell(1,5),area=[0,144,792,339], zoom=[440,156,563,377];
    const choices=el(".formula-option").filter({hasText:"AVERAGE"});
    if (across) {
      await take(1,0,area,[183,212,418,56],"look");
      await take(1,2,area,header(5));
      await type(header(5),"Mean (m)");await wait(320);
      await take(1,4.4,[310,162,486,252],header(5),"look");
    } else {
      await take(1,0,sheet,[185,267,138,248],"look");
      await drag(cell(1,2),cell(8,2));
      await take(1,3.2,sheet,"#sheet-cell-reference","look","B1:B8");
    }
    await take(2,0,area,e1);
    await click(e1);
    await page.keyboard.type("=AV",{delay:90});
    await take(2,1.8,zoom,choices);
    await press("Tab");
    await take(2,4.6,area,e1,"type","=AVERAGE(");
    await take(3,0,area,cell(1,2),"down");
    const end = across?cell(1,4):cell(8,2);
    await drag(cell(1,2),end);
    await take(3,1.8,[0,157,769,418],end,"drag");
    await press("Enter");
    await settle();
    await click(e1);
    assert.equal(Number(await e1.inputValue()),across ? 2 : 9.075);
    await take(3,4.3,area,e1,"look");
    if (across) {
      const corner=e1.locator("..").locator("[data-fill-handle]");
      await take(4,0,[395,188,394,287],corner,"double");
      await corner.dblclick();
      await wait(220);
      await take(4,1.55,area,[603,268,138,246],"look");
      await click("[data-sheet-column-select='0']");
      await el("[data-sheet-column-select='4']").click({modifiers:["Control"]});
      await take(4,3.1,[0,110,776,429],chart);
      await click(chart);await settle();
      await take(4,4.75,plot,null,"look");
    } else {
      await take(4,0,[0,150,758,390],e1,"look","72.6 ÷ 8");
      await take(4,3.25,[425,169,481,240],e1,"look","9.075");
    }
  }

class Director {
  constructor(scene) {Object.assign(this,scene);}
  async frame(step,sec,selector,action="look",note="",h=300) {
    const node = this.el(selector);
    await node.evaluate(e=>{
      for (let p=e;p;p=p.parentElement) if(p.tagName==="DETAILS")p.open=true;
      e.scrollIntoView({block:"center",behavior:"instant"});
    });
    await this.wait(110);
    let [x,y,w,height]=await this.box(node);
    const width=Math.max(407,Math.min(w+32,777));
    h=Math.max(h,Math.min(height+42,495));
    const focus=[Math.min(W-width, Math.max(0,x+(w-width)/2)),Math.min(H-h,Math.max(85,y+(height-h)/2)),width,h];
    await this.take(step,sec,focus,node,action,note);
  }
  async grab(step,sec,note="",mark=null,part="full"){
    await this.settle();
    const [x,y,w,h]=await this.box(this.plot);
    const region={full:[x,y,w,h],legend:[x,y,Math.min(w,436),194],
      value:[x+w*.52,y+h*.08,.445*w,.54*h],
      residuals:[x,y+.641*h,w,h*.36],end:[x,y+.49*h,.5*w,.51*h]}[part];
    await this.take(step,sec,region,mark,"look",note);
  }
  field(name){
    const sel='[name="'+name+'"]';
    return this.page.locator('.fc-glass-text:has('+sel+') input:not(.fc-native-control),'+sel+':not(.fc-native-control)').first();
  }
  async input(name,value) {
    const field=this.field(name);
    await this.type(field,String(value));await this.settle();
    assert.equal(await this.el('[name="'+name+'"]').inputValue(),String(value));
  }
  async check(name,checked=true) {
    const input=this.el('input[name="'+name+'"]');
    if (await input.isChecked()!==checked) {
      await this.click(input.locator("xpath=ancestor::label[1]"));
      await this.settle();
    }
    assert.equal(await input.isChecked(),checked);
  }
  label(name) {return this.el('input[name="'+name+'"]').locator("xpath=ancestor::label[1]");}
  async fold(selector) {
    const details=this.el(selector).locator("xpath=ancestor::details[1]");
    if(!await details.evaluate(d=>d.open)) await this.click(details.locator("summary").first());
  }
  async pick(step,selector,choice,sec=0){
    const button=this.glass(selector);
    await this.frame(step,sec,button,"click");
    await this.click(button);
    const option=this.opt(choice);
    await this.frame(step,sec+1.7,option,"click");
    await this.choose(selector,choice);
  }
  async model(name){
    await this.el("#active-model").selectOption(name,{force:true});await this.settle();
    assert.equal(await this.el("#active-model").inputValue(),name);
  }
  async stats(sub="overview"){
    await this.tab("stats");
    await this.click('[data-stats-tab="'+sub+'"]');
    await this.wait(110);
  }
  async review() {
    await this.tab("export");
    if(!await this.el("#figure-review").evaluate(e=>e.open))await this.click("#figure-review>summary");
  }
  async copy(step,sec) {
    const button=this.el("[data-copy-fit]");
    await this.frame(step,sec,button,"click");
    await this.click(button);
    assert((await button.getAttribute("data-copy-fit")).length>6);
    await this.frame(step,sec+1.7,button);
  }
}

const lessons = {
  "select-chart-range":async({take,sheet,cell,drag,click,settle,chart,plot,el})=>{
    await take(1,0,sheet,[45,212,277,56],"look");
    await take(1,3.5,[0,202,437,318],cell(2,1));
    await take(2,0,[0,202,437,318],cell(2,1),"down");
    await drag(cell(2,1),cell(6,2));
    await take(2,1.5,[0,202,437,318],cell(6,2),"drag");
    await take(2,4.2,[0,126,573,355],"#sheet-cell-reference","look","A2:B6");
    await take(3,0,[0,114,641,367],chart);
    await click(chart);await settle();
    await take(3,2.3,plot,null,"look");
    await take(4,0,[0,70,944,430],"[data-clear-plot]");
    await click("[data-clear-plot]");await settle();
    assert(!(await el("[data-clear-plot]").isVisible()));
    await take(4,3,plot,null,"look","All 8 points");
  },
  "first-trend-line":async({take,click,choose,glass,opt,control,plot,box,tab,settle,el})=>{
    await tab("data");
    await take(1,0,[930,73,441,348],"[data-tab=fit]");
    await tab("fit");
    await take(1,3,control,"#active-model","look");
    await take(2,0,control,glass("#active-model"));
    await click(glass("#active-model"));
    await take(2,1.6,control,opt("Linear"));
    await choose("#active-model","Linear");
    await take(2,4,plot,null,"look");
    const [x,y,w,h]=await box(plot);
    await take(3,0,plot,[x+42,y+23,197,46],"look");
    await take(3,2.8,[x,y,425,218],[x+44,y+39,173,28],"look","About 2 per second");
    const residual=el("input[name=show_residuals]").locator("..");
    await take(4,0,[964,166,408,382],residual);
    await click(residual);await settle();
    await take(4,2.6,plot,null,"look");
    await take(4,4.7,[x,y+h*.63,w,h*.37],null,"look","Above and below zero");
  },
  "inspect-measurements":async({page,plot,take,box,button,click,cell,view})=>{
    const [x,y,w,h]=await box(plot), px=x+w*.737,py=y+h*.307;
    const dot=[px-11,py-11,22,22];
    await take(1,0,plot,null,"look");
    await take(1,2.9,[px-232,py-163,459,338],dot,"look");
    await take(2,0,[px-232,py-163,459,338],dot);
    await page.mouse.click(px,py);
    const show=button("Show row");
    await show.waitFor();
    const area=await box(page.locator("dialog[open]").first());
    await take(2,2.5,area,"#reading-heading","look");
    await take(3,0,area,show);
    await click(show);
    await cell(7,2).waitFor();
    await take(3,2,[0,210,457,324],[0,453,320,31],"look","X = 6, Y = 48");
    await take(4,0,[0,80,556,440],"[data-workspace-tab=figure]");
    await view("figure");
    await take(4,2.4,plot,dot,"look","Check the original notes");
  },
  "compare-curve-predictions":async({take,click,tab,el,settle,control})=>{
    await tab("data");
    await take(1,0,control,"[data-tab=fit]");
    await tab("fit");
    await take(1,2.7,control,"[data-compare-panel] summary");
    await click("[data-compare-panel] summary");
    await take(2,0,[970,287,402,320],"[data-compare-start]");
    await click("[data-compare-start]");await settle();
    await take(2,3.4,[967,298,405,341],"[data-compare-panel] label","look");
    const board=el('[data-part=model-table]'),row=board.locator("tr").last();
    assert.match(await board.innerText(),/Lowest validation RMSE: Quadratic/);
    await take(3,0,board,board.locator("tr").first().locator("th").nth(1),"look");
    await take(3,3.7,board,board.locator("tr").nth(1),"look","Line: 8.11");
    await take(4,0,board,row,"look","Quadratic: 4.64");
    await take(4,3.3,board,board.locator("strong").first(),"look","Smaller prediction error");
  },
  "series-error-bars":async({take,click,choose,glass,opt,control,plot,box,el})=>{
    const err='select[data-error-series="Trial B"]', summary="#error-columns>summary";
    await take(1,0,[971,115,402,435],"#series-editor","look");
    await take(1,3.5,plot,null,"look");
    await take(2,0,[971,220,405,368],summary);
    await click(summary);
    await take(2,3,[971,327,405,332],"#error-columns","look");
    await click(glass("#yerr"));
    await take(3,0,[970,446,406,388],opt("Error A"));
    await choose("#yerr","Error A");
    await click(glass(err));
    await take(3,3.5,[970,420,406,437],opt("Error B"));
    await choose(err,"Error B");
    assert.equal(await el(err).inputValue(),"Error B");
    await take(4,0,plot,null,"look");
    const [x,y,w,h]=await box(plot);
    await take(4,3.2,[x,y+.59*h,.43*w,.41*h],null,"look","Two different sizes");
  },
  "scatter-plots-and-error-bars":async({take,click,glass,opt,choose,control,plot,view,box,el})=>{
    const summary="#error-columns>summary";
    await take(1,0,control,"#series-editor","look");
    await take(1,2.7,control,summary);
    await click(summary);
    await take(1,4.4,[970,283,406,328],"#error-columns","look");
    await view("data");
    await take(2,0,[0,178,519,310],[185,238,275,60],"look");
    await take(2,3,[164,184,353,196],[326,267,133,32],"look","Size = 0.35");
    await view("figure");
    if (!await el("#yerr").evaluate(e=>e.closest("details").open)) await click(summary);
    await take(3,0,[966,279,410,388],glass("#yerr"));
    await click(glass("#yerr"));
    await take(3,2.7,[966,399,410,400],opt("Uncertainty"));
    await choose("#yerr","Uncertainty");
    await take(4,0,plot,null,"look");
    const [x,y,w,h]=await box(plot);
    await take(4,2.7,[x,y+h*.64,317,h*.36],null,"look","2.2 ± 0.35");
  },
  "pro-multiple-series":async({take,click,control,plot,view,settle,box,el})=>{
    await view("data");
    await take(1,0,[0,138,575,413],[44,210,419,56],"look");
    await take(1,3.5,[0,62,518,345],"[data-workspace-tab=figure]");
    await view("figure");
    await take(2,0,control,"#add-series");
    await click("#add-series");
    const choice = el('#series-choices input[value="Trial B"]').locator("..");
    await take(2,3.7,[970,265,406,337],"#series-choices","look");
    await take(3,0,[970,265,406,337],choice);
    await click(choice);
    await settle();
    assert.equal(await el('#series-choices input[value="Trial B"]').isChecked(),true);
    await take(3,2.8,plot,null,"look");
    await take(4,0,plot,null,"look","Two series, one time axis");
    await take(4,3.5,control,"#extra-series-list","look");
  },
  "edit-chart-labels":async({page,click,plot,take,control,type,el,settle})=>{
    const title=".fc-glass-text:has([name=title]) input:not(.fc-native-control)", y=".fc-glass-text:has([name=y_label]) input:not(.fc-native-control)";
    await click("[data-collapse-editor]");
    const [x,y0,w,h]=await el(plot).boundingBox().then(b=>[b.x,b.y,b.width,b.height]);
    await take(1,0,plot,[x+w/2-12,y0+h/2-12,24,24],"double");
    await el(plot).dblclick();
    await take(1,3.2,control,"[data-tab=graph]","look");
    await take(2,0,control,title);
    await el(title).fill("Distance");
    await take(2,2.5,control,title,"type");
    await type(title,"Distance over time");await settle();
    await take(2,4.3,control,title,"look");
    await take(3,0,control,y);
    await el(y).fill("Distance");
    await take(3,2.1,control,y,"type");
    await type(y,"Distance (m)");await settle();
    await take(3,4.4,control,y,"look");
    assert.equal(await el("input[name=title]").inputValue(),"Distance over time");
    assert.equal(await el("input[name=y_label]").inputValue(),"Distance (m)");
    await take(4,0,plot,null,"look");
    await take(4,4,[0,198,317,554],null,"look","Distance in meters");
  },
  "average-trials":ctx=>recordFormula(true,ctx),
  "spreadsheet-formulas":ctx=>recordFormula(false,ctx),
  "split-screen":async({take,click,settle,cell,press,wait,el,control})=>{
    await take(1,0,control,"[data-collapse-editor]");
    await click("[data-collapse-editor]");
    await take(1,3,"#plot-preview",null,"look");
    await take(2,0,[787,0,583,296],"#workspace-add-pane");
    await click("#workspace-add-pane");
    await take(2,2.3,"#workspace-pane-dialog .workspace-pane-dialog", "[data-add-workspace-pane=data]");
    await click("[data-add-workspace-pane=data]");
    await wait(280);
    const both=[0,85,1376,744];
    await take(2,5,both,null,"look");
    const c=cell(3,2);
    const [x,y]=await c.evaluate(e=>{const b=e.getBoundingClientRect();return [b.x,b.y];});
    assert.equal(Number(await c.inputValue()),5.8);
    await take(3,0,[x-191,y-200,493,356],c);
    await click(c);await press("7");await press(".");await press("8");await press("Enter");
    await settle();
    await take(3,2.75,both,c,"look","B3 = 7.8");
    await take(4,0,[x-184,81,479,340],".table-editor [data-icon=undo]");
    await click(".table-editor [data-icon=undo]");await settle();
    assert.equal(Number(await c.inputValue()),5.8);
    await take(4,3,both,c,"look","B3 = 5.8");
  },
  "find-and-sort":async({take,menu,click,command,press,wait,cell,el,button,sheet,settle})=>{
    await take(1,0,[0,0,664,359],"[data-menu=Edit]");
    await menu("Edit");
    await take(1,2.8,[170,0,413,358],command("find"));
    await click(command("find"));
    const dialog=".sheet-menu[open]", search=el(".sheet-find input");
    await take(2,0,dialog,search,"type");
    await search.fill("14.3");await press("Enter");await wait(460);
    await take(2,2.35,dialog,search,"look","B7");
    await press("Escape");await wait(165);
    await take(2,4.45,sheet,cell(7,2),"look");
    await click('[data-sheet-column-select="1"]');
    await take(3,0,sheet,"[data-sheet-menu]");
    await click("[data-sheet-menu]");
    const sort=button("Sort descending");
    await take(3,2.75,dialog,sort);
    await click(sort);await settle();
    assert.equal(Number(await cell(2,2).inputValue()),14.3);
    await take(4,0,sheet,[45,298,277,30],"look","Still paired");
    await take(4,2.55,sheet,".table-editor [data-icon=undo]");
    await click(".table-editor [data-icon=undo]");await settle();
    assert.equal(Number(await cell(7,2).inputValue()),14.3);
    await take(4,4.85,sheet,cell(7,2),"look");
  },
  "getting-started":async({take,el,click,settle,chart,plot,view,startup,wait,cell,header,type,paste,bar,sheet})=>{
    await startup();
    await take(1,0,[133,90,766,270],".new-sheet");
    await click(".new-sheet");await cell(1,1).waitFor();await wait(560);
    await take(1,3.5,bar,header(1),"type");
    await type(header(1),"Time (s)");
    await type(header(2),"Distance (m)");
    await take(2,0,sheet,cell(1,1));
    await click(cell(1,1));await paste(cell(1,1),samples);
    await wait(240);
    await take(2,2.4,sheet,[46,240,276,273],"look");
    await take(3,0,[0,119,644,427],chart);
    await click(chart);await settle();
    await take(3,3.1,plot,null,"look");
    await take(4,0,plot,null,"look","8 rows, 8 dots");
    await view("data");
    await take(4,2.65,sheet,[46,267,276,31],"look","1 s, 2.2 m");
    await view("figure");await take(4,4.9,plot,null,"look");
  },
  "csv-to-scatter-plot":async({take,click,cell,el,control,sheet,plot,view,startup,settle,wait,box})=>{
    const file={name:"Ramp study.csv",mimeType:"text/csv",buffer:Buffer.from("Time (s),Distance (m)\n"+samples.replaceAll("\t",","))};
    async function upload() {
      await el("#file-select").setInputFiles(file);
      await el("#plot-preview").waitFor();
      await settle();
    }
    await startup();await upload();await view("data");
    await take(1,0,sheet,[45,228,277,41],"look");
    await take(1,3.25,[5,165,429,278],[45,239,277,30],"look","Time (s) and Distance (m)");
    await startup();
    await take(2,0,[147,83,1057,254],".upload-sheet");
    await take(2,2.8,await box(".upload-sheet"),".upload-sheet","look","Ramp study.csv");
    await upload();
    await take(3,0,control,"#series-editor","look");
    await take(3,3.1,plot,null,"look");
    await take(4,0,[0,61,545,352],"[data-workspace-tab=data]");
    await view("data");
    await take(4,2,sheet,cell(1,2),"look");
    await take(4,3.6,[0,65,549,352],"[data-workspace-tab=figure]");
    await view("figure");
    await take(4,5.25,plot,null,"look");
  },
  "save-and-reopen":async({page,take,el,menu,command,click,plot,wait,type,startup,settle})=>{
    const bar=[0,0,702,280],name="#project-title";
    await take(1,0,bar,name);
    await el(name).fill("Ramp");
    await take(1,1.9,bar,name,"type");
    await type(name,"Ramp study");await wait(820);
    await take(1,4,bar,name,"look");
    await take(2,0,bar,"[data-menu=File]");
    await menu("File");
    await take(2,2.7,[142,0,470,420],command("download"));
    const downloading=page.waitForEvent("download");
    await click(command("download"));
    const file=await downloading,buffer=fs.readFileSync(await file.path());
    const project=JSON.parse(buffer);
    assert.equal(project.name,"Ramp study");
    await take(3,0,plot,null,"look",file.suggestedFilename());
    await startup();
    await take(3,3.4,[133,88,1100,330],".upload-sheet","look","A project, not a picture");
    await take(4,0,[133,88,1100,330],".upload-sheet");
    await el("#file-select").setInputFiles({name:file.suggestedFilename(),mimeType:"application/json",buffer});
    await el(name).waitFor();await settle();
    assert.equal(await el(name).inputValue(),"Ramp study");
    await take(4,2.7,bar,name,"look");
    await take(4,4.5,plot,null,"look","The fit is back");
  },
  "exporting":async({page,take,click,glass,choose,tab,el,opt,control,plot,settle})=>{
    await tab("data");
    const review="#figure-review>summary", file="#download-format";
    await take(1,0,[776,0,600,292],"[data-doc-export]");
    await click("[data-doc-export]");
    await take(1,3,control,"[data-tab=export]","look");
    await take(2,0,[971,173,405,380],review);
    await click(review);
    await take(2,2.5,[974,340,400,431],"#figure-review","look");
    await click(review);
    await take(3,0,control,glass(file));
    await click(glass(file));
    await take(3,2.4,[971,167,405,429],opt("PDF"));
    await choose(file,"PDF");
    await take(4,0,control,"[data-download-link]");
    const downloading=page.waitForEvent("download");
    await click("[data-download-link]");
    const download=await downloading;
    assert.equal(fs.readFileSync(await download.path()).subarray(0,4).toString(),"%PDF");
    await take(4,3.05,plot,null,"look","Ready to share as PDF");
  },
  "better-graphs":async d=>{
    await d.review();
    await d.frame(1,0,"#figure-review>summary","look");
    await d.frame(1,2.8,"#figure-review","look","Check units");
    await d.tab("graph");
    await d.frame(2,0,"[name=y_label]","type");
    await d.input("y_label","Distance (m)");
    await d.grab(2,3.3);
    await d.fold("[name=show_legend]");
    await d.frame(3,0,d.label("show_legend"),"click");
    await d.check("show_legend",false);
    await d.grab(3,3,"Fewer labels");
    await d.fold("[name=width_px]");
    await d.frame(4,0,"[name=width_px]","look","Width in pixels",333);
    await d.frame(4,3.4,"[name=height_px]","look","Height in pixels",333);
  },
  "scientific-axis-labels-and-units":async d=>{
    await d.review();
    await d.frame(1,0,"#figure-review>summary");
    await d.frame(1,3,"#figure-review","look","Missing Y unit");
    await d.tab("graph");
    await d.frame(2,0,"[data-tab=graph]","look");
    await d.frame(2,2.6,"[name=x_label]","look","Time (s)");
    await d.frame(3,0,"[name=y_label]","type");
    await d.input("y_label","Distance (m)");
    await d.frame(3,3.5,"[name=y_label]","look","Distance (m)");
    await d.grab(4,0);
    await d.grab(4,3.4,"Same measurements",null,"end");
  },
  "publication-ready-figures":async d=>{
    await d.review();
    await d.frame(1,0,"#figure-review");
    await d.tab("graph");await d.frame(1,3.7,"[name=y_label]","type");
    await d.input("y_label","Distance (m)");
    await d.fold("[name=font_size]");
    await d.frame(2,0,"[name=width_px]","look","Width and height");
    await d.frame(2,3.1,"[name=font_size]","look");
    await d.tab("export");
    await d.pick(3,"#download-format","PDF");
    await d.frame(3,4.3,"[data-download-link]","click");
    const downloading=d.page.waitForEvent("download");
    await d.click("[data-download-link]");
    const download=await downloading;
    assert.equal(fs.readFileSync(await download.path()).subarray(0,4).toString(),"%PDF");
    await d.grab(4,0,"Vector PDF");
    await d.grab(4,3.8,"Check labels",null,"end");
  },
  "logarithmic-axes":async d=>{
    await d.tab("graph");await d.fold("[name=log_y]");await d.check("log_y",false);
    await d.grab(1,0);
    await d.grab(1,3.6,"Linear scale",null,"end");
    await d.view("data");await d.take(2,0,d.sheet,[183,238,140,246],"look");
    await d.take(2,3.2,d.sheet,d.cell(1,2),"look","Smallest value: 1");
    await d.view("figure");await d.tab("graph");await d.fold("[name=log_y]");
    await d.frame(3,0,d.label("log_y"),"click");
    await d.check("log_y");
    await d.grab(3,3);
    await d.grab(4,0,"Equal ratios");
    await d.grab(4,3.45,"10 times larger",null,"end");
  },
  "scatter-plot-vs-line-graph":async d=>{
    await d.tab("graph");
    await d.pick(1,"[name=graph_type]","Scatter");
    await d.grab(1,4,"Measured points");
    await d.grab(2,0,"No in-between values",null,"end");
    await d.view("data");await d.take(2,3.6,d.sheet,[46,266,138,246],"look","1 second apart");
    await d.view("figure");await d.tab("graph");
    await d.pick(3,"[name=graph_type]","Line");
    await d.grab(3,4.55);
    await d.grab(4,0,"Joined readings",null,"end");
    await d.grab(4,3.45,"Not a trend line");
  },
  "rename-legend":async d=>{
    await d.tab("graph");await d.frame(1,0,".legend-controls summary","click");
    await d.fold("[name=data_label]");
    await d.frame(1,3.6,d.label("show_legend"),"look");
    await d.frame(2,0,"[name=data_label]","type");
    await d.input("data_label","Trial A");
    await d.frame(2,3,"[name=data_label]","look","Trial A");
    await d.grab(3,0);
    await d.grab(3,3,"Two entries",null,"legend");
    await d.frame(4,0,d.label("show_data_legend"),"click");
    await d.check("show_data_legend",false);
    await d.grab(4,3.3,"Equation only",null,"legend");
  },
  "zoom-axis-range":async d=>{
    await d.tab("graph");await d.fold("[name=x_range_min]");
    await d.frame(1,0,"[name=x_range_min]","look");
    await d.grab(1,3.5,"A narrower window");
    await d.input("x_range_min","1");
    await d.frame(2,0,"[name=x_range_min]","type");
    await d.input("x_range_min","2");
    await d.frame(2,3,"[name=x_range_min]","look","Lower = 2");
    await d.frame(3,0,"[name=x_range_max]","type");
    await d.input("x_range_max","7");await d.grab(3,3.3,"2 to 7 seconds");
    await d.input("x_range_min","0");await d.input("x_range_max","9");
    await d.frame(4,0,"[name=x_range_max]","look","0 to 9 seconds");
    await d.grab(4,3.2,"All eight readings");
  },
  "linear-fit-slope":async d=>{
    await d.tab("data");await d.frame(1,0,"#series-editor","look");
    await d.grab(1,3.5,"Model and observations");
    await d.tab("fit");await d.pick(2,"#active-model","Linear");
    await d.grab(2,4.1);
    await d.grab(3,0,"Slope near 2",null,"legend");
    await d.grab(3,3.75,"Per second");
    await d.grab(4,0,"At time zero",null,"legend");
    await d.view("data");await d.take(4,3.5,d.sheet,d.cell(1,1),"look","First time: 1 s");
  },
  "copy-fit-equation":async d=>{
    await d.tab("fit");await d.pick(1,"#active-model","Linear");await d.grab(1,4.5);
    await d.copy(2,0);
    const expression=await d.el("[data-copy-fit]").getAttribute("data-copy-fit");
    const name=expression.replace(/^y\s*=\s*/,"");
    await d.grab(3,0,"Keep all digits",null,"legend");
    await d.frame(3,3.1,"[data-copy-fit]","look",name);
    await d.view("data");await d.take(4,0,d.sheet,[45,361,276,29],"look","Observed: 8.2");
    await d.view("figure");await d.grab(4,3.2,"Predicted: about 8");
  },
  "fit-through-origin":async d=>{
    await d.tab("fit");await d.check("force_fit_point",false);
    await d.frame(1,0,"#active-model");
    await d.grab(1,2.55,"Free intercept",null,"legend");
    await d.frame(2,0,d.label("force_fit_point"),"click");
    await d.check("force_fit_point");
    await d.frame(2,3,"[name=fit_point_y]","look","X = 0, Y = 0",352);
    await d.grab(3,0);
    await d.grab(3,3.1,"No constant term",null,"legend");
    await d.frame(4,0,d.label("force_fit_point"),"click");
    await d.check("force_fit_point",false);
    await d.grab(4,3.5,"Free intercept",null,"residuals");
  },
  "set-fit-slope":async d=>{
    await d.tab("fit");
    await d.check("force_fit_slope",false);
    await d.frame(1,0,"[name=degree]","look","Degree 2");
    await d.grab(1,3.4,"Anchor at (0, 1)");
    await d.frame(2,0,"[name=fit_point_x]","look","X = 0");
    await d.frame(2,3.4,"[name=fit_point_y]","look","Y = 1");
    await d.frame(3,0,d.label("force_fit_slope"),"click");
    await d.check("force_fit_slope");await d.input("fit_slope","0");
    await d.frame(3,2,"[name=fit_slope]","look","Slope = 0");
    await d.grab(3,4.5,"Horizontal",null,"end");
    await d.input("fit_slope","1");
    await d.frame(4,0,"[name=fit_slope]","look","Slope = 1");
    await d.grab(4,2.9,"Same anchor",null,"end");
  },
  "manual-function":async d=>{
    await d.tab("fit");await d.check("show_residuals",false);
    await d.pick(1,"#active-model","Manual function");
    await d.frame(1,4.25,"[name=manual_function]");
    await d.frame(2,0,"[name=manual_function]","type");
    await d.input("manual_function","x**2 + 1");await d.grab(2,3.4,"x² + 1");
    await d.grab(3,0,"6² + 1 = 37",null,"value");
    await d.view("data");await d.take(3,3.45,d.sheet,d.cell(7,2),"look","Measured: 48");
    await d.view("figure");await d.tab("fit");
    await d.frame(4,0,d.label("show_residuals"),"click");await d.check("show_residuals");
    await d.grab(4,3.1,"48 − 37 = 11",null,"residuals");
  },
  "log-log-fit":async d=>{
    await d.view("data");await d.take(1,0,d.sheet,[44,241,415,268],"look","Positive values");
    await d.view("figure");await d.tab("data");await d.frame(1,3.6,"#y-column","look","Power response");
    await d.tab("fit");await d.pick(2,"#active-model","Log-log linear");
    await d.grab(2,4.4,"Logarithmic scales");
    await d.grab(3,0,"Exponent near 1.5",null,"legend");
    await d.grab(3,3.25,"2 raised to 1.5 ≈ 2.83");
    await d.grab(4,0,"Read the intercept",null,"legend");
    await d.frame(4,3.5,"[data-copy-fit]","look","Multiplier = 10^intercept");
  },
  "gaussian-peak":async d=>{
    await d.tab("fit");await d.model("None");await d.grab(1,0,"A single peak");
    await d.view("data");await d.take(1,3.5,d.sheet,d.cell(5,1),"look","Center near 4");
    await d.view("figure");await d.tab("fit");await d.pick(2,"#active-model","Gaussian");
    await d.grab(2,4.4);
    await d.grab(3,0,"Locate the center",null,"legend");
    await d.grab(3,3.15,"Height above baseline");
    await d.check("show_residuals");await d.grab(4,0);
    await d.grab(4,3.1,"Check for patterns",null,"residuals");
  },
  "sine-period":async d=>{
    await d.tab("fit");await d.model("None");await d.grab(1,0,"Two cycles in 8 s");
    await d.view("data");await d.take(1,3.55,d.sheet,[44,268,279,151],"look","0 to 4 seconds");
    await d.view("figure");await d.tab("fit");await d.pick(2,"#active-model","Sine");
    await d.grab(2,4);
    await d.grab(3,0,"Frequency ≈ 0.25 Hz",null,"legend");
    await d.grab(3,3.7,"Period ≈ 4 s");
    await d.check("show_residuals");await d.grab(4,0,"Midline near 2");
    await d.grab(4,3.3,"Look for repeats",null,"residuals");
  },
  "logarithmic-fit":async d=>{
    await d.view("data");await d.take(1,0,d.sheet,[44,268,138,245],"look","X is positive");
    await d.view("figure");await d.tab("fit");await d.grab(1,3.25,"A slowing rise");
    await d.pick(2,"#active-model","Logarithmic");
    await d.grab(2,4.3,"Natural log");
    await d.view("data");await d.take(3,0,d.sheet,[45,266,277,62],"look","X: 1 to 2");
    await d.take(3,3.2,d.sheet,[45,299,277,90],"look","X: 2 to 4");
    await d.view("figure");await d.grab(4,0,"ln(1) = 0",null,"legend");
    await d.grab(4,3.6,"Y = b at X = 1");
  },
  "data-and-series":async d=>{
    await d.view("figure");await d.tab("data");
    await d.take(1,0,[894,0,482,390],"#settings-button","look");
    await d.frame(1,3.2,"#group-column","look","Pro workspace");
    await d.view("data");await d.take(2,0,[0,144,679,400],[460,237,139,279],"look","Group");
    await d.take(2,3.45,d.sheet,d.cell(1,4),"look","Control or Treatment");
    await d.view("figure");await d.tab("data");await d.pick(3,"#group-column","Group");
    await d.grab(3,4.35);
    await d.grab(4,0,"Two categories");
    await d.grab(4,3.1,"Color by group",null,"legend");
  },
  "fit-each-series":async d=>{
    await d.tab("data");await d.pick(1,"#group-column","Group");await d.grab(1,4.5);
    await d.tab("fit");await d.frame(2,0,"#fit-series","click");
    await d.click(d.glass("#fit-series"));
    const options=await d.page.getByRole("option").all();
    assert.equal(options.length,2);
    await d.frame(2,2.4,options[0],"click");
    await d.click(options[0]);await d.settle();
    await d.pick(3,"#active-model","Linear");
    await d.grab(3,4.3,"First fit");
    await d.click(d.glass("#fit-series"));
    await d.frame(4,0,d.page.getByRole("option").last(),"click");
    await d.click(d.page.getByRole("option").last());await d.settle();
    await d.model("Linear");
    await d.grab(4,2.55,"Separate slopes");
    await d.grab(4,4.9,"Both equations",null,"legend");
  },
  "pro-axis-functions":async d=>{
    await d.tab("data");await d.frame(1,0,"#y-column","look","Signal");
    await d.frame(1,3.5,"[data-axis-math=y]>summary","click");
    await d.pick(2,"#y-function","log10(x)");
    await d.frame(2,4.5,"[data-axis-math=y] [data-expression]","look","A calculation per row");
    await d.view("data");await d.take(3,0,d.sheet,d.cell(3,2),"look","Before: 10");
    await d.view("figure");await d.grab(3,3.2,"After: 1");
    await d.tab("graph");await d.frame(4,0,"[name=y_label]","look","log10 signal");
    await d.fold("[name=log_y]");await d.frame(4,3.4,d.label("log_y"),"look","Leave Log y off");
    assert(!await d.el("[name=log_y]").isChecked());
  },
  "pro-combine-columns":async d=>{
    await d.tab("data");await d.frame(1,0,"#x-column","look","Time (s)");
    await d.frame(1,3.15,"#y-column","look","Measurement");
    await d.pick(2,"#y-op","Divide (÷)");
    await d.frame(2,4.15,"#y-other","look","Time (s)");
    await d.view("data");await d.take(3,0,d.sheet,[46,299,277,29],"look","4.1 ÷ 2 = 2.05");
    await d.view("figure");await d.grab(3,3.3);
    await d.frame(4,0,"[data-axis-math=y] [data-expression]","look");
    await d.grab(4,3.5,"Measurement per second");
  },
  "pro-group-panels":async d=>{
    await d.tab("graph");await d.fold("[name=facet_by_group]");await d.check("facet_by_group",false);
    await d.tab("data");await d.frame(1,0,"#group-column","look","Group");await d.grab(1,3.4,"Shared axes");
    await d.tab("graph");await d.frame(2,0,d.label("facet_by_group"),"click");
    await d.check("facet_by_group");await d.frame(2,3.2,d.label("facet_by_group"),"look");
    await d.grab(3,0,"Read the same X");
    await d.grab(3,3.8,"Two panels");
    await d.frame(4,0,d.label("facet_by_group"),"click");await d.check("facet_by_group",false);
    await d.grab(4,3.3,"One graph, two groups");
  },
  "pro-fit-label":async d=>{
    await d.tab("fit");await d.input("fit_label","");
    await d.frame(1,0,"#active-model","look","Polynomial");
    await d.grab(1,3.3,"Automatic equation",null,"legend");
    await d.frame(2,0,"[name=fit_label]","type");
    await d.input("fit_label","Quadratic model");
    await d.frame(2,3.3,"[name=fit_label]","look","Quadratic model");
    await d.grab(3,0);
    await d.grab(3,2.8,"Shorter legend",null,"legend");
    await d.copy(4,0);await d.input("fit_label","");
    await d.grab(4,4.35,"Equation restored",null,"legend");
  },
  "pro-export-statistics":async d=>{
    await d.tab("fit");await d.frame(1,0,"#active-model","look","Linear");
    await d.grab(1,3.55,"Read the slope",null,"legend");
    await d.stats();await d.frame(2,0,"[data-part=overview] .metric-grid","look");
    const slope=d.page.locator("#gradient-uncertainty-card .metric").filter({hasText:"Best gradient"});
    await d.frame(2,3.3,slope,"look","Slope");
    await d.tab("export");await d.frame(3,0,"[data-tab=export]","look");
    const csv='[href^="/stats.csv"]';
    await d.frame(3,2.7,csv,"click");
    const getting=d.page.waitForEvent("download");
    await d.click(csv);
    const file=await getting;
    const data=fs.readFileSync(await file.path(),"utf8");
    assert.match(data,/linear/i);
    await d.frame(4,0,csv,"look","Statistics CSV");
    await d.grab(4,3.1,"Check the same fit");
  },
  "saving-work":async d=>{
    await d.take(1,0,[872,0,504,289],"#saves-button");
    await d.click("#saves-button");
    await d.frame(1,3,"#project-save-name","look");
    await d.el("#project-save-name").fill("Trial 1");
    await d.frame(2,0,"#project-save-name","type","Trial 1");
    await d.frame(2,3.8,"#save-project-button","look");
    await d.frame(3,0,"#save-project-button","click");
    await d.click("#save-project-button");await d.wait(450);
    await d.frame(3,3.65,"#local-save-list .save-entry","look","In this browser");
    await d.startup();await d.frame(4,0,"#startup-saves-button","click");
    await d.click("#startup-saves-button");
    await d.frame(4,3,"#local-save-list .save-entry","look","Choose Open");
  },
  "fits-and-statistics":async d=>{
    await d.tab("fit");await d.pick(1,"#active-model","Polynomial");
    await d.frame(1,4,"[name=degree]","look","Degree = 2");
    await d.grab(2,0,"One bend");
    await d.grab(2,3.35,"Measured and fitted",null,"value");
    await d.frame(3,0,d.label("show_residuals"),"click");await d.check("show_residuals");
    await d.grab(3,3.3);
    await d.grab(4,0,"X = 6 stands out",null,"residuals");
    await d.view("data");await d.take(4,3.7,d.sheet,d.cell(7,2),"look","Check the reading: 48");
  },
  "choosing-a-curve-fit":async d=>{
    await d.tab("fit");await d.pick(1,"#active-model","Linear");
    await d.frame(1,4.4,d.label("show_residuals"),"look");
    await d.grab(2,0);
    await d.grab(2,3.1,"A curved pattern",null,"residuals");
    await d.pick(3,"#active-model","Polynomial");await d.input("degree","2");
    await d.frame(3,4.4,"[name=degree]","look","Degree = 2");
    await d.grab(4,0);
    await d.grab(4,3.05,"Look at X = 6",null,"residuals");
  },
  "interpreting-r-squared-and-correlation":async d=>{
    await d.tab("fit");await d.frame(1,0,"#active-model","look","Polynomial");
    await d.frame(1,3.5,"[name=degree]","look","Degree = 2");
    const result='[data-part=fit]';
    await d.frame(2,0,result,"look","R² ≈ 0.98");
    await d.grab(2,3.4);
    await d.frame(3,0,result,"look","Fitted vs. measured");
    await d.grab(3,3.5,"Not a causal test",null,"legend");
    await d.check("show_residuals");await d.grab(4,0);
    await d.grab(4,3.25,"Inspect X = 6",null,"residuals");
  },
  "how-to-read-residual-plot":async d=>{
    await d.tab("fit");await d.check("show_residuals",false);
    await d.frame(1,0,d.label("show_residuals"),"click");
    await d.check("show_residuals");await d.grab(1,2.9);
    await d.grab(2,0,"Measurement minus fit",null,"residuals");
    await d.grab(2,3.35,"Zero = exact agreement");
    await d.grab(3,0,"Above the curve",null,"value");
    await d.grab(3,3.2,"Positive at X = 6",null,"residuals");
    await d.pick(4,"#active-model","Linear");
    await d.grab(4,4,"The line misses a bend",null,"residuals");
  },
  "cubic-spline-curve-fitting":async d=>{
    await d.tab("fit");await d.frame(1,0,"#active-model","look","Cubic spline");await d.grab(1,3.05);
    await d.frame(2,0,"[name=spline_boundaries]","type");
    await d.input("spline_boundaries","0, 2, 5, 8");
    await d.frame(2,3,"[name=spline_boundaries]","look","3 regions");
    await d.grab(3,0,"One continuous curve");
    await d.grab(3,3.75,"Check the joins",null,"value");
    await d.copy(4,0);
    await d.grab(4,4.2,"One rule per interval");
  },
  "polynomial-regression-degree":async d=>{
    await d.tab("fit");await d.pick(1,"#active-model","Polynomial");
    await d.frame(1,4.1,"[name=degree]","look","Degree = 2");
    await d.grab(2,0);await d.grab(2,3.1,"X = 6",null,"residuals");
    await d.frame(3,0,"[name=degree]","type");
    await d.input("degree","3");
    await d.frame(3,2.35,"[name=degree]","look","Degree = 3");
    await d.grab(3,4.5);
    await d.frame(4,0,"[data-page=fit] .fit-card","look","Check the evidence");
    await d.grab(4,3.7,"Watch the scale",null,"residuals");
  },
  "fourier-curve-fitting-periodic-data":async d=>{
    await d.tab("fit");await d.frame(1,0,"#active-model","look","Fourier");
    await d.frame(1,3,"[name=degree]","look","1 term");
    await d.grab(2,0,"Two measured peaks");await d.grab(2,3.2,"Missing structure",null,"residuals");
    await d.frame(3,0,"[name=degree]","type");await d.input("degree","2");
    await d.frame(3,3,"[name=degree]","look","2 terms");
    await d.grab(4,0,"Both peaks");await d.grab(4,3.5,"Compare the scales",null,"residuals");
  },
  "exponential-vs-power-law-fit":async d=>{
    await d.tab("data");await d.frame(1,0,"#y-column");
    await d.tab("fit");await d.frame(1,3.4,"#active-model","look","Exponential");
    await d.grab(2,0);
    await d.view("data");await d.take(2,3.15,d.sheet,[183,235,140,277],"look","Factor near 1.35");
    await d.view("figure");await d.tab("data");await d.pick(3,"#y-column","Power response");
    await d.tab("fit");await d.pick(3,"#active-model","Power",3.6);
    await d.check("show_residuals");
    await d.grab(4,0,"Power fit");
    await d.grab(4,3.35,"Inspect the gaps",null,"residuals");
  },
  "missing-fit":async d=>{
    await d.tab("data");await d.frame(1,0,"#series-editor","look","Input and Response");
    await d.grab(1,2.9);
    await d.tab("fit");await d.pick(2,"#active-model","Linear");
    await d.grab(2,4.2,"Start with a line");
    await d.view("data");await d.take(3,0,d.sheet,d.cell(1,1),"look","Input starts at 0");
    await d.take(3,3.6,[0,201,371,260],d.cell(1,1),"look","ln(0) is undefined");
    await d.view("figure");await d.tab("fit");await d.pick(4,"#active-model","Polynomial");
    await d.check("show_residuals");await d.grab(4,4,"Look for patterns");
  },
  "spreadsheet-editing":async d=>{
    await d.view("data");await d.take(1,0,d.sheet,d.cell(1,1));
    await d.click(d.cell(1,1));await d.take(1,3.3,d.sheet,d.cell(1,1),"look","A1");
    await d.take(2,0,d.sheet,d.cell(1,1),"down");await d.drag(d.cell(1,1),d.cell(8,2));
    await d.take(2,2.2,d.sheet,d.cell(8,2),"drag","A1:B8");
    await d.drag(d.cell(1,1),d.cell(2,1));
    const corner=d.page.locator("[data-fill-handle]:visible").first();
    await d.take(3,0,d.sheet,corner,"down");await d.drag(corner,d.cell(10,1));
    assert.equal(Number(await d.cell(10,1).inputValue()),10);
    await d.take(3,2.7,[0,209,456,418],d.cell(10,1),"drag","9 and 10");
    await d.drag(d.cell(1,1),d.cell(8,2));
    await d.take(4,0,[0,118,584,452],d.chart);
    await d.click(d.chart);await d.grab(4,3.5,"8 matching pairs");
  },
  "standard-deviation-vs-standard-error":async d=>{
    await d.stats("outliers");
    await d.frame(1,0,d.label("show_sd"),"click");await d.check("show_sd");
    await d.grab(1,3.1,"Residual spread");
    await d.grab(2,0,"One residual SD",null,"legend");
    await d.grab(2,3.2,"Distances from the line",null,"end");
    await d.view("data");
    const formula="=3/SQRT(9)";
    await d.click(d.cell(1,5));await d.page.keyboard.type(formula);
    await d.take(3,0,[0,153,778,303],d.cell(1,5),"type",formula);
    await d.press("Enter");await d.settle();
    assert.equal(Number(await d.cell(1,5).inputValue()),1);
    await d.take(3,3.1,[447,144,400,259],d.cell(1,5),"look","Standard error = 1");
    await d.view("figure");await d.tab("data");await d.frame(4,0,"#yerr","look","Choose Y errors");
    await d.grab(4,3.4,"Separate quantities");
  },
  "uncertainty-calculations":async d=>{
    await d.tab("data");await d.frame(1,0,"#yerr","look","Y uncertainty");
    await d.grab(1,3.45,"Sizes, not endpoints");
    await d.tab("fit");await d.frame(2,0,"#active-model","look","Linear");
    await d.grab(2,3.4,"Best estimate",null,"legend");
    await d.stats();const gradient="#gradient-uncertainty-card";
    await d.frame(3,0,gradient+" .metric-grid","look","Slope limits",363);
    await d.frame(3,3.5,d.label("show_gradient_bounds"),"look");
    const metric=d.page.locator(gradient+" .metric").filter({hasText:"Gradient uncertainty"});
    const number=await metric.innerText();console.log("Uncertainty:",number);
    await d.frame(4,0,metric,"look","Half the range");
    await d.grab(4,3.8,"Check the limits");
  },
  "ib-gradient-uncertainty":async d=>{
    await d.tab("fit");await d.frame(1,0,"#active-model","look","Straight line");
    await d.grab(1,3.45,"Vertical bars");
    await d.stats();await d.frame(2,0,d.label("show_gradient_bounds"),"click");
    await d.check("show_gradient_bounds");await d.grab(2,3.6,"Two limits");
    await d.grab(3,0,"Check every bar",null,"end");
    await d.grab(3,3.7,"Do both lines cross?");
    const metric=d.page.locator("#gradient-uncertainty-card .metric").filter({hasText:"Gradient uncertainty"});
    await d.frame(4,0,metric,"look","Half the slope range");
    await d.grab(4,3.6,"Y errors only");
  },
  "outliers-and-data-cleaning":async d=>{
    await d.stats("outliers");await d.frame(1,0,"[name=stats_trend]","look","Quadratic baseline");
    await d.check("highlight_outliers",false);await d.grab(1,3.15);
    await d.frame(2,0,"[name=outlier_method]","look","Residual 1.5 IQR");
    await d.frame(2,3.4,'[data-part=candidates]',"look","Review the coordinates");
    await d.frame(3,0,d.label("highlight_outliers"),"click");
    await d.check("highlight_outliers");await d.grab(3,3.2,"Check X = 6",null,"value");
    const option=d.page.locator("[data-part=candidates] label").filter({hasText:"48"}).first();
    await d.frame(4,0,option,"click");
    await d.click(option);
    await d.frame(4,3.3,"#exclude-fit-button","look","Only with a reason");
  },
  "exclude-outlier-fit":async d=>{
    await d.grab(1,0);await d.grab(1,3.3,"X = 6, Y = 48",null,"value");
    await d.stats("outliers");await d.frame(2,0,"[name=outlier_method]","look","Residuals");
    const option=d.page.locator("[data-part=candidates] label").filter({hasText:"48"}).first();
    await d.frame(2,3.5,option,"look");
    await d.frame(3,0,option,"click");await d.click(option);
    await d.frame(3,2.15,"#exclude-fit-button","click");
    await d.click("#exclude-fit-button");await d.settle();
    await d.grab(3,4.4,"Still visible");
    await d.grab(4,0,"Check the new curve",null,"value");
    await d.stats("outliers");await d.frame(4,3.25,'[name=outlier_action][value=restore_fit]',"look","Reversible");
    assert.match(await d.el("[data-part=excluded]").innerText(),/48/);
  },
  "pro-residual-trend":async d=>{
    await d.tab("fit");await d.frame(1,0,"[name=degree]","look","Degree 2");
    await d.check("show_residuals");await d.grab(1,3.2);
    await d.stats("outliers");await d.pick(2,"[name=stats_trend]","Selected fit model");
    await d.grab(2,4.5);
    await d.frame(3,0,"[data-part=candidates]","look","Compare X and Y");
    await d.grab(3,3.6,"X = 6",null,"residuals");
    await d.pick(4,"[name=stats_trend]","Linear trend");
    await d.grab(4,3.8,"Different reference");
  },
  "comparing-two-groups":async d=>{
    await d.tab("data");await d.pick(1,"#group-column","Group");
    await d.frame(1,4.35,"#group-column","look","Group by category");
    await d.grab(2,0);await d.grab(2,3.2,"Control and Treatment",null,"legend");
    await d.stats("compare");
    await d.frame(3,0,"#compare-a","look","A: Control");
    await d.frame(3,3.3,"#compare-b","look","B: Treatment");
    const g=d.page.locator("#chart-editor [data-part=comparison] .metric").filter({hasText:"Hedges"});
    assert.match(await g.innerText(),/-/);
    await d.frame(4,0,g,"look","Negative effect");
    await d.frame(4,3.5,"#chart-editor [data-part=comparison] .stats-card p:nth-of-type(2)","look","A is lower");
  },
  "t-test-vs-mann-whitney":async d=>{
    await d.stats("compare");
    await d.frame(1,0,"[data-stats-tab=compare]","look");
    await d.frame(1,3,"[data-compare-series]","look","Two groups");
    await d.frame(2,0,d.label("paired_data"),"look","Independent groups");
    assert(!await d.el("[name=paired_data]").isChecked());
    const result=selector=>d.page.locator("#chart-editor [data-part=comparison] "+selector);
    await d.frame(2,3.75,result(".stats-card p").first(),"look","Not matched");
    await d.frame(3,0,result("tr").nth(1),"look","Welch: means");
    await d.frame(3,3.4,result(".metric").filter({hasText:"Mean A"}),"look","Mean difference");
    await d.frame(4,0,result("tr").nth(2),"look","Mann-Whitney: ranks");
    await d.frame(4,3.4,result(".metric").filter({hasText:"Rank effect"}),"look","Rank effect");
  },
  "pro-paired-comparison":async d=>{
    await d.view("data");
    await d.take(1,0,d.sheet,[45,234,416,35],"look","Before and After");
    await d.take(1,3.3,d.sheet,[46,267,412,33],"look","Same sample");
    await d.view("figure");await d.stats("compare");
    await d.check("paired_data",false);
    await d.frame(2,0,"#compare-a","look","A: Before");
    await d.frame(2,3.7,"#compare-b","look","B: After");
    await d.frame(3,0,d.label("paired_data"),"click");
    await d.check("paired_data");
    await d.frame(3,3.6,"#chart-editor [data-part=comparison] .stats-card p","look","Matched observations");
    await d.frame(4,0,d.page.locator("#chart-editor [data-part=comparison] tr").nth(1),"look","Paired differences");
    await d.frame(4,3.7,"#chart-editor [data-part=comparison] .metric-grid","look","Check the direction");
  },
};

(async()=>{
  const browser=await chromium.launch({channel:process.env.FIGURECHECK_BROWSER||"chrome",headless:true});
  try {
    const names=process.argv.slice(2);
    for(const slug of names.length ? names : Object.keys(lessons)) {
      assert(catalog[slug] && lessons[slug],slug);
      await record(browser, slug, lessons[slug]);
    }
  } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
