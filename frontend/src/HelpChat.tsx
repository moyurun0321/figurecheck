import React, { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { createRoot } from 'react-dom/client';
import { ArrowUp, BookOpen, ChartSpline, Check, ChevronLeft, ChevronRight, Copy, Globe, Maximize2, Minimize2, MessageCircleQuestion, MessageSquare, Minus, PanelRightOpen, Paperclip, Pencil, PictureInPicture2, Play, Redo2, RotateCcw, Sparkles, Undo2, X } from 'lucide-react';
import { AgentResult, type Approval } from './AgentResult';
import { AnswerText } from './AnswerText';
import { helpAnswer, lessonLink } from './help';
import { askAssistant, attachmentId, avoidWeb, needsMeasurements, needsPublicLookup, workspaceIntent, conversationText, isTable, pastedFile, readOnlyQuestion, replyText, route, type Activity, type Intent, type Mode, type Preset, type Proposal, type Reply, type Turn } from './assistant';
import { doFigureTask, figureTask } from './figureRequests';

const codeRequest = /\b(?:graph code|plot code|code editor|matplotlib|(?:write|use|using|generate|edit|custom|plotting|python) (?:some )?code|hexbin|(?:second|secondary|right(?:-hand)?) y[ -]?axis|shaded? band|fill_between|twinx|density plot)\b/i;
import { useOnlineAI } from './OnlineAI';
import {typedRows, typedCell} from './projectActions';

const prompts: Record<string, string[]> = {
  home: ['Make my first plot', 'Import an Excel file', 'Open a saved project'],
  data: ['Select a range of cells', 'Add error bars', 'Split data into groups'],
  graph: ['Change the legend', 'Use log axes', 'Adjust the X range'],
  fit: ['Choose a fit', 'Fit through the origin', 'Copy the equation'],
  stats: ['Check for outliers', 'Compare two groups', 'Show min and max gradients'],
  review: ['Fix missing units', 'Read residuals', 'Check overfitting'],
  export: ['Export a PDF', 'Set the image size', 'Download Python code'],
};
const tasks: [Preset, string, string][] = [
  ['inspect', 'Analyze this series', 'Summarize this series, check outliers and review the plot. Do not change the graph.'],
  ['fit', 'Compare fits and suggest one', 'Compare fits with cross-validation, apply the best one, check for unusual points and review the result.'],
  ['gradients', 'Draw min and max gradients', 'Calculate and show minimum and maximum gradients using my Y error bars.'],
  ['publish', 'Prepare a publication PDF', 'Prepare a publication PDF'],
];
const graphExamples = ['Plot y = x^2 from -5 to 5', 'Plot (0, 1), (1, 3), (2, 4) and fit a straight line', 'Graph annual JMA tsunami warning issuances in Japan'];
const chatKey = 'figurecheck.help.conversation.v1';
const projectKey = (sid:string) => sid ? chatKey + '.' + sid : chatKey;

function transcript(sid: string) {
  try {
    const stored = JSON.parse(sessionStorage.getItem(projectKey(sid)) || sessionStorage.getItem(chatKey) || 'null');
    if (stored?.sid === sid && Array.isArray(stored.turns)) {
      return { turns: stored.turns as Turn[] };
    }
  } catch { /* Private browsing may disable storage. */ }
  return { turns: [] as Turn[] };
}

function record(sid: string, turns: Turn[]) {
  try {
    if (turns.length) sessionStorage.setItem(projectKey(sid), JSON.stringify({sid, turns}));
    else {
      sessionStorage.removeItem(projectKey(sid));
      if (sid && JSON.parse(sessionStorage.getItem(chatKey) || 'null')?.sid === sid) sessionStorage.removeItem(chatKey);
    }
    return true;
  } catch {
    return false;
  }
}
import { LiveVoice } from './LiveVoice';
import { Plus, Zap } from 'lucide-react';

const choices = [
  ['luna', '6 Luna', 'Medium'],
  ['terra', '6.1 Terra', 'Medium'],
  ['sol', '6.2 Sol', 'Medium'],
  ['sol_xhigh', '6.2 Sol', 'Extra High'],
  ['astra', '6.3 Astra', 'High'],
] as const;

function ModelPicker({value, disabled, select, fast, setFast}: {
  value: Exclude<Mode,'local'>; disabled:boolean; select:(v:Exclude<Mode,'local'>)=>void
  fast:boolean; setFast:(on:boolean)=>void
}) {
  const trigger = useRef<HTMLButtonElement>(null);
  const menu = useRef<HTMLDivElement>(null);
  const tipId = React.useId();
  const [showCost, setShowCost] = useState(false);
  const tipTimer = useRef<number | undefined>(undefined);
  useLayoutEffect(()=>()=>window.clearTimeout(tipTimer.current),[]);
  const index = Math.max(0, choices.findIndex(([id])=>id===value));
  const [drag, setDrag] = useState<number|null>(null);
  const pointer = useRef<number|null>(null);
  const last = choices.length - 1;
  const position = drag ?? index;
  const [,name,effort] = choices[Math.round(position)];
  function positionAt(e: React.PointerEvent<HTMLDivElement>) {
    const {left,width} = e.currentTarget.getBoundingClientRect();
    return Math.max(0,Math.min(last,(e.clientX-left-14)*last/Math.max(1,width-28)));
  }
  function open() {
    const panel = menu.current!;
    if (panel.matches(':popover-open')) return panel.hidePopover();
    const rect = trigger.current!.getBoundingClientRect();
    panel.style.left = Math.max(8, Math.min(innerWidth-288, rect.left+rect.width/2-140))+'px';
    panel.style.bottom = innerHeight-rect.top+8+'px';
    setShowCost(false);
    panel.showPopover();
    panel.style.setProperty('--tip-x', Math.max(0, 46-panel.getBoundingClientRect().left)+'px');
    panel.querySelector('input')?.focus({preventScroll:true});
  }
  return <>
    <button type="button" className="model-toggle" ref={trigger} disabled={disabled}
      aria-label={'Chat model: '+name+' '+effort+(fast?', Fast mode':'')} aria-haspopup="dialog" aria-expanded="false"
      onClick={open}>{fast && <Zap size={14} fill="currentColor"/>}{choices[index][1]}</button>
    <div ref={menu} popover="auto" role="dialog" aria-label="Choose model and reasoning effort" className="model-menu"
      onToggle={e=>trigger.current?.setAttribute('aria-expanded',String(e.newState==='open'))}
      onKeyDown={e=>{
        if (e.key==='Escape' || (e.key==='Enter' && e.target instanceof HTMLInputElement)) {
          e.preventDefault();e.stopPropagation();
          menu.current?.hidePopover();trigger.current?.focus();
        }
      }}>
      <div><button type="button" className="fast-toggle" aria-label="Fast mode" aria-pressed={fast}
        aria-describedby={tipId}
        onPointerDown={e=>{
          if (e.pointerType==='mouse') return;
          window.clearTimeout(tipTimer.current);
          setShowCost(true);
          tipTimer.current=window.setTimeout(()=>setShowCost(false),2500);
        }}
        onClick={()=>setFast(!fast)}><Zap size={16} fill={fast?'currentColor':'none'}/></button>
        <span role="tooltip" className="fast-usage-tip" id={tipId} data-visible={showCost}>
          <strong>Faster responses</strong>
          <span>2× usage</span>
        </span>
        <div className="model-preview" data-top={position>last-.5}>
          <strong aria-live="polite">{effort}</strong>
          <small>GPT-{name}</small>
        </div>
        <button className="preset-reset" type="button" title="Reset to Luna Medium" aria-label="Reset to Luna Medium"
          onClick={()=>{select('luna');setFast(false);}}><RotateCcw size={15}/></button></div>
      <div className="model-track" data-dragging={drag!==null} data-fast={fast}
        data-top={position>last-.5}
        style={{'--progress':(position*100/last)+'%'} as React.CSSProperties}
        onPointerDown={e=>{
          if (!e.isPrimary || e.button!==0 || disabled) return;
          e.preventDefault();
          e.currentTarget.setPointerCapture(e.pointerId);
          pointer.current=e.pointerId;
          setDrag(positionAt(e));
        }}
        onPointerMove={e=>{if(pointer.current===e.pointerId) setDrag(positionAt(e));}}
        onPointerUp={e=>{
          if(pointer.current!==e.pointerId) return;
          pointer.current=null;
          select(choices[Math.round(positionAt(e))][0]);
          setDrag(null);
        }}
        onLostPointerCapture={()=>{pointer.current=null;setDrag(null);}}>
        <div className="model-rail" aria-hidden="true">
          <span className="model-fill">{fast && Array.from({length:32},(_,i)=>
            <i key={i} style={{top: (12+i*37%77)+'%',animationDelay:-(i*0.317)+'s',animationDuration:(1.25+i%7*.21)+'s'}}/>
          )}</span>
          {choices.map(([id])=><i key={id}/>)}
          <b/>
        </div>
        <input type="range" min={0} max={last} step={1} value={Math.round(position)}
          aria-label="Model and reasoning effort" aria-valuetext={name+' '+effort}
          onChange={e=>select(choices[e.target.valueAsNumber][0])}/>
      </div>
    </div>
  </>;
}
const labels = { local: 'FigureCheck', fast: '6 Luna Fast', luna: '6 Luna Medium', terra: '6.1 Terra Medium', sol: '6.2 Sol Medium', sol_xhigh: '6.2 Sol Extra High', astra: '6.3 Astra High' };

function Question({text, filename}:{text:string;filename?:string}) {
  return <div className="help-question">{filename && <span><Paperclip size={14}/>{filename}</span>}{text}</div>;
}

type View = 'floating' | 'fullscreen' | 'docked' | 'minimized' | 'closed';

function webPreference() {
  try {
    const saved = sessionStorage.getItem('fc-web-search');
    return saved === null ? null : saved === 'on';
  } catch { return null; }
}
declare global {
  interface Window {
    figurecheckChatPane?: { canDock: () => boolean; toggle: (open: boolean) => void };
  }
}

function CopyButton({label, value}: {label: string; value: () => string}) {
  const [notice, setNotice] = useState('');
  const timer = useRef<number | undefined>(undefined);
  useLayoutEffect(() => () => window.clearTimeout(timer.current), []);
  async function copy(button: HTMLButtonElement) {
    const text = value();
    let copied = false;
    try {
      await navigator.clipboard.writeText(text);
      copied = true;
    } catch {
      // Some in-app browsers only support copying a selection within the modal.
      const field = document.createElement('textarea');
      field.readOnly = true;
      field.value = text;
      field.style.cssText = 'position:fixed;top:0;left:0;opacity:0';
      button.closest('dialog')?.append(field);
      try {
        field.select();
        copied = document.execCommand('copy');
      } catch { /* The original text remains selectable. */ }
      field.remove();
      button.focus({preventScroll:true});
    }
    setNotice(copied ? 'Copied' : 'Copy unavailable');
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => setNotice(''), 2000);
  }
  return <button type="button" className="help-copy" title={label} aria-label={label}
    onClick={e => copy(e.currentTarget)}>
    {notice === 'Copied' ? <Check size={16}/> : <Copy size={16}/>}
    <span role="status">{notice}</span>
  </button>;
}

