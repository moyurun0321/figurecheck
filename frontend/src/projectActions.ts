import type { Approve, Readings, Reply } from './assistant';

type UndoReceipt = { receipt:string; kind:'rows'|'figure'; description:string };
type Block = {headers:string[]; rows:number[][]};
export type Destination = {columns:[string,string][]; mapping:string[]; headers:string[]};
export type { UndoReceipt };

export function appendIntent(question:string) {
  return /\b(append|add (?:the |these |those |new )?(?:rows?|readings|measurements)|(?:to|in|into) (?:the |my |this )?(?:existing |current )?(?:sheet|spreadsheet|table))\b/i.test(question);
}

export function newFigureIntent(question:string) {
  return /\b(?:another|new|additional|separate|second|third|extra|duplicate)(?: a)? (?:figure|graph|plot|chart)\b/i.test(question)
    && !/\b(?:without|don['’]t|do not|not|no) (?:creating |adding |making )?(?:a |another )?(?:new |second |separate )?(?:figure|graph|plot|chart)\b/i.test(question);
}

// Accept complete numeric row literals only. Never fill gaps from neighboring measurements.
export function typedRows(question:string): Block | null {
  const match = /^(?:(?:please|can you|could you) )?(?:append|add|insert) (?:the following |new )?(?:rows?|readings|measurements|points?)\s*[:=]?\s*([\s\S]+)$/i.exec(question.trim());
  if(!match)return null;
  const input=match[1].trim().replace(/(?:\)\s*(?:,|;|and)?\s*\()|(?:\]\s*(?:,|;|and)?\s*\[)/gi,';')
    .replace(/^[\[(]/,'').replace(/[\])]$/,'');
  const cells=input.split(/[;\n]/).map(line=>line.trim().split(/\s*[,\t]\s*|\s+/));
  if(!cells.length || cells.length>250 || cells[0].length>26 ||
      cells.some(row=>row.length!==cells[0].length || row.some(cell=>
        !/^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(cell) ||
        !Number.isFinite(Number(cell)) || Math.abs(Number(cell))>Number.MAX_SAFE_INTEGER)))return null;
  return {headers:cells[0].map((_,i)=>'Value '+(i+1)),rows:cells.map(row=>row.map(Number))};
}

export function typedCell(question:string) {
  const edit=/^(?:(?:please|can you|could you) )?(?:change|set|update|edit|replace) (?:cell )?([A-Z]{1,3}[1-9]\d{0,2})\s*(?:to|with|=)\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?)\s*[!?]?$/i.exec(question.trim());
  return edit && Number.isFinite(+edit[2]) && Math.abs(+edit[2])<=Number.MAX_SAFE_INTEGER ?
    {[edit[1].toUpperCase()]:edit[2]} : null;
}

export function readingLines(data: Readings, first = 1): [string,string][] {
  const lines:[string,string][] = [['Columns', data.headers.join(' · ')]];
  if (data.source === 'chart') lines.unshift(['Estimate', 'Approximate graph coordinates.']);
  data.rows.forEach((row,i)=>lines.push(['Row '+(first+i),row.join(' · ')]));
  if (data.note) lines.push(['Check',data.note]);
  return lines;
}

async function project(action:string, body:object, signal:AbortSignal) {
  const studio = window.figurecheckStudio;
  if (!studio) throw Error('Open a project first.');
  const response=await fetch('/analysis',{method:'POST',signal,headers:{'Content-Type':'application/json'},
    body:JSON.stringify({action,query:studio.values().toString(), ...body})});
  const result=await response.json();
  if (!response.ok||result.error)throw Error(result.error || 'Reopen the table and try again.');
  return result;
}

function nextView(result:{location:string;receipt?:string}, description:string, kind:UndoReceipt['kind']):Reply {
  const url = new URL(result.location,location.origin);
  if(url.origin!==location.origin || url.pathname!=='/app' ||
      url.searchParams.get('sid')!==new URLSearchParams(location.search).get('sid'))throw Error('Unexpected project location.');
  return {answer:description, applied:true, location:url.pathname+url.search, outcome:description,
    undoReceipt:result.receipt ? {kind,receipt:result.receipt,description} : undefined};
}

export async function appendReadings(readings:Readings, stamp:string, signal:AbortSignal, approve?:Approve):Promise<Reply> {
  const source = await project('plan-rows',{},signal);
  const columns:[string,string][] = source.columns;
  const first = source.start;
  const last = first + readings.rows.length - 1;
  const mapping = readings.headers.map((name,i)=>{
    const matches = columns.filter(([c])=>c.toLowerCase()===name.toLowerCase());
    if (matches.length===1) return matches[0][0];
    if (readings.source==='typed' || (first===1 && columns.map(x=>x[0]).join(',')==='X,Y'))
      return columns[i]?.[0] || name;
    return '';
  });
  const ok = await approve?.({title:'Add to current table · row '+first+(last!==first?'–'+last:''),applyLabel:'Apply',
    destination:{mapping,columns,headers:readings.headers},
    changes:[...readingLines(readings,first),['Existing data','No values replaced.']]});
  if(!ok || signal.aborted)return {answer:'No measurements added.'};
  if(stamp!==window.figurecheckPlot?.stamp())throw Error('Your table changed. Check the measurements again.');
  const block = {mapping,readings:{...readings,source:readings.source==='typed'?'table':readings.source},version:source.version};
  const preview=await project('preview-rows',block,signal);
  if (preview.start!==first || preview.end!==last || stamp!==window.figurecheckPlot?.stamp()) {
    throw Error('Your table changed. Review the destination again.');
  }
  const result=await project('append-rows',{...block,stamp:preview.stamp},signal);
  const kind=readings.source==='chart'?'approximate chart readings':'measurements';
  return nextView(result,'Added '+kind+' to rows '+first+'–'+last+' in '+mapping.join(', ')+'.','rows');
}

export async function addFigure(edits:Record<string,string|string[]>, name:string, signal:AbortSignal) {
  const result = await project('add-figure',{edits,name},signal);
  return nextView(result,'Created “'+name+'” in this project. The previous figure is unchanged.','figure');
}

export async function undoProject(item:UndoReceipt,signal:AbortSignal,approve?:Approve) {
  const undoRows=item.kind==='rows';
  const plot = window.figurecheckPlot;
  const before=await plot?.prepare(false);
  if(!await approve?.({title:undoRows?'Undo the last import?':'Archive the new figure?',
      changes:[['Last change',item.description],['Result',undoRows?'Restore the table before this import.':'Return to the previous figure.']]}))
    return {answer:'Nothing changed.'};
  if (!before || plot?.stamp()!==before.stamp)throw Error('Your project changed. Check it before undoing.');
  const result=await project(undoRows?'undo-rows':'undo-add-figure',{receipt:item.receipt},signal);
  return nextView(result,undoRows?'Restored the table before this import.':'Archived the new figure.',item.kind);
}
