import React, { useLayoutEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { ArrowDown, ArrowUp, ArrowDownAZ, ArrowUpAZ, Eraser, RefreshCw, Rows2, Search, TableColumnsSplit, TableRowsSplit, Trash2, X } from 'lucide-react';

type Selection = {
  top:number; left:number; name:string; label:string; rows:number; columns:number; rowCount:number;
  columnHeader:boolean; rowHeader:boolean; contiguous:boolean; width:number; position:number;
};
type Sheet = {
  selection:(target?:Element) => Selection;
  cancel:()=>void;
  clear:()=>void;
  change:(operation:string,index:number,count:number)=>Promise<void>;
  find:(term:string,position:number,previous:boolean)=>Promise<{count:number;address?:string}>;
};
declare global { interface Window { figurecheckSheet?:Sheet } }

type Page = 'menu' | 'find' | 'delete-row' | 'delete-column';

function Actions({sheet, dialog, origin, selection:s, initial, close}:{
  sheet:Sheet; dialog:HTMLDialogElement; origin:{x:number;y:number}; selection:Selection; initial:Page; close:()=>void;
}) {
  const [page,setPage] = useState<Page>(initial);
  const [status,setStatus] = useState('');
  const [busy,setBusy] = useState(false);
  const [term,setTerm] = useState('');
  const search = useRef<HTMLInputElement>(null);
  const row = s.top+1;
  const column = s.label + (s.name ? ' · ' + s.name : '');
  const allowsRows = s.top+s.rows<=s.rowCount;
  const allowsColumns = s.contiguous && s.left+s.columns<=s.width;
  const rows = s.rows > 1 ? s.rows+' rows' : 'row';
  const cols = s.columns > 1 ? s.columns+' columns' : 'column';
  const remove = page === 'delete-row' ? (s.rows > 1 ? 'rows '+row+' to '+(s.top+s.rows) : 'row '+row)
    : s.columns>1 ? cols+' starting at '+s.label : 'column '+column;
  const title = page === 'find' ? 'Find in table' : page === 'menu' ?
    (s.rowHeader ? 'Row '+row : s.columnHeader ? 'Column '+column : 'Cell '+s.label+row) : 'Delete '+remove+'?';

  useLayoutEffect(() => {
    const place = () => {
      const box = dialog.getBoundingClientRect();
      const x = page==='find' ? innerWidth-box.width-14 : origin.x;
      const y = page==='find' ? 12 : origin.y;
      dialog.style.left = Math.max(8,Math.min(x,innerWidth-box.width-8))+'px';
      dialog.style.top = Math.max(8,Math.min(y,innerHeight-box.height-8))+'px';
    };
    place();
    const observer = new ResizeObserver(place);
    observer.observe(dialog);
    window.addEventListener('resize',place);
    if (page==='find') search.current?.focus();
    else dialog.querySelector<HTMLButtonElement>('[data-first]')?.focus({preventScroll:true});
    return () => {observer.disconnect(); window.removeEventListener('resize',place);};
  },[page]);

  async function run(op:string) {
    if(busy) return;
    setBusy(true); setStatus('');
    try {
      const isRow = op.endsWith('row');
      await sheet.change(op,isRow?s.top:s.left,op.startsWith('sort')?1:isRow?s.rows:s.columns);
      close();
    } catch (e) {
      setStatus(e instanceof Error ? e.message : 'Could not confirm this change. Reopen the table to check.');
    } finally {setBusy(false);}
  }
  async function find(previous=false) {
    if (!term.trim() || busy) return;
    setBusy(true);
    try {
      const result = await sheet.find(term,sheet.selection().position,previous);
      setStatus(result.count ? result.address+' · '+result.count+' match'+(result.count===1?'':'es') : 'No matches');
    } catch(e) { setStatus(e instanceof Error ? e.message : 'Could not search the table.'); }
    finally { setBusy(false);search.current?.focus({preventScroll:true}); }
  }
  const go = (view:Page) => {setPage(view); setStatus('');};
  return <>
    <header><strong>{title}</strong>
      <button aria-label="Close sheet actions" disabled={busy} onClick={close}><X size={17}/></button>
    </header>
    {page==='find' ? <div className="sheet-find">
      <input ref={search} type="search" value={term} maxLength={256} autoComplete="off" readOnly={busy}
        placeholder="Value or formula" aria-label="Find in table" onChange={e=>{setTerm(e.target.value);setStatus('');}}
        onKeyDown={e=>{if (e.key==='Enter') {e.preventDefault();find(e.shiftKey);}}}/>
      <button title="Previous match" aria-label="Previous match" disabled={busy||!term.trim()} onClick={()=>find(true)}><ArrowUp size={16}/></button>
      <button title="Next match" aria-label="Next match" disabled={busy||!term.trim()} onClick={()=>find()}><ArrowDown size={16}/></button>
    </div> : page==='menu' ? <fieldset disabled={busy}>
      <button data-first onClick={()=>go('find')}><Search/>Find in table</button>
      <button onClick={()=>{close(); sheet.clear();}}><Eraser/>Clear contents</button>
      <button disabled={s.rowCount<2} onClick={()=>run('use-headers')}><Rows2/>Use first row as headers</button>
      <button onClick={()=>run('recalculate')} title="Recalculate formulas and draw new random numbers (F9)"><RefreshCw/>Recalculate formulas</button>
      <hr/>
      <button disabled={s.top>s.rowCount} onClick={()=>run('insert-row')}><TableRowsSplit/>Insert {rows} above</button>
      <button disabled={!s.contiguous||s.left>s.width} onClick={()=>run('insert-column')}><TableColumnsSplit/>Insert {cols} to the left</button>
      <button disabled={!allowsRows || s.rowCount<=s.rows} onClick={()=>go('delete-row')}><Trash2/>Delete {rows}</button>
      <button disabled={!allowsColumns||s.width-s.columns<2} onClick={()=>go('delete-column')}><Trash2/>Delete {cols}</button>
      <hr/>
      <small>Sort entire table by {column}</small>
      <button disabled={!s.name} onClick={()=>run('sort-up')}><ArrowDownAZ/>Sort ascending</button>
      <button disabled={!s.name} onClick={()=>run('sort-down')}><ArrowUpAZ/>Sort descending</button>
    </fieldset> : <>
      <p>This affects the entire shared table, not just the selected cells.</p>
      <footer>
        <button data-first disabled={busy} onClick={close}>Cancel</button>
        <button disabled={busy} className="sheet-delete" onClick={()=>run(page)}>Delete</button>
      </footer>
    </>}
    {(busy || status) && <p role="status">{busy ? page==='find' ? 'Searching…':'Updating…' : status}</p>}
  </>;
}

export function installSheetMenu() {
  const sheet = window.figurecheckSheet;
  const editor = document.querySelector<HTMLElement>('.table-editor');
  const trigger = editor?.querySelector<HTMLButtonElement>('[data-sheet-menu]');
  if (!sheet || !editor || !trigger) return;
  const dialog = document.createElement('dialog');
  dialog.className = 'sheet-menu fc-react-owned';
  dialog.setAttribute('aria-label','Sheet actions');
  document.body.append(dialog);
  const root = createRoot(dialog);
  let id = 0;
  function close(restore=true) {
    if (!dialog.open) return;
    dialog.close();
    trigger!.setAttribute('aria-expanded','false');
    root.render(null);
    if (restore) sheet!.cancel();
  }
  function show(page:Page='menu',event?:MouseEvent) {
    const {left,bottom} = trigger!.getBoundingClientRect();
    const origin = event ? {x:event.clientX,y:event.clientY} : {x:left,y:bottom+4};
    const selection = sheet!.selection(event?.target instanceof Element?event.target:undefined);
    if (!dialog.open) dialog.show();
    trigger!.setAttribute('aria-expanded','true');
    root.render(<Actions key={++id} sheet={sheet!} dialog={dialog} origin={origin}
      initial={page} selection={selection} close={()=>close()}/>);
  }
  trigger.addEventListener('click',()=>dialog.open ? close() : show());
  editor.querySelector('[data-find-cell]')?.addEventListener('click',()=>show('find'));
  editor.addEventListener('contextmenu',event=>{
    if (!(event.target instanceof Element) || !event.target.closest('[data-sheet-column-select],[data-sheet-row-select],[data-sheet-cell]') ||
        editor.hasAttribute('data-formula-point')) return;
    event.preventDefault();show('menu',event);
  });
  document.addEventListener('pointerdown',e=>{
    if (dialog.open && e.target instanceof Element && !dialog.contains(e.target) && !trigger.contains(e.target)) close(false);
  },true);
  dialog.addEventListener('keydown',e=>{
    if (e.key==='Escape') {e.preventDefault(); e.stopPropagation(); close();}
    if (['ArrowUp','ArrowDown'].includes(e.key) && e.target instanceof HTMLButtonElement) {
      e.preventDefault();
      const items = Array.from(dialog.querySelectorAll<HTMLButtonElement>('button:enabled'));
      items[(items.indexOf(e.target)+(e.key==='ArrowDown'?1:-1)+items.length)%items.length]?.focus();
    }
  });
  editor.addEventListener('keydown',e=>{
    if (e.defaultPrevented || e.isComposing || !(e.target instanceof Element) ||
        !e.target.closest('[data-sheet-cell],[data-sheet-row-select],[data-sheet-column-select]')) return;
    if (e.key==='ContextMenu'||(e.shiftKey && e.key==='F10')) { e.preventDefault();show();return;}
    if (!(e.ctrlKey || e.metaKey) || e.altKey) return;
    if (e.key.toLowerCase()==='f') { e.preventDefault();show('find');return;}
    if (e.key!=='+' && e.key!=='-') return;
    const s=sheet.selection();
    if (!s.columnHeader && !s.rowHeader) return;
    e.preventDefault();
    const kind=s.columnHeader?'column':'row';
    if (e.key==='-') show('delete-'+kind as Page);
    else if(s.contiguous) sheet.change('insert-'+kind,s.columnHeader?s.left:s.top,s.columnHeader?s.columns:s.rows)
      .catch(()=>show());
  });
}