function duration(ms:number) {
  const seconds = Math.floor(Math.max(0,ms)/1000);
  return seconds < 60 ? seconds + 's' : Math.floor(seconds/60) + 'm ' + seconds%60 + 's';
}

function WorkTimer({start}:{start:number}) {
  const [now,setNow] = useState(Date.now);
  useEffect(()=>{
    const timer = window.setInterval(()=>setNow(Date.now()), 1000);
    return ()=>window.clearInterval(timer);
  },[]);
  return <time role="timer" aria-label="Working time">{duration(now-start)}</time>;
}

function ActivityLog({steps, active, cancel, elapsed, start}: {
  steps: Activity[]; active?: string; cancel?: () => void; elapsed?:number; start?:number;
}) {
  if (!active && !steps.length) return !elapsed || elapsed < 1000 ? null :
    <div className="help-activity">Worked for {duration(elapsed)}</div>;
  const entries = steps.map(({message, detail, sites}, i) => {
    const Icon = message.includes('web') ? Globe : message.includes('graph') ? ChartSpline : Check;
    return <li key={i}><Icon size={15} aria-hidden/><span>{detail || message}
      {sites?.length ? <span className="help-sites">{(active ? sites.slice(-4) : sites).join(' · ')}</span> : null}
    </span></li>;
  });
  if (!active) return <details className="help-activity">
    <summary>{elapsed != null && 'Worked for '+duration(elapsed)+' · '}{steps.length === 1 ? '1 step' : steps.length + ' steps'}</summary>
    <ul>{entries}</ul>
  </details>;
  return <div className="help-activity">
    <ul>{entries.slice(-3)}</ul>
    <div className="help-thinking">
      <span role="status"><Sparkles size={16} aria-hidden/>{active}</span>
      {start != null && <WorkTimer start={start}/>}
      <button type="button" onClick={cancel}>Cancel</button>
    </div>
  </div>;
}

