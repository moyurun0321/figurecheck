// The server is the only formula evaluator. This editor uses its function catalog.
type Catalog = Record<string, [string, string]>;
type Span = { start: number; end: number };
type Reference = Span & { text: string };
type Point = { row: number; col: number };
type SelectionKind = 'cells' | 'rows' | 'columns';

function outsideStrings(text: string) {
  return text.replace(/"(?:[^"]|"")*(?:"|$)/g, s => ' '.repeat(s.length));
}

export function expressionAt(text: string, caret: number, catalog: Catalog) {
  const before = text.slice(0, caret);
  if (!before.startsWith('=') || before.split('"').length % 2 === 0) return null;
  const input = outsideStrings(before);
  const stack: { name: string; index: number }[] = [];
  for (const part of input.matchAll(/([a-z][a-z0-9.]*)?\(|[),;]/gi)) {
    if (part[0] === ')') stack.pop();
    else if (part[0] === ',' || part[0] === ';') {
      if (stack.length) stack[stack.length - 1].index++;
    } else stack.push({name: (part[1] || '').toUpperCase(), index: 0});
  }
  const fragment = input.match(/(?:^|[=+\-*/^&(<>,;]\s*)([a-z][a-z0-9.]*)$/i)?.[1] ?? '';
  const prefix = fragment.toUpperCase();
  const matches = prefix ? Object.keys(catalog).filter(key => key.startsWith(prefix))
    .sort((a, b) => a === prefix ? -1 : b === prefix ? 1 : a.localeCompare(b)) : [];
  return {
    prefix, matches, start: caret - prefix.length, end: caret,
    call: stack.reverse().find(part => Object.hasOwn(catalog, part.name)),
    acceptsCell: /[=+\-*/^&(<>,;:]\s*$/.test(before),
  };
}

// Only close outstanding groups on commit. Do not change quoted text or a half-typed argument.
export function closeGroups(text:string) {
  if (!text.startsWith('=') || text.split('"').length % 2 === 0 ||
      !/[\w"%)\u00c0-\uffff]\s*$/.test(text)) return text;
  let depth = 0;
  for (const char of outsideStrings(text)) {
    if (char === '(') depth++;
    if (char === ')' && --depth < 0) return text;
  }
  return depth > 0 && depth <= 32 ? text.trimEnd()+')'.repeat(depth) : text;
}

export function references(text:string): Reference[] {
  const tokens = outsideStrings(text).matchAll(/(?<![\w.$])(?:\$?[1-9]\d*:\$?[1-9]\d*|\$?[a-z]{1,4}:\$?[a-z]{1,4}|\$?[a-z]{1,4}\$?[1-9]\d*(?::\$?[a-z]{1,4}\$?[1-9]\d*)?)(?![\w.$]|\s*\()/gi);
  return Array.from(tokens, match => ({start:match.index!, end:match.index!+match[0].length, text:match[0]}));
}

export function lockReference(reference:string) {
  if (!/\d/.test(reference) || !/[a-z]/i.test(reference)) return reference.split(':').map(col=>col.startsWith('$') ? col.slice(1) : '$'+col).join(':');
  return reference.replace(/(\$?)([A-Z]+)(\$?)([1-9]\d*)/gi, (_, colLock, col, rowLock, row) => {
    // A1, $A$1, A$1, $A1, A1
    return !colLock && !rowLock ? '$'+col+'$'+row :
      colLock && rowLock ? col+'$'+row : rowLock ? '$'+col+row : col+row;
  });
}

function columnName(index: number) {
  let result = '';
  for (let n = index + 1; n > 0; n = Math.floor((n - 1) / 26)) {
    result = String.fromCharCode(65 + (n - 1) % 26) + result;
  }
  return result;
}

const address = ({row, col}: Point) => columnName(col) + (row + 1);
const point = (cell: HTMLElement): Point => ({row: Number(cell.dataset.sheetRow), col: Number(cell.dataset.sheetColumn)});

function asPoint(address:string) {
  const parts = address.replaceAll('$','').match(/^([A-Z]+)([1-9]\d*)$/i);
  if (!parts) return null;
  const col = [...parts[1].toUpperCase()].reduce((x, letter) => 26*x + letter.charCodeAt(0)-64, 0);
  return { row:Number(parts[2])-1, col:col-1 };
}

export function shiftReferences(text:string, rows:number, cols:number) {
  if (!text.trimStart().startsWith('=')) return text;
  for (const ref of references(text).reverse()) {
    const value = ref.text.split(':').map(part => {
      if (!/[a-z]/i.test(part)) {
        const row = Number(part.replace('$','')) + rows;
        return part.startsWith('$') ? part : row > 0 ? String(row) : '#REF!';
      }
      const wholeColumn = !/\d/.test(part);
      const p = asPoint(wholeColumn ? part+'1' : part)!;
      const cLock = part.startsWith('$'), rLock = wholeColumn || /\$\d/.test(part);
      const col = p.col + (cLock ? 0 : cols), row = p.row + (rLock ? 0 : rows);
      if (row < 0 || col < 0) return '#REF!';
      return (cLock ? '$' : '') + columnName(col) + (wholeColumn ? '' : (rLock ? '$' : '') + (row + 1));
    }).join(':');
    text = text.slice(0,ref.start) + value + text.slice(ref.end);
  }
  return text;
}

// A cut moves the referenced cells themselves, even for $-locked references.
// A partially overlapping range keeps its original rectangular boundaries.
export function movedReferences(text:string, source:{top:number;left:number;bottom:number;right:number}, rows:number, cols:number) {
  if (!text.trimStart().startsWith('=')) return text;
  for (const ref of references(text).reverse()) {
    const parts = ref.text.split(':');
    const positions = parts.map(asPoint);
    if (positions.some(p=>!p || p.row<source.top || p.row>source.bottom || p.col<source.left || p.col>source.right)) continue;
    const value = parts.map((part,i)=>{
      const {row,col} = positions[i]!;
      return (part.startsWith('$')?'$':'') + columnName(col+cols) + (/\$\d/.test(part)?'$':'') + (row+rows+1);
    }).join(':');
    text = text.slice(0,ref.start) + value + text.slice(ref.end);
  }
  return text;
}

declare global {
  interface Window {
    figurecheckShiftReferences?: typeof shiftReferences;
    figurecheckMoveReferences?: typeof movedReferences;
  }
}

export function installFormulaEditor() {
  const sheet = document.querySelector<HTMLElement>('.table-editor[data-formula-functions]');
  if (!sheet) return;
  const editor = sheet;
  window.figurecheckShiftReferences = shiftReferences;
  window.figurecheckMoveReferences = movedReferences;
  const catalog:Catalog = JSON.parse(editor.dataset.formulaFunctions!);
  const box = document.createElement('div');
  box.className = 'sheet-assist fc-react-owned';
  box.hidden = true;
  const list = document.createElement('div');
  list.id = 'sheet-functions';
  list.setAttribute('role','listbox');
  list.setAttribute('aria-label','Spreadsheet functions');
  const hint = document.createElement('div');
  hint.className = 'function-hint';
  hint.id = 'sheet-function-hint';
  hint.setAttribute('role','status');
  box.append(list,hint);
  document.body.append(box);
  let input:HTMLInputElement|null = null;
  let entries:string[] = [];
  let selected = 0;
  let span:Span = {start:0, end:0};
  let drag: {anchor:Point; pointer:number; span:Span; kind:SelectionKind; last:Point} | null = null;
  let pointMode: {anchor:Point; end:Point; span:Span} | null = null;
  let enabled = true;
  let browsing = false;
  let pickedCell = false;
  const picker = editor.querySelector<HTMLButtonElement>('.formula-list');
  const formulaField = (el:EventTarget|null): el is HTMLInputElement =>
    el instanceof HTMLInputElement && el.matches('[data-sheet-cell],#sheet-formula-input');
  const gridCell = (el:EventTarget|null) => el instanceof Element
    ? el.closest('.sheet-cell')?.querySelector<HTMLInputElement>('[data-sheet-cell]') : null;
  const cellAt = (p:Point) => editor.querySelector<HTMLInputElement>(
    '[data-sheet-row="'+p.row+'"][data-sheet-column="'+p.col+'"]');
  const offset = () => Number(editor.dataset.rowOffset || 0);
  const headerAt = (el:EventTarget|null) => el instanceof Element ?
    el.closest<HTMLElement>('[data-sheet-column-select],[data-sheet-row-select]') : null;
  const lastCell = () => {
    const rows = editor.querySelector('tbody')?.rows;
    return {row:offset()+(rows?.length || 1)-1, col: (rows?.[0].cells.length || 2)-2};
  };
  const clearMarks = () => editor.querySelectorAll('.formula-reference').forEach(td=>td.classList.remove('formula-reference'));
  function close() {
    box.hidden = true;
    entries = [];
    browsing = false;
    picker?.setAttribute("aria-expanded","false");
    if (input) {
      input.removeAttribute('aria-controls');
      input.removeAttribute('aria-activedescendant');
      input.removeAttribute('aria-autocomplete');
      input.removeAttribute('aria-describedby');
    }
  }
  function reset() {
    close();
    clearMarks();
    drag = pointMode = input = null;
    editor.removeAttribute("data-formula-point");
  }
  function position() {
    if (box.hidden || !input) return;
    const bounds = input.getBoundingClientRect();
    const viewport = window.visualViewport;
    const top = viewport?.offsetTop ?? 0;
    const bottom = top + (viewport?.height ?? window.innerHeight);
    const right = viewport?.width ?? window.innerWidth;
    if (!bounds.width || bounds.bottom < top || bounds.top > bottom) { close(); return; }
    const above = bounds.top - top - 10, below = bottom - bounds.bottom - 10;
    const down = below >= Math.min(235,box.scrollHeight) || below >= above;
    box.style.maxHeight = Math.max(72,down ? below : above) + 'px';
    box.style.left = Math.max(6,Math.min(bounds.left,right-box.offsetWidth-6)) + 'px';
    box.style.top = (down ? bounds.bottom + 4 : Math.max(top + 5, bounds.top-box.offsetHeight-4)) + 'px';
  }
  function describe(name:string, arg?:number) {
    hint.replaceChildren();
    const [signature,description] = catalog[name];
    const line = document.createElement('div');
    line.append(name+'(');
    const labels = signature.split(', ');
    labels.forEach((part,i)=>{
      if (i) line.append(', ');
      const label = document.createElement(i === arg || (part.includes('...') && i < (arg ?? 0))?'strong':'span');
      label.textContent = part;
      line.append(label);
    });
    line.append(')');
    hint.append(line,description);
    input?.setAttribute('aria-describedby',hint.id);
  }
  function select(index:number) {
    selected = Math.max(0,Math.min(entries.length-1,index));
    Array.from(list.children).forEach((child,i)=>child.setAttribute('aria-selected', String(i===selected)));
    const option = list.children[selected] as HTMLElement;
    input?.setAttribute('aria-activedescendant',option.id);
    describe(entries[selected]);
    position();
    if (option.offsetTop < list.scrollTop) list.scrollTop = option.offsetTop;
    else if (option.offsetTop + option.offsetHeight > list.scrollTop+list.clientHeight) {
      list.scrollTop = option.offsetTop + option.offsetHeight - list.clientHeight;
    }
  }
  function paintRange(a:Point, b:Point) {
    clearMarks();
    const rows = editor.querySelector('tbody')?.rows;
    if (!rows) return;
    const first = offset();
    for (let r=Math.max(0,Math.min(a.row,b.row)-first); r<=Math.max(a.row,b.row)-first && r<rows.length; r++) {
      const cells = rows[r].cells;
      for (let c=Math.min(a.col,b.col)+1; c<=Math.max(a.col,b.col)+1 && c<cells.length; c++) {
        cells[c].classList.add('formula-reference');
      }
    }
  }
  function refresh(field:HTMLInputElement, all=false) {
    close();
    clearMarks();
    input = field;
    editor.toggleAttribute("data-formula-point", canPoint(field));
    const inserting = all && !field.value.startsWith('=');
    if (!inserting && (!field.value.startsWith('=') || field.selectionStart !== field.selectionEnd)) return;
    const caret = field.selectionStart ?? field.value.length;
    const context = expressionAt(inserting ? '=' : field.value,inserting ? 1 : caret,catalog);
    if (!context) return;
    const ref = references(field.value).find(r=>r.start<=caret && r.end>=caret);
    if (ref) {
      const [first, last=first] = ref.text.split(':');
      if (!/\d/.test(ref.text)) {
        paintRange(asPoint(first+'1')!,{row:lastCell().row,col:asPoint(last+'1')!.col});
      } else if (!/[a-z]/i.test(ref.text)) {
        paintRange({row:Number(first.replace('$',''))-1,col:0},{row:Number(last.replace('$',''))-1,col:lastCell().col});
      } else {
        const a = asPoint(first), b = asPoint(last);
        if (a && b) paintRange(a,b);
      }
    }
    if (!enabled) return;
    entries = all && !context.prefix ? Object.keys(catalog).sort() : context.matches;
    list.hidden = !entries.length;
    list.replaceChildren();
    if (entries.length) {
      browsing = inserting;
      if (all) picker?.setAttribute("aria-expanded","true");
      span = inserting ? {start:0,end:field.value.length} : context;
      field.setAttribute('aria-controls',list.id);
      field.setAttribute('aria-autocomplete','list');
      entries.forEach((name,i)=>{
        const option = document.createElement('div');
        option.setAttribute('role','option');
        option.className = 'formula-option';
        option.id = 'function-'+i;
        option.dataset.index = String(i);
        option.textContent = name;
        list.append(option);
      });
      box.hidden = false;
      list.scrollTop = 0;
      select(0);
    } else if (context.call) {
      describe(context.call.name, context.call.index);
      box.hidden = false;
      position();
    }
  }
  function insert(field:HTMLInputElement, at:Span, value:string) {
    const next = field.value.slice(0,at.start)+value+field.value.slice(at.end);
    const pos = at.start+value.length;
    field.value = next;
    field.setSelectionRange(pos,pos);
    field.dispatchEvent(new Event('input',{bubbles:true}));
    at.end = pos;
  }
  function accept(i:number) {
    if (!input || !entries[i]) return;
    const field = input;
    const hasParen = !browsing && field.value[span.end] === '(';
    const empty = !catalog[entries[i]][0];
    const pos = span.start + entries[i].length + (browsing ? 2 : 1);
    insert(field,span,(browsing ? '=' : '')+entries[i]+(hasParen?'':empty?'()':'('));
    if (hasParen) {
      field.setSelectionRange(pos,pos);
      refresh(field);
    }
  }
  function chooseRange(field:HTMLInputElement, start:Point, end:Point, replace:Span, kind:SelectionKind = 'cells') {
    if (kind === 'columns') {
      insert(field,replace,columnName(Math.min(start.col,end.col))+':'+columnName(Math.max(start.col,end.col)));
      paintRange(start,{...end,row:lastCell().row});
      return;
    }
    if (kind === 'rows') {
      insert(field,replace,(Math.min(start.row,end.row)+1)+':'+(Math.max(start.row,end.row)+1));
      paintRange(start,{...end,col:lastCell().col});
      return;
    }
    const a = address({row:Math.min(start.row,end.row), col:Math.min(start.col,end.col)});
    const b = address({row:Math.max(start.row,end.row), col:Math.max(start.col,end.col)});
    insert(field,replace,a===b?a:a+':'+b);
    paintRange(start,end);
  }
  function canPoint(field:HTMLInputElement) {
    const caret = field.selectionStart ?? 0;
    return field.value.startsWith('=') &&
      (expressionAt(field.value,caret,catalog)?.acceptsCell ||
       (caret !== field.selectionEnd && /^\$?[a-z]+\$?\d+(?::\$?[a-z]+\$?\d+)?$/i.test(field.value.slice(caret,field.selectionEnd!))));
  }
  picker?.setAttribute('aria-controls',list.id);
  picker?.addEventListener('pointerdown',event=>event.preventDefault());
  picker?.addEventListener('click',()=>{
    if (!box.hidden && picker.getAttribute('aria-expanded')==='true') {close();return;}
    const field = editor.querySelector<HTMLInputElement>('#sheet-formula-input');
    if (!field) return;
    field.focus({preventScroll:true});
    if (!field.value.startsWith('=')) field.select();
    else if (field.selectionStart !== field.selectionEnd) field.setSelectionRange(field.value.length,field.value.length);
    enabled = true;
    refresh(field,true);
  });
  list.addEventListener('pointerdown', event=>event.preventDefault());
  list.addEventListener('click', event=>{
    const row = (event.target as HTMLElement).closest<HTMLElement>('[data-index]');
    if (row) accept(Number(row.dataset.index));
  });
  // Keep focus and the edit transaction in the formula, not in a referenced cell.
  editor.addEventListener('click', event=>{
    // Touch browsers can send a compatibility click to the referenced cell after capture.
    if (pickedCell && (gridCell(event.target) || headerAt(event.target))) {
      event.preventDefault();
      event.stopPropagation();
      pickedCell = false;
    }
  },true);
  editor.addEventListener('pointerdown',event=>{
    pickedCell = false;
    const field = document.activeElement;
    const cell = gridCell(event.target);
    const header = headerAt(event.target);
    if ((!cell && !header) || event.button !== 0 || !formulaField(field) || !canPoint(field) ||
        cell === field || (event.target as HTMLElement).closest('[data-fill-handle]')) return;
    event.preventDefault();
    event.stopPropagation();
    pickedCell = true;
    const at = {start:field.selectionStart!,end:field.selectionEnd!};
    const kind = cell ? 'cells' : header?.hasAttribute('data-sheet-column-select') ? 'columns' : 'rows';
    const anchor = cell ? point(cell) : {row:offset()+Number(header?.dataset.sheetRowSelect || 0),col:Number(header?.dataset.sheetColumnSelect || 0)};
    drag = {anchor,span:at,pointer:event.pointerId,kind,last:anchor};
    editor.setPointerCapture(event.pointerId);
    chooseRange(field,anchor,anchor,at,kind);
    close();
  },true);
  editor.addEventListener('pointermove',event=>{
    if (!drag || !input || event.pointerId !== drag.pointer) return;
    const el = document.elementFromPoint(event.clientX,event.clientY);
    if (!el || !editor.contains(el)) return;
    const cell = gridCell(el), header = headerAt(el);
    let target:Point;
    if (drag.kind === 'columns' && header?.dataset.sheetColumnSelect) target = {row:0,col:Number(header.dataset.sheetColumnSelect)};
    else if (drag.kind === 'rows' && header?.dataset.sheetRowSelect) target = {row:offset()+Number(header.dataset.sheetRowSelect),col:0};
    else if (cell) target = point(cell);
    else return;
    if (target.row === drag.last.row && target.col === drag.last.col) return;
    drag.last = target;
    chooseRange(input,drag.anchor,target,drag.span,drag.kind);
    close();
  },true);
  const endDrag = () => {
    if (!drag) return;
    drag = null;
    if (input) refresh(input);
  };
  editor.addEventListener('pointerup',endDrag,true);
  editor.addEventListener('pointercancel',endDrag,true);
  editor.addEventListener('input', event=>{
    if (!formulaField(event.target)) return;
    enabled = true;
    pointMode = null;
    refresh(event.target);
  });
  editor.addEventListener('focusout', event=>{
    if (event.target === input) reset();
  });
  editor.addEventListener('click', event=>{
    if (formulaField(event.target) && document.activeElement === event.target) refresh(event.target);
  });
  editor.addEventListener('keydown',event=>{
    const field = event.target;
    if (!formulaField(field) || event.isComposing || (!field.value.startsWith('=') && !browsing)) return;
    const caret = field.selectionStart ?? 0;
    const stop = () => {event.preventDefault();event.stopPropagation();};
    if (event.altKey && event.key==='ArrowDown') {
      stop();
      enabled = box.hidden || !enabled;
      refresh(field,true);
      return;
    }
    if (entries.length && input===field && !box.hidden) {
      const next = new Map([['ArrowUp',selected-1],['ArrowDown',selected+1],['Home',0],
        ['End',entries.length-1],['PageUp',selected-5],['PageDown',selected+5]]).get(event.key);
      if (next !== undefined) {stop(); select(next); return;}
      if ((event.key==='Tab' || (browsing && event.key==='Enter')) && !event.shiftKey) {stop(); accept(selected); return;}
      if (event.key==='Escape') {stop(); close(); return;}
    }
    if (event.key==='F4') {
      const end = field.selectionEnd ?? caret;
      const ref = references(field.value).find(r=>r.start<=end && r.end>=caret);
      if (ref) {
        stop();
        const text = field.value.slice(caret,end);
        if (text && references(text)[0]?.text===text) insert(field,{start:caret,end},lockReference(text));
        else insert(field,ref,lockReference(ref.text));
        pointMode = null;
      }
      return;
    }
    const delta = new Map([['ArrowLeft',[0,-1]],['ArrowRight',[0,1]],['ArrowUp',[-1,0]],['ArrowDown',[1,0]]]).get(event.key);
    if (delta && !event.ctrlKey && !event.metaKey && !event.altKey && (canPoint(field) || pointMode)) {
      const origin = editor.querySelector<HTMLElement>('.sheet-cell-selected [data-sheet-cell]');
      if (!origin) return;
      const p = pointMode?.end ?? point(origin);
      const end = {row:p.row+delta[0],col:p.col+delta[1]};
      const cell = cellAt(end);
      stop();
      if (!cell) return;
      const anchor = event.shiftKey && pointMode ? pointMode.anchor : end;
      const replace = pointMode?.span ?? {start:caret,end:field.selectionEnd!};
      chooseRange(field,anchor,end,replace);
      pointMode = {anchor,end,span:replace};
      cell.scrollIntoView({block:'nearest',inline:'nearest'});
      return;
    }
    if (event.key === 'Tab' || event.key === 'Enter') {
      const complete = closeGroups(field.value);
      if (complete !== field.value) insert(field, {start:0,end:field.value.length}, complete);
    }
    if (['Tab','Enter','Escape'].includes(event.key)) reset();
  },true);
  editor.addEventListener('figurecheck-formula-edit', event=>{
    if (formulaField(event.target)) refresh(event.target);
  });
  editor.addEventListener('keyup',event=>{
    if (!formulaField(event.target)) return;
    if (event.key === 'F2' || (input===event.target && !pointMode &&
        ['ArrowLeft','ArrowRight','Home','End'].includes(event.key) && !entries.length)) refresh(event.target);
  });
  editor.querySelector('.table-wrap')?.addEventListener('scroll',position,{passive:true});
  window.addEventListener('resize',position);
  window.visualViewport?.addEventListener('resize',position);
}
