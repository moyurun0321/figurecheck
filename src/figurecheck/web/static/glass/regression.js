(() => {
  const panel = document.querySelector("[data-regression]");
  if (!panel) return;
  const form = panel.closest("form");
  const model = form.elements.fit_model;
  const config = form.elements.custom_regression;
  const method = form.elements.regression_method;
  const input = panel.querySelector('#regression-expression');
  const grid = panel.querySelector('[data-parameters]');
  const presets = {
    saturation: {expression:"a*(1-exp(-b*x))+c",parameters:{a:{start:1},b:{start:0.1,min:0},c:{start:0}}},
    decay: {expression:"a*exp(-x/tau)+c",parameters:{a:{start:1},tau:{start:1,min:1e-12},c:{start:0}}},
    logistic: {expression:"L/(1+exp(-k*(x-x0)))",parameters:{L:{start:1},k:{start:1},x0:{start:0}}}
  };
  const reserved = new Set("x y pi e sin cos tan exp log log10 ln sqrt abs tanh sinh cosh".split(" "));
  const parameters = () => {
    const cleaned = input.value.replace(/^\s*y\s*=\s*/i,"").replace(/(?:\d+\.?\d*|\.\d+)[Ee][+-]?\d+/g,"0");
    return [...new Set(cleaned.match(/[a-zA-Z][a-zA-Z0-9_]*/g) || [])].filter(n=>!reserved.has(n)).slice(0,10);
  };
  function snapshot(){
    const result=Object.create(null);
    for(const row of grid.querySelectorAll('[data-coefficient]')) {
      const parameter = {};
      for (const el of row.querySelectorAll('[data-key]')) {
        if(el.type==="checkbox") parameter.fixed=el.checked;
        else if(el.value!=="") parameter[el.dataset.key]=el.value;
      }
      result[row.dataset.coefficient] = parameter;
    }
    return result;
  }
  function render(params) {
    grid.replaceChildren();
    const head=document.createElement("div");
    head.className="coeff-row";
    for (const item of ["Term","Start","Min","Max","Fix"]) {
      const label=document.createElement("span");
      label.textContent=item;head.append(label);
    }
    grid.append(head);
    for (const name of parameters()) {
      const row = document.createElement("div");
      row.className="coeff-row";row.dataset.coefficient=name;
      const label=document.createElement("strong");label.textContent=name;row.append(label);
      const saved = Object.hasOwn(params, name) && params[name] || {};
      for (const key of ["start","min","max","fixed"]) {
        const field=document.createElement("input");
        field.type=key==="fixed"?"checkbox":"number";
        field.setAttribute("aria-label", name+" "+key);
        field.dataset.key=key;
        if(key==="fixed") field.checked=saved.fixed===true;
        else {
          field.step="any"; field.placeholder=key==="start"?"1":"";
          field.value=saved[key] ?? (key==="start"?1:"");
        }
        row.append(field);
      }
      grid.append(row);
    }
  }
  function persist() {
    config.value=JSON.stringify({expression:input.value.trim(),parameters:snapshot()});
  }
  function restore() {
    let settings;
    try {settings=JSON.parse(config.value);} catch {}
    if (!settings || typeof settings.expression!=="string") settings=presets.saturation;
    input.value=settings.expression;
    render(settings.parameters || {});
  }
  function sync() {
    const custom = model.value==="Custom regression";
    panel.querySelector("[data-equation-fields]").hidden=!custom;
    panel.querySelector("[data-weights]").hidden=!custom&&!["Linear","Polynomial"].includes(model.value);
    panel.querySelector("[data-weight-note]").hidden=method.value!=="Weighted";
    panel.querySelector("[data-ortho-note]").hidden=method.value!=="Orthogonal";
    const supported=custom || model.value==="Linear" || model.value==="Polynomial";
    const bands=form.querySelector("[data-band-options]");
    if (bands) {
      bands.hidden=!supported;
      bands.querySelector('[name=prediction_band]').closest('label').hidden=method.value!=="Ordinary";
    }
    const diagnostics=form.querySelector('.fit-diagnostics');
    if(diagnostics)diagnostics.hidden=!['Polynomial','Fourier'].includes(model.value);
    if (model.value!=="Linear" && method.value==="Orthogonal") {
      method.value="Ordinary";
      method.dispatchEvent(new Event('input',{bubbles:true}));
      panel.querySelector("[data-ortho-note]").hidden=true;
    }
    if (custom && !config.value) persist();
  }
  const start = form.querySelector("[data-compare-start]");
  if (start) {
    const choices = [...form.querySelectorAll("[name=comparison_models]")];
    function syncCompare() { start.hidden = choices.some(el => el.checked); }
    start.addEventListener("click", () => {
      for (const el of choices) {
        if (el.value !== "Linear" && el.value !== "Quadratic") continue;
        el.checked = true;
        el.dispatchEvent(new Event("change", {bubbles:true}));
      }
      choices[0]?.focus({preventScroll:true});
    });
    for (const el of choices) el.addEventListener("change", syncCompare);
    syncCompare();
  }
  const report = document.querySelector(".all-results .coefficient-report");
  if (report) report.open = true;
  form.addEventListener("change",event=>{
    if (event.target===input) render(snapshot());
    if(event.target===model || event.target===method) {
      sync();
      if(event.target===method && method.value!=="Ordinary") {
        const check=form.querySelector("[name=force_fit_point]");
        if(check?.checked)check.click();
      }
    }
    if(event.target===input || grid.contains(event.target)) persist();
  }, true);
  panel.querySelectorAll("[data-reg-preset]").forEach(button=>{
    button.addEventListener("click",()=>{
      config.value=JSON.stringify(presets[button.dataset.regPreset]);
      restore();
      config.dispatchEvent(new Event("change",{bubbles:true}));
    });
  });
  config.addEventListener('input',restore);
  form.addEventListener("figurecheck-series-selected", sync);
  document.addEventListener("figurecheck-rendered",sync);
  restore();sync();
})();