function Chat({dialog, active, view, restore, show}: {
  dialog: HTMLDialogElement; active: string; view: View; restore: View; show: (view: View) => void;
}) {
  const input = useRef<HTMLTextAreaElement>(null);
  const log = useRef<HTMLDivElement>(null);
  const sid = document.querySelector<HTMLInputElement>('#figure-form input[name=sid]')?.value || '';
  const [restored] = useState(() => transcript(sid));
  const [turns, setTurns] = useState<Turn[]>(restored.turns);
  const [draft, setDraft] = useState('');
  const [queue, setQueue] = useState<string[]>([]);
  const [paused, setPaused] = useState(false);
  const inFlight = useRef(false);
  const nextMessages = useRef({draft, queue});
  nextMessages.current = {draft, queue};
  const [returnNote,setReturnNote] = useState('');
  useLayoutEffect(()=>{
    try {
      const saved = JSON.parse(sessionStorage.getItem('fc-ai-signin-draft') || 'null');
      if (saved?.sid !== sid || !dialog.hasAttribute('data-resume-question'))return;
      sessionStorage.removeItem('fc-ai-signin-draft');
      dialog.removeAttribute('data-resume-question');
      if(saved.until > Date.now() && typeof saved.text==='string') {
        setDraft(saved.text);
        setReturnNote(saved.attached ? 'Signed in. Reattach the file, then review and send.' :
          saved.voice ? 'Signed in. Select the microphone to start voice chat.' : 'Signed in. Your draft is ready to review and send.');
      }
    } catch {}
  },[dialog,sid,view]);
  const [edit, setEdit] = useState<{index:number; text:string} | null>(null);
  useLayoutEffect(() => {
    const field = input.current;
    if (!field) return;
    field.style.height = 'auto';
    field.style.height = field.scrollHeight + 'px';
  }, [draft, view]);
  const [file, setFile] = useState<File | null>(null);
  const [pendingQuestion,setPendingQuestion] = useState('');
  const [findings,setFindings] = useState<Reply>();
  const [previewError,setPreviewError] = useState('');
  const [previewImage,setPreviewImage] = useState('');
  const [previewLoaded,setPreviewLoaded] = useState(false);
  const [dragging,setDragging] = useState(false);
  // The checked default is a preference, not permission to send measurements.
  const [share, setShare] = useState(() => {
    try { return sessionStorage.getItem('fc-table-sharing') !== 'off'; } catch { return true; }
  });
  const [approvedTable, setApprovedTable] = useState('');
  const {connected, connectionPanel} = useOnlineAI();
  const scope = [sid, document.querySelector<HTMLInputElement>('#figure-form [name=analysis_id]')?.value || '',connected].join(':');
  const [choice, setChoice] = useState('');
  const revision = useRef<Proposal | null>(null);
  useLayoutEffect(() => {
    const revoke = () => { setApprovedTable(''); cancel(); setApproval(undefined); };
    setApprovedTable('');
    document.addEventListener('figurecheck-ai-identity-changed',revoke);
    return () => document.removeEventListener('figurecheck-ai-identity-changed',revoke);
  },[scope]);
  const [approval, setApproval] = useState<Approval>();
  const [destinations, setDestinations] = useState<string[]>([]);
  const [proposal, setProposal] = useState<(Proposal & {decide: (value: boolean) => void}) | null>(null);
  const research = proposal?.research ?? findings;
  const [previewIndex, setPreviewIndex] = useState(0);
  const [archiveCombined, setArchiveCombined] = useState(false);
  const selectedPreview = proposal?.previews?.[previewIndex];
  const needsPreview = !!(proposal?.preview || selectedPreview || proposal?.renderPreview);
  useLayoutEffect(() => {
    setPreviewError('');
    setPreviewImage(selectedPreview?.src || proposal?.preview || '');
    setPreviewLoaded(false);
    if (!proposal?.renderPreview || (proposal.choice && !choice)) return;
    const pending = new AbortController();
    const limit = window.setTimeout(() => {
      pending.abort();
      setPreviewError('The preview timed out. Cancel and try again.');
    }, 45000);
    proposal.renderPreview(choice,pending.signal).then(src=>{
      if (!pending.signal.aborted) setPreviewImage(src);
    }).catch(error=>{
      if (!pending.signal.aborted) setPreviewError(error instanceof Error ? error.message : 'Could not preview this change.');
    }).finally(()=>window.clearTimeout(limit));
    return () => { window.clearTimeout(limit); pending.abort(); };
  }, [proposal, choice, selectedPreview]);

  function review(change: Proposal, signal: AbortSignal) {
    return new Promise<boolean>(resolve => {
      if (signal.aborted) { resolve(false); return; }
      let answered = false;
      function abort() { decide(false); }
      function decide(value:boolean) {
        if (answered) return;
        answered=true;
        signal.removeEventListener('abort',abort);
        setProposal(null);
        resolve(value);
      }
      setPreviewIndex(0);
      setArchiveCombined(!!change.archive?.checked);
      setChoice(change.choice?.value || '');
      setDestinations(change.destination?.mapping.slice() || []);
      signal.addEventListener('abort',abort,{once:true});
      setProposal({...change,decide});
    });
  }
  const building = active === 'builder' && !sid;
  function enabledForPlot() { return !!sid && !!window.figurecheckPlot; }
  const [search, setSearch] = useState<boolean | null>(webPreference);
  function chooseSearch(on: boolean) {
    setSearch(on);
    try { sessionStorage.setItem('fc-web-search', on ? 'on' : 'off'); } catch { /* In memory only. */ }
  }
  const lastFile = useRef<File | null>(null);
  const [status, setStatus] = useState('');
  const [activity, setActivity] = useState<Activity[]>([]);
  const [workingSince, setWorkingSince] = useState<number>();
  const [reviewTime, setReviewTime] = useState<number>();
  const [model, setModel] = useState<Exclude<Mode, 'local'>>(() => {
    try {
      const saved = sessionStorage.getItem('fc-chat-model');
      return choices.find(([id])=>id===saved)?.[0] ?? 'luna';
    } catch { return 'luna'; }
  });
  const [fast, setFast] = useState(() => {
    try { return sessionStorage.getItem('fc-chat-fast') === 'on'; } catch { return false; }
  });
  useLayoutEffect(()=>{
    try {
      sessionStorage.setItem('fc-chat-model',model);
      sessionStorage.setItem('fc-chat-fast',fast ? 'on' : 'off');
    } catch { /* Preferences are optional. */ }
  },[model,fast]);
  const [retry, setRetry] = useState<Mode>('local');
  const [approving, setApproving] = useState(false);
  const busy = !!status || approving;
  const controller = useRef<AbortController | null>(null);
  const picker = useRef<HTMLInputElement>(null);
  const enabled = !!connected || document.body.hasAttribute('data-ai-help');
  const history = window.figurecheckPlot?.history();
  const last = turns.at(-1)?.reply;
  const suggestions = prompts[active] ?? prompts.home;
  const next = last?.lesson && (last.step ?? 1) < 4;
  const table = sid && !(file && isTable(file));
  const routing = (text: string): Intent => {
    if (enabledForPlot() && (typedRows(text) || typedCell(text))) return 'plot';
    if ((last?.undoReceipt || last?.undoCells) && /^undo[.!?]?$/i.test(text.trim())) return 'undo';
    if (/^(?:undo|redo)(?: that| it| last change)?[.!?]?$/i.test(text.trim()) &&
        (history?.undo || history?.redo)) return /^redo/i.test(text.trim()) ? 'redo' : 'undo';
    if (enabledForPlot() && !file && codeRequest.test(text)) return readOnlyQuestion(text) ? 'ask' : 'agent';
    if (enabledForPlot() && !file && figureTask(text,turns.at(-1))) return 'plot';
    const offline = avoidWeb.test(text.replace(/’/g,"'"));
    if (enabled && search && !file && !offline) {
      // Keep workspace commands and private measurements out of a sticky public search.
      if (enabledForPlot() && !/\b(?:research|search|look up|cite|sources?|published)\b/i.test(text) &&
          (/\b(?:y|f\s*\(\s*x\s*\))\s*=|\b(?:my|our|current|this) (?:table|data|dataset|measurements|series)\b/i.test(text) ||
           /\b(?:change|rename|set|hide|show|edit|move|adjust|remove|make|add|apply|switch|fit|refit|zoom|export)\b.*\b(?:legend|axes|axis|title|colou?rs?|labels?|font|trend ?line|fit|quadratic|linear|regression|polynomial|spline|residuals?|range|outliers?|cells?|rows?|columns?)\b/i.test(text))) {
        return workspaceIntent(text,readOnlyQuestion(text) ? 'ask' : 'plot',true,null);
      }
      return workspaceIntent(text, 'research', enabledForPlot(), null);
    }
    if (enabled && search === null && !file &&
        /^(?:please )?(?:research|search online|search the web)(?: (?:it|this|that))?[.!?]*$/i.test(text.trim())) return 'research';
    if (!enabled || !text.trim()) return 'local';
    const previous = turns.at(-1);
    const sameFile = file && previous?.attachmentId === attachmentId(file);
    let intent = route(text, helpAnswer(text, last), file, file && !sameFile ? undefined : previous);
    if (intent === 'research' && (search === false || offline)) intent='ask';
    if (building && !readOnlyQuestion(text) && intent !== 'research' && intent !== 'local' && intent !== 'ask') return 'plot';
    if (intent === 'local' && retry !== 'local') intent='ask';
    // A continuing task should not switch to public search just because a column has a science name.
    if (enabledForPlot() && !file && search === null && turns.at(-1)?.tableContext &&
        intent === 'research' && !/\b(?:research|search|sources?|references?|citations?|look up|literature)\b/i.test(text)) intent='ask';
    return workspaceIntent(text,intent,enabledForPlot(),file);
  };
  const sameAttachment = file && turns.at(-1)?.attachmentId === attachmentId(file);
  const intent = routing(draft);
  const web = intent === 'research';
  const webPressed = web || search === true;
  function compareWithTable(question: string) {
    if (!table || file || !share) return false;
    if (needsMeasurements(question.replace(/\bcompare\b/ig,''),'ask',null)) return true;
    // Public clarifications like "all of them" continue the request for a second series.
    const overlay = /\b(?:same|current|existing|that) (?:chart|graph|plot|figure)\b|\boverlay\b|同じグラフ/i;
    if (overlay.test(question)) return true;
    for (let i=turns.length-1; i>=0; --i) {
      const turn=turns[i];
      if (turn.intent !== 'research' || !turn.reply.clarify || turn.tableContext) break;
      if (overlay.test(turn.question) || needsMeasurements(turn.question,'ask',null)) return true;
    }
    return false;
  }
  const localDraft = !file && !!draft && (['local','undo','redo'].includes(intent) ||
    !!typedCell(draft) || !!typedRows(draft) || (enabledForPlot() && !codeRequest.test(draft) && !!figureTask(draft,turns.at(-1))));
  const requestsTable = table && needsMeasurements(draft,intent,file);
  function signIn(text: string, voice = false) {
    setDraft(text);
    show('closed');
    try {
      sessionStorage.setItem('fc-ai-signin-draft', JSON.stringify({
        sid, text, voice, attached: !!file || !!lastFile.current, until: Date.now() + 600000
      }));
    } catch { /* Sign-in still works without tab storage. */ }
    if (window.figurecheckAiIdentity) window.figurecheckAiIdentity.signIn();
    else window.location.assign('/app?signin=ai');
  }
  function cancel() {
    setPaused(true);
    finishRequest();
  }
  function finishRequest() {
    controller.current?.abort();
    controller.current = null;
    setPendingQuestion('');
    setFindings(undefined);
    setStatus('');
    setActivity([]);
    setWorkingSince(undefined);
  }
  // Only an approved graph navigation may carry queued messages into another workspace.
  function carryDraft(target:string) {
    const next = nextMessages.current;
    inFlight.current = true;
    if (!next.draft && !next.queue.length) return true;
    try {
      sessionStorage.setItem(projectKey(target)+'.pending', JSON.stringify({...next, until:Date.now()+60000}));
      return true;
    } catch {
      inFlight.current = false;
      return false;
    }
  }
  useLayoutEffect(()=>{
    if (!sid) return;
    try {
      const key = projectKey(sid)+'.pending';
      const saved = JSON.parse(sessionStorage.getItem(key) || 'null');
      sessionStorage.removeItem(key);
      if (saved?.until > Date.now() && Array.isArray(saved.queue)) {
        setDraft(saved.draft);
        setQueue(saved.queue);
      }
    } catch { /* No draft to restore. */ }
  },[sid]);
  useLayoutEffect(() => {
    // A restored back/forward-cache page must not bring back a cleared thread.
    function restore(event: PageTransitionEvent) {
      if (!event.persisted) return;
      const saved = transcript(sid);
      setTurns(saved.turns);
      setApprovedTable('');
      try { setShare(sessionStorage.getItem('fc-table-sharing') !== 'off'); } catch { /* Keep tab preference. */ }
      setSearch(webPreference());
      setApproval(undefined);
      lastFile.current = null;
      setFile(null);
    }
    window.addEventListener('pageshow', restore);
    // Moving the same dialog between a pane and the top layer also fires close.
    function onClose() {
      if (!dialog.open && !dialog.hasAttribute('data-minimized')) cancel();
    }
    dialog.addEventListener('close', onClose);
    function paste(event: ClipboardEvent) {
      if (!enabled || !event.clipboardData || controller.current) return;
      const pasted = pastedFile(event.clipboardData);
      if (!pasted) return;
      event.preventDefault();
      event.stopPropagation();
      setFile(pasted);
    }
    function drag(event:DragEvent) {
      if (!enabled || controller.current) return;
      if (event.type === 'dragleave') {setDragging(false);return;}
      if (!event.dataTransfer?.types.includes('Files')) return;
      event.preventDefault();
      setDragging(event.type === 'dragover');
      if (event.type === 'drop' && event.dataTransfer.files.length) {
        setFile(event.dataTransfer.files[0]); input.current?.focus();
      }
    }
    dialog.addEventListener('paste', paste);
    dialog.addEventListener('dragover',drag);
    dialog.addEventListener('dragleave',drag);
    dialog.addEventListener('drop',drag);
    return () => {
      dialog.removeEventListener('dragover',drag);
      dialog.removeEventListener('dragleave',drag);
      dialog.removeEventListener('drop',drag);
      window.removeEventListener('pageshow', restore);
      dialog.removeEventListener('close', onClose);
      dialog.removeEventListener('paste', paste);
    };
  }, [dialog, enabled, sid]);
  useLayoutEffect(() => {
    const lastTurn = research ? log.current?.querySelector<HTMLElement>('.pending-research') : log.current?.lastElementChild;
    if (lastTurn instanceof HTMLElement && log.current && dialog.open)
      log.current.scrollTop = pendingQuestion && !research ? log.current.scrollHeight : lastTurn.offsetTop;
  }, [turns, dialog, pendingQuestion, proposal, previewLoaded, activity, research]);
  useLayoutEffect(() => {
    if (view === 'minimized') document.querySelector<HTMLButtonElement>('.help-restore')?.focus({preventScroll:true});
    if (view !== 'minimized' && log.current && log.current.scrollHeight > log.current.clientHeight &&
        log.current.dataset.newReply) {
      log.current.lastElementChild?.scrollIntoView({ block:'start' });
      delete log.current.dataset.newReply;
    }
  }, [view]);
  async function openTable() {
    if (!file || busy || controller.current) return;
    setStatus('Opening data file...');
    try {
      if (sid) await window.figurecheckPlot?.prepare(false);
      const form = document.querySelector<HTMLFormElement>('#upload-form, #figure-form');
      const preferences = form && new FormData(form);
      const upload = document.createElement('form');
      upload.method = 'post';
      upload.action = '/upload';
      upload.enctype = 'multipart/form-data';
      upload.hidden = true;
      upload.addEventListener('formdata', ({ formData }) => {
        formData.append('datafile', file);
        for (const k of ['workspace_mode','theme','language']) {
          const value = preferences?.get(k);
          if (value) formData.append(k, value);
        }
      });
      document.body.appendChild(upload);
      upload.requestSubmit();
      if (!sid) record('', []);
    } catch (error) {
      setReturnNote(error instanceof Error ? error.message : 'Save your work first, then open the file from Setup.');
    } finally {
      setStatus('');
    }
  }
  async function ask(text: string, action: Intent = routing(text), preset?: Preset) {
    const question = text.trim() || (file ? 'Make this a graph' : '');
    if (file && (!text.trim() || /^(?:i only have|use|from) (?:this|the) (?:image|photo|screenshot)[.!]?$/i.test(question))) {
      action = 'plot';
    }
    if (!question || busy || controller.current) return;
    if (action === 'research' && search === null) chooseSearch(true);
    setReturnNote('');
    revision.current = null;
    setApproval(undefined);
    setEdit(null);
    if (!queue.length) setPaused(false);
    if (!edit && text === draft) setDraft('');
    const local = helpAnswer(question, last);
    const undoing = action === 'undo' || action === 'redo';
    const mode = retry === 'local' ? model : retry;
    let reply: Reply = local;
    const steps: Activity[] = [];
    let elapsed:number|undefined;
    let tableContext = false;
    const task = enabledForPlot() && !file && !undoing && action !== 'research' && action !== 'local' &&
      !codeRequest.test(question) && (!preset || preset==='publish') ? figureTask(question,turns.at(-1)) : undefined;
    if ((task || enabled || undoing || typedRows(question) || typedCell(question)) && action !== 'local') {
      const request = new AbortController();
      controller.current = request;
      let start = Date.now();
      setWorkingSince(start);
      setPendingQuestion(question);
      input.current?.blur();
      setStatus(undoing ? 'Updating figure' : file ? 'Reading your file' : 'Thinking');
      const progress = (message: string, detail?: string, result?:Reply, site?:string) => {
        if (request.signal.aborted) return;
        if (result) setFindings(result);
        setStatus(message);
        if (site) {
          const previous = steps.at(-1);
          if (previous?.sites) steps[steps.length-1] = {...previous, sites:[...previous.sites,site]};
          else steps.push({message,detail:'Search results',sites:[site]});
          setActivity([...steps]);
          return;
        }
        if (!detail || detail === steps.at(-1)?.detail) return;
        steps.push({message, detail});
        setActivity([...steps]);
      };
      try {
        const approve = async (change:Proposal) => {
          const pausedAt = Date.now();
          setReviewTime(Math.max(0, pausedAt - start));
          const accepted = await review(change, request.signal);
          start += Date.now() - pausedAt;
          if (!request.signal.aborted) setWorkingSince(start);
          return accepted;
        };
        if (task) {
          tableContext = true;
          const recentPdf = turns.slice(-3).some(turn => turn.reply.agent?.export === 'PDF');
          reply = await doFigureTask(task,question,turns.at(-1),request.signal,approve,recentPdf);
        } else {
          const canAskWeb = !file && !preset && !undoing && enabled && !typedRows(question) &&
            !typedCell(question) && !avoidWeb.test(question.replace(/’/g,"'"));
          let needsPermission = action !== 'research' && canAskWeb && search !== true && needsPublicLookup(question);
          let shareApproved = false;
          // At most one non-web answer followed by one explicitly approved public lookup.
          for (;;) {
            if (needsPermission) {
              const allow = await approve({title:'May I access the internet?',applyLabel:'Yes',cancelLabel:'No',
                changes:[['Web search','OpenAI receives this question and prior web exchanges, not your table.'],
                  ['Access','Web search stays on in this tab until you turn it off.']]});
              if (request.signal.aborted) return;
              if (!allow) {
                reply = {answer:'I didn’t search the web. You can attach a source or paste the data here instead.'};
                break;
              }
              chooseSearch(true);
              action = 'research';
              progress('Searching the web');
            }
            const compare = action === 'research' && compareWithTable(question);
            const needsTable = compare || (!!table && needsMeasurements(question,action,file));
            let shareNow = needsTable && (shareApproved || (share && approvedTable === scope));
            if (needsTable && !shareNow) {
              shareNow = await approve({title:compare ? 'Use your table with web results?' : share ? 'Share this table for this chat?' : 'Share this table just once?',
                applyLabel:'Share and send', changes:[['Recipient','FigureCheck and OpenAI'],
                ...(compare ? [['Web search','Your question and prior public searches. No table or private chat.']] as [string,string][] : []),
                ['Sent',compare ? 'Your table and graph settings go to OpenAI separately, with search tools off.' : 'All rows in this table, graph settings including applied graph code, and this chat.'],
                ['Access',share ? 'For requests about this table until you uncheck sharing, clear chat or reload.' : 'This request only. Sharing stays off.']]});
              if (request.signal.aborted) return;
              if (!shareNow) {cancel();return;}
              shareApproved = true;
              if (share) setApprovedTable(scope);
            }
            tableContext = shareNow || !!file || !!typedRows(question) || !!typedCell(question);
            reply = await askAssistant(mode, question, turns, local, undoing ? null : file,
              shareNow, sid, action, request.signal, progress, preset, approve, connected, fast, compare);
            if (reply.needsWeb && canAskWeb && action !== 'research' && !request.signal.aborted) {
              needsPermission = true;
              continue;
            }
            if (compare && reply.generated && reply.clarify && !reply.sources) {
              // A public clarification comes before the private comparison step.
              tableContext = false;
            }
            if (reply.signIn) setApprovedTable('');
            break;
          }
        }
        if (!request.signal.aborted && reply.agent && window.figurecheckPlot && !reply.warning) {
          const stamp = window.figurecheckPlot.stamp();
          const cells = reply.agent.cells && await window.figurecheckCells?.preview(reply.agent.cells);
          if (request.signal.aborted) return;
          if (stamp !== window.figurecheckPlot.stamp()) throw new Error('The table changed. Ask for a fresh proposal.');
          setApproval({stamp, cells});
        }
      } catch (error) {
        reply = task ? {answer: error instanceof Error && !(error instanceof TypeError) ? error.message :
            'Could not update the figure. Check the current table and try again.'}
          : action==='research' ? {answer:'Research was interrupted. Please retry your question.', clarify:true}
          : error instanceof TypeError ? {answer:'Online AI could not connect. Please retry your question.'}
          : { answer: error instanceof Error ? error.message : 'Request failed. Please try again.' };
      }
      if (request.signal.aborted) return;
      const declined = revision.current as Proposal | null;
      if (declined) {
        const outline = declined.changes.filter(([label]) => !/^Row \d/.test(label)).slice(0,12)
          .map(([name,value])=>name+': '+value).join('; ').slice(0,1400);
        reply = {...declined.research, answer:(declined.research ? declined.research.answer+'\n\n' : '')+
          'Preview not applied. What would you like to change?', clarify:true,
          outcome:'Unapplied proposal (revise, do not assume it was applied): '+outline,
          sources:declined.sources};
        revision.current=null;
      }
      if (steps.length || Date.now() - start >= 1000) elapsed = Math.max(0,Date.now()-start);
      finishRequest();
      if (reply.signIn || reply.warning || reply.clarify || reply.answer === 'No changes applied.') setPaused(true);
    }
    lastFile.current = reply.generated ? file : null;
    // Keep measurements and scores in the conversation, never pending write permissions.
    if (reply.agent) delete reply.agent.cells;
    const { graph, location:nextView, ...message } = reply;
    const turn: Turn = { ...(steps.length && {activity:steps}), elapsed, timestamp: Date.now(), requestedModel: mode, question, tableContext, reply: message, mode: reply.generated ? reply.usedModel ?? mode : 'local',
      intent: action, ...(file && {attachmentId:attachmentId(file),filename:file.name}) };
    const updated = [...turns, turn];
    if (nextView) {
      if (!carryDraft(sid)) {setPaused(true);setReturnNote('Keep this page open to finish your queued messages.');return;}
      record(sid,updated);
      try {sessionStorage.setItem('fc-open-chat',sid);} catch {}
      window.figurecheckLeaving?.();
      window.location.assign(nextView);
      return;
    }
    if (graph && !dialog.open) {
      // Do not navigate away from a workspace while the user is editing behind the chat.
      turn.reply = {...message, graph};
      record(sid, updated);
    } else if (graph) {
      // Persist the final exchange before leaving for the new editable dataset.
      const destination = new URL(graph.url, window.location.origin);
      if (reply.generated) destination.searchParams.set('generated_by', reply.usedModel ?? mode);
      if (['Image transcription','Chart estimate'].includes(graph.source)) destination.searchParams.set('from_image', '1');
      const graphSid = graph.workspace || destination.searchParams.get('sid')!;
      const related = file ? updated.filter(t=>t.attachmentId === attachmentId(file)) :
        action === 'research' ? updated.filter(t=>t.intent === 'research' && (!t.tableContext || t===turn)) : updated;
      if (record(graphSid, related) && carryDraft(graphSid)) {
        record(sid, sid ? turns : []);
        try {sessionStorage.setItem('fc-graph-conversation',graphSid);} catch {}
        window.figurecheckLeaving?.();
        window.location.assign(destination.href);
        return;
      }
      turn.reply = { ...message, graph, warning: 'Tab storage is unavailable. Opening the graph will leave this chat.' };
    } else if (!record(sid, updated)) {
      turn.reply = { ...message, warning: [message.warning, 'Chat is only available until you reload.'].filter(Boolean).join(' ') };
    }
    setTurns(updated);
    if (!undoing && (reply.generated || reply.applied || graph || action === 'local') && !reply.warning) {
      setRetry('local');
      if (action !== 'local' && !reply.clarify && !(file && action === 'ask')) setFile(null);
    }
    if (!dialog.open && log.current) log.current.dataset.newReply = 'true';
    if (dialog.open && (!dialog.classList.contains('help-docked') || dialog.contains(document.activeElement))) {
      input.current?.focus({ preventScroll:true });
    }
    if (reply.agent && !reply.applied) return 'A proposal is waiting in chat. Nothing applied yet.';
    return [reply.warning, reply.answer, reply.outcome].filter(Boolean).join(' ').slice(0, 2400);
  }
  const waitingForDecision = !!(approval?.cells?.length || (approval && last?.agent?.canExclude && last.agent.points?.length));
  const queuing = !!pendingQuestion || !!queue.length || waitingForDecision;
  function submit() {
    if (!queuing) { void ask(draft); return; }
    if (!draft.trim()) return;
    setQueue(items=>[...items,draft.trim()]);
    setDraft('');
  }
  useLayoutEffect(()=>{
    if (!queue.length || paused || busy || proposal || waitingForDecision || controller.current || inFlight.current) return;
    const [question,...rest] = queue;
    setQueue(rest);
    void ask(question);
  },[queue,paused,busy,proposal,waitingForDecision,turns]);
  function finishApproval(answer: string, applied: boolean, undoCells?:string) {
    const updated: Turn[] = [...turns, {timestamp:Date.now(), question: 'Review decision', tableContext:true, mode:'local', intent:'agent',
      reply:{ answer, applied, undoCells }}];
    setApproval(undefined);
    setTurns(updated);
    record(sid, updated);
  }
  async function delegateVoice(question: string) {
    if (busy || controller.current || proposal || approval || file || edit || draft.trim())
      return 'Finish the pending chat, attachment or preview first, then repeat the request.';
    const intent = routing(question);
    if (intent === 'undo' || intent === 'redo') return 'Use the Undo or Redo button in chat.';
    const result = await ask(question, intent === 'local' ? 'ask' : intent);
    return result || 'No confirmed result. Check the chat before continuing.';
  }
  const docked = view === 'docked';
  const expanded = view === 'fullscreen';
  const expandLabel = !expanded ? 'Expand chat to full screen' : restore === 'docked' ? 'Return to chat pane' : 'Return to sidebar';
  return <>
    {view === 'minimized' && createPortal(
      <button type="button" className="fc-react-owned help-restore" title="Restore chat"
        aria-label="Restore chat" aria-haspopup="dialog" aria-busy={busy} onClick={() => show('floating')}>
        <MessageSquare size={23} aria-hidden/>
      </button>, document.body)}
    <header>
      {enabled ? <Sparkles size={21} aria-hidden/> : <MessageCircleQuestion size={23} aria-hidden/>}
      <strong id="help-title">{enabled ? 'FigureCheck AI' : 'FigureCheck help'}</strong>
      {(history?.undo || history?.redo) && <>
        <button type="button" className={!history.undo ? 'history-unavailable' : undefined} aria-label="Undo graph change" title={history.undoColumn ? 'Undo graph and remove ' + history.undoColumn : 'Undo graph change'} disabled={busy || !history.undo}
          onClick={() => ask('Undo', 'undo')}><Undo2 size={18}/></button>
        <button type="button" className={!history.redo ? 'history-unavailable' : undefined} aria-label="Redo graph change" title={history.redoColumn ? 'Redo graph and restore ' + history.redoColumn : 'Redo graph change'} disabled={busy || !history.redo}
          onClick={() => ask('Redo', 'redo')}><Redo2 size={18}/></button>
      </>}
      <button type="button" aria-label="Clear chat" title="Clear chat" disabled={approving || (!turns.length && !draft && !busy && !file && !queue.length)}
        onClick={() => { cancel(); setQueue([]); setPaused(false); setReturnNote(''); setApproval(undefined); record(sid, []); setTurns([]); setDraft(''); setApprovedTable(''); setEdit(null); setFile(null); setRetry('local'); lastFile.current = null; input.current?.focus(); }}><RotateCcw size={18}/></button>
      {window.figurecheckChatPane && !expanded && <button type="button" className="help-dock-toggle"
        aria-label={docked ? 'Undock chat' : 'Dock chat'} title={docked ? 'Undock chat' : 'Dock chat as a pane'}
        onClick={() => show(docked ? 'floating' : 'docked')}>
        {docked ? <PictureInPicture2 size={18}/> : <PanelRightOpen size={18}/>}
      </button>}
      <button type="button" className="help-expand" aria-label={expandLabel} title={expandLabel}
        onClick={() => show(expanded ? restore : 'fullscreen')}>
        {expanded ? <Minimize2 size={18}/> : <Maximize2 size={18}/>}
      </button>
      <button type="button" aria-label="Minimize chat" title="Minimize chat" onClick={() => show('minimized')}><Minus size={19}/></button>
      <button type="button" aria-label="Close help chat" title="Close" onClick={() => show('closed')}><X size={21}/></button>
    </header>
    {dragging && <div className="help-drop">Drop a table, image or PDF</div>}
    <div className="help-log" role="log" aria-label="Help conversation" ref={log}>
      {enabled && enabledForPlot() && !turns.length && !pendingQuestion && !file && <div className="help-welcome">
        <h2>What would you like to find out?</h2>
        <button type="button" className="builder-file" onClick={()=>picker.current?.click()}>
          <Paperclip size={18}/><span>Graph a file<small>Table, image or PDF</small></span><ChevronRight size={16}/>
        </button>
        {tasks.map(([preset, name, task]) => <button key={name} type="button" disabled={busy || !!file}
          onClick={() => ask(task, 'agent', preset)}>{name}<ChevronRight size={17} aria-hidden/></button>)}
      </div>}
      {building && !turns.length && !pendingQuestion && !file && <div className="help-welcome builder-start">
        <h2>What would you like to plot?</h2>
        <button type="button" className="builder-file" onClick={()=>picker.current?.click()}>
          <Paperclip size={20}/><span>Choose a table, image or PDF<small>CSV, TSV, Excel, a screenshot or a document</small></span><ChevronRight size={16}/>
        </button>
        <h3>Or try a prompt</h3>
        {graphExamples.map(text => <button type="button" key={text} disabled={busy} onClick={() => {
          setDraft(text); input.current?.focus();
        }}><ChartSpline size={17}/><span>{text}</span><ChevronRight size={16}/></button>)}
      </div>}
      {!building && turns.length === 0 && !pendingQuestion && !file && !(enabled && enabledForPlot()) && <div className="help-welcome">
        <h2>What are you working on?</h2>
        {suggestions.map(text => <button key={text} type="button" disabled={busy} onClick={() => ask(text, 'local')}>
          {text}<ChevronRight size={17} aria-hidden/>
        </button>)}
      </div>}
      {file && !turns.length && !pendingQuestion && <div className="help-welcome builder-start">
        <h2>{file.name}</h2>
        <p>{isTable(file) ? 'Keep the original columns and choose what to plot.' : 'Review the extracted values before opening the graph.'}</p>
        <button type="button" className="builder-file" onClick={()=>ask('Make this a graph','plot')}>
          <ChartSpline size={18}/><span>Preview an editable graph</span><ChevronRight size={16}/></button>
        {sid && <button type="button" onClick={()=>ask('Append these readings to my current table','plot')}>Add rows to this table<ChevronRight size={16}/></button>}
      </div>}
      {turns.map(({ question, reply, filename, activity, elapsed, timestamp, requestedModel, mode: source }, i) => {
        const link = lessonLink(reply);
        const follow = reply.follow;
        return <div key={i} className="help-turn">
          {edit?.index === i ? <div className="help-edit">
            <textarea aria-label="Edit prompt" autoFocus value={edit.text} rows={3} maxLength={4000}
              onKeyDown={event => {
                if (event.key === 'Escape') { event.preventDefault(); setEdit(null); }
              }}
              onChange={event => setEdit({index:i, text:event.target.value})}/>
            <div className="help-next">
              <button type="button" onClick={() => setEdit(null)}>Cancel</button>
              <button type="button" disabled={!edit.text.trim() || busy}
                onClick={() => ask(edit.text)}>Send as new</button>
            </div>
          </div> : <Question text={question} filename={filename}/>}
          <div className="message-actions prompt-actions">
            <CopyButton label="Copy prompt" value={() => question}/>
            {edit?.index !== i && question !== 'Review decision' && <button type="button" title="Edit prompt"
              aria-label="Edit prompt" disabled={busy} onClick={() => setEdit({index:i,text:question})}><Pencil size={16}/></button>}
          </div>
          <ActivityLog steps={activity ?? []} elapsed={elapsed}/>
          {reply.generated && <small className="help-credit">AI-generated by OpenAI · {labels[source]}{reply.sources && ' · Web research'}</small>}
          {reply.warning && <strong role="alert">{reply.warning}</strong>}
          <AnswerText reply={reply} CopyButton={CopyButton}/>
          {!!reply.sources?.length && <details className="help-sources">
            <summary>{reply.sources.length===1 ? 'Source' : 'Sources ('+reply.sources.length+')'}</summary>
            {reply.sources.filter(s=>/^https?:\/\//i.test(s.url)).map((s,n)=>
              <a href={s.url} key={n} target="_blank" rel="noopener noreferrer">{s.title}</a>)}
          </details>}
          {reply.signIn && !returnNote && !busy && i === turns.length - 1 &&
            <button type="button" onClick={() => signIn(question)}>
              {document.getElementById('dev-sign-in-email') ? 'Sign in with email' : 'Sign in with Google'}
            </button>}
          {reply.agent && <AgentResult report={reply.agent} downloaded={reply.downloaded}
            approval={!status && i === turns.length - 1 ? approval : undefined} onBusy={setApproving} onFinish={finishApproval}/>}
          {reply.applied && reply.agent && <div className="help-applied"><Check size={15}/>
            <span>{reply.addedColumn ? 'Added ' + reply.addedColumn : 'Graph updated'}</span>
            {i === turns.length - 1 && history?.undo && <button type="button" disabled={busy}
              title={history.undoColumn ? 'Remove ' + history.undoColumn + ' and restore the graph' : 'Undo graph change'}
              onClick={() => ask('Undo','undo')}><Undo2 size={15}/>Undo</button>}
          </div>}
          {reply.clarify && file && i===turns.length-1 && <small>The file is still attached.</small>}
          {reply.clarify && filename && !file && i===turns.length-1 && <small>Reattach {filename} to continue this request.</small>}
          {reply.graph && <a href={reply.graph.url} onClick={() => {
            const destination = new URL(reply.graph!.url, window.location.origin);
            record(reply.graph!.workspace || destination.searchParams.get('sid')!, turns);
          }}>Open graph</a>}
          {link && <a href={link.url} target="_blank" rel="noopener noreferrer" className="help-video"
            title={link.title + ' (opens in a new tab)'}><Play size={16} aria-hidden/>Watch: {link.chapter}</a>}
          <div className="message-actions">
            <CopyButton label="Copy response" value={() => replyText(reply)}/>
            <small className="reply-meta">{source === 'local' && turns[i].intent === 'research' && reply.sources?.length
              ? 'FigureCheck AI · Published table' + (requestedModel ? ' · Requested: '+labels[requestedModel] : '')
              : reply.attemptedModel ? 'Tried: '+labels[reply.attemptedModel]
              : source === 'local' && requestedModel && reply.warning ? 'Requested: '+labels[requestedModel] : labels[source]}
              {reply.generated && reply.tier && ' · '+reply.tier}
              {timestamp && <> · <time dateTime={new Date(timestamp).toISOString()} title={new Date(timestamp).toLocaleString()}>
                {new Date(timestamp).toLocaleTimeString([], {hour:'numeric',minute:'2-digit'})}</time></>}
            </small>
          </div>
          {!busy && i === turns.length - 1 && <div className="help-next">
            {!!reply.figureCount && sid && !reply.graph && <button type="button" onClick={()=>{
              show('minimized');document.querySelector<HTMLButtonElement>('[data-figures]')?.click();
            }}><ChartSpline size={16}/>View all figures</button>}
            {reply.openedGraph && !reply.graph && sid && <>
              <button type="button" onClick={()=>{show('minimized');document.querySelector<HTMLButtonElement>('[data-workspace-tab=data]')?.click();}}>Edit table</button>
              <button type="button" onClick={()=>{show('minimized');window.figurecheckStudio?.go?.('fit','[name=fit_model]');}}>Try a fit</button>
              <button type="button" onClick={()=>{show('minimized');window.figurecheckStudio?.go?.('stats','[data-stats-tab=overview]');}}>Check data</button>
              {enabled && <button type="button" onClick={()=>ask('Explain the pattern in my graph. Do not make changes.','agent')}>Explain my graph</button>}
            </>}
            {(reply.undoReceipt || reply.undoCells) && <button type="button" onClick={()=>ask('Undo','undo')}><Undo2 size={16}/>Undo</button>}
            {reply.applied && reply.agent?.edits?.plot_code && <button type="button" onClick={()=>{
              show('minimized');
              document.querySelector<HTMLButtonElement>('[data-code-editor]')?.click();
            }}>Edit graph code</button>}
            {reply.applied && <button type="button" onClick={() => {
              window.figurecheckStudio?.selectWorkspace(reply.showTable||reply.undoReceipt?.kind==='rows'||reply.undoCells?'data':'figure');
              show('minimized');
            }}>{reply.showTable||reply.undoReceipt?.kind==='rows'||reply.undoCells?'View table':'View figure'}</button>}
            {enabled && source !== 'terra' && !reply.signIn && !reply.clarify && !reply.outcome && !reply.applied && !reply.warning && <button type="button" onClick={() => {
              setRetry(source === 'luna' ? 'terra' : 'luna'); setDraft(question);
              setFile(lastFile.current); input.current?.focus();
            }}>{source === 'luna' ? 'Try with Terra' : 'Ask for more detail'}</button>}
            {follow && <button type="button" onClick={() => ask(follow, 'local')}>{follow}</button>}
            {next && <button type="button" onClick={() => ask('Next step', 'local')}>Next step</button>}
          </div>}
        </div>;
      })}
      {pendingQuestion && <div className="help-turn pending-research">
        <Question text={pendingQuestion} filename={file?.name}/>
         <ActivityLog steps={activity} active={proposal ? undefined : status} start={workingSince}
           elapsed={proposal ? reviewTime : undefined} cancel={cancel}/>
        {research && <>
          <small className="help-credit">AI-generated by OpenAI · {labels[research.usedModel || model]} · Web research</small>
          <AnswerText reply={research} CopyButton={CopyButton}/>
        </>}
      </div>}
      {needsPreview && <div className="help-preview" aria-live="polite">
        {proposal?.previews && selectedPreview && <div className="help-preview-nav">
          <button type="button" title="Previous figure" aria-label="Previous figure" disabled={!previewIndex}
            onClick={()=>setPreviewIndex(i=>i-1)}><ChevronLeft size={18}/></button>
          <strong>{selectedPreview.name} <small>({previewIndex+1}/{proposal.previews.length})</small></strong>
          <button type="button" title="Next figure" aria-label="Next figure" disabled={previewIndex+1>=proposal.previews.length}
            onClick={()=>setPreviewIndex(i=>i+1)}><ChevronRight size={18}/></button>
        </div>}
        {previewError ? <p role="alert">{previewError}</p> :
          previewImage ? <img key={previewImage} src={previewImage} width="1600" height="1000" alt={selectedPreview?.name || "Proposed graph"}
            onLoad={()=>setPreviewLoaded(true)} onError={()=>setPreviewError('The preview could not be loaded. Cancel and retry.')}/> :
          <p role="status">{proposal?.choice && !choice ? 'Choose a column to preview the error bars.' : 'Drawing a preview…'}</p>}
      </div>}
    </div>
    <footer>
      {returnNote && <small role="status">{returnNote}</small>}
      {!busy && connectionPanel}
      {(enabled || !!status || !!proposal) && <>
        {enabled && <><div className="help-share">
          {file && <button type="button" disabled={busy} title="Remove attachment"
            onClick={() => {setFile(null);lastFile.current=null;}}><X size={16}/>{file.name}</button>}
          <input hidden type="file" accept=".csv,.tsv,.xlsx,.pdf,image/jpeg,image/png,image/webp" ref={picker}
            onChange={e => { const selected = e.target.files?.[0]; if (selected) setFile(selected); e.target.value = ''; }}/>
          {file && turns.length > 0 && !busy && !draft && !sameAttachment && <button type="button"
            onClick={()=>ask('Make this a graph','plot')}>Preview an editable graph</button>}
          {file && isTable(file) && !busy && <button type="button" onClick={openTable}
            title="Start a separate project with this file. No request to OpenAI.">Open table without AI</button>}
          {table && !file && <label><input type="checkbox" disabled={busy}
            checked={share} onChange={e => {
              setShare(e.target.checked);
              setApprovedTable('');
              try { sessionStorage.setItem('fc-table-sharing',e.target.checked ? 'on' : 'off'); } catch { /* In memory only. */ }
            }}/>Share current table</label>}

          {retry !== 'local' && <button type="button" onClick={() => setRetry('local')}>{labels[retry]} <X size={14}/></button>}
        </div>
        <small>{web && compareWithTable(draft)
          ? 'Web search gets your question, not the table. OpenAI compares approved data separately.'
          : web ? 'OpenAI web search receives this question and prior web exchanges, not your table.' :
          localDraft ? 'Handled in FigureCheck without sending your table to OpenAI.' :
          requestsTable && (!share || approvedTable !== scope) ? 'You’ll be asked before sharing your table, graph settings and chat with OpenAI.' :
          requestsTable ? 'OpenAI receives your question, table, graph settings and chat. Uncheck to stop sharing.' :
          file ? 'Sending shares the file, question and earlier messages about this file with OpenAI, not your current table.' :
          table && !draft && share ? 'For analysis, OpenAI can use this table after you confirm. Review edits before applying.' :
          'OpenAI receives your question and relevant context, not your table.'}</small></>}
        {!status && draft.trim() && !web && readOnlyQuestion(draft) && <span className="help-readonly">Read only</span>}
        {proposal ? <section className="help-plan" role="region" aria-live="polite" aria-label="Pending approval">
          <strong>{proposal.title}</strong>
          {proposal.sources?.filter(s=>/^https?:\/\//i.test(s.url)).map(s=><a key={s.url} className="help-source"
            href={s.url} target="_blank" rel="noopener noreferrer">{s.title}</a>)}
          {proposal.choice && <div className="help-destinations help-error-column">
            <label><span>{proposal.choice.label}</span>
              <select value={choice} onChange={e=>setChoice(e.target.value)}>
                <option value="">Choose a column</option>
                {proposal.choice.options.map(col=><option key={col} value={col}>{col}</option>)}
              </select>
            </label>
          </div>}
          {proposal.destination && <div className="help-destinations">
            {proposal.destination.headers.map((name,i) => <label key={i}><span>{name}</span>
              <select value={destinations[i] || ''} aria-label={'Destination for '+name} onChange={e=>{
                const updated=destinations.slice();updated[i]=e.target.value;setDestinations(updated);
              }}>
                <option value="">Choose column</option>
                {proposal.destination!.columns.map(([col,letter])=><option key={col} value={col}>{letter} · {col}</option>)}
                {!proposal.destination!.columns.some(([col])=>col===name) && <option value={name}>New column · {name}</option>}
              </select></label>)}
            {new Set(destinations.filter(Boolean)).size!==destinations.filter(Boolean).length &&
              <small role="alert">Choose each column only once.</small>}
          </div>}
          {proposal.cancelLabel ? <p className="help-permission">{proposal.changes.map(([,text])=>text).join(' ')}</p> :
          <dl tabIndex={0}>{proposal.changes.map(([term,value],i)=><React.Fragment key={i}>
             <dt>{term}</dt><dd>{term==='Graph code' ? <code className="graph-code-review">{value}</code> : value}</dd>
          </React.Fragment>)}</dl>}
          {proposal.archive && <label className="help-archive"><input type="checkbox" checked={archiveCombined}
            onChange={e=>setArchiveCombined(e.target.checked)}/>Archive the combined graph (restorable)</label>}
          <button type="button" disabled={(needsPreview && (!previewLoaded || !!previewError)) || (!!proposal.choice && !choice) || !!proposal.destination && (destinations.includes('') ||
            new Set(destinations).size!==destinations.length)}
            onClick={()=>{
              if(proposal.archive)proposal.archive.checked=archiveCombined;
              if(proposal.choice)proposal.choice.value=choice;
              if(proposal.destination)proposal.destination.mapping.splice(0,destinations.length,...destinations);
              proposal.decide(true);
            }}><Check size={16}/>{proposal.applyLabel || 'Apply'}</button>
          {needsPreview && <button type="button" onClick={()=>{
            revision.current=proposal;
            proposal.decide(false);
          }}>Revise</button>}
          <button type="button" autoFocus onClick={()=>proposal.decide(false)}>{proposal.cancelLabel || 'Cancel'}</button>
        </section> : !!status && !pendingQuestion && <div role="status">{status} <button type="button" onClick={cancel}>Cancel</button></div>}
      </>}
      {!!queue.length && <div className="help-queue" aria-label="Queued messages" role="region">
        <small role="status">{waitingForDecision || proposal ? 'Waiting for your review' : paused ? 'Paused' : 'Queued'} · {queue.length}</small>
        {paused && !busy && !waitingForDecision && <button type="button" onClick={()=>setPaused(false)}>Resume</button>}
        {queue.map((text,index)=><div key={index}>
          <span title={text}>{text}</span>
          <button type="button" aria-label={'Remove queued message '+(index+1)} title="Remove from queue"
            onClick={()=>setQueue(items=>items.filter((_,i)=>i!==index))}><X size={15}/></button>
        </div>)}
      </div>}
      <div className="help-compose" role="group" aria-label="Message">
        {enabled && <button type="button" className="attach-toggle" disabled={busy}
          aria-label="Attach file" title="Attach a table, image or PDF"
          onClick={()=>picker.current?.click()}><Plus size={21}/></button>}
        <textarea rows={1} ref={input} aria-label="Ask FigureCheck" placeholder={queuing ? "Add a follow-up..." : file ? 'What should I plot?' : building ? "Describe your graph..." : enabled ? "Ask a question or describe a change..." : "Ask about FigureCheck..."}
          onKeyDown={event => {
            if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
              event.preventDefault();
              submit();
            }
          }}
          value={draft} readOnly={busy && !pendingQuestion} onChange={event => setDraft(event.target.value)} maxLength={4000} autoComplete="off"/>
        {enabled && <ModelPicker value={retry==='local'?model:retry} disabled={busy} fast={fast} setFast={setFast}
          select={id=>{setRetry('local');setModel(id);}}/>}
        {enabled && !connected && (docked || expanded || view === 'floating') && <LiveVoice
          model={labels[retry === "local" ? model : retry]+(fast?' · Fast':'')} delegate={delegateVoice}
          busy={busy} signIn={() => signIn(draft, true)}/>}
          {enabled && <button className="web-toggle" type="button" disabled={busy || !!file}
            title={file ? 'Files are handled separately. Web search resumes after you remove the attachment.' : 'Search the web. Table comparison runs separately.'}
            aria-label="Web search" aria-pressed={webPressed} onClick={() => chooseSearch(!webPressed)}><Globe size={18}/></button>}
        <button type="button" onClick={submit} aria-label="Send question" title={queuing?'Queue follow-up':'Send'}
          disabled={busy && !pendingQuestion || (!draft.trim() && (queuing || !file))}><ArrowUp size={22}/></button>
      </div>
      <div className="help-footer">
        <a href="/tutorial" target="_blank" rel="noopener noreferrer"><BookOpen size={15} aria-hidden/>All tutorials</a>
        {turns.length ? <CopyButton label="Copy conversation" value={() => conversationText(turns)}/> :
          <span>Chat saved in this tab</span>}
      </div>
    </footer>
  </>;
}

