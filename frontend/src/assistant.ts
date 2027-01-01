import type { Answer } from './help';
import { clipboardBlock } from './clipboard';
import { appendIntent, appendReadings, readingLines, addFigure, addFigures, describeFigures, type FigureSet, type PlannedFigure, newFigureIntent, typedRows, typedCell, undoProject, type UndoReceipt, type Destination } from './projectActions';

export type Mode = 'local' | 'fast' | 'luna' | 'terra' | 'sol' | 'sol_xhigh' | 'astra';
export type CellChange = { address: string; before: string; after: string };
export type Preset = 'inspect' | 'fit' | 'publish' | 'gradients';
type Calculation = {request: {source:string; name:string} &
  ({expression:string} | {observations:[number | string, number][]}); stamp:string};
type PlotEdits = Record<string, string | string[]>;
export type AgentReport = {
  plotted?: string[];
  newFigure?: boolean;
  figureSet?: FigureSet;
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
  needsWeb?: boolean;
  agent?: AgentReport;
  publicAnswer?: string;
  usedModel?: Mode;
  attemptedModel?: Mode;
  tier?: 'Fast' | 'Standard' | 'Fast requested';

  addedColumn?: string;
  warning?: string;
  generated?: boolean;
  applied?: boolean;
  downloaded?: boolean;
  outcome?: string;
  sources?: { title: string; url: string }[];
  signIn?: boolean;
  location?:string;
  clarify?:boolean;
  openedGraph?:boolean;
  figureCount?:number;
  undoReceipt?:UndoReceipt;
  undoCells?:string;
  showTable?:boolean;
  graph?: { url: string; workspace?:string; title: string; rows: number; source: string; x: string; y: string; fit: string; domain?: [number, number];
    branches?:number; coverage?:string;
    figures?:PlannedFigure[]; ys?:string[]; group?:string; kind?:string; errors?:Record<string,string>; calculation?:string; missing?:Record<string,number>; missingErrors?:Record<string,number> };
};

export type Action = 'undo' | 'redo';
export type Intent = 'local' | 'research' | 'plot' | 'ask' | 'agent' | Action;
export type Activity = {message: string; detail?: string; sites?: string[]};
export type Turn = { question: string; reply: Reply; mode: Mode; intent: Intent; tableContext?: boolean; timestamp?:number; requestedModel?:Mode;
  activity?:Activity[];
  elapsed?:number;
  attachmentId?:string; filename?:string };

// File identity, not a filename, links follow-up questions to the same upload. No file bytes in tab storage.
const attachments = new WeakMap<File,string>();
export function attachmentId(file: File) {
  if (!attachments.has(file)) attachments.set(file, crypto.randomUUID());
  return attachments.get(file)!;
}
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
  return turns.map(({ question, reply, mode, filename }) => {
    const author = reply.generated ? 'OpenAI (' + mode + ')' : 'FigureCheck';
    return 'You: ' + question + (filename ? ' [' + filename + ']' : '') + '\n\n' + author + ': ' + replyText(reply);
  }).join('\n\n');
}

export function conversation(turns: Turn[], web: boolean, share = false) {
  // Preserve the public request boundary after an overlay, not its private comparison or plot settings.
  return turns.map(turn => web && turn.intent === 'research' && turn.reply.applied && turn.reply.publicAnswer
    ? {...turn, tableContext:false, reply:{answer:turn.reply.publicAnswer + '\nAdded series to the current graph.',
      sources:turn.reply.sources} as Reply}
    : turn).filter(turn => {
    if (web) return turn.intent === 'research' && !turn.tableContext && !turn.attachmentId &&
      !turn.reply.agent && !turn.reply.signIn && !typedRows(turn.question) && !typedCell(turn.question);
    if (share) return true;
    return !turn.tableContext && !turn.reply.agent && !turn.reply.undoReceipt &&
      !turn.reply.undoCells && !typedCell(turn.question) && !typedRows(turn.question);
  })
    .map(({question, reply, intent}) => ({
      question, web: intent === 'research',
      answer: [reply.answer, reply.warning, reply.outcome,
        web && reply.sources?.filter(s=>s.url).map((s,i)=>'['+(i+1)+'] '+s.title+' '+s.url).join('\n'),
        share && reply.agent?.steps.find(s=>s.name==='FigureCheck calculation')?.detail,
        share && reply.applied && 'FigureCheck verified: applied.',
        share && reply.downloaded && 'FigureCheck: download started.',
        share && !reply.downloaded && reply.agent?.export && 'Offered download: '+reply.agent.export,
      ].filter(Boolean).join('\n'),
    }));
}

