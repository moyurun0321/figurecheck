// Capture the homepage walkthrough in an isolated editor. No live services or user projects.
const {chromium} = require("playwright");
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const base = process.env.FIGURECHECK_PREVIEW || "http://127.0.0.1:8820";
if (!["127.0.0.1", "localhost"].includes(new URL(base).hostname)) throw Error("Local preview only");
const folder = path.resolve(__dirname, "../output/demo");
fs.mkdirSync(folder,{recursive:true});

async function capture(browser) {
  const page = await browser.newPage({
    viewport:{width:1376,height:860}, deviceScaleFactor:1.5, reducedMotion:"reduce",
    colorScheme:"light", acceptDownloads:true, locale:"en-US"
  });
  page.setDefaultTimeout(9000);
  await page.route("**/*", r=>new URL(r.request().url()).origin===base ? r.continue() : r.abort());
  const wait=ms=>page.waitForTimeout(ms);
  const el=s=>typeof s==="string"?page.locator(s).first():s;
  const click=async s=>{await el(s).click(); await wait(200);};
  const settle = async ()=>{
    await wait(320);
    await page.waitForFunction(()=>!!window.figurecheckStudio && !window.figurecheckStudio.pending() &&
      !document.querySelector(".table-editor.dirty") && [...document.querySelectorAll("#plot-preview")].every(e=>!e.src||e.complete));
    await wait(240);
  };
  const glass = s=>el(s).locator("..").locator("button[role=combobox]").first();
  const opt = name=>page.getByRole("option",{name,exact:true}).first();
  const box=async s=>Object.values(await el(s).boundingBox()).map(Math.round);
  const shots = {};
  async function take(name,target) {
    await page.mouse.move(1375,859);
    await wait(170);
    const region=target?await box(target):null;
    await page.screenshot({path:path.join(folder,name+".png"),animations:"disabled"});
    console.log(name,region);
    shots[name]=region;
  }
  const plot=async name=>{
    await settle();
    await take(name,"#plot-preview");
    const [x,y,w,h]=shots[name];
    const ratio=await el("#plot-preview").evaluate(e=>e.naturalWidth/e.naturalHeight);
    const width=Math.min(w,h*ratio),height=width/ratio;
    shots[name]=[x+(w-width)/2,y+(h-height)/2,width,height];
  };
  await page.goto(base+"/app");
  await wait(650);
  await take("home",".upload-sheet");
  const file=path.resolve(__dirname,"../src/figurecheck/web/static/lessons/Cart-motion.csv");
  await el("#file-select").setInputFiles(file);
  await el("#plot-preview").waitFor();
  await settle();
  await click("[data-workspace-tab=data]");
  await take("sheet","[data-workspace-tab=figure]");
  await click("[data-workspace-tab=figure]");
  await click("[data-tab=data]");
  await plot("chart");
  await take("setup","#error-columns>summary");
  if (!await el("#yerr").evaluate(e=>e.closest("details").open)) await click("#error-columns>summary");
  await take("error",glass("#yerr"));
  console.log("Error column:",await el("#yerr").inputValue());
  assert.equal(await el("#yerr").inputValue(),"Distance error (m)");
  await take("fitTab","[data-tab=fit]");
  await click("[data-tab=fit]");
  await take("fit",glass("#active-model"));
  await click(glass("#active-model"));
  await take("linear",opt("Linear"));
  await click(opt("Linear"));
  await plot("slope");
  const residual=el("input[name=show_residuals]").locator("..");
  await take("residual",residual);
  await click(residual);
  await plot("check");
  await take("export","[data-doc-export]");
  await click("[data-doc-export]");
  await take("format",glass("#download-format"));
  await click(glass("#download-format"));
  await take("pdf",opt("PDF"));
  await click(opt("PDF"));
  await settle();
  await take("download","[data-download-link]");
  const download=async selector=>{
    const done=page.waitForEvent("download");
    await click(selector);
    return fs.readFileSync(await (await done).path());
  };
  assert.equal((await download("[data-download-link]")).subarray(0,4).toString(),"%PDF");
  await take("file","[data-menu=File]");
  await click("[data-menu=File]");
  await take("save","[data-command=download]");
  const project=await download("[data-command=download]");
  assert.ok(JSON.parse(project).name);
  fs.writeFileSync(path.join(folder,"shots.json"),JSON.stringify(shots,null,2));
}
(async()=>{
  const browser=await chromium.launch({channel:process.env.FIGURECHECK_BROWSER || "chrome"});
  try {await capture(browser);} finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
