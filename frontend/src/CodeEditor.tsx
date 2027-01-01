import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { BookOpen, Check, CodeXml, Copy, Download, Play, Redo2, Sparkles, Trash2, Undo2, X } from 'lucide-react';

const examples = [
  ['Mean line', 'ax.axhline(\n    np.mean(y), color="#d95324",\n    linestyle="--", label="Mean"\n)'],
  ['Middle 50% of Y', 'low = np.percentile(y, 25)\nhigh = np.percentile(y, 75)\nax.axhspan(\n    low, high, color="#1769db",\n    alpha=0.14, label="Middle 50%"\n)'],
  ['Mark the highest point', 'i = np.argmax(y)\nax.scatter(\n    x[i], y[i], s=100,\n    color="#db5524", label="Peak"\n)'],
  ['Second axis: running total', 'right = ax.twinx()\nright.plot(\n    x, np.cumsum(y),\n    color="#db5524",\n    label="Running total"\n)\nright.set_ylabel("Running total")'],
  ['Density plot (replace chart)', 'ax.clear()\nax.hexbin(\n    x, y, gridsize=22, mincnt=1,\n    cmap="viridis"\n)\nax.set_title("Point density")\nax.set_xlabel("X")\nax.set_ylabel("Y")'],
];

type Plot = NonNullable<Window['figurecheckPlot']>;
type Prepared = Awaited<ReturnType<Plot['prepare']>>;
type Props = { plot: Plot; initial?: string; field: HTMLInputElement; close: ()=>void };

