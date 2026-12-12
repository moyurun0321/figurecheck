import React, { useLayoutEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { ArrowUp, BookOpen, ChevronRight, MessageCircleQuestion, Play, RotateCcw, X } from 'lucide-react';
import { helpAnswer, lessonLink, type Answer } from './help';

const prompts: Record<string, string[]> = {
  home: ['Make my first plot', 'Import an Excel file', 'Open a saved project'],
  data: ['Select a range of cells', 'Add error bars', 'Split data into groups'],
  graph: ['Change the legend', 'Use log axes', 'Adjust the X range'],
  fit: ['Choose a fit', 'Fit through the origin', 'Copy the equation'],
  stats: ['Check for outliers', 'Compare two groups', 'Show min and max gradients'],
  review: ['Fix missing units', 'Read residuals', 'Check overfitting'],
  export: ['Export a PDF', 'Set the image size', 'Download Python code'],
};
type Turn = { question: string; reply: Answer };

function Chat({ dialog, active }: { dialog: HTMLDialogElement; active: string }) {
  const input = useRef<HTMLInputElement>(null);
  const log = useRef<HTMLDivElement>(null);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [draft, setDraft] = useState('');
  const last = turns.at(-1)?.reply;
  const suggestions = prompts[active] ?? prompts.home;
  const next = last?.lesson && (last.step ?? 1) < 4;
  useLayoutEffect(() => {
    const lastTurn = log.current?.lastElementChild;
    if (lastTurn instanceof HTMLElement && log.current) log.current.scrollTop = lastTurn.offsetTop;
  }, [turns]);
  function ask(text: string) {
    const question = text.trim();
    if (!question) return;
    const reply = helpAnswer(question, last);
    setTurns(history => [...history.slice(-29), { question, reply }]);
    setDraft('');
    input.current?.focus({ preventScroll: true });
  }
  return <>
    <header>
      <MessageCircleQuestion size={23} aria-hidden/>
      <strong id="help-title">FigureCheck help</strong>
      <button type="button" aria-label="Clear chat" title="Clear chat" disabled={!turns.length && !draft}
        onClick={() => { setTurns([]); setDraft(''); input.current?.focus(); }}><RotateCcw size={18}/></button>
      <button type="button" aria-label="Close help chat" title="Close" onClick={() => dialog.close()}><X size={21}/></button>
    </header>
    <div className="help-log" role="log" aria-label="Help conversation" ref={log}>
      {turns.length === 0 && <div className="help-welcome">
        <h2>What are you working on?</h2>
        <p>Ask about a FigureCheck feature. Answers come from built-in help, not a live agent.</p>
        {suggestions.map(text => <button key={text} type="button" onClick={() => ask(text)}>
          {text}<ChevronRight size={17} aria-hidden/>
        </button>)}
      </div>}
      {turns.map(({ question, reply }, i) => {
        const link = lessonLink(reply);
        const follow = reply.follow;
        return <div key={i} className="help-turn">
          <div className="help-question">{question}</div>
          <p>{reply.answer}</p>
          {link && <a href={link.url} target="_blank" rel="noopener noreferrer" className="help-video"
            title={link.title + ' (opens in a new tab)'}><Play size={16} aria-hidden/>Watch: {link.chapter}</a>}
          {i === turns.length - 1 && <div className="help-next">
            {follow && <button type="button" onClick={() => ask(follow)}>{follow}</button>}
            {next && <button type="button" onClick={() => ask('Next step')}>Next step</button>}
            {!follow && !link && suggestions.filter(text => text !== question).map(text =>
              <button key={text} type="button" onClick={() => ask(text)}>{text}</button>)}
          </div>}
        </div>;
      })}
    </div>
    <footer>
      <form onSubmit={event => { event.preventDefault(); ask(draft); }}>
        <input type="text" ref={input} aria-label="Ask FigureCheck" placeholder="Ask about FigureCheck..."
          value={draft} onChange={event => setDraft(event.target.value)} maxLength={500} autoComplete="off"/>
        <button type="submit" aria-label="Send question" title="Send" disabled={!draft.trim()}><ArrowUp size={22}/></button>
      </form>
      <div className="help-footer">
        <a href="/tutorial" target="_blank" rel="noopener noreferrer"><BookOpen size={15} aria-hidden/>All tutorials</a>
        <span>Chat stays on this page</span>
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
      requestAnimationFrame(() => element.querySelector('input')?.focus({ preventScroll: true }));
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
