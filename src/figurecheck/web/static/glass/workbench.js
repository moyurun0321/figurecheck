(() => {
  const $ = selector => document.querySelector(selector);
  const version = document.currentScript.dataset.web;
  const form = $('#figure-form');
  const studio = window.figurecheckStudio;
  const online = !document.body.hasAttribute("data-offline");
  const day = 86400000;
  function metric(event) {
    if (typeof gtag !== "function") return;
    gtag("event",event,{page_location:location.origin + "/app",event_category:"workspace"});
  }
  const progress = {};
  try {
    const now = online && Date.now();
    const first = Number(localStorage.getItem("fc-first-visit"));
    if (online && !first) {
      localStorage.setItem("fc-first-visit", String(now));
      metric("first_workspace_open");
    } else if (online && now-first >= day && now-first <= 30*day && !localStorage.getItem("fc-return")) {
      localStorage.setItem("fc-return","1");
      metric("workspace_return_30d");
    }
  } catch {}
  window.figurecheckMetric = event => {
    if (!progress[event]) { metric(event); progress[event] = true; }
    if (online && event === "figure_exported") {
      try {
        if (!localStorage.getItem("fc_first_export")) {
          localStorage.setItem("fc_first_export", "1");
          metric("first_figure_export");
        }
      } catch {}
    }
  };
  metric("workspace_opened");
  document.querySelectorAll('[data-dismiss]').forEach(b => b.onclick=()=>b.closest('dialog').close());
  if ($('#paste-dialog')) {
    const box = $('#paste-dialog'), input = $('#paste-values'), error = box.querySelector('[role=alert]');
    $('#paste-open').onclick = () => { box.showModal(); input.focus(); };
    $('#paste-plot').onclick = () => {
      let text = input.value.replace(/^\uFEFF/,'').replace(/^(?:\r?\n)+|(?:\r?\n)+$/g,'');
      const sep = text.includes('\t') ? '\t' : ',';
      const rows = window.figurecheckClipboard?.(text).rows || text.split(/\r?\n/).map(line=>line.split(sep));
      if (rows.length < 2 || !text.trim()) {
        error.hidden = false; error.textContent = "Paste a list of measurements or a table with at least two rows."; return;
      }
      const headers = rows[0];
      const hasHeadings = window.figurecheckHeadings ? window.figurecheckHeadings(rows) :
        !headers.some(n=>n.trim() && Number.isFinite(Number(n)));
      if (!hasHeadings) {
        const width = rows.reduce((n,row)=>Math.max(n,row.length),0);
        text = Array.from({length:width},(_,i)=>i===0?"X":i===1?"Y":"Column "+(i+1)).join(sep) + '\n' + text;
      }
      const data = new DataTransfer();
      data.items.add(new File([text],sep === '\t' ? 'Pasted data.tsv' : 'Pasted data.csv',{type:'text/plain'}));
      const picker = $('#file-select');
      picker.files = data.files;
      box.close();
      picker.form.requestSubmit();
    };
    document.addEventListener('paste',e=>{
      if (e.target.closest('input,textarea,dialog,[contenteditable=true]')) return;
      const text = e.clipboardData?.getData('text/plain');
      if (!text || !text.includes('\n')) return;
      if (!/[,\t]/.test(text) && !text.trim().split(/\r?\n/).slice(1).every(n=>Number.isFinite(Number(n)))) return;
      e.preventDefault(); input.value=text; $('#paste-open').click();
    });
  }
  if (!form || !studio) return;
  const issue = $('#issue');
  const status = issue.querySelector('output');
  const detail = issue.querySelector('pre');
  const diagnostics = $('#report-details');
  $('#report-issue').onclick = () => {
    detail.textContent = 'v'+version+' / '+(document.body.classList.contains('simple-mode')?'Simple':'Pro')
      +' / '+(matchMedia('(max-width:860px)').matches?'phone':'desktop');
    status.value = '';
    issue.showModal();
  };
  diagnostics.onchange = () => { detail.hidden=!diagnostics.checked; };
  $('#send-issue').onclick = async e => {
    const button=e.currentTarget;
    button.disabled=true;
    try {
      const response=await fetch('/feedback',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({message:issue.querySelector('textarea').value,diagnostics:diagnostics.checked?detail.textContent:""})});
      const result = await response.json();
      if (!response.ok) {status.value = result.error || 'Could not submit.'; return;}
      status.value='Report received: '+result.reference;
      issue.querySelector('textarea').value='';
      diagnostics.checked=false; detail.hidden=true;
    } catch { status.value='Could not send the report. Try again.'; }
    finally { button.disabled=false; }
  };
  const guides = {
    yerr_col:['scatter-plots-and-error-bars','Error bars'], group_col:['data-and-series','Grouping series'],
    x_transform:['logarithmic-axes','Transformations'], show_residuals:['how-to-read-residual-plot','Reading residuals'],
    degree:['polynomial-regression-degree','Choosing a degree'], spline_boundaries:['cubic-spline-curve-fitting','Spline boundaries'],
    force_fit_point:['fit-through-origin','Required fit point'], outlier_method:['outliers-and-data-cleaning','Outliers'],
    show_gradient_bounds:['ib-gradient-uncertainty','Gradient limits'], export_dpi:['publication-ready-figures','Export resolution'],
    legend_location:['better-graphs','Placing a legend'], study_series_a:['comparing-two-groups','Comparing samples']
  };
  for(const [field,[slug,label]] of Object.entries(guides)){
    const element = form.querySelector('[name="'+field+'"]');
    const row=element?.closest('.field-row,.check-row');
    if (!row) continue;
    const link=document.createElement('a');
    link.href='/tutorial/'+slug;
    link.target='_blank'; link.rel='noopener';
    link.title=label; link.setAttribute('aria-label',label+' tutorial');
    link.className='context-help'; link.textContent='i';
    if(row.matches("label")) {
      const wrap=document.createElement("div");
      wrap.className="check-with-guide";
      row.before(wrap);
      wrap.append(row,link);
    } else {
      row.querySelector('label')?.after(link);
      row.classList.add('guided-row');
    }
  }
  let activeRequest;
  const dialog=$('#reading');
  const reading=$('#reading-content');
  const number=n=>Number(n.toPrecision(8)).toString();
  function show(title,detail) {
    $('#reading-heading').textContent=title;
    const p=document.createElement("p");
    p.textContent=detail;
    reading.replaceChildren(p);
    if (!dialog.open) dialog.showModal();
  }
  function action(label,fn) {
    const button=document.createElement('button');
    button.type='button'; button.textContent=label; button.className='button';
    button.onclick=()=>{dialog.close();fn();};
    reading.append(button);
  }
  function present(result) {
    if(result.kind==='axis') {studio.go('graph','[name='+result.axis+'_label]');return;}
    if(result.kind==='fit'){
      show(result.title,result.detail+(result.params.length?'\n\nParameters: '+result.params.map(number).join(', '):''));
      action('Fit settings',()=>studio.go('fit','[name=fit_model]'));
    } else if(result.kind==='bin'||result.kind==='box'){
      show(result.title,result.detail);
      action('View summary',()=>studio.go('stats'));
    } else if(result.kind==='bar'||result.kind==='point'){
      const extra=result.excluded?'\nExcluded from fitting':Number.isFinite(result.residual)?'\nResidual: '+number(result.residual):'';
      const err=value=>Array.isArray(value)?' (−'+number(value[0])+', +'+number(value[1])+')':Number.isFinite(value)?' ± '+number(value):'';
      if(result.kind==='bar') show(result.title+' · Row '+result.row,result.detail);
      else show(result.series+' · Row '+result.row,result.xColumn+': '+number(result.x)+err(result.xUncertainty)+'\n'+result.yColumn+': '+number(result.y)+err(result.uncertainty)+extra);
      action('Show row',async()=>{
        $('[data-workspace-tab=data]').click();
        if (window.figurecheckSheet) {
          if (await window.figurecheckSaveTableOnly()) await window.figurecheckSheet.showRow(result.row-1);
          return;
        }
        const target=form.querySelectorAll(".linked-view tbody tr")[result.row-1];
        if (target) {
          target.scrollIntoView({block:'center'});
          target.tabIndex=-1;
          target.focus();
        } else show('Row '+result.row,'Open Original measurements to view the source table.');
      });
      if(result.kind==='bar') return;
      action(result.excluded?'Include row in fits':'Exclude row from fits',()=>{
        const fields=form.querySelector('[data-part=excluded]');
        if (result.excluded) {
          for (const field of fields.querySelectorAll('[name=excluded_fit_rows]')) if(field.value===result.key) field.remove();
        } else {
          const field=document.createElement('input');
          field.type='hidden'; field.name='excluded_fit_rows'; field.value=result.key; fields.append(field);
        }
        studio.refresh('Updating fit…');
      });
    }
  }
  async function inspect(event, img) {
    if(studio.pending() || img.closest('.figure-frozen') || !img.naturalWidth) return;
    const rect=img.getBoundingClientRect();
    const ratio=Math.min(rect.width/img.naturalWidth,rect.height/img.naturalHeight);
    const width=ratio*img.naturalWidth, height=ratio*img.naturalHeight;
    const u=.5+(event.clientX-rect.left-rect.width/2)/width;
    const v=.5+(event.clientY-rect.top-rect.height/2)/height;
    if(!(0<=u && u<=1 && 0<=v && v<=1)) return;
    const body = new URL(img.dataset.liveSrc,location.origin).searchParams;
    const size=studio.values().get('preview');
    if(size) body.set('preview',size);
    body.set("u",u);body.set("v",v);body.set("radius",Math.min(.12,(event.pointerType==='touch'?16:10)/width));
    activeRequest?.abort();
    const controller=activeRequest=new AbortController();
    img.classList.add('reading-point');
    try {
      const response=await fetch('/inspect',{method:'POST',body,signal:controller.signal});
      const result=await response.json();
      if (!response.ok) throw new Error(result.error || 'Could not read this point.');
      if (controller===activeRequest && !studio.pending() && !img.closest('.figure-frozen')) present(result);
    } catch (error) {
      if(error.name!=='AbortError') show('Could not inspect the plot',error.message);
    } finally { if(controller===activeRequest) img.classList.remove('reading-point'); }
  }
  studio.inspectAt = (img, x, y) => inspect({clientX:x,clientY:y}, img);
  function trackGraph(img) {
    if (form.dataset.hasPoints !== "1" || img.closest('.figure-frozen') || !img.complete ||
        !img.naturalWidth || !img.closest('.workspace-page.active') || !img.getClientRects().length) return;
    window.figurecheckMetric('first_graph_generated');
    if($('[data-copy-fit]')?.dataset.copyFit) window.figurecheckMetric("fit_performed");
  }
  function trackWorkspace() {
    if (form.dataset.hasData === "1") window.figurecheckMetric("data_entered");
    form.querySelectorAll('.workspace-page.active .plot-preview').forEach(trackGraph);
  }
  document.addEventListener("figurecheck-chat-pane", trackWorkspace);
  document.addEventListener("figurecheck-rendered", trackWorkspace);
  trackWorkspace();
  form.querySelectorAll('.figure-surface').forEach(surface=>{
    const img=surface.querySelector('img');
    if(!img) return;
    let tap, timer;
    surface.addEventListener('dblclick',event=>{
      if (!event.target.closest('img') || img.closest('.figure-frozen') || form.dataset.hasData !== '1') return;
      clearTimeout(timer);
      activeRequest?.abort();
      // Opening Style should not delay the first render by starting a text edit.
      const busy=studio.pending();
      studio.go('graph',busy ? '[data-tab=graph]' : '[name=title]');
      if (!busy) document.activeElement?.select?.();
    });
    surface.addEventListener('pointerdown',e=>{tap=e.isPrimary&&e.button===0?e:null;});
    surface.addEventListener('pointercancel',()=>{tap=null;});
    surface.addEventListener('pointerup',e=>{
      if(tap?.pointerId===e.pointerId && Math.hypot(e.clientX-tap.clientX,e.clientY-tap.clientY)<6) {
        clearTimeout(timer);
        // A double-click edits the chart. Keep single-click inspection out of its way.
        if (e.pointerType==='mouse') timer=setTimeout(()=>inspect(e,img),265);
        else inspect(e,img);
      }
      tap=null;
    });
    img.addEventListener('load',()=>trackGraph(img));
  });
  document.addEventListener("figurecheck-rendered",()=>{
    activeRequest?.abort();
    document.querySelectorAll('.reading-point').forEach(el=>el.classList.remove('reading-point'));
  });
})();