function CodeEditor({plot,initial,field,close}:Props) {
  const dialog=useRef<HTMLDialogElement>(null);
  const area=useRef<HTMLTextAreaElement>(null);
  const lines=useRef<HTMLPreElement>(null);
  const [text,setText]=useState(initial ?? field.value);
  const [session,setSession]=useState<Prepared>();
  const [image,setImage]=useState('');
  const [valid,setValid]=useState<string>();
  const [error,setError]=useState('');
  const [busy,setBusy]=useState(false);
  const [copied,setCopied]=useState(false);
  const [retry,setRetry]=useState(0);
  const [showHelp,setShowHelp]=useState(false);
  const dirty=text!==field.value;
  const history=plot.history();

  useLayoutEffect(()=>{
    dialog.current!.showModal();
    if (!matchMedia('(max-width:760px)').matches) area.current!.focus();
  },[]);
  useEffect(()=>{
    let active=true;
    plot.prepare(false).then(data=>{if(active) setSession(data);})
      .catch(err=>{if(active) setError(err.message);});
    return ()=>{active=false;};
  },[plot,retry]);

  useEffect(()=>{
    if (!session || busy) return;
    const request=new AbortController();
    const timer=window.setTimeout(async()=>{
      try {
        if (session.stamp!==plot.stamp()) throw Error('The graph changed. Preview again.');
        const src=await plot.preview!({plot_code:text},session.revision,request.signal);
        if (!request.signal.aborted) {
          setImage(src);
          setValid(text);
          setError('');
        }
      } catch(err) {
        if (!request.signal.aborted) setError((err as Error).message);
      }
    }, text===field.value ? 0 : 500);
    return ()=>{clearTimeout(timer); request.abort();};
  },[session,text,busy,plot,field]);

  function change(value:string) {
    setText(value);
    setError('');
    setCopied(false);
    setValid(undefined);
  }
  function refresh() {
    setSession(undefined);
    setError('');
    setValid(undefined);
    setRetry(n=>n+1);
  }
  function insert(value:string,append=false) {
    const input=area.current!;
    const start=append ? text.length : input.selectionStart;
    const end=append ? start : input.selectionEnd;
    const piece=(append && text && !text.endsWith('\n') ? '\n':'')+value;
    change(text.slice(0,start)+piece+text.slice(end));
    requestAnimationFrame(()=>{
      input.focus();
      input.setSelectionRange(start+piece.length,start+piece.length);
      if (append) input.scrollTop=input.scrollHeight;
    });
  }
  async function commit(action:'apply'|'undo'|'redo') {
    if (!session || busy) return;
    setBusy(true);
    try {
      if (session.stamp!==plot.stamp()) throw Error('The graph changed. Preview again.');
      await plot.apply(action==='apply'?{plot_code:text}:action,session.revision,new AbortController().signal);
      if (action==='apply') dialog.current!.close();
      else {
        change(field.value);
        refresh();
      }
    } catch(err) {
      setError((err as Error).message);
      setBusy(false);
      return;
    }
    setBusy(false);
  }
  const hint=session && new URLSearchParams(session.state);
  const axes=hint ? [hint.get('x_col'), hint.get('analysis_y_col')||hint.get('y_col')].filter(Boolean).join(' / ') : '';
  const status=busy?'Updating graph...':error || (valid!==text?'Rendering preview...':dirty?'Preview ready':'Current graph');
  return <dialog ref={dialog} className="graph-code" aria-labelledby="graph-code-title"
    onCancel={e=>{if(busy)e.preventDefault();}} onClose={close} onKeyDown={e=>e.stopPropagation()}>
    <header>
      <h2 id="graph-code-title"><CodeXml size={21}/>Code editor</h2>
      <button type="button" aria-expanded={showHelp} onClick={()=>setShowHelp(!showHelp)}><BookOpen size={16}/>Guide</button>
      <button type="button" aria-label="Close code editor" title="Close" disabled={busy} onClick={()=>dialog.current!.close()}><X size={19}/></button>
    </header>
    {showHelp && <section className="gc-guide">
      <p>Draw on the current graph with a subset of Matplotlib. Start with <code>ax.clear()</code> to replace the drawing. The table and fitted results stay unchanged.</p>
      <p><code>x</code> and <code>y</code> are the active series after exclusions. On bar charts and distributions they are sample positions and the first visible sample. Pair two <code>df["Column"]</code> values to use the same table rows.</p>
      <p><b>Draw</b> with <code>ax.plot(x, y)</code>, <code>scatter</code>, <code>step</code>, <code>bar</code>, <code>barh</code>, <code>hist</code>, <code>hexbin</code>, <code>fill_between</code>, <code>vlines</code> or <code>hlines</code>. Use <code>right = ax.twinx()</code> for a right axis.</p>
      <p><b>Annotate</b> with <code>ax.text(x[0], y[0], "Start")</code>, <code>axhline</code>, <code>axvline</code>, <code>axhspan</code>, <code>axvspan</code>, <code>legend</code>, <code>grid</code>, <code>set_title</code>, <code>set_xlabel</code>, <code>set_ylabel</code>, <code>set_xlim</code>, <code>set_ylim</code> or <code>set_facecolor</code>.</p>
      <p><b>Calculate</b> with arithmetic and <code>np.mean(y)</code>, median, percentile, std, min, max, argmin, argmax, sqrt, abs, log, log10, exp, sin, cos, tan, cumsum, sort, diff and linspace.</p>
      <p>Use up to 32 statements. No imports, loops, files or network access. Apply first, then download the Python script for more options locally.</p>
    </section>}
    <div className="gc-content">
      <div className="gc-source">
        <div className="gc-tools">
          <select aria-label="Add example" disabled={busy} value="" onChange={e=>{
            const example=examples[Number(e.target.value)][1];
            if (example.startsWith('ax.clear')) change(example);
            else insert(example,true);
          }}>
            <option value="" disabled>Add example</option>
            {examples.map(([name,code],i)=><option key={name} value={i} disabled={!!text.trim() && code.startsWith('ax.clear')}>{name}</option>)}
          </select>
          <select aria-label="Insert column" value="" disabled={!session || busy} onChange={e=>insert('df['+JSON.stringify(e.target.value)+']')}>
            <option value="" disabled>Insert column</option>
            {session?.columns.map(name=><option key={name}>{name}</option>)}
          </select>
          <button type="button" aria-label="Copy graph code" title={copied?'Copied':'Copy code'} disabled={!text} onClick={async()=>{
            try {await navigator.clipboard.writeText(text);setCopied(true);} catch {area.current?.select();}
          }}>{copied?<Check size={16}/>:<Copy size={16}/>}</button>
          <button type="button" aria-label="Clear graph code" title="Clear code" disabled={!text||busy} onClick={()=>change('')}><Trash2 size={16}/></button>
        </div>
        <div className="gc-script">
          <pre aria-hidden="true" ref={lines}>{text.split('\n').map((_,i)=>i+1).join('\n')}</pre>
          <textarea ref={area} aria-label="Graph code" spellCheck={false} autoCapitalize="off" autoCorrect="off"
            disabled={busy} value={text} wrap="off" onChange={e=>change(e.target.value)}
            onScroll={e=>{lines.current!.scrollTop=e.currentTarget.scrollTop;}}
            onKeyDown={e=>{if(e.key==='Enter' && (e.metaKey||e.ctrlKey)){e.preventDefault();refresh();}}}
            placeholder={'# Try a line at the average\nax.axhline(np.mean(y))'}/>
        </div>
        <div className="gc-tools gc-history">
          <button type="button" aria-label="Undo applied code" title="Undo applied code" disabled={!history.undoCode||dirty||busy||!session} onClick={()=>commit('undo')}><Undo2 size={16}/></button>
          <button type="button" aria-label="Redo applied code" title="Redo applied code" disabled={!history.redoCode||dirty||busy||!session} onClick={()=>commit('redo')}><Redo2 size={16}/></button>
          <button type="button" disabled={!dirty||busy} onClick={()=>change(field.value)}>Reset</button>
          <button type="button" disabled={busy} onClick={refresh}><Play size={14}/>Preview</button>
        </div>
      </div>
      <div className="gc-result">
        <div className="gc-tools"><strong>Preview</strong><span title={axes}>{axes}</span></div>
        <div className="gc-image">{image && <img src={image} alt="Graph preview"/>}</div>
        <div role="status" className={error?'gc-error':''}>{status}{error && image ? ' Showing the last valid preview.':''}</div>
      </div>
    </div>
    <footer>
      <button type="button" aria-label="Download Python script" title={dirty?'Apply your changes first':'Download Python script'}
        disabled={dirty||busy||valid!==text} onClick={()=>plot.download('Python').catch(err=>setError(err.message))}>
        <Download size={17}/><span>Python</span>
      </button>
      {document.body.hasAttribute('data-ai-help') && <button type="button" disabled={busy||dirty}
        title={dirty?'Apply or reset the draft before asking AI':'Ask AI about graph code'}
        onClick={()=>{dialog.current!.close(); document.querySelector<HTMLButtonElement>('.doc-assist')?.click();}}><Sparkles size={16}/>Ask AI</button>}
      <button type="button" className="gc-cancel" disabled={busy} onClick={()=>dialog.current!.close()}>Cancel</button>
      <button type="button" className="gc-apply" disabled={busy||!dirty||valid!==text||!!error} onClick={()=>commit('apply')}>Apply</button>
    </footer>
  </dialog>;
}

export function installCodeEditor() {
  const field=document.querySelector<HTMLInputElement>('#figure-form [name=plot_code]');
  if (!field) return;
  function open(initial?:string) {
    const plot=window.figurecheckPlot;
    if (!plot?.preview || document.querySelector('.graph-code')) return;
    document.getElementById('figure-context-menu')?.setAttribute('hidden','');
    const host=document.createElement('div');
    document.body.append(host);
    const root=createRoot(host);
    root.render(<CodeEditor plot={plot} initial={initial} field={field!} close={()=>{root.unmount();host.remove();}}/>);
  }
  document.querySelectorAll('[data-code-editor]').forEach(button=>button.addEventListener('click',()=>open()));
  document.addEventListener('figurecheck-code',e=>{
    const source=(e as CustomEvent).detail?.source;
    if (typeof source==='string') open(source);
  });
}