export type History = { undo: boolean; redo: boolean; undoCode?: boolean; redoCode?: boolean; undoColumn?: string; redoColumn?: string };
export type CodePreview = {
  preview: string;
  edits: PlotEdits;
  python: (signal: AbortSignal) => Promise<string>;
};
type Plot = {
  history: () => History;
  stamp: () => string;
  source: (signal: AbortSignal) => Promise<string>;
  previewCode: (text: string, revision: number, signal: AbortSignal) => Promise<CodePreview>;
  download: (format: string) => Promise<void>;
  prepare: (share: boolean) => Promise<{
    revision: number; stamp: string; state: string; settings: Record<string, string | boolean>;
    publication: Record<string,string>; series: string[]; columns: string[];
  }>;
  preview?: (edits: PlotEdits, revision: number, signal: AbortSignal, expected?: string[], column?: Calculation) => Promise<string>;
  apply: (change: Action | PlotEdits, revision: number, signal: AbortSignal, exclude?: string[], expected?: string[], column?: Calculation) =>
    Promise<History & {plotted?: string[]}>;
};
declare global {
  interface Window {
    figurecheckPlot?: Plot;
    figurecheckStudio?: {values:()=>URLSearchParams;selectWorkspace:(name:string)=>void;go?:(tab:string,selector:string)=>void};
    figurecheckLeaving?: ()=>void;
    figurecheckAiIdentity?: {token: () => Promise<string>; signIn: () => void};
    figurecheckCells?: {
      preview: (changes: Record<string, string>) => CellChange[] | Promise<CellChange[]>;
      commit: (changes: CellChange[]) => Promise<string>;
      undo: (receipt:string) => Promise<void>;
    };
  }
}

