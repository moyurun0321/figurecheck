import type { Answer } from './help';
import { appendIntent, appendReadings, readingLines, addFigure, newFigureIntent, typedRows, typedCell, undoProject, type UndoReceipt, type Destination } from './projectActions';

export type Mode = 'local' | 'luna' | 'terra' | 'sol';
export type CellChange = { address: string; before: string; after: string };
export type Preset = 'inspect' | 'fit' | 'publish' | 'gradients';
type Calculation = {request: {source:string; name:string; expression:string}; stamp:string};
type PlotEdits = Record<string, string | string[]>;
export type AgentReport = {
  plotted?: string[];
  newFigure?: boolean;
  seriesLabels?: string[];
  canExclude?: boolean;
  readOnly?: boolean;
  column?: Calculation;
  steps: { name: string; detail: string }[];
  scores?: { label: string; rmse: number }[];
  points?: { row: string; position: number; x: string; y: string }[];
  cells?: Record<string, string>;
  edits?: PlotEdits;
  export?: string;
};
export type Reply = Answer & {
  agent?: AgentReport;
  usedModel?: Mode;
  addedColumn?: string;
  warning?: string;
  generated?: boolean;
  applied?: boolean;
  downloaded?: boolean;
  outcome?: string;
  sources?: { title: string; url: string }[];
  signIn?: boolean;
  location?:string;
  undoReceipt?:UndoReceipt;
  undoCells?:string;
  graph?: { url: string; title: string; rows: number; source: string; x: string; y: string; fit: string; domain?: [number, number] };
};

export type Action = 'undo' | 'redo';
export type Intent = 'local' | 'research' | 'plot' | 'ask' | 'agent' | Action;
export type Turn = { question: string; reply: Reply; mode: Mode; intent: Intent; tableContext?: boolean };
export function replyText(reply: Reply): string {
  const { agent, sources } = reply;
  return [
    reply.warning, reply.answer,
    ...(agent?.steps.map(step => step.name + ': ' + step.detail) ?? []),
    ...(agent?.scores?.map(s => s.label + ' RMSE ' + s.rmse.toPrecision(5)) ?? []),
    ...(agent?.points?.map(p => 'Row ' + p.position + ': x = ' + p.x + ', y = ' + p.y) ?? []),
    reply.addedColumn && 'Added column: ' + reply.addedColumn,
    ...(sources?.map((s, i) => '[' + (i + 1) + '] ' + s.title + ' ' + s.url) ?? []),
  ].filter(Boolean).join('\n');
}

export function conversationText(turns: Turn[]): string {
  return turns.map(({ question, reply, mode }) => {
    const author = reply.generated ? 'OpenAI (' + mode + ')' : 'FigureCheck';
    return 'You: ' + question + '\n\n' + author + ': ' + replyText(reply);
  }).join('\n\n');
}

export function conversation(turns: Turn[], web: boolean, share = false) {
  return turns.filter(turn => {
    if (web) return turn.intent === 'research' && turn.reply.sources?.length;
    if (share) return true;
    return !turn.tableContext && !turn.reply.agent && !turn.reply.undoReceipt &&
      !turn.reply.undoCells && !typedCell(turn.question) && !typedRows(turn.question);
  })
    .map(({question, reply, intent}) => ({
      question, web: intent === 'research' && !!reply.sources?.length,
      answer: [reply.answer, reply.warning, reply.outcome,
        share && reply.applied && 'FigureCheck verified: applied.',
        share && reply.downloaded && 'FigureCheck: download started.',
        share && !reply.downloaded && reply.agent?.export && 'Offered download: '+reply.agent.export,
      ].filter(Boolean).join('\n'),
    }));
}

