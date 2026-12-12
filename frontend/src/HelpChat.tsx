import React, { useLayoutEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { ArrowUp, BookOpen, ChevronRight, MessageCircleQuestion, Paperclip, Play, RotateCcw, X } from 'lucide-react';
import { helpAnswer, lessonLink } from './help';
import { askAssistant, type Mode, type Reply } from './assistant';

const prompts: Record<string, string[]> = {
  home: ['Make my first plot', 'Import an Excel file', 'Open a saved project'],
  data: ['Select a range of cells', 'Add error bars', 'Split data into groups'],
  graph: ['Change the legend', 'Use log axes', 'Adjust the X range'],
  fit: ['Choose a fit', 'Fit through the origin', 'Copy the equation'],
  stats: ['Check for outliers', 'Compare two groups', 'Show min and max gradients'],
  review: ['Fix missing units', 'Read residuals', 'Check overfitting'],
  export: ['Export a PDF', 'Set the image size', 'Download Python code'],
};
type Turn = { question: string; reply: Reply; mode: Mode };
const labels = { local: 'Built-in', luna: 'Luna', terra: 'Terra' };

function Chat({ dialog, active }: { dialog: HTMLDialogElement; active: string }) {
  const input = useRef<HTMLInputElement>(null);
  const log = useRef<HTMLDivElement>(null);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [draft, setDraft] = useState('');
  const [mode, setMode] = useState<Mode>('local');
  const [file, setFile] = useState<File | null>(null);
  const [share, setShare] = useState(false);
  const [busy, setBusy] = useState(false);
  const controller = useRef<AbortController | null>(null);
  const picker = useRef<HTMLInputElement>(null);
  const sid = document.querySelector<HTMLInputElement>('#figure-form input[name=sid]')?.value;
  const enabled = document.body.hasAttribute('data-ai-help');
  function cancel() {
    controller.current?.abort();
    controller.current = null;
    setBusy(false);
    setShare(false);
    setFile(null);
  }
  useLayoutEffect(() => {
    dialog.addEventListener('close', cancel);
    return () => dialog.removeEventListener('close', cancel);
  }, [dialog]);
  const last = turns.at(-1)?.reply;
  const suggestions = prompts[active] ?? prompts.home;
  const next = last?.lesson && (last.step ?? 1) < 4;
  useLayoutEffect(() => {
    const lastTurn = log.current?.lastElementChild;
    if (lastTurn instanceof HTMLElement && log.current) log.current.scrollTop = lastTurn.offsetTop;
  }, [turns]);
  async function ask(text: string) {
    const question = text.trim();
    if (!question || busy) return;
    const local = helpAnswer(question, last);
    let reply: Reply = local;
    if (enabled && mode !== 'local') {
      const request = new AbortController();
      controller.current = request;
      setBusy(true);
      const prior = turns.at(-1);
      const previous = prior && prior.mode !== 'local' && prior.question !== question ? prior.question : '';
      try {
        reply = await askAssistant(mode, question, previous, local, file, share && sid ? sid : '', request.signal);
      } catch {
        reply = { ...local, warning: 'AI unavailable. Showing built-in help.' };
      }
      if (request.signal.aborted) return;
      cancel();
    }
    setTurns(history => [...history.slice(-29), { question, reply, mode }]);
    setDraft('');
    input.current?.focus({ preventScroll: true });
  }
  return <>
    <header>
      <MessageCircleQuestion size={23} aria-hidden/>
      <strong id="help-title">FigureCheck help</strong>
      <button type="button" aria-label="Clear chat" title="Clear chat" disabled={!turns.length && !draft && !busy && !file && !share}
        onClick={() => { cancel(); setTurns([]); setDraft(''); input.current?.focus(); }}><RotateCcw size={18}/></button>
      <button type="button" aria-label="Close help chat" title="Close" onClick={() => dialog.close()}><X size={21}/></button>
    </header>
    <div className="help-log" role="log" aria-label="Help conversation" ref={log}>
      {turns.length === 0 && <div className="help-welcome">
        <h2>What are you working on?</h2>
        <p>{mode === 'terra' ? 'Solve a plotting problem or draft a graph in a new project.' :
          mode === 'luna' ? 'Ask Luna about a setting, a fit or a result.' :
          'Ask about a FigureCheck feature. Answers come from built-in help, not a live agent.'}</p>
        {suggestions.map(text => <button key={text} type="button" disabled={busy} onClick={() => ask(text)}>
          {text}<ChevronRight size={17} aria-hidden/>
        </button>)}
      </div>}
      {turns.map(({ question, reply, mode: source }, i) => {
        const link = lessonLink(reply);
        const follow = reply.follow;
        return <div key={i} className="help-turn">
          <div className="help-question">{question}</div>
          {enabled && <small>{labels[source]} {reply.warning}</small>}
          <p>{reply.answer}</p>
          {reply.graph && <div className="help-graph">
            <strong>{reply.graph.title}</strong>
            <div>{reply.graph.source} · {reply.graph.rows} rows · {reply.graph.y} vs {reply.graph.x}</div>
            <a href={reply.graph.url} target="_blank" rel="noopener noreferrer">Open editable graph <ChevronRight size={16}/></a>
          </div>}
          {link && <a href={link.url} target="_blank" rel="noopener noreferrer" className="help-video"
            title={link.title + ' (opens in a new tab)'}><Play size={16} aria-hidden/>Watch: {link.chapter}</a>}
          {!busy && i === turns.length - 1 && <div className="help-next">
            {source === 'luna' && mode !== 'terra' && <button type="button" onClick={() => {
              setMode('terra'); setDraft(question); input.current?.focus();
            }}>Try with Terra</button>}
            {follow && <button type="button" onClick={() => ask(follow)}>{follow}</button>}
            {next && <button type="button" onClick={() => ask('Next step')}>Next step</button>}
            {!follow && !link && suggestions.filter(text => text !== question).map(text =>
              <button key={text} type="button" onClick={() => ask(text)}>{text}</button>)}
          </div>}
        </div>;
      })}
    </div>
    <footer>
      {enabled && <>
        <div className="help-modes" role="group" aria-label="Answer source">
          {(['local','luna','terra'] as const).map(option => <button type="button" key={option}
            disabled={busy} aria-pressed={mode === option} onClick={() => { cancel(); setMode(option); }}>
            {labels[option]}</button>)}
        </div>
        {mode === 'terra' && <div className="help-share">
          <button type="button" disabled={busy} onClick={() => file ? setFile(null) : picker.current?.click()}>
            {file ? <><X size={16}/>{file.name}</> : <><Paperclip size={16}/>Attach file</>}</button>
          <input hidden type="file" accept=".csv,.tsv,.xlsx,image/jpeg,image/png,image/webp" ref={picker}
            onChange={e => { const selected = e.target.files?.[0]; if (selected) {
              setFile(selected); if (!selected.type.startsWith('image/')) setShare(false);
            } e.target.value = ''; }}/>
          {sid && (!file || file.type.startsWith('image/')) && <label><input type="checkbox" disabled={busy}
            checked={share} onChange={e => setShare(e.target.checked)}/>Use current table</label>}
        </div>}
        {mode !== 'local' && <small>OpenAI receives this and the previous AI question.
          {mode === 'terra' && ' Attachments share the image or table columns, ranges and up to 12 rows.'}</small>}
        {busy && <div role="status">Asking {labels[mode]}... <button type="button" onClick={cancel}>Cancel</button></div>}
      </>}
      <form onSubmit={event => { event.preventDefault(); ask(draft); }}>
        <input type="text" ref={input} aria-label="Ask FigureCheck" placeholder="Ask about FigureCheck..."
          value={draft} readOnly={busy} onChange={event => setDraft(event.target.value)} maxLength={500} autoComplete="off"/>
        <button type="submit" aria-label="Send question" title="Send" disabled={busy || !draft.trim()}><ArrowUp size={22}/></button>
      </form>
      <div className="help-footer">
        <a href="/tutorial" target="_blank" rel="noopener noreferrer"><BookOpen size={15} aria-hidden/>All tutorials</a>
        <span>{mode === 'local' ? 'Chat stays on this page' : 'Check AI answers before use'}</span>
      </div>
    </footer>
  </>;
}

export function installHelpChat() {
  let opener: HTMLElement | null = null;
  function createChat() {
    const element = document.createElement('dialog');
    element.className = 'fc-react-owned help-chat';
    element.setAttribute('aria-labelledby', 'help-title');
    document.body.append(element);
    const root = createRoot(element);
    const viewport = window.visualViewport;
    const size = () => {
      element.style.setProperty('--chat-height', (viewport?.height ?? innerHeight) + 'px');
      element.style.setProperty('--chat-top', (viewport?.offsetTop ?? 0) + 'px');
    };
    element.addEventListener('keydown', event => event.stopPropagation());
    element.addEventListener('click', event => {
      if (event.target === element) element.close();
    });
    element.addEventListener('close', () => {
      viewport?.removeEventListener('resize', size);
      viewport?.removeEventListener('scroll', size);
      opener?.focus({ preventScroll: true });
    });
    return () => {
      const active = document.querySelector<HTMLElement>('.tab-button.active')?.dataset.tab || 'home';
      root.render(<Chat dialog={element} active={active}/>);
      size();
      viewport?.addEventListener('resize', size);
      viewport?.addEventListener('scroll', size);
      element.showModal();
      requestAnimationFrame(() => element.querySelector<HTMLInputElement>('input[type=text]')?.focus({ preventScroll: true }));
    };
  }
  let show: ReturnType<typeof createChat> | undefined;
  for (const trigger of document.querySelectorAll<HTMLElement>('[data-help-chat]')) {
    trigger.setAttribute('aria-haspopup', 'dialog');
    trigger.addEventListener('click', event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      const menu = trigger.closest<HTMLElement>('#figure-context-menu');
      if (menu) menu.hidden = true;
      opener = menu ? document.querySelector<HTMLElement>('[data-plot-menu]') : trigger;
      show ??= createChat();
      show();
    });
  }
}
