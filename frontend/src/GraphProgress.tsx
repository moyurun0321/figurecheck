import { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { createPortal } from 'react-dom';
import { Check, ChevronDown, ChevronLeft, ChevronRight, CodeXml, X } from 'lucide-react';

type Step = {
  id:string; name:string; hint:string; tab:string; target:string;
  optional?:boolean; needsPlot?:boolean;
};

function guide(layout:string,kind:string):Step[] {
  const xy=layout==='xy', bars=layout==='bars';
  const steps:Step[]=[
    {id:'table',name:'Add data',hint:'Enter or paste your measurements.',tab:'',target:'[data-workspace-tab=data]'},
    {id:'type',name:'Choose a chart',hint:'Compare groups, plot pairs or see a distribution.',tab:'data',target:'#chart-type'},
  ];
  if (xy || bars) steps.push({id:'x',name:bars?'Choose categories':'Choose X',tab:'data',target:'#x-column',
    hint:bars?'Pick the names for the bars.':'Pick what changes, such as time.'});
  steps.push({id:'y',name:xy?'Choose Y and series':'Choose values',tab:'data',target:'#y-column',
    hint:xy?'Pick what you measured. Add more lines here.':bars?'Pick the numbers that set bar lengths.':'Choose a list of measurements.'});
  if (kind==='Histogram') steps.push({id:'bins',name:'Group values',tab:'data',target:'#histogram-bins',
    hint:'Set the number of intervals or keep automatic.',optional:true});
  if (xy || bars) steps.push({id:'errors',name:'Add error bars',tab:'data',target:'#yerr',
    hint:'Show the uncertainty in each measurement.',optional:true});
  if (xy) steps.push({id:'fit',name:'Fit a line or curve',tab:'fit',target:'[name=fit_model]',
    hint:'Choose a trend that makes sense for your data.',optional:true,needsPlot:true});
  steps.push(
    {id:'labels',name:'Label the graph',tab:'graph',target:'[name=title]',hint:'Check the title, axes and units.'},
    {id:'stats',name:'Check the numbers',tab:'stats',target:xy?'[data-stats-tab=overview]':'[data-stats-page=overview]',
      hint:xy?'Look at averages, spread and unusual points.':'See a summary of the values.',optional:true,needsPlot:true},
    {id:'review',name:'Review the figure',tab:'export',target:'#figure-review > summary',
      hint:'Check for missing labels or other issues.',needsPlot:true},
    {id:'export',name:'Export',tab:'export',target:'#download-format',
      hint:'Choose a format and download the graph.',needsPlot:true},
  );
  return steps;
}

function GraphProgress({form,header}:{form:HTMLElement;header:HTMLElement}) {
  const root=useRef<HTMLDivElement>(null);
  const trigger=useRef<HTMLButtonElement>(null);
  const sheet=form.querySelector<HTMLElement>('.table-editor');
  const [open,setOpen]=useState(false);
  const [guided,setGuided]=useState(false);
  const [done,setDone]=useState(false);
  const [step,setStep]=useState('table');
  const [state,refresh]=useState(()=>({...form.dataset}));
  const [inEditor,setInEditor]=useState(false);
  const steps=guide(state.chartLayout||'xy',state.chartKind||'');
  const hasData=state.hasData==='1', ready=state.hasPoints==='1'&&!state.chartError;
  const index=done?steps.length-1:Math.max(0,steps.findIndex(s=>s.id===step));
  const current=steps[index];
  const available=(s:Step)=>s.id==='table'||(hasData && (!s.needsPlot||ready));

  useEffect(()=>{
    const update=()=>{
      const {hasData,chartLayout,chartKind}=form.dataset;
      const editorVisible=!!header.getClientRects().length && !form.querySelector('.settings-page.active');
      const tab=editorVisible?form.querySelector<HTMLElement>('.tab-button.active')?.dataset.tab:'';
      const onTable=form.querySelector('[data-workspace-tab=data].active') && !form.hasAttribute('data-tools');
      const route=guide(chartLayout||'xy',chartKind||'');
      refresh({...form.dataset});
      setInEditor(editorVisible);
      setStep(old=>{
        if (hasData!=='1'||(onTable && !editorVisible)) return 'table';
        if (!tab) return old==='table'||!route.some(s=>s.id===old)?'type':old;
        if (route.some(s=>s.id===old && s.tab===tab)) return old;
        return tab==='export'?'export':route.find(s=>s.tab===tab)?.id||'type';
      });
    };
    // Follow actual controls too, including the custom select's combobox and keyboard focus.
    const follow=(event:Event)=>{
      const el=event.target;
      if (!(el instanceof Element) || el.closest('#graph-progress,.gs-guide,[data-code-editor]')) return;
      const hit=el.closest('.field-row')||el;
      const control=(selector:string)=>hit.matches(selector)||hit.querySelector(selector);
      let id='';
      if (el.closest('.table-editor') && !el.closest('[data-sheet-role=chart]')) id='table';
      else if (control('#chart-type')) id='type';
      else if (control('#x-column')||el.closest('[data-axis-math=x]')) id='x';
      else if (control('#y-column')||el.closest('#add-series,#series-choices,#extra-series-list,[data-axis-math=y]')) id='y';
      else if (el.closest('[data-histogram-tools]')) id='bins';
      else if (el.closest('#error-columns')) id='errors';
      else if (el.closest('#figure-review')) id='review';
      else if (el.closest('[data-page=export]')) id='export';
      else if (el.closest('.tab-button[data-tab=data]')) id='type';
      else if (el.closest('.tab-button[data-tab=export]')) id='export';
      if (id) setStep(id);
    };
    const observer=new MutationObserver(update);
    observer.observe(form,{attributes:true,attributeFilter:['data-has-data','data-has-points','data-chart-error',
      'data-chart-layout','data-chart-kind','data-editor-closed','data-editor-open','data-sheet-only','data-tools','data-editor-pane']});
    for (const tab of form.querySelectorAll('.tab-button,.workspace-tab,.settings-page')) {
      observer.observe(tab,{attributes:true,attributeFilter:['class']});
    }
    const reset=()=>setDone(false);
    const exported=()=>{setDone(true);setGuided(false);};
    form.addEventListener('figurecheck-exported',exported);
    form.addEventListener('focusin',follow);
    form.addEventListener('click',follow);
    document.addEventListener('figurecheck-project-changed',reset);
    window.addEventListener('resize',update);
    update();
    return ()=>{
      observer.disconnect();
      form.removeEventListener('figurecheck-exported',exported);
      form.removeEventListener('focusin',follow);
      form.removeEventListener('click',follow);
      document.removeEventListener('figurecheck-project-changed',reset);
      window.removeEventListener('resize',update);
    };
  },[form,header]);
  useEffect(()=>{
    if (!open) return;
    const outside=(e:Event)=>{if(!root.current?.contains(e.target as Node))setOpen(false);};
    const escape=(e:KeyboardEvent)=>{if(e.key==='Escape'){setOpen(false);trigger.current?.focus();}};
    const list=root.current?.querySelector('nav');
    const active=list?.querySelector<HTMLElement>('button[aria-current=step]');
    if (list && active) list.scrollTop=Math.max(0,active.offsetTop-list.clientHeight/2);
    document.addEventListener('pointerdown',outside);
    document.addEventListener('focusin',outside);
    document.addEventListener('keydown',escape);
    return ()=>{
      document.removeEventListener('pointerdown',outside);
      document.removeEventListener('focusin',outside);
      document.removeEventListener('keydown',escape);
    };
  },[open]);

  function go(s:Step) {
    if (!available(s)) return;
    setOpen(false);
    setDone(false);
    setGuided(true);
    setStep(s.id);
    const click=(selector:string)=>form.querySelector<HTMLButtonElement>(selector)?.click();
    if (s.id==='table') {
      if (form.querySelector('.settings-page.active')) click('#settings-back');
      if (form.hasAttribute('data-sheet-only') && form.hasAttribute('data-editor-open')) click('[data-collapse-editor]');
      click(s.target);
      return;
    }
    if (form.hasAttribute('data-sheet-only')) click('[data-workspace-tab=figure]');
    window.figurecheckStudio?.go?.(s.tab,s.target);
  }
  const previous=steps[index-1];
  const next=steps.slice(index+1).find(s=>available(s));
  const required=steps.slice(index+1).find(s=>!s.optional && available(s));
  const label='Step '+(index+1)+' of '+steps.length+': '+current.name;
  return <div className="graph-steps" ref={root}>
    <button type="button" ref={trigger} className="gs-toggle" aria-expanded={open} aria-controls="gs-steps"
      aria-label={done?'Graph exported, view steps':label} title={done?'Graph exported':label} onClick={()=>setOpen(!open)}>
      {done ? <><Check size={15}/>Exported</> : <><span>Step </span>{index+1} of {steps.length}</>}
      <ChevronDown size={14}/>
      <span className="gs-track" aria-hidden="true">{steps.map((s,i)=><i key={s.id} data-filled={i<=index}/>)}</span>
    </button>
    <nav aria-label="Graph progress" id="gs-steps" hidden={!open}>
      {steps.map((s,i)=><button type="button" key={s.id} data-step={s.id} onClick={()=>go(s)}
        disabled={!available(s)} aria-current={i===index?'step':undefined}>
        <span className="gs-number">{s.id==='table' && hasData || s.id==='export' && done?<Check size={15}/>:i+1}</span>
        <span><strong>{s.name}</strong>{s.optional && <em>Optional</em>}<small>{s.hint}</small></span>
      </button>)}
      {hasData && <button type="button" className="gs-code" onClick={()=>{
        setOpen(false);
        form.querySelector<HTMLButtonElement>('[data-code-editor]')?.click();
      }}><CodeXml size={16}/>Code editor</button>}
    </nav>
    {guided && sheet && !current.tab && createPortal(<div className="gs-guide">
      <span><strong>Add data</strong><small>One measurement per row, with names at the top.</small></span>
      <button type="button" className="gs-next" aria-label="Next: Choose a chart" disabled={!hasData}
        onClick={()=>go(steps[1])}>Next<ChevronRight size={15}/></button>
      <button type="button" title="Hide guidance" aria-label="Hide guidance" onClick={()=>setGuided(false)}><X size={15}/></button>
    </div>,sheet)}
    {guided && inEditor && current.tab && createPortal(<div className="gs-guide">
      <button type="button" title={previous?.name} aria-label="Previous step" disabled={!previous} onClick={()=>go(previous)}><ChevronLeft size={16}/></button>
      <span><strong>{current.name}</strong>{current.optional && <em>Optional</em>}
        <small>{!ready && !next?'Check your data and columns before exporting.':current.hint}</small></span>
      {next?.optional && required && <button type="button" className="gs-skip" aria-label={'Skip to '+required.name}
        title={'Skip to '+required.name} onClick={()=>go(required)}>Skip</button>}
      {next && <button type="button" className="gs-next" aria-label={'Next: '+next.name} title={next.name}
        onClick={()=>go(next)}>Next<ChevronRight size={15}/></button>}
      <button type="button" title="Hide guidance" aria-label="Hide guidance" onClick={()=>setGuided(false)}><X size={15}/></button>
    </div>,header)}
  </div>;
}

export function installGraphProgress() {
  const host=document.querySelector('#graph-progress');
  const form=document.getElementById('figure-form');
  const header=form?.querySelector<HTMLElement>('.controls-header');
  if(host && form && header && !document.getElementById('tutorial-tour-progress')) {
    createRoot(host).render(<GraphProgress form={form} header={header}/>);
  }
}