export type History = { undo: boolean; redo: boolean; undoColumn?: string; redoColumn?: string };
type Plot = {
  history: () => History;
  stamp: () => string;
  download: (format: string) => Promise<void>;
  prepare: (share: boolean) => Promise<{
    revision: number; stamp: string; state: string; settings: Record<string, string | boolean>;
    publication: Record<string,string>; series: string[]; columns: string[];
  }>;
  apply: (change: Action | PlotEdits, revision: number, signal: AbortSignal, exclude?: string[], expected?: string[], column?: Calculation) =>
    Promise<History & {plotted?: string[]}>;
};
declare global {
  interface Window {
    figurecheckPlot?: Plot;
    figurecheckStudio?: {values:()=>URLSearchParams;selectWorkspace:(name:string)=>void};
    figurecheckLeaving?: ()=>void;
    figurecheckAiIdentity?: {token: () => Promise<string>; signIn: () => void};
    figurecheckCells?: {
      preview: (changes: Record<string, string>) => CellChange[];
      commit: (changes: CellChange[]) => Promise<string>;
      undo: (receipt:string) => Promise<void>;
    };
  }
}

export function readOnlyQuestion(question: string): boolean {
  const q = question.toLowerCase().trim().replace(/’/g, "'").replace(/\s+/g, ' ');
  if (/\b(?:read[- ]only|(?:do not|don't|never|without|no) (?:making |make |any )?(?:edit\w*|chang\w*|modif\w*|alter\w*|updat\w*|touch\w*)|leave .{0,45} unchanged)\b/.test(q)) return true;
  return /^(?:(?:please|can you|could you) )?(?:use .{1,60} to |using .{1,60}, )?(?:explain|interpret|describe|review|check|inspect|analy[sz]e|compare|summari[sz]e|evaluate|assess|why|what|which|is|are|did|does|how (?:does|do|can (?:i|this|that|it|we)|should|would|to)|(?:calculate|find|estimate) (?:the )?(?:slope|mean|median|correlation|uncertainty|standard deviation|average|error|rmse|variance|p[- ]?value|gradient|intercept))\b/.test(q)
    && !/\b(?:and|then|also) (?:please )?(?:add|apply|plot|draw|change|set|fit|update|make|export|create|append|replace|edit|remove|exclude)\b/.test(q);
}

export function route(question: string, local: Answer, file: File | null, prior?: Turn): Intent {
  const previous = prior?.reply;
  const q = question.toLowerCase().trim().replace(/[.!?]+$/, '').replace(/\s+/g, ' ');
  if (!file && /^(please )?(undo|go back|revert)( (it|that|last change|the last change))?$/.test(q)) return 'undo';
  if (!readOnlyQuestion(q) && (typedCell(q) || typedRows(q) || appendIntent(q) ||
      (file && /\b(?:transcribe|extract|import|digitize|read .+ into)\b/.test(q)))) return 'plot';
  if (!file && /^(please )?redo( (it|that|last change))?$/.test(q)) return 'redo';
  if (!file && prior && /^(?:(?:can|could|would) you (?:do|apply) (?:this|that|it)|(?:no,? )?(?:as in|i meant?) .+|how (?:can|should) (?:this|it) be interpreted|what does (?:this|it) mean)$/.test(q)) {
    return readOnlyQuestion(q) ? 'ask' : 'agent';
  }
  const tutorial = /^(how (can|do|would|should|to)|where|can i|show me how|teach me|what button|why can't i)\b/.test(q);
  const research = /\b(research|search (online|the web|the internet)|look up|cite|citations?|references|sources|published studies|papers|literature)\b/.test(q);
  const science = /\b(physics|chemistry|biology|astronomy|gravity|light speed|planck|constant|energy|velocity|acceleration|uncertainty propagation|thermodynamics|entropy|kinetics|reaction|molecules?|electrons?|atoms?|quantum|wavelength|orbit|stars?|galax(y|ies)|cepheids?|luminosity|mass|force|electric field|magnetic|temperature|enzyme|diffusion|photosynthesis|scientific|theory|law of|hypothesis|experiment|standard deviation|p.value|confidence interval|significance)\b/.test(q);
  const personal = /\b(my|our|this|these|attached|here|table|dataset|spreadsheet|csv|figurecheck)\b/.test(q);
  if (!file && research && !/\b(my|our|attached) (table|dataset|file|data)\b/.test(q)) return 'research';
  if (readOnlyQuestion(q) && (personal || file || /^(use |using |do not |don't |read.only)/.test(q)) && !tutorial) return 'ask';
  const curve = previous?.outcome?.startsWith('Theoretical curve:');
  const inChat = previous?.generated || previous?.applied || curve;
  const plotThread = inChat && (prior?.intent === 'plot' || previous?.applied || curve);
  const followUp = /^(and |but |then |that |it |what about|how about|why\b|which one|what if|can you explain|tell me more|yes\b|no\b|actually\b|instead\b)|\b(same|earlier|above|previous|those|them|that|it|you said|you mentioned)\b/.test(q);
  if (!tutorial && /^(?:i (?:want|wanted)|show|plot|draw|include|keep) (?:them )?both(?: series| lines| curves| graphs)?(?: together| though| please)?$/.test(q)) return 'plot';
  if (!file && !inChat && tutorial && !local.unmatched) return 'local';
  if (!tutorial && !/^(what|why|how|is|does|explain|describe|can i)\b/.test(q)
    && (/\b(theoretical|example|sample|ideal)\s+(graph|plot|curve|figure)\b/.test(q)
      || /\b(y|f\s*\(\s*x\s*\))\s*=\s*.+/.test(q))) return 'plot';
  const command = q.replace(/^(?:(?:can you|could you|would you|please|i want you to|now|also|then|let's|instead|just),? )+/, '');
  const edit = /^(prepare|download|export|change|modify|adjust|make|draw|create|generate|graph|plot|fit|refit|add|set|turn|switch|move|remove|hide|include|rename|label|colou?r|swap|flip|invert|update|edit|apply|use|enable|disable|increase|decrease|put|show|try|fix|zoom|replace)\b/.test(command)
    || /\b(can|could|would) you (make|edit|change|plot|fit|draw|set|add|update|create)\b/.test(q)
    || /\b(instead|should be|want (a|the|my)|through the origin)\b/.test(q)
    || (previous?.applied && /^(red|blue|green|orange|larger|smaller|darker|lighter|no,|actually|and )/.test(q));
  if (!tutorial && edit && !/^show me (why|what|how|the (science|research|evidence))\b/.test(command)) return 'plot';
  if (plotThread && !tutorial && !readOnlyQuestion(q) && !/^(why|explain|what (is|are|does)|how (does|did)|describe|tell me|analy[sz]e|interpret|calculate|find|check|is |does |did )\b/.test(q)
    && (!science || followUp || file)) return 'plot';
  if (inChat && (tutorial || followUp) && !file) {
    if (previous?.sources && !personal && !tutorial && followUp) return 'research';
    return 'ask';
  }
  if (file || (personal && /\b(why|explain|analy[sz]e|interpret|calculate|find|what does|what is|wrong|check my)\b/.test(q))) return 'ask';
  const general = /^(what (is|are|causes|does)|why |how (does|do |is )|explain |compare |who discovered|define )/.test(q);
  if (!personal && (science || (general && (local.unmatched || /\b(variance|residuals?|regression|correlation|pearson|overfitting|underfitting|power law|r squared|r²)\b/.test(q))))) return 'research';
  if (inChat || local.unmatched || /\b(doesn.t work|didn.t help|not helpful|still stuck|wrong|confused|more detail|don.t understand)\b/.test(q)) return 'ask';
  // A matching help topic alone does not establish that the user wants a tutorial.
  return tutorial || /^(next|next step|previous step|help|tips|tutorials?)$/.test(q) ? 'local' : 'ask';
}

export function isTable(file: File) {
  return /\.(csv|tsv|xlsx)$/i.test(file.name) || /csv|tab-separated|spreadsheetml/.test(file.type);
}

export function pastedFile(clipboard: DataTransfer): File | null {
  const file = clipboard.files?.[0] ?? Array.from(clipboard.items ?? []).find(i => i.kind === 'file')?.getAsFile();
  if (file && !file.type.startsWith('image/')) return file;
  // Excel can put a screenshot and structured cells on the clipboard together.
  const text = (clipboard.getData('text/plain') || '').trimEnd();
  const lines = text.split(/\r?\n/);
  const sep = text.includes('\t') ? '\t' : ',';
  const first = lines[0].split(sep);
  if (lines.length > 1 && first.length > 1 && lines.every(l => l.split(sep).length === first.length)
    && (sep === '\t' || lines.slice(1).some(l => l.split(sep).some(v => v.trim() && Number.isFinite(Number(v)))))) {
    const header = first.every(v => !v.trim() || Number.isFinite(Number(v))) ?
      first.map((_, i) => 'Column ' + (i + 1)).join(sep) + '\n' : '';
    return new File([header + text], sep === '\t' ? 'Pasted cells.tsv' : 'Pasted cells.csv');
  }
  return file ?? null;
}

async function attachment(file: File) {
  const kind = ({ 'application/pdf': 'pdf', 'text/csv': 'csv', 'text/tab-separated-values': 'tsv',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': 'xlsx' } as Record<string, string>)[file.type]
    ?? file.name.split('.').pop()?.toLowerCase() ?? '';
  let blob: Blob = file;
  const image = ['image/jpeg', 'image/png', 'image/webp'].includes(file.type) || ['jpg', 'jpeg', 'png', 'webp'].includes(kind);
  if (image) {
    if (file.size > 10000000) throw new Error('Use an image under 10 MB.');
    const bitmap = await createImageBitmap(file);
    const scale = Math.min(1, 1600 / Math.max(bitmap.width, bitmap.height));
    const canvas = document.createElement('canvas');
    canvas.width = Math.max(1, Math.round(bitmap.width * scale));
    canvas.height = Math.max(1, Math.round(bitmap.height * scale));
    const context = canvas.getContext('2d')!;
    context.fillStyle = '#fff';
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    bitmap.close();
    if (kind !== 'png' || scale !== 1 || file.size > 1048576) {
      blob = await new Promise<Blob>((resolve, reject) => canvas.toBlob(b => b ? resolve(b) :
        reject(new Error('Try a smaller image.')), 'image/jpeg', 0.92));
    }
  } else if (!['csv', 'tsv', 'xlsx', 'pdf'].includes(kind)) throw new Error('Select a CSV, TSV, XLSX, PDF or chart image.');
  if (!blob.size || blob.size > 1048576) throw new Error('Choose a nonempty file under 1 MB after resizing.');
  const base64 = await new Promise<string>((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(',')[1]);
    reader.onerror = () => reject(new Error('Could not read this file.'));
    reader.readAsDataURL(blob);
  });
  return { kind: image ? (blob === file ? 'png' : 'jpeg') : kind, base64 };
}

export type Proposal = {
  title: string; changes: [string,string][]; applyLabel?:string; destination?:Destination;
  choice?: {label:string; options:string[]; value:string};
};
export type Approve = (proposal: Proposal) => Promise<boolean>;

export type Readings = {headers: string[]; rows: number[][]; source: string; note?: string};

function previewEdits(edits: PlotEdits, column?: Calculation): Proposal {
  const changes: [string,string][] = [];
  if (column) {
    const { name, expression, source } = column.request;
    changes.push(["Add column", name + " = " + expression + " (x = " + source + ")"]);
  }
  const labels: Record<string,string> = { xerr_col:'X error', regression_method:'How to weight points',
    x_transform:'X function',y_transform:'Y function',spline_boundaries:'Spline regions',
    outlier_iqr_multiplier:'Outlier distance (IQR)', confidence_band:'Confidence band for the mean',
    prediction_band:'Prediction band for a new point', y_cols:'Additional Y series', yerr_col:'Y error', x_col:'X', y_col:'Y',
    visible_series:'Visible series', fit_model:'Fit', graph_type:'Graph type', force_fit_point:'Require point',
    title:'Graph title', x_label:'X-axis title', y_label:'Y-axis title', fit_label:'Fit label', degree:'Degree / terms' };
  for (const [key, value] of Object.entries(edits)) {
    if (key === 'analysis_series') {
      const [column, group] = JSON.parse(String(value));
      changes.unshift(['Active series',group ? column+' / '+group : column]);
      continue;
    }
    if (key === 'guides' && value) {
      const guides = JSON.parse(String(value));
      for (const [kind,start,end,label] of guides)
        changes.push([String(label),String(kind).replaceAll('_',' ') + ': '+start+(end?' to '+end:'')]);
      continue;
    }
    const name = key.startsWith('yerr_for:') ? 'Error bars for ' + key.slice(9) : labels[key] || key.replaceAll('_',' ');
    const text = Array.isArray(value) ? value.join(', ') : value === 'true' ? 'On' : value === 'false' ? 'Off' : value;
    changes.push([name,text || 'Clear']);
  }
  return {title:'Review proposed changes',changes};
}

export function needsMeasurements(text:string, intent:Intent, file:File | null) {
  if (file || typedRows(text) || typedCell(text) || ['research','local','undo','redo'].includes(intent)) return false;
  if (intent === 'agent') return true;
  if (/\b(?:password|sign[- ]?in|pairing code|log[- ]?in|billing|offline mode|internet|connection|connectivity|network)\b/i.test(text)
      && !/\b(?:plot|fit|add|graph|column|analy[sz]e)\b/i.test(text)) return false;
  if (/^(?:how (?:do|can|would|should) i|show me how|where|which button|what is a)\b/i.test(text.trim())) return false;
  if (/\b(?:interpret(?:ation|ed)?|what (?:does|is) (?:it|this)|uncertaint(?:y|ies)|error bars?)\b/i.test(text)) return true;
  if (/\b(?:change|set|make|turn|move)\b.{0,45}\b(?:title|colou?r|legend|labels?|font|dark mode)\b/i.test(text)
      && !/\b(analy[sz]e|fit|points|slope|residuals?)\b/i.test(text)) return false;
  if (/\b(?:y|f\s*\(\s*x\s*\))\s*=.+(?:from|between)\b/i.test(text)
      && !/\b(another|second|series|add|existing)\b/i.test(text)) return false;
  return intent === 'plot' ||
    /\b(my|this|our|these|table|data|cell|row|column|points?|outliers?|fit|slope|residuals?|correlation|series|compare)\b/i.test(text);
}

export function workspaceIntent(text:string, base:Intent, existing:boolean, file:File|null): Intent {
  if (!existing || file || ['undo','redo','local','research'].includes(base)) return base;
  if (needsMeasurements(text,base,file)) return 'agent';
  // Unmatched requests can still describe a goal or correct a previous proposal.
  // Do not send a table for support, tutorials or settings-only edits.
  if (base === 'ask' && text.trim() &&
      !/^(?:hi|hey|hello|thanks|thank you|good (?:morning|evening))[.! ]*$/i.test(text.trim()) &&
      !/^(?:how (?:do|can|should|would) i|where|which button|what is a|show me how)\b/i.test(text.trim()) &&
      !/\b(?:password|sign[- ]?in|pairing code|log[- ]?in|billing|offline mode|internet|connection|connectivity|network)\b/i.test(text)) return 'agent';
  return base;
}

export async function askAssistant(mode: Exclude<Mode, 'local'>, question: string, turns: Turn[],
  local: Answer, file: File | null, share: boolean, sid: string | undefined,
  intent: Exclude<Intent, 'local'>, signal: AbortSignal, progress?: (message: string) => void, preset?: Preset, approve?: Approve,
  connection?:string): Promise<Reply> {
  const declined: Reply = {answer:'No changes applied.'};
  const stale: Reply = {answer:'The workspace changed. Request a fresh proposal.'};
  const plot = window.figurecheckPlot;
  const web = intent === 'research';
  const appending = !!(sid && plot && file && !readOnlyQuestion(question) && intent==='plot' && appendIntent(question));
  const current = sid && !web && !(file && isTable(file)) ? sid : undefined;
  // An attachment is its own source. Never bundle another table or its private history.
  if (file || web || !current) share = false;
  const previous = turns.at(-1)?.reply;
  if (intent==='undo' && previous?.undoReceipt) return undoProject(previous.undoReceipt,signal,approve);
  if (intent==='undo' && previous?.undoCells && window.figurecheckCells) {
    if(!await approve?.({title:'Undo this spreadsheet edit?',changes:[['Last change',previous.answer]]})) return declined;
    if(signal.aborted)return declined;
    await window.figurecheckCells.undo(previous.undoCells);
    return {answer:'Restored the previous cell values.',applied:true};
  }
  const rows = !file && !readOnlyQuestion(question) && typedRows(question);
  const cell = !file && !readOnlyQuestion(question) && typedCell(question);
  if (sid && plot && (rows || cell)) {
    const localState=await plot.prepare(false);
    if (rows) return appendReadings({...rows,source:'typed'}, localState.stamp, signal, approve);
    if(cell && window.figurecheckCells) {
      const edits=window.figurecheckCells.preview(cell);
      if(!await approve?.({title:'Edit the current table?', changes:edits.map(c=>[c.address,(c.before||'Empty')+' → '+c.after])}))return declined;
      if(signal.aborted || plot.stamp()!==localState.stamp)return stale;
      const undoCells = await window.figurecheckCells.commit(edits);
      return {answer:'Updated '+edits.map(c=>c.address).join(', ')+'.',applied:true,undoCells};
    }
  }
  if(sid && !file && /^(?:append|add|insert) (?:a |new |the )?(?:rows?|points?|measurements?|readings?)[.?!]*$/i.test(question.trim())) {
    return {answer:'Which values should I add? Type a complete row, such as “append row (1, 3)”, or attach a table.'};
  }
  if (intent === 'agent' && (!share || !current || !plot)) {
    return {answer: 'Use current table: open a graph and choose Share current table to analyze it.'};
  }
  const prepared = (current || appending) && plot ? await plot.prepare(share) : undefined;
  if (intent === 'undo' || intent === 'redo') {
    if (!plot || !prepared || !plot.history()[intent]) return { answer: 'No graph changes to ' + intent + '.' };
    const column = intent === 'undo' ? plot.history().undoColumn : plot.history().redoColumn;
    if (!await approve?.({title: intent === 'undo' ? 'Undo last change?' : 'Redo last change?',
      changes: [['Graph settings',intent === 'undo' ? 'Restore previous settings' : 'Reapply settings'],
        ...(column ? [[intent === 'undo' ? 'Remove column' : 'Restore column', column] as [string,string]] : [])]})) return declined;
    if (signal.aborted || prepared.stamp !== plot.stamp()) return stale;
    await plot.apply(intent, prepared.revision, signal);
    if (column) return {answer: intent === 'undo' ? 'Restored the previous graph and removed ' + column + '.'
      : 'Restored ' + column + ' and its graph settings.', applied: true};
    return { answer: intent === 'undo' ? 'Reverted the last graph change.' : 'Reapplied the graph change.', applied: true };
  }
  const upload = file && !web ? await attachment(file) : undefined;
  const startupForm = !current && !web ? document.querySelector<HTMLFormElement>('#upload-form') : null;
  const startup = startupForm && new FormData(startupForm);
  const identity = window.figurecheckAiIdentity;
  const token = !connection && identity ? await identity.token() : '';
  const signIn = {answer:"Sign in for online AI. Your local help and graph tools are still available.", signIn:true};
  if (identity && !connection && !token) return signIn;
  if (signal.aborted) return declined;
  const headers:Record<string,string> = {'Content-Type': 'application/json'};
  if (token) headers.Authorization = 'Bearer ' + token;
  const response = await fetch(connection ? '/offline/ai' : '/help/ask', {
    method: 'POST', headers, signal,
    body: JSON.stringify({ mode, question, intent, preset, history: conversation(turns, web, share),
      ...(connection && {connection, online:true}),
      ...(share && current && {consent:true}),
      ...(appending && {destination:'append'}),
      ...(!web && {
        lesson: intent === 'ask' && !turns.length ? local.lesson : undefined, file: upload, workspace: current, table: share ? current : undefined,
        settings: prepared && JSON.stringify(prepared.settings), state: share ? prepared?.state : undefined,
        startup: startup ? JSON.stringify(Object.fromEntries(['workspace_mode','language','theme'].map(k=>[k,startup.get(k)]))) : undefined,
      }) }),
  });
  if (response.status === 401 && !connection) return signIn;
  if (response.status === 401 && connection) {
    window.dispatchEvent(new Event('figurecheck-disconnect'));
    return {answer:"This connection expired. Reconnect to use AI, or continue with built-in help."};
  }
  if (response.status === 429) return { ...local, warning: 'Request limit reached. No changes made.' };
  if (response.status >= 500) return {...local, warning:'Online AI is unavailable. Showing built-in help. Nothing changed.'};
  const data = await response.json();
  if (!response.ok || typeof data.answer !== 'string') {
    return { answer: data.error || 'Could not get a response. Please try again. No changes were made.' };
  }
  const reply: Reply = { answer: data.answer, generated: data.mode !== 'local', warning: data.warning, sources: data.sources };
  if (data.mode === 'sol' || data.mode === 'local') reply.usedModel = data.mode;
  if (appending && prepared && plot) {
    if(!data.readings)return {answer:'I could not read a complete table. Please check the headings and values.'};
    if(signal.aborted || plot.stamp()!==prepared.stamp)return stale;
    const imported=await appendReadings(data.readings,prepared.stamp,signal,approve);
    return {...imported,generated:reply.generated,usedModel:reply.usedModel};
  }
  const proposeFigure = async (edits:PlotEdits):Promise<Reply> => {
    if (!prepared || !plot) return stale;
    const name=String(edits.title || question).trim().slice(0,95);
    if(!await approve?.({title:'Add a figure to this project?',changes:[
      ['New figure',name],['Data','Same measurements. Keep the current graph.'],...previewEdits(edits).changes.filter(([k])=>k!=='Graph title')]}))return declined;
    if(signal.aborted || prepared?.stamp!==plot?.stamp())return stale;
    return {...await addFigure(edits,name,signal), generated:reply.generated,usedModel:reply.usedModel};
  };
  if (intent === 'agent' && data.agent && prepared && plot) {
    if (signal.aborted || prepared.stamp !== plot.stamp()) return {answer: 'The workspace changed. Run the analysis again.'};
    const report: AgentReport = data.agent;
    reply.agent = report;
    const evidence = report.steps.map(s => s.name + ': ' + s.detail);
    if (report.scores) evidence.push(...report.scores.map(s => s.label + ' RMSE ' + s.rmse.toPrecision(5)));
    if (report.points?.length) evidence.push(report.points.map(p => 'Row ' + p.position + ': x=' + p.x + ', y=' + p.y).join('; '));
    const column = report.column;
    delete report.column;
    if (report.readOnly || readOnlyQuestion(question)) {
      delete report.cells;
      report.edits = {};
      report.canExclude = false;
      report.readOnly = true;
      reply.outcome = evidence.join('\n');
      return reply;
    }
    const separate = report.newFigure ?? newFigureIntent(question);
    if(separate && (report.cells || column)){
      return {answer:'Review the data change separately, then ask for a new figure. Nothing changed.'};
    }
    if (separate && !report.cells && !column && (report.newFigure || Object.keys(report.edits??{}).length ||
        /\b(?:copy|duplicate|identical|same)\b/i.test(question))) {
      return proposeFigure(report.edits ?? {});
    }
    if (column || (report.edits && Object.keys(report.edits).length)) {
      const proposal = previewEdits(report.edits ?? {},column);
      if (report.export) proposal.changes.push(['Download option',report.export+' after applying']);
      if (!await approve?.(proposal)) return declined;
      if (signal.aborted || prepared.stamp !== plot.stamp()) return stale;
      progress?.(column ? 'Checking the calculation and graph...' : 'Verifying the updated figure...');
      try {
        const result = await plot.apply(report.edits ?? {}, prepared.revision, signal, [], report.plotted, column);
        if (column) {
          reply.addedColumn = column.request.name;
          evidence.push('Added column: ' + reply.addedColumn);
        }
        if (report.plotted?.length) {
          if (!report.plotted.every(name => result?.plotted?.includes(name))) {
            throw new Error('Could not verify all series. Refresh the page and try again.');
          }
          const names = report.seriesLabels ?? report.plotted;
          reply.answer = 'Plotted ' + names.length + ' series together: ' + names.join(', ') + '.';
          evidence.push(reply.answer);
        }
        reply.applied = true;
        evidence.push('Applied settings: ' + JSON.stringify(report.edits));
      } catch (error) {
        reply.answer = 'I could not update the figure.';
        reply.warning = (reply.addedColumn ? 'Column saved. Graph unchanged. ' : 'No changes applied. ') +
          (error instanceof Error ? error.message : 'Please try again.');
        report.points = [];
        report.export = '';
        report.steps = [];
        report.scores = [];
      }
    }
    reply.outcome = reply.warning ? [reply.addedColumn, reply.warning].filter(Boolean).join(' ') : evidence.join('\n');
  } else if (intent === 'plot' && data.edits && prepared && plot && !readOnlyQuestion(question)) {
    if (prepared.stamp !== plot.stamp()) return {answer: 'The workspace changed. Ask for the edit again.'};
    try {
      if (newFigureIntent(question)) return await proposeFigure(data.edits);
      if (!await approve?.(previewEdits(data.edits))) return declined;
      if (signal.aborted || prepared.stamp !== plot.stamp()) return stale;
      await plot.apply(data.edits, prepared.revision, signal);
      reply.applied = true;
      reply.outcome = 'Applied settings: ' + JSON.stringify(data.edits);
    } catch (error) {
      reply.warning = 'No changes applied. ' + (error instanceof Error ? error.message : 'Please try again.');
    }
  } else if ((intent === 'plot' || intent === 'agent') &&
      !readOnlyQuestion(question) &&
      ((!current && intent === 'plot') || data.graph?.source === 'Theoretical curve' ||
       (!!upload && ['Image transcription','Chart estimate'].includes(data.graph?.source))) &&
      /^\/(?:app)?\?sid=[a-f0-9]{32}&/.test(data.graph?.url)) {
    if (prepared && plot && prepared.stamp !== plot.stamp()) {
      return {answer: 'The workspace changed. Ask for the graph again.'};
    }
    if (!signal.aborted && (!plot || await plot.prepare(false))) {
      const { source, title, rows, domain } = data.graph;
      if (!await approve?.({title:'Open a new project?',changes:[['Source',source],['Graph',title],['Rows',String(rows)],
        ['Axes',String(data.graph.x || 'x')+' / '+String(data.graph.y || 'y')],
        ...(data.readings ? readingLines(data.readings) : [])]})) return declined;
      if (signal.aborted || (prepared && prepared.stamp !== plot?.stamp())) return stale;
      reply.graph = data.graph;
      reply.outcome = source + ': ' + title + (domain ? ' (x = ' + domain.join(' to ') + ')' : '') + ', ' + rows + ' rows.';
    }
  }
  return reply;
}