export function installHelpChat() {
  const generated = new URLSearchParams(location.search).get('generated_by');
  const status = document.getElementById('preview-state');
  if (status && (generated === 'fast' || generated === 'luna' || generated === 'terra' || generated === 'sol' || generated === 'sol_xhigh' || generated === 'astra')) {
    const image = new URLSearchParams(location.search).has('from_image');
    status.textContent = image ? 'AI transcription · ' + labels[generated] + ' by OpenAI. Check the values in Data table.'
      : 'Graph generated by OpenAI · ' + labels[generated] + '. Verify the data and fit.';
    status.hidden = false;
    const notice = status.textContent;
    setTimeout(() => { if (status.textContent === notice) status.hidden = true; }, 8000);
  }
  let opener: HTMLElement | null = null;
  const pane = document.querySelector<HTMLElement>('[data-workspace-page="chat"]');
  let view: View = 'closed';
  let restore: 'floating' | 'docked' = 'floating';
  let element: HTMLDialogElement | undefined;
  let root: ReturnType<typeof createRoot>;
  const viewport = window.visualViewport;
  function size() {
    element?.style.setProperty('--chat-height', (viewport?.height ?? innerHeight) + 'px');
    element?.style.setProperty('--chat-top', (viewport?.offsetTop ?? 0) + 'px');
  }
  function show(next: View) {
    if (next === 'fullscreen') restore = view === 'docked' ? 'docked' : 'floating';
    if (next === 'docked' && view === 'fullscreen' && !window.figurecheckChatPane?.canDock()) next = 'floating';
    if (next === 'docked' && (!pane || !window.figurecheckChatPane?.canDock())) {
      if (element?.open) {
        show('minimized');
        document.getElementById('workspace-add-pane')?.click();
      }
      return;
    }
    if (!element) {
      const dialog = element = document.createElement('dialog');
      dialog.className = 'fc-react-owned help-chat';
      dialog.setAttribute('aria-labelledby', 'help-title');
      root = createRoot(dialog);
      dialog.addEventListener('keydown', e => e.stopPropagation());
      dialog.addEventListener('click', e => {
        if (e.target === dialog && view === 'floating') show('closed');
      });
      dialog.addEventListener('cancel', e => { e.preventDefault(); show(view === 'fullscreen' ? restore : 'closed'); });
    }
    if (view !== next) {
      const old = view;
      view = next;
      element.toggleAttribute('data-minimized', next === 'minimized');
      const modal = next === 'floating' || next === 'fullscreen';
      const dock = next === 'docked';
      // Keep a docked pane in place under the modal, including its position and width.
      const hadPane = old === 'docked' || (old === 'fullscreen' && restore === 'docked');
      const keepPane = dock || (next === 'fullscreen' && restore === 'docked');
      element.classList.toggle('help-expanded', next === 'fullscreen');
      element.classList.toggle('help-docked', dock);
      if (!(modal && (old === 'floating' || old === 'fullscreen'))) {
        if (element.open) element.close();
        viewport?.removeEventListener('resize', size);
        viewport?.removeEventListener('scroll', size);
        (dock ? pane! : document.body).append(element);
        if (hadPane !== keepPane) window.figurecheckChatPane?.toggle(keepPane);
        if (dock) element.show();
        if (modal) {
          size();
          viewport?.addEventListener('resize', size);
          viewport?.addEventListener('scroll', size);
          element.showModal();
        }
      }
      if (next === 'closed') opener?.focus({preventScroll:true});
    }
    const active = opener?.hasAttribute('data-build-graph') ? 'builder' :
      document.querySelector<HTMLElement>('.tab-button.active')?.dataset.tab || 'home';
    element.classList.toggle('help-builder', active === 'builder');
    root.render(<Chat dialog={element} active={active} view={view} restore={restore} show={show}/>);
    if (element.open) requestAnimationFrame(() => {
      if (element?.open) element.querySelector<HTMLTextAreaElement>('.help-compose textarea')?.focus({preventScroll:true});
    });
  }
  if (pane) {
    const sync = () => {
      if (view === 'fullscreen' && restore === 'docked') {
        if (!pane.classList.contains('active')) show('fullscreen');
        return;
      }
      if (pane.classList.contains('active') && view !== 'docked') show('docked');
      else if (!pane.classList.contains('active') && view === 'docked') show('minimized');
    };
    document.addEventListener('figurecheck-chat-pane', sync);
    sync();
  }
  for (const trigger of document.querySelectorAll<HTMLElement>('[data-help-chat]')) {
    trigger.setAttribute('aria-haspopup', 'dialog');
    trigger.addEventListener('click', event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      const menu = trigger.closest<HTMLElement>('#figure-context-menu');
      if (menu) menu.hidden = true;
      opener = menu ? document.querySelector<HTMLElement>('[data-plot-menu]') : trigger;
      show(view === 'docked' ? 'docked' : opener?.hasAttribute('data-build-graph') ? 'fullscreen' : 'floating');
    });
  }
  try {
    const current = document.querySelector<HTMLInputElement>('#figure-form [name=sid]')?.value;
    if(current && current === sessionStorage.getItem('fc-open-chat')) {
      sessionStorage.removeItem('fc-open-chat');
      show('floating');
    } else if(current && current === sessionStorage.getItem('fc-graph-conversation')) {
      sessionStorage.removeItem('fc-graph-conversation');
      show('minimized');
    }
  } catch {}
  function resumeDraft() {
    if (!document.body.hasAttribute('data-resume-question')) return;
    document.body.removeAttribute('data-resume-question');
    show('floating');
    element?.setAttribute('data-resume-question','');
  }
  document.addEventListener('figurecheck-ai-signed-in',resumeDraft);
  resumeDraft();
  if (new URLSearchParams(location.search).get('build') === 'ai') {
    document.querySelector<HTMLButtonElement>('[data-build-graph]')?.click();
  }
}
