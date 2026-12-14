// Optional end-to-end test. Use a fresh browser, test data and a local server.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const origin = new URL(process.argv[2] || "http://127.0.0.1:8765").origin;
assert.match(origin, /^http:\/\/(?:127\.0\.0\.1|localhost):\d+$/);

async function visit(browser,phone) {
  const context=await browser.newContext({
    viewport:phone?{width:390,height:844}:{width:1376,height:860},
    colorScheme:phone?"dark":"light",hasTouch:phone,isMobile:phone,
  });
  const page=await context.newPage(),errors=[],movies=[];
  page.setDefaultTimeout(11000);
  page.setDefaultNavigationTimeout(30000);
  await context.route("**/*",r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  page.on("request",r=>{if(r.url().includes(".mp4"))movies.push(r.url());});
  page.on("pageerror",e=>errors.push(e.message));
  page.on("requestfailed",request=>{
    const url=new URL(request.url());
    if(url.origin===origin && ["script","stylesheet"].includes(request.resourceType())) {
      errors.push([url.pathname,request.failure()?.errorText]);
    }
  });
  page.on("response",r=>{if(r.status()>=400)errors.push([r.status(),new URL(r.url()).pathname]);});
  const el=s=>page.locator(s).first();
  const click=s=>el(s).click();
  const key=k=>page.keyboard.press(k);
  const to=async path=>{
    await page.goto(origin+path);
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  };
  const cell=(r,c)=>el('[data-sheet-row="'+r+'"][data-sheet-column="'+c+'"]');
  const ready=()=>page.waitForFunction(()=>!!window.figurecheckStudio && !window.figurecheckStudio.pending() &&
    !document.querySelector(".table-editor.saving,.table-editor.dirty"));
  const menu=async(name,cmd)=>{
    await click('[data-menu="'+name+'"]');await click('[data-command="'+cmd+'"]');
  };
  const edit=async(field,value)=>{await el(field).fill(value);await key("Enter");};
  const chart=()=>page.waitForFunction(()=>{
    const img=document.querySelector("#plot-preview");
    return img?.getBoundingClientRect().width>50 && img.complete && img.naturalWidth>100;
  });
  try {
    await to("/");
    if(phone) {
      await click(".mast-menu");assert(await el("#site-links").isVisible());
      await key("Escape");assert(!(await el("#site-links").isVisible()));
    } else assert(!(await el(".mast-menu").isVisible()));
    const graph=el("#live-example"), canvas=await graph.boundingBox();
    const base=await el("#example-y").inputValue();
    if(phone) {
      await graph.tap({position:{x:canvas.width/2,y:canvas.height/2}});
      await el("#example-value-input").fill("2.7");
    } else {
      await page.mouse.move(canvas.x+canvas.width/2,canvas.y+canvas.height/2);
      await page.mouse.down();
      await page.mouse.move(canvas.x+canvas.width/2,canvas.y+canvas.height/2+32,{steps:7});
      await page.mouse.up();
    }
    assert.notEqual(await el("#example-y").inputValue(),base);
    await page.waitForFunction(()=>document.querySelector("#example-score").value.startsWith("R²"));
    await click("#reset-example");
    assert.equal(await el("#example-y").inputValue(),base);
    await click('[data-example="2"]');
    await graph.focus();await key("ArrowUp");
    const edited=JSON.parse(await el("#example-y").inputValue());
    await click("#example-open button");
    await chart();
    assert.equal(Number(await cell(Math.floor(edited.length/2),1).inputValue()),edited[Math.floor(edited.length/2)]);
    for(const [route,input,word,selector] of [
      ["/science","#science-search","pendulum",".guide-card"],
      ["/tools","#tool-search","resistance",".tool-card"],
      ["/tutorial","#tutorial-search","smoothing spline",".tutorial-card"]
    ]) {
      await to(route);
      assert.deepEqual(errors,[], route+" could not load: "+JSON.stringify(errors));
      await el(".topic-picker select").waitFor({state:"attached"});
      await el(input).fill("zzzxxyy");
      assert.equal(await page.locator(selector+":visible").count(),0);
      await el(input).fill(word);
      assert(await page.locator(selector+":visible").count()>0);
      await el(input).fill("");
      if (phone) {
        const picker = el(".topic-picker select");
        await picker.selectOption({index:(await picker.locator("option").count())-1});
      } else await click("[data-topic]:last-of-type");
      assert(await page.locator(selector+":visible").count()>6);
      await page.goBack();
    }
    await to("/tutorial");
    assert.equal(movies.length,0);
    const pick='[data-lesson=select-chart-range]';
    await click(pick);
    await page.waitForFunction(()=>document.querySelector(".watch-desk video")?.currentTime>.1);
    await click(".watch-steps button:nth-child(3)");
    await page.waitForFunction(()=>document.querySelector(".watch-desk video")?.currentTime>=14);
    await click("[data-player=close]");
    await click(pick);
    await page.waitForFunction(()=>document.querySelector(".watch-desk video").currentTime>=14);
    await click("[data-player=browse]");
    await el(".watch-desk input").fill("average trials");
    await click(".watch-items button");
    await page.waitForFunction(()=>document.querySelector("#watch-title").textContent==="Average trials with a formula");
    await key("Escape");
    assert(!(await el(".watch-desk").isVisible()));
    await to("/tutorial/select-chart-range");
    await el("#lesson-video").evaluate(video=>video.play());
    await page.waitForFunction(()=>document.querySelector("#lesson-video").currentTime>=14);
    await to("/tutorial");
    await click('button[name=slug][value=select-chart-range]');
    await el("#tutorial-tour-popover").waitFor();
    await click("#tutorial-tour [data-lesson]");
    await page.waitForFunction(()=>document.querySelector(".watch-desk video")?.currentTime>=14);
    assert(!(await el("#tutorial-tour").isVisible()));
    await click("[data-player=close]");
    await to("/tutorial/inspect-measurements");
    await click('button[name=slug][value=inspect-measurements],form[action="/tutorial/start"] button');
    await el("#tutorial-tour-popover").waitFor();
    for(let i=0;i<3;i++) await click("#tutorial-tour-next");
    await el("#tutorial-point").waitFor();
    const point=await el("#tutorial-point").boundingBox();
    const pop=await el("#tutorial-tour-popover").boundingBox();
    assert(point.y + point.height < pop.y || point.y > pop.y + pop.height ||
      point.x > pop.x + pop.width || point.x + point.width < pop.x);
    await click("#tutorial-point");
    await el("#reading[open]").waitFor();
    assert.match(await el("#reading").innerText(),/Row 7/);
    await page.getByRole("button",{name:"Show row",exact:true}).click();
    assert.equal(Number(await cell(6,1).inputValue()),48);
    await to("/app");
    await click("[data-start-preferences]");
    assert(await el("#workspace-options").isVisible());
    await click("[data-start-preferences]");
    await click("[data-start-blank]");
    await ready();
    assert(await cell(0,0).isVisible());
    if(!phone) {
      // File > Open must not replace the current spreadsheet.
      const another=context.waitForEvent("page");
      const choosing=page.waitForEvent("filechooser");
      await menu("File","upload");
      await (await choosing).setFiles({name:"Readings.csv",mimeType:"text/csv",buffer:Buffer.from("a,b\n1,3\n2,5\n3,7")});
      const imported=await another;
      await imported.waitForSelector("#project-title");
      assert.equal(await imported.locator("#project-title").inputValue(),"Readings");
      assert.equal(Number(await imported.locator('[data-sheet-row="2"][data-sheet-column="1"]').inputValue()),7);
      await imported.close();
      assert.equal(await cell(0,0).inputValue(),"");
      await key("Alt+/");await el("#control-search input").fill("find in table");
      await key("Enter");await el(".sheet-find input").waitFor();
      await key("Escape");
      await menu("Insert","function");
      await el(".formula-option").waitFor();
      await key("Escape");
    }
    await click("[data-help-videos]");
    await el(".watch-items button").waitFor();
    await click(".watch-items button");await click("[data-player=shrink]");
    await cell(0,0).click();
    await cell(0,0).evaluate(item=>{
      const clipboardData=new DataTransfer();
      clipboardData.setData("text/plain","1\t2\t=B1/10\t4\n2\t4\t0.3\t6\n3\t8\t0.4\t9\n4\t16\t0.4\t22");
      item.dispatchEvent(new ClipboardEvent("paste",{bubbles:true,cancelable:true,clipboardData}));
    });
    await click("[data-player=expand]");await click("[data-player=side]");
    await click("[data-player=close]");
    assert.equal(await cell(3,1).inputValue(),"16");
    await edit("#project-title","Ramp readings");
    await edit("#sheet-cell-reference","A1:B4");
    if(phone) await click("[data-sheet-role=chart]"); else await menu("Insert","chart");
    await chart();
    if(!phone) {
      await click("[data-collapse-editor]");
      await el("#plot-preview").dblclick();
      await el("[data-tab=graph].active").waitFor();
      await key("Alt+/");await el("#control-search input").fill("error bars");await key("Enter");
      await el("#error-columns[open]").waitFor();
    }
    await ready();
    await click("#saves-button");
    await el("#project-save-name").fill("Lab copy");
    await click("#save-project-button");
    await page.locator("#local-save-list").getByText("Lab copy",{exact:true}).first().waitFor();
    await click("#close-saves-button");
    if(!phone) {
      const download=page.waitForEvent("download");
      await menu("File","download");
      const data=JSON.parse(fs.readFileSync(await (await download).path(),"utf8"));
      assert.equal(data.name,"Ramp readings");
      assert(!data.query.project_name&&!data.query.copy_name);
    }
    await to("/app");
    await page.locator("[data-recent] button").filter({hasText:"Lab copy"}).first().click();
    await ready();
    assert.equal(await el("#project-title").inputValue(),"Lab copy");
    assert.equal(Number(await cell(3,1).inputValue()),16);
    assert.equal(await cell(0,2).getAttribute("data-cell-formula"),"=B1/10");
    // Follow the home link immediately, without waiting for debounced saving.
    if (!phone) {
      await menu("View","table");
      await cell(3,1).fill("17");
      await click(".document-bar .brand-title");
      await page.waitForURL(origin+"/");
      await to("/app");
      await page.locator("[data-recent] button").filter({hasText:"Lab copy"}).first().click();
      await ready();
      assert.equal(Number(await cell(3,1).inputValue()),17);
    }
    assert.deepEqual(errors,[]);
    console.log((phone?"Phone":"Desktop")+" first visit, lessons and recent projects passed");
  } finally {await context.close();}
}

// Stub only the cloud client. Use a genuine project snapshot and the real import and autosave routes.
async function cloudList(browser) {
  const context=await browser.newContext();
  const page=await context.newPage();
  page.setDefaultTimeout(12000);
  await context.route("**/*",r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const instance=await page.request.post(origin+"/tutorial/start",{form:{slug:"average-trials"},maxRedirects:0});
  const params=new URL(instance.headers().location,origin).searchParams;
  params.set("copy_name","Cloud practice");
  const response=await page.request.post(origin+"/project/snapshot",{
    data:params.toString(),headers:{"Content-Type":"application/x-www-form-urlencoded"}
  });
  assert.equal(response.status(),200);
  const copy=await response.json();
  assert.equal(copy.name,"Cloud practice");
  const calls=[];
  await page.exposeFunction("recordCloud",(operation,field)=>calls.push([operation,field]));
  await context.addInitScript(snapshot=>{
    Object.defineProperty(window,"FIGURECHECK_SUPABASE",{
      get:()=>({url:"https://mock.invalid",publishableKey:"test-double"}), set:()=>{},
    });
    const session={user:{id:"test",email:"test@example.invalid"}};
    const client={
      auth:{getSession:async()=>({data:{session}}),onAuthStateChange(){}},
      from() {
        return {
          select(value){this.fields=value;return this;},
          eq(_,id){this.id=id;return this;},order(){return this;},
          async limit(){
            await window.recordCloud("list",this.fields);
            return {data:[{id:"copy",name:"Cloud practice",updated_at:"2026-01-01T00:00:00Z"}]};
          },
          async maybeSingle(){
            await window.recordCloud("fetch",this.fields);
            return {data:this.id==="copy"?{project_data:snapshot}:null};
          },
          async upsert(record){
            await window.recordCloud("write",record.id);
            return {error:null};
          }
        };
      }
    };
    window.supabase={createClient:()=>client};
  },copy);
  try {
    await page.goto(origin+"/app");
    await page.waitForFunction(()=>document.getElementById("save-account-name").textContent==="test@example.invalid");
    assert.deepEqual(calls,[]);
    await page.locator("#startup-saves-button").click();
    const open=page.locator("#cloud-save-list").getByRole("button",{name:"Open",exact:true});
    await open.waitFor();
    assert.deepEqual(calls,[["list","id,name,updated_at"]]);
    await open.click();
    await page.locator("#project-title").waitFor();
    assert.equal(await page.locator("#project-title").inputValue(),"Cloud practice");
    assert.deepEqual(calls[1],["fetch","project_data"]);
    await page.waitForFunction(()=>document.getElementById("autosave-state").textContent==="Saved to cloud");
    const id=calls.find(([op])=>op==="write")[1];
    assert(id && id!=="copy" && id!==copy.project_id);
    console.log("On-demand cloud save lookup and independent project copy passed");
  } finally {await context.close();}
}
(async()=>{
  const browser=await chromium.launch({channel:process.env.PLAYWRIGHT_CHANNEL||"chrome",headless:true});
  try {await visit(browser,false);await visit(browser,true);await cloudList(browser);}
  finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
