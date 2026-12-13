(() => {
  const studio = window.figurecheckStudio;
  const dialog = document.querySelector("#scientific");
  if (!studio || !dialog) return;
  const form = document.querySelector("#process-form");
  const edit = dialog.querySelector("[data-processor]");
  const history = dialog.querySelector("[data-work-history]");
  const result = dialog.querySelector("[data-processed]");
  const options = form.querySelector("[data-operation-options]");
  const description = form.querySelector("[data-op-description]");
  const status = dialog.querySelector("output");
  const state = document.querySelector('#figure-form');
  const op = form.elements.op, x = form.elements.x, y = form.elements.y;
  const apply = dialog.querySelector("#process-apply");
  const name = dialog.querySelector("#process-title");
  let validation = "", currentRequest = 0, events;
  const guides = {
    repeats:"repeated-trials-by-column", derivative:"position-velocity-displacement", integral:"position-velocity-displacement",
    interpolate:"interpolating-measurements", baseline:"baseline-correction-normalization", normalize:"baseline-correction-normalization",
    periodogram:"lomb-scargle-phase-folding", phase:"lomb-scargle-phase-folding", bootstrap:"bootstrap-a-slope"
  };
  const descriptions = {
    repeats:"Choose measurements of the same thing in the same units. Equal X values are grouped. SD measures how spread out the readings are. SEM estimates uncertainty in their mean for independent trials.",
    derivative:"Estimate how quickly Y changes as X increases. For example, position over time gives velocity. Each estimate uses three points, so noise can grow.",
    integral:"Add up the area under the curve from the smallest X. Areas below zero subtract. For example, velocity over time gives change in position.",
    interpolate:"Estimate Y between measured X values. These are estimates, not extra observations. The calculation stops at the outermost measurements.",
    baseline:"Subtract a known offset or the mean of observations in an X interval. Blank endpoints use the first X value.",
    normalize:"Put signals of different sizes on a comparable scale while keeping the original readings.",
    periodogram:"Look for repetition in unevenly spaced time readings. Use the time units of X. The highest peak suggests a possible repeating interval, not proof.",
    phase:"Line up repeated cycles. Give the cycle length and a starting time in X units. Phase 0 means the start, and 0.5 is halfway through a cycle.",
    bootstrap:"Check how sensitive the slope and intercept are to which points you measured. Resample whole rows, allowing repeats. Assumes independent observations."
  };
  function make(tag, text, parent) {
    const el = document.createElement(tag);
    if (text != null) el.textContent = text;
    if (parent) parent.append(el);
    return el;
  }
  function invalidate() {
    currentRequest++;
    result.hidden = true;
    status.textContent = "";
    validation = "";
    apply.disabled = true;
    form.querySelector('[type=submit]').disabled = false;
  }
  function render(method) {
    invalidate();
    options.replaceChildren();
    description.textContent = descriptions[op.value];
    form.querySelector("[data-process-guide]").href="/science/"+guides[op.value];
    name.value = op.selectedOptions[0]?.text || "";
    function field(key, label, value="", step="any") {
      const input=make("input",null,make("label",label,options));
      input.type="number";input.name=key;input.step=step;input.value=value;
    }
    function choice(key, label, values) {
      const select=make("select",null,make("label",label,options));
      select.name=key;
      for (const [id, text] of values) select.add(new Option(text,id));
      return select;
    }
    if(op.value==="repeats"){
      const trials=make("fieldset",null,options);
      make("legend","Other trial columns",trials);
      for(const col of y.options){
        if (col.value===x.value || col.value===y.value) continue;
        const label=make("label",null,trials), check=make("input",null,label);
        check.type="checkbox";check.name="trials";check.value=col.value;label.append(col.value);
      }
      if(!trials.querySelector("input"))make("p","Using repeated X values in the Y column.",trials);
    } else if(op.value==="interpolate"){
      choice("method","Method",[["linear","Linear"],["pchip","Shape-preserving cubic"]]);
      const target=choice("target","New X positions",[["","Even spacing"],...[...x.options].map(o=>[o.value,o.value])]);
      field("count","Number of positions","101","1");
      target.onchange=()=>{form.elements.count.closest("label").hidden=!!target.value;};
    } else if(op.value==="baseline"){
      const m=choice("method","Baseline",[["range","Mean over X interval"],["constant","Constant"]]);
      m.onchange=()=>render(m.value);m.value=method || "range";
      if(m.value==="range"){field("from","From X");field("to","To X");}
      else field("offset","Offset","0");
    } else if(op.value==="normalize"){
      choice("method","Scaling",[["range","Minimum to maximum (0–1)"],["peak","Divide by absolute peak"],["zscore","Standard score (z)"]]);
    } else if(op.value==="periodogram"){
      field("min_period","Minimum period");field("max_period","Maximum period");field("count","Frequency samples","800","1");
    } else if(op.value==="phase"){
      field("period","Period");field("epoch","Epoch","0");
    } else if(op.value==="bootstrap"){
      field("count","Resamples","1000","1");field("seed","Random seed","1741","1");
    }
  }
  const query = () => studio.values().toString();
  async function saved() {
    if(window.figurecheckSaveTableOnly && !await window.figurecheckSaveTableOnly()) throw Error("Resolve the spreadsheet error before continuing.");
  }
  async function send(action, fields={}) {
    await saved();
    const response=await fetch("/analysis",{method:"POST",headers:{"Content-Type":"application/json"},
      body:JSON.stringify({action,query:query(),...fields})});
    const data=await response.json();
    if (!response.ok || data.error) throw Error(data.error||"Could not process this table.");
    return data;
  }
  function transition(data) {
    const next=new URL(data.location,location.origin);
    if(next.origin===location.origin && next.pathname==="/app"){
      window.figurecheckLeaving?.();
      location.assign(next.href);
    }
    else throw Error("This view could not be opened.");
  }
  function readRecipe(){
    const values = new FormData(form);
    const recipe=Object.fromEntries(values);
    recipe.trials=values.getAll("trials");delete recipe.scope;
    return {recipe,scope:values.get("scope")};
  }
  function rows(data) {
    const table=result.querySelector("table");
    table.replaceChildren();
    const head=make("tr",null,make("thead",null,table));
    for(const col of data.columns) make("th",col,head);
    const body=make("tbody",null,table);
    for(const values of data.rows){
      const tr=make("tr",null,body);
      for(const val of values)make("td",val==null?"":String(Number(val.toPrecision(7))),tr);
    }
  }
  form.oninput=invalidate;
  form.onchange=event=>{
    if([op,x,y].includes(event.target)) render();
    else invalidate();
  };
  form.onsubmit=async event=>{
    event.preventDefault();
    invalidate();
    const ticket=currentRequest;
    status.textContent="Calculating…";
    form.querySelector('[type=submit]').disabled=true;
    try{
      const data=await send("preview",readRecipe());
      if(ticket!==currentRequest || !dialog.open)return;
      rows(data);
      validation=data.stamp;
      result.querySelector("h3").textContent=data.n+" result rows"+(data.n>8?" · first 8 shown":"");
      result.querySelector("p").textContent=data.note;
      status.textContent="";result.hidden=false;apply.disabled=false;
      result.scrollIntoView({block:"nearest"});
    } catch(error){if(ticket===currentRequest)status.textContent=error.message;}
    finally{form.querySelector('[type=submit]').disabled=false;}
  };
  apply.onclick=async()=>{
    if(!validation)return;
    status.textContent="Opening result…";
    apply.disabled=true;
    try{
      const pending=send("apply",{...readRecipe(),stamp:validation,name:name.value});
      form.inert=true;
      transition(await pending);
    }catch(error){status.textContent=error.message;form.inert=false;apply.disabled=false;}
  };
  async function switchTo(target){
    try {transition(await send("switch",{target}));}
    catch(error) {
      if(!dialog.open)dialog.showModal();
      status.textContent=error.message;
    }
  }
  async function openHistory() {
    const list=history.querySelector("ol");
    const views=history.querySelector("[data-analysis-list]");
    views.replaceChildren();list.replaceChildren();
    status.textContent="Loading history…";
    try {
      events=await send("history");
      status.textContent="";
      for (const [id,item] of Object.entries(events.analyses)) {
        const button=make("button",item.name,views);
        button.className="button";button.type="button";button.onclick=()=>switchTo(id);
      }
      for (const event of events.history.slice().reverse()){
        const item=make("li",null,list);
        make("small",new Date(event.time).toLocaleString()+" · v"+event.version,item);
        make("strong",event.name,item);
        const parts=event.detail.split("\n");
        make("p",parts[0],item);
        if(parts.length>1) {
          const details=make("details",null,item);
          make("summary","Calculation settings",details);
          make("p",parts.slice(1).join("\n"),details);
        }
      }
      if(!events.history.length)status.textContent="No analysis steps recorded yet.";
    }catch(error){status.textContent=error.message;}
  }
  document.querySelectorAll("[data-source-open]").forEach(b=>b.onclick=()=>switchTo(""));
  document.querySelectorAll("[data-download-table]").forEach(b=>b.onclick=()=>{
    const params=new URLSearchParams(location.search);
    location.assign("/analysis.csv?"+new URLSearchParams({sid:params.get("sid"),analysis_id:studio.values().get("analysis_id")}));
  });
  dialog.querySelector("#download-log").onclick=()=>{
    if(!events)return;
    const url=URL.createObjectURL(new Blob([JSON.stringify(events,null,2)],{type:"application/json"}));
    const link=make("a");link.href=url;link.download="figurecheck-history.json";link.click();
    setTimeout(()=>URL.revokeObjectURL(url),10000);
  };
  document.querySelectorAll("[data-work-study]").forEach(b=>b.onclick=async()=>{
    const reading=b.dataset.workStudy==="history";
    dialog.querySelector("h2").textContent=reading?"Analysis history":"Process data";
    edit.hidden=reading;history.hidden=!reading;
    invalidate();
    dialog.showModal();
    dialog.scrollTop=0;
    if(reading){await openHistory();return;}
    try {
      await saved();
      const values=studio.values();
      const columns=[...state.querySelector("select[name=x_col]").options].filter(o=>o.value);
      for (const [field,selected] of [[x,values.get("x_col")],[y,values.get("y_col")]]){
        field.replaceChildren(...columns.map(o=>new Option(o.value,o.value,false,o.value===selected)));
      }
      const recipe=JSON.parse(form.dataset.preset || "null");
      if (recipe) op.value=recipe.op;
      render(recipe?.method);
      if (recipe) {
        for (const [key,value] of Object.entries(recipe)) {
          if (key==="trials") {
            for (const choice of form.querySelectorAll("[name=trials]")) choice.checked=value.includes(choice.value);
          } else if (form.elements[key]) form.elements[key].value=value;
        }
        delete form.dataset.preset;
      }
    } catch(error){status.textContent=error.message;}
  });
  dialog.addEventListener("close",invalidate);
  if (form.dataset.preset && form.dataset.preset!=="null") {
    document.querySelector("[data-work-study=calculate]")?.click();
  }
})();