export function readOnlyQuestion(question: string): boolean {
  const q = question.toLowerCase().trim().replace(/’/g, "'").replace(/\s+/g, ' ');
  if (/\b(?:read[- ]only|(?:do not|don't|never|without|no) (?:making |make |any )?(?:edit\w*|chang\w*|modif\w*|alter\w*|updat\w*|touch\w*)|leave .{0,45} unchanged)\b/.test(q)) return true;
  return /^(?:(?:please|can you|could you) )?(?:use .{1,60} to |using .{1,60}, )?(?:explain|interpret|describe|review|check|inspect|analy[sz]e|compare|summari[sz]e|evaluate|assess|why|what|which|is|are|did|does|how (?:does|do|can (?:i|this|that|it|we)|should|would|to)|(?:calculate|find|estimate) (?:the )?(?:slope|mean|median|correlation|uncertainty|standard deviation|average|error|rmse|variance|p[- ]?value|gradient|intercept))\b/.test(q)
    && !/\b(?:and|then|also) (?:please )?(?:add|apply|plot|graph|chart|draw|change|set|fit|update|make|turn|export|create|append|replace|edit|remove|exclude)\b/.test(q);
}

function interpretRequest(text:string) {
  return /\b(?:interpret|read|understand|explain|evaluate|analy[sz]e)\s+(?:the |our |my |this |these |those |its )?(?:results?|fit|data|pattern|points|measurements|graph|plot|equation|trend|residuals?|slope|series)\b|\b(?:this|these|our|my) (?:results?|graph|fit|data|points|measurements) (?:mean|say|imply|suggest|show)\b/i.test(text);
}

export const avoidWeb = /\b(?:offline only|no (?:internet|web|online)|(?:don't|do not|never|without) (?:use |using |search(?:ing)? |access(?:ing)? |browse |browsing )?(?:the )?(?:web|internet|online|search|brows\w*))\b/i;

export function needsPublicLookup(text:string) {
  const q = text.replace(/’/g,"'");
  if (avoidWeb.test(q) || /^(?:how (?:can|do|should) i|show me how|what button)\b/i.test(q.trim())) return false;
  if (/\b(?:research|search (?:online|the web|the internet)|look up|cite|find sources|latest|as of today|today's)\b/i.test(q)) return true;
  return /\b(?:graph|plot|compare|chart|visuali[sz]e|trend)\b|グラフ/i.test(q) &&
    !/\b(?:my|our|attached|current|this|these|theoretical|example|sample|simulated|dummy|spreadsheet)\b|=/i.test(q) &&
    /\b(?:historic(?:al)?|yearly|annual(?:ly)?|each year|every year|per year|year by year|over (?:the )?(?:years|decades)|worldwide|most populous|real[- ]world|since (?:19|20)\d\d)\b|\/\s*(?:year|yr)\b|毎年|年別|(?:19|20)\d\d年?\s*(?:to|through|and|から|[-–—〜～])\s*(?:19|20)\d\d/i.test(q);
}

const richExplanation = /\b(?:diagrams?|flow\s?charts?|schematics?|mind maps?|latex|markdown table)\b/i;
export function route(question: string, local: Answer, file: File | null, prior?: Turn): Intent {
  const previous = prior?.reply;
  const q = question.toLowerCase().trim().replace(/[.!?]+$/, '').replace(/\s+/g, ' ');
  if (!file && /^(please )?(undo|go back|revert)( (it|that|last change|the last change))?$/.test(q)) return 'undo';
  if (!readOnlyQuestion(q) && (typedCell(q) || typedRows(q) || appendIntent(q) ||
      (file && /\b(?:transcribe|extract|import|digitize|read .+ into)\b/.test(q)))) return 'plot';
  if (!file && /^(please )?redo( (it|that|last change))?$/.test(q)) return 'redo';
  // Simple navigation questions work locally even in an ongoing AI conversation.
  if (!file && !local.unmatched && /^(?:what (?:is|are|do|does)|how (?:do i|to)|where (?:do i|to)|explain) /.test(q)
      && /\b(?:combine with|tabs|autocomplete|formula suggestions|how do i start|where do i start)\b/.test(q)) return 'local';
  if (!file && richExplanation.test(q)
      && !/\b(?:plot|graph|edit|append|insert|research|search)\b/.test(q)) return 'ask';
  const publicThread = prior?.intent === 'research' && !prior.tableContext && (!previous?.outcome || previous.clarify) && !previous?.openedGraph;
  if (!file && prior && !publicThread && /^(?:(?:can|could|would) you (?:do|apply) (?:this|that|it)|(?:no,? )?(?:as in|i meant?) .+|how (?:can|should) (?:this|it) be interpreted|what does (?:this|it) mean)$/.test(q)) {
    return readOnlyQuestion(q) ? 'ask' : 'agent';
  }
  const tutorial = /^(how (can|do|would|should|to)|where|can i|show me how|teach me|what button|why can't i)\b/.test(q);
  const research = /\b(research|search (online|the web|the internet)|look up|cite|citations?|references|sources|published studies|papers|literature)\b/.test(q);
  const science = /\b(physics|chemistry|biology|astronomy|gravity|light speed|planck|constant|energy|velocity|acceleration|uncertainty propagation|thermodynamics|entropy|kinetics|reaction|molecules?|electrons?|atoms?|quantum|wavelength|orbit|stars?|galax(y|ies)|cepheids?|luminosity|mass|force|electric field|magnetic|temperature|enzyme|diffusion|photosynthesis|scientific|theory|law of|hypothesis|experiment|standard deviation|p.value|confidence interval|significance)\b/.test(q);
  const personal = /\b(my|our|attached|here|table|dataset|spreadsheet|csv|figurecheck)\b|この表|添付|自分の|私の/.test(q);
  const publicGraph = needsPublicLookup(q) && !/\bexisting\b/.test(q);
  const mathTopic = /\b(?:theorem|hypothesis|proof|conjecture|calculus|integrals?|derivatives?|[a-z]+ function)\b/.test(q)
    && /^(?:(?:can|could) you |please )?(?:explain|what|why|how does|tell me|describe|define)\b/.test(q)
    && !/\b(?:my|this|these|spreadsheet|manual|formula|cell|excel|fitted|copy|column|curve fit)\b/.test(q);
  if (!file && !tutorial && !personal && (research || publicGraph || mathTopic)) return 'research';
  // Keep agency names, years and short corrections in the public thread, not the workspace.
  if (!file && publicThread && !personal && !tutorial &&
      !/\b(fit|equation|axis|axes|color|colour|title|legend|edit|export|undo|pdf|residuals?|column|current|this graph|points|error bars?)\b|=/.test(q) &&
      (previous?.clarify || previous?.sources || previous?.generated)) return 'research';
  if (!file && research && !/\b(my|our|attached) (table|dataset|file|data)\b/.test(q)) return 'research';
  if (readOnlyQuestion(q) && (personal || file || /\b(this|these)\b|^(use |using |do not |don't |read.only)/.test(q)) && !tutorial) return 'ask';
  if (!tutorial && !readOnlyQuestion(q) && /\b(?:histograms?|(?:box|violin) ?plots?|(?:bar|column|area|step) (?:charts?|graphs?|plots?))\b/.test(q)) return 'plot';
  if (file && !readOnlyQuestion(q) && !tutorial &&
      (prior?.reply.clarify || /\b(?:draw|make|plots?|graphs?|charts?|figures?|split|separate|visuali[sz]e|fit|vs|versus|against)\b/.test(q))) return 'plot';
  const curve = previous?.outcome?.startsWith('Theoretical curve:');
  const inChat = previous?.generated || previous?.applied || curve;
  const plotThread = inChat && (prior?.intent === 'plot' || previous?.applied || curve);
  const followUp = /^(and |but |then |that |it |what about|how about|why\b|which one|what if|can you explain|tell me more|yes\b|no\b|actually\b|instead\b)|\b(same|earlier|above|previous|those|them|that|it|you said|you mentioned)\b/.test(q);
  if (!tutorial && /^(?:i (?:want|wanted)|show|plot|draw|include|keep) (?:them )?both(?: series| lines| curves| graphs)?(?: together| though| please)?$/.test(q)) return 'plot';
  if (interpretRequest(q)) return readOnlyQuestion(q) || tutorial ? 'ask' : 'plot';
  if (!file && !inChat && tutorial && !local.unmatched) return 'local';
  if (!tutorial && !/^(what|why|how|is|does|explain|describe|can i)\b/.test(q)
    && (/\b(theoretical|example|sample|ideal)\s+(graph|plot|curve|figure)\b/.test(q)
      || /\b(y|f\s*\(\s*x\s*\))\s*=\s*.+/.test(q))) return 'plot';
  const command = q.replace(/^(?:(?:can you|could you|would you|please|i want you to|now|also|then|let's|instead|just),? )+/, '');
  const edit = /^(separate|split|prepare|download|export|change|modify|adjust|make|draw|create|generate|graph|plot|fit|refit|add|set|turn|switch|move|remove|hide|include|rename|label|colou?r|swap|flip|invert|update|edit|apply|use|enable|disable|increase|decrease|put|show|try|fix|zoom|replace)\b/.test(command)
    || /\b(can|could|would) you (make|edit|change|plot|fit|draw|set|add|update|create)\b/.test(q)
    || /\b(instead|should be|want (a|the|my)|through the origin)\b/.test(q)
    || (previous?.clarify && !!previous.outcome && !readOnlyQuestion(command))
    || (previous?.applied && /^(red|blue|green|orange|larger|smaller|darker|lighter|no,|actually|and )/.test(q));
  if (!tutorial && edit && !/^show me (why|what|how|the (science|research|evidence))\b/.test(command)) return 'plot';
  if (plotThread && !tutorial && !readOnlyQuestion(q) && !/^(why|explain|what (is|are|does)|how (does|did)|describe|tell me|analy[sz]e|interpret|calculate|find|check|is |does |did )\b/.test(q)
    && (!science || followUp || file)) return 'plot';
  if (inChat && (tutorial || followUp) && !file) {
    if (publicThread && previous?.sources && !personal && !tutorial && followUp) return 'research';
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
  const text = (clipboard.getData('text/plain') || '').replace(/[\r\n]+$/, '');
  const {rows,delimiter:sep} = clipboardBlock(text);
  const first = rows[0];
  if (sep && rows.length > 1 && first.length > 1 && rows.every(r => r.length === first.length)
    && (sep === '\t' || rows.slice(1).some(row => row.some(v => v.trim() && Number.isFinite(Number(v)))))) {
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
  title: string; changes: [string,string][]; applyLabel?:string; cancelLabel?:string; destination?:Destination;
  preview?: string; sources?: Reply['sources']; research?: Reply;
  previews?: {name:string;src:string}[];
  archive?: {checked:boolean};
  renderPreview?: (choice:string, signal:AbortSignal)=>Promise<string>;
  choice?: {label:string; options:string[]; value:string};
};
export type Approve = (proposal: Proposal) => Promise<boolean>;

export type Readings = {headers: string[]; rows: (number | string | null)[][]; source: string; note?: string};

function previewEdits(edits: PlotEdits, column?: Calculation): Proposal {
  const changes: [string,string][] = [];
  if (column) {
    const {name, source} = column.request;
    if ('observations' in column.request) {
      const {observations} = column.request;
      changes.push(['Add column', name], ['Match by', source + ' (' + observations.length + ' values)'],
        ['Source', 'Check the values and any partial periods against the citations.']);
    } else {
      changes.push(["Add column", name + " = " + column.request.expression + " (x = " + source + ")"]);
    }
  }
  const labels: Record<string,string> = { xerr_col:'X error', regression_method:'How to weight points',
    x_transform:'X function',y_transform:'Y function',spline_boundaries:'Spline regions',
    outlier_iqr_multiplier:'Outlier distance (IQR)', confidence_band:'Confidence band for the mean',
    prediction_band:'Prediction band for a new point', y_cols:'Additional Y series', yerr_col:'Y error', x_col:'X', y_col:'Y',
    visible_series:'Visible series', fit_model:'Fit', graph_type:'Chart type', histogram_bins:'Number of bins', histogram_percent:'Percent per series', force_fit_point:'Require point',
    title:'Graph title', x_label:'X-axis title', y_label:'Y-axis title', fit_label:'Fit label', degree:'Degree / terms' };
  for (const [key, value] of Object.entries(edits)) {
    if (key === 'plot_code') {
      changes.push(['Graph code',String(value) || 'Remove custom code']);
      continue;
    }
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
  if (interpretRequest(text)) return true;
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
  if (!existing || file || ['undo','redo','local'].includes(base)) return base;
  if (base==='ask' && richExplanation.test(text)
      && !needsMeasurements(text,base,file)) return base;
  if (base === 'research') {
    // The same statistic may be a general science question or a request about this plot.
    if (/\b(?:research|search|sources?|references?|citations?|look up|literature|published|papers?)\b/i.test(text)) return base;
    const measured = /^(?:what(?:'s| is| are)|calculate|find|estimate|compute) (?:the |its )?(?:slope|gradient|intercept|mean|median|standard deviation|correlation|r squared|r²|p[- ]?value)(?: (?:of|for|in|on) (?:x|y|this (?:fit|graph|series|line|plot|table)))?[ ?.!]*$/i;
    return measured.test(text.trim()) || /\b(?:these|both|the two|selected|visible) (?:series|columns|groups|measurements|curves|samples|datasets)\b/i.test(text) ? 'agent' : base;
  }
  if (needsMeasurements(text,base,file)) return 'agent';
  // Unmatched requests can still describe a goal or correct a previous proposal.
  // Do not send a table for support, tutorials or settings-only edits.
  if (base === 'ask' && text.trim() &&
      !/^(?:hi|hey|hello|thanks|thank you|good (?:morning|evening))[.! ]*$/i.test(text.trim()) &&
      !/^(?:how (?:do|can|should|would) i|where|which button|what is a|show me how)\b/i.test(text.trim()) &&
      !/\b(?:password|sign[- ]?in|pairing code|log[- ]?in|billing|offline mode|internet|connection|connectivity|network)\b/i.test(text)) return 'agent';
  return base;
}

type ReportProgress = (message: string, detail?: string, research?: Reply, site?: string) => void;

// A response can end in an error after the first milestone was sent. Only the
// terminal record carries the result; never treat partial progress as success.
async function readAssistantResponse(response: Response, progress?: ReportProgress) {
  if (!response.body || !response.headers.get('Content-Type')?.startsWith('application/x-ndjson')) return response;
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let pending = '';
  try {
    while (true) {
      const {value, done} = await reader.read();
      pending += decoder.decode(value, {stream: !done});
      const lines = pending.split('\n');
      pending = lines.pop()!;
      for (const line of lines) {
        if (!line.trim()) continue;
        const event = JSON.parse(line);
        if (typeof event.progress === 'string') {
          const detail = typeof event.detail === 'string' ? event.detail : '';
          const finding = event.research;
          if (typeof finding?.answer === 'string' && Array.isArray(finding.sources) && finding.sources.length) {
            progress?.(event.progress, detail, {answer:finding.answer, sources:finding.sources,
              generated:true, usedModel:finding.usedModel});
          } else progress?.(event.progress, detail, undefined, typeof event.site === 'string' ? event.site : undefined);
        } else if (Number.isInteger(event.status) && event.result && typeof event.result === 'object') {
          return Response.json(event.result, {status: event.status});
        }
      }
      if (done) break;
    }
  } finally {
    reader.releaseLock();
  }
  throw new Error('The connection ended before the answer arrived. Please try again.');
}

export async function askAssistant(mode: Exclude<Mode, 'local'>, question: string, turns: Turn[],
  local: Answer, file: File | null, share: boolean, sid: string | undefined,
  intent: Exclude<Intent, 'local'>, signal: AbortSignal, progress?: ReportProgress, preset?: Preset, approve?: Approve,
  connection?:string, fast=false, compareTable=false): Promise<Reply> {
  const declined: Reply = {answer:'No changes applied.'};
  const stale: Reply = {answer:'The workspace changed. Request a fresh proposal.'};
  const plot = window.figurecheckPlot;
  const web = intent === 'research';
  const appending = !!(sid && plot && file && !readOnlyQuestion(question) && intent==='plot' && appendIntent(question));
  // A checked preference alone never authorizes table use on a public search.
  const compare = web && compareTable && share && !!sid && !file;
  const current = sid && (!web || compare) && !file ? sid : undefined;
  if (file || !current) share = false;
  const previous = turns.at(-1)?.reply;
  if (intent==='undo' && previous?.undoReceipt) return undoProject(previous.undoReceipt,signal,approve);
  if (intent==='undo' && previous?.undoCells && window.figurecheckCells) {
    if(!await approve?.({title:'Undo this spreadsheet edit?',changes:[['Last change',previous.answer]]})) return declined;
    if(signal.aborted)return declined;
    await window.figurecheckCells.undo(previous.undoCells);
    return {answer:'Restored the previous cell values.',applied:true,showTable:true};
  }
  const rows = !file && !readOnlyQuestion(question) && typedRows(question);
  const cell = !file && !readOnlyQuestion(question) && typedCell(question);
  if (sid && plot && (rows || cell)) {
    const localState=await plot.prepare(false);
    if (rows) return appendReadings({...rows,source:'typed'}, localState.stamp, signal, approve);
    if(cell && window.figurecheckCells) {
      const edits=await window.figurecheckCells.preview(cell);
      if(signal.aborted || plot.stamp()!==localState.stamp)return stale;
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
  const prepared = sid && plot && (current || appending || !!file) ? await plot.prepare(share) : undefined;
  const initialStamp = web ? plot?.stamp() : undefined;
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
  if (!connection && progress) headers.Accept = 'application/x-ndjson';
  let findings: Reply | undefined;
  const onProgress: ReportProgress = (message, detail, research, site) => {
    if (web && research) {
      findings = research;
      progress?.(message, detail, research);
    } else if (web && site) progress?.(message, detail, undefined, site);
    else progress?.(message, detail);
  };
  const interrupted = () => ({...findings!, warning:'The graph could not finish. Your research is below. No changes made.'});
  let response: Response;
  try {
    response = await readAssistantResponse(await fetch(connection ? '/offline/ai' : '/help/ask', {
      method: 'POST', headers, signal,
      body: JSON.stringify({ mode, question, intent:compare ? 'research_table' : intent, preset, ...(fast && {fast:true}),
        history: file ? conversation(turns.filter(t => t.attachmentId === attachmentId(file)), false, true)
          : conversation(turns, web, share && !web),
        ...(connection && {connection, online:true}),
        ...(share && current && {consent:true}),
        ...(appending && {destination:'append'}),
        ...((!web || compare) && {
          lesson: intent === 'ask' && !turns.length ? local.lesson : undefined, file: upload, workspace: current, table: share ? current : undefined,
          settings: share && current && prepared ? JSON.stringify(prepared.settings) : undefined, state: share ? prepared?.state : undefined,
          startup: startup ? JSON.stringify(Object.fromEntries(['workspace_mode','language','theme'].map(k=>[k,startup.get(k)]))) : undefined,
        }) }),
    }), onProgress);
  } catch (error) {
    if (findings && !signal.aborted) return interrupted();
    throw error;
  }
  if (findings && !response.ok) return interrupted();
  if (response.status === 401 && !connection) return signIn;
  if (response.status === 401 && connection) {
    window.dispatchEvent(new Event('figurecheck-disconnect'));
    return {answer:"This connection expired. Reconnect to use AI, or continue with built-in help."};
  }
  if (response.status === 429) {
    const problem = await response.json().catch(() => null);
    return { answer: problem?.error || 'FigureCheck is limiting requests. Please try again later.',
      warning: 'No changes made.', clarify: true };
  }
  if (response.status >= 500) {
    if (web) {
      const problem = await response.json().catch(() => ({}));
      return {answer: problem?.error || (response.status === 504 ? 'The web search timed out. Please try again.' :
        'The research service did not return an answer. Please try again.'),
        ...(['luna','terra','sol','sol_xhigh','astra'].includes(problem?.attemptedModel) &&
          {attemptedModel:problem.attemptedModel}),
        warning:'No changes made.', clarify:true};
    }
    return file ? {answer:'I couldn’t read your attachment online. Retry or open the data file directly.', warning:'No changes made.'}
      : {answer:'Online AI is unavailable. Please try again.', warning:'No changes made.'};
  }
  const data = await response.json();
  if (!response.ok || typeof data.answer !== 'string') {
    return { answer: data.error || 'Could not get a response. Please try again. No changes were made.', clarify: !!file };
  }
  if (data.needsWeb === true && !web) return {answer:data.answer,needsWeb:true};
  const reply: Reply = { answer: data.answer, generated: data.mode !== 'local', warning: data.warning, sources: data.sources,
    ...(data.clarify && {clarify:true}),
    ...(fast && {tier:data.tier === 'fast' ? 'Fast' : data.tier === 'default' ? 'Standard' : 'Fast requested'}) };
  if (['sol','sol_xhigh','luna','terra','astra','local'].includes(data.mode)) reply.usedModel = data.mode;
  if (appending && prepared && plot) {
    if(!data.readings)return {answer:'I could not read a complete table. Please check the headings and values.'};
    if(signal.aborted || plot.stamp()!==prepared.stamp)return stale;
    const imported=await appendReadings(data.readings,prepared.stamp,signal,approve);
    return {...imported,generated:reply.generated,usedModel:reply.usedModel,tier:reply.tier};
  }
  const proposeFigure = async (edits:PlotEdits):Promise<Reply> => {
    if (!prepared || !plot) return stale;
    const source=new URLSearchParams(prepared.state);
    const y=edits.y_col || source.get('y_col'), x=edits.x_col || source.get('x_col');
    const fallback=y && x ? y+' vs '+x : 'New figure';
    const title=String(edits.title || '').trim();
    const name=(title && title!==question.trim() ? title : fallback).slice(0,95);
    if(!await approve?.({title:'Add a figure to this project?',
      renderPreview: edits.plot_code && plot.preview ? (_,signal)=>plot.preview!(edits,prepared.revision,signal) : undefined,
      changes:[
      ['New figure',name],['Data','Same measurements. Keep the current graph.'],...previewEdits(edits).changes.filter(([k])=>k!=='Graph title')]}))return declined;
    if(signal.aborted || prepared?.stamp!==plot?.stamp())return stale;
    return {...await addFigure(edits,name,signal), generated:reply.generated,usedModel:reply.usedModel,tier:reply.tier};
  };
  const overlay = compare && data.sources?.length && data.agent?.column?.request?.observations;
  if ((intent === 'agent' || overlay) && data.agent && prepared && plot) {
    if (signal.aborted || prepared.stamp !== plot.stamp()) return overlay ? {...reply, warning:stale.answer} : stale;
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
    if (report.figureSet) {
      progress?.('Checking each figure...');
      const batch = await addFigures(report.figureSet,prepared.stamp,signal,approve);
      return {...batch,generated:reply.generated,usedModel:reply.usedModel,tier:reply.tier};
    }
    const separate = !overlay && (report.newFigure ?? newFigureIntent(question));
    if(separate && (report.cells || column)){
      return {answer:'Review the data change separately, then ask for a new figure. Nothing changed.'};
    }
    if (separate && !report.cells && !column && (report.newFigure || Object.keys(report.edits??{}).length ||
        /\b(?:copy|duplicate|identical|same)\b/i.test(question))) {
      return proposeFigure(report.edits ?? {});
    }
    if (column || (report.edits && Object.keys(report.edits).length)) {
      const proposal = previewEdits(report.edits ?? {},column);
      if (overlay) {
        proposal.title = 'Add this series to the current graph?';
        proposal.research = reply;
        proposal.sources = reply.sources;
      }
      if (plot.preview) proposal.renderPreview = (_, abort) =>
        plot.preview!(report.edits ?? {}, prepared.revision, abort, report.plotted, column);
      if (report.export) proposal.changes.push(['Download option',report.export+' after applying']);
      if (!await approve?.(proposal)) return overlay ? {...reply, agent:undefined, outcome:declined.answer} : declined;
      if (signal.aborted || prepared.stamp !== plot.stamp()) return overlay ? {...reply, agent:undefined, warning:stale.answer} : stale;
      progress?.(column && !overlay ? 'Checking the calculation and graph...' : 'Verifying the updated figure...');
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
          const plotted = 'Plotted ' + names.length + ' series together: ' + names.join(', ') + '.';
          if (!overlay) reply.answer = plotted;
          evidence.push(plotted);
        }
        reply.applied = true;
        if (overlay && typeof data.publicAnswer === 'string') reply.publicAnswer = data.publicAnswer;
        evidence.push('Applied settings: ' + JSON.stringify(report.edits));
      } catch (error) {
        if (!overlay) reply.answer = 'I could not update the figure.';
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
      const proposal = previewEdits(data.edits);
      if (plot.preview) proposal.renderPreview = (_, abort) => plot.preview!(data.edits, prepared.revision, abort);
      if (!await approve?.(proposal)) return declined;
      if (signal.aborted || prepared.stamp !== plot.stamp()) return stale;
      await plot.apply(data.edits, prepared.revision, signal);
      reply.applied = true;
      reply.outcome = 'Applied settings: ' + JSON.stringify(data.edits);
    } catch (error) {
      reply.warning = 'No changes applied. ' + (error instanceof Error ? error.message : 'Please try again.');
    }
  } else if ((intent === 'plot' || intent === 'agent' || web) && !readOnlyQuestion(question) &&
      ((!current && intent === 'plot') || data.graph?.source === 'Theoretical curve' ||
       (web && data.graph?.source === 'Web research' && data.readings && data.sources?.length)) &&
      (/^\/(?:app)?\?sid=[a-f0-9]{32}&/.test(data.graph?.url) ||
        (/^\/app\?view=[a-zA-Z0-9_-]{20}$/.test(data.graph?.url) && /^[a-f0-9]{32}$/.test(data.graph.workspace)))) {
    if (prepared && plot && prepared.stamp !== plot.stamp()) {
      return web ? {...reply, warning:stale.answer} : stale;
    }
    if (web && plot && !prepared) {
      try {
        if (!await plot.prepare(false) || initialStamp !== plot.stamp()) return {...reply, warning:stale.answer};
      } catch {
        return {...reply, warning:'Save your current work before opening a new graph.'};
      }
    }
    if (!signal.aborted && (web || !plot || prepared || await plot.prepare(false))) {
      const graph = data.graph as NonNullable<Reply['graph']>;
      const { source, title, rows, domain, x, y, ys, errors, missing } = graph;
      const batch=graph.figures?.length ? describeFigures(graph.figures,graph.workspace || new URL(graph.url,location.origin).searchParams.get('sid')!) : null;
      const horizontal = graph.kind === 'Bar' || graph.kind === 'Stacked bar';
      const distribution = ['Box plot','Violin plot','Histogram'].includes(graph.kind || '');
      const changes:[string,string][] = batch ? [['Table',source+' · '+rows+' rows shared across all figures'], ...batch.changes] :
        [['Source',source],['Graph',title],['Rows',String(rows)]];
      if (!batch) {
        if (!distribution) changes.push([horizontal ? 'Vertical labels' : 'Horizontal (X)', x || 'x']);
        changes.push([distribution ? 'Measurements' : horizontal ? 'Horizontal values' : 'Vertical (Y)', ys?.join(', ') || y || 'y']);
      }
      if (graph.coverage) changes.unshift(['Coverage', graph.coverage]);
      if ((graph.branches ?? 0) > 1) changes.push(['Curve', graph.branches+' separate branches']);
      if (graph.calculation) changes.push(['Calculation', graph.calculation]);
      if (graph.group) changes.push(['Group by', graph.group]);
      if (!batch) {
        for (const [col,err] of Object.entries(errors || {})) changes.push([col + ' error',err]);
        if (graph.fit && graph.fit !== 'None') changes.push(['Fit',graph.fit]);
      }
      for (const [col,count] of Object.entries(missing || {})) changes.push([col,count + ' incomplete rows not drawn']);
      for (const [col,count] of Object.entries(graph.missingErrors || {})) changes.push([col,count + ' missing error sizes; points kept']);
      if (web && source === 'Web research') changes.push(['Check','Verify the values and date range against the cited sources.']);
      if (data.readings) changes.push(...readingLines(data.readings));
      if (!await approve?.({title:batch ? 'Open '+batch.previews.length+' figures in one project?' : 'Open a new editable graph?',
        changes, sources:data.sources, previews:batch?.previews, research:web && reply.sources?.length ? reply : undefined,
        applyLabel:batch ? 'Open '+batch.previews.length+' figures' : undefined,
        preview:batch ? undefined : graph.url.replace(/^\/(app)?\?/, '/plot?')})) return web ? {...reply, outcome:declined.answer} : declined;
      if (signal.aborted || (plot && (prepared?.stamp ?? initialStamp) !== plot.stamp()))
        return web ? {...reply, warning:stale.answer} : stale;
      reply.graph = graph;
      reply.openedGraph = true;
      if (batch) reply.figureCount=batch.previews.length;
      reply.outcome = (batch ? 'Opened '+batch.previews.length+' separate figures: ' : web ? 'Opened editable graph: ' : '') + source + ': ' + title +
        (domain ? ' (x = ' + domain.join(' to ') + ')' : '') + ', ' + rows + ' rows. X: ' + x + '. Y: ' + (ys?.join(', ') || y) + '.';
    }
  }
  return reply;
}
