import type { Approve, Reply, Turn } from './assistant';

type Task = 'pdf' | 'publish' | 'errors' | 'publish-errors' | 'pdf-errors' | 'clarify' | 'status';
const clarify = 'Do you want the uncertainty bars, a PDF, or both?';
const errorWords = /\b(?:uncertaint(?:y|ies)|error[ -]?bars?|[xy][ -]?errors?)\b/i;
const publication = /\bpublication(?:[ -]ready)?\b/i;
const pdf = /\bpdf\b/i;
const follow = /^(?:(?:yes|ok(?:ay)?|sure)[, ]+)?(?:(?:can|could|would) you |please )?(?:do (?:that|it|this)|go ahead|yes|please do|apply (?:it|that))(?: please)?$/;

function normalized(input:string) {
  return input.toLowerCase().trim().replace(/[.?!]+$/, '').replace(/\s+/g, ' ');
}

// Only short, explicit requests belong here. Leave multi-step analysis and how-to questions alone.
export function figureTask(text:string, previous?:Turn): Task | undefined {
  const q = normalized(text);
  if (q.length>320) return;
  if (previous && /^(?:why (?:did nothing change|didn['’]t (?:it|that|anything) (?:work|change)|was nothing changed)|did you do (?:that|it))$/.test(q)) return 'status';
  if (previous && follow.test(q)) {
    const last = previous.reply;
    if (last.agent?.export==='PDF' && !last.warning) return 'pdf';
    if (last.applied || last.warning || last.signIn || last.sources) return;
    const request = previous.question + ' ' + last.answer;
    const bars = errorWords.test(request) && /\b(?:show|add|display|plot|include|set|use)\b/i.test(last.answer);
    if (bars && pdf.test(request)) return 'clarify';
    if (bars) return 'errors';
    if (pdf.test(request) && /\b(?:download|prepare|export|save|make)\b/i.test(request)) {
      return publication.test(request) ? 'publish' : 'pdf';
    }
    return;
  }
  const command = q.replace(/\buncertainty[ -]bars?\b/g,'error bars').replace(/^(?:(?:please|can you|could you|would you|also|now|then|i want|i need|just)[, ]+)+/, '')
    .replace(/[,]? please$/, '');
  if (/^(?:[xy] )?error bars?$/.test(command)) return 'errors';
  if (previous && /^(?:(?:no|as in|i meant|i mean|just|the)[, ]+)*(?:[xy] )?(?:uncertaint(?:y|ies)|error[ -]?bars?)$/.test(command)) return 'errors';
  if (previous?.reply.answer===clarify && /^(?:both|do both)$/.test(command)) return 'publish-errors';
  const isPdf = (value:string) => /^(?:(?:make|prepare|create|generate|give me|download|export|save|get|print|produce) )?(?:(?:this|it|my|current|the|a|as|to|in|plot|graph|figure|chart|of|for|me|publication(?:[ -]ready)?|quality|high|ready) )*pdf(?: (?:file|version|of|for|the|my|this|graph|plot|figure|chart|current|publication|please))*$/.test(value);
  const bars = (value:string) => /^(?:add|show|apply|display|include|draw|plot|use|set|put|turn on) (?:[a-z -]+ )?(?:uncertaint(?:y|ies)|error[ -]?bars?|[xy] errors?)(?: (?:on|for|to) (?:the |my |this )?(?:plot|chart|graph|figure|[xy](?: axis)?|[a-z][a-z -]*))?$/.test(value)
    && !/\b(?:no|not|never|remove|standard|calculate|propagate|fit|gradient|estimate|confidence|mean|without|hide|column|and|compare|prediction|relative|percent|combined)\b/.test(value);
  if (isPdf(command)) return publication.test(command) ? 'publish' : 'pdf';
  const parts=command.split(/ (?:with|and then|and|then) /);
  if (parts.length===2 && ((isPdf(parts[0]) && bars('show '+parts[1])) || (bars(parts[0]) && isPdf(parts[1])))) {
    return publication.test(command) ? 'publish-errors' : 'pdf-errors';
  }
  if (parts.length===1 && bars(command)) return 'errors';
}

const errorLabel = /\b(?:err(?:ors?)?|unc(?:ertaint(?:y|ies))?|sigma|sd|sem|std|stdev)\b|[±σ]|^[xy](?:err|unc)$/i;
const words = (text:string) => text.toLowerCase().replace(/[_-]/g,' ').replace(/\s+/g,' ').trim();
const base = (text:string) => words(text).replace(/\([^)]*\)|\[[^\]]*\]/g,' ')
  .replace(/\b(?:err(?:ors?)?|unc(?:ertaint(?:y|ies))?|sd|sem|std|stdev|sigma|standard deviation|standard error|of|in|the)\b|[±σ]/g,' ')
  .replace(/\s+/g,' ').trim();

export function errorChoice(name:string, numeric:string[], existing:string, hint:string, axis:'x'|'y'='y') {
  const candidates = numeric.filter(col=>errorLabel.test(words(col)));
  const horizontal = axis === 'x';
  const unit = (s:string) => s.match(/(?:\(([^()]+)\)|\[([^\]]+)\])\s*$/)?.slice(1).find(Boolean)?.trim();
  const compatible = (s:string) => !unit(s) || !unit(name) || unit(s)===unit(name);
  const mentioned = candidates.filter(c=>words(hint).includes(words(c)));
  const matched = candidates.filter(c=>compatible(c) && base(name) && base(c)===base(name));
  if (mentioned.length===1 && matched.includes(mentioned[0])) return mentioned[0];
  if (matched.length===1) return matched[0];
  if (existing && candidates.includes(existing) && compatible(existing) && !matched.length) return existing;
  const generic=candidates.filter(c=>horizontal ? /^x ?(?:err(?:or)?|unc(?:ertainty)?|sigma|sd|sem|std|stdev|σ)$/i.test(words(c))
    : /^(?:y ?)?(?:err(?:or)?|unc(?:ertainty)?|sigma|sd|sem|std|stdev|σ)$/i.test(words(c)));
  return candidates.length===1 && generic.length===1 && compatible(generic[0]) ? generic[0] : '';
}

export async function doFigureTask(task:Task, question:string, previous:Turn|undefined,
  signal:AbortSignal, approve:Approve, recentPdf=false):Promise<Reply> {
  const plot=window.figurecheckPlot!;
  if (task==='clarify') return {answer:clarify};
  if (task==='status') {
    const reply=previous!.reply;
    if (reply.warning) return {answer:'The last request failed: '+reply.warning+' Your graph is unchanged.'};
    if (reply.applied) return {answer:'The change was applied to the current graph. Use Undo to reverse it.'};
    if (reply.agent?.export) return {answer:'Exporting a file does not change the graph. Ask for the PDF again to download a fresh copy.'};
    if (reply.signIn) return {answer:reply.answer,signIn:true};
    return {answer:'The last reply did not apply a graph change. Ask me to “show error bars” or “prepare a publication PDF” to preview it.'};
  }
  const ready=await plot.prepare(false);
  const state=new URLSearchParams(ready.state);
  const publish=task.startsWith('publish');
  const errors=task.endsWith('errors');
  const download=task!=='errors' || recentPdf || pdf.test(previous?.question || '');
  const saveOnApply=publish || task==='pdf-errors';
  const edits: Record<string,string> = {};
  const changes: [string,string][]=[];
  if (publish) {
    Object.assign(edits,ready.publication);
    changes.push(['Figure size',edits.width_px+' × '+edits.height_px+' px'],['Text and legend',edits.font_size+' px, automatic legend position']);
  }
  let errorField='', target='';
  let choice;
  if (errors) {
    const q=words(question);
    const x=state.get('x_col') || '';
    const primary=state.get('y_col') || '';
    const active=state.get('analysis_series');
    const series=ready.series || [];
    const mentions=(col:string)=>base(col).length>1 && (' '+q+' ').includes(' '+base(col)+' ');
    const named=series.filter(mentions);
    const horizontal=/\b(?:x|horizontal)(?: axis)? (?:error|uncertaint)|\b(?:on|for) x\b/.test(q) ||
      (!named.length && mentions(x) && !/\b(?:y|vertical)\b/.test(q));
    const selected=active?.startsWith('[') ? JSON.parse(active)[0] : primary;
    target=horizontal ? x : named.length===1 ? named[0] : selected;
    if (!target || (!horizontal && (!series.includes(target) || named.length>1))) {
      return {answer:'Which series should get error bars? Choose a visible series in Fit, then ask again.'};
    }
    errorField=horizontal?'xerr_col':target===primary?'yerr_col':'yerr_for:'+target;
    const columns=(ready.columns || []).filter(col=>col!==x && col!==primary && !state.getAll('y_cols').includes(col));
    if (!columns.length) return {answer:'No separate numeric uncertainty column is available. Add a column of error sizes, then ask again. I won’t invent measurements.'};
    const hint=question+' '+(previous?.reply.answer || '');
    const value=errorChoice(target,columns,state.get(errorField)||'',hint,horizontal?'x':'y');
    choice={label:'Error sizes for '+target,options:columns,value};
    changes.push(['Bars',horizontal?'Horizontal (X), all series':'Vertical (Y)'],['Values','Use error sizes, not measurements.']);
    edits.graph_type='Error bar';
  }
  if (download) changes.push(['Export',saveOnApply?'Download as PDF':'Updated PDF available']);
  if (Object.keys(edits).length) {
    const renderPreview=plot.preview ? (column:string, abort:AbortSignal) =>
      plot.preview!(errors ? {...edits,[errorField]:column} : edits,ready.revision,abort,
        errors && errorField!=='xerr_col' ? [target] : []) : undefined;
    if (!await approve({title:publish?'Prepare a publication PDF?':'Show uncertainty bars?',changes,choice,renderPreview,
        applyLabel:saveOnApply?'Apply & download PDF':'Apply'})) {
      return {answer:'No changes applied.'};
    }
    if (signal.aborted || plot.stamp()!==ready.stamp) return {answer:'The figure changed. Ask again to review the latest version.'};
    if (choice) {
      if (!choice.options.includes(choice.value)) return {answer:'Select a valid error column. No changes applied.'};
      edits[errorField]=choice.value;
    }
    await plot.apply(edits,ready.revision,signal,[],errors && errorField!=='xerr_col'?[target]:[]);
  }
  const applied=Object.keys(edits).length>0;
  const message=choice?'Error bars for '+target+' use '+choice.value+'. ':'';
  const agent={steps:[],edits,export:download?'PDF':''};
  if (saveOnApply && !signal.aborted) {
    try {
      await plot.download('PDF');
      return {answer:message+'The PDF download started.',applied,agent,downloaded:true};
    } catch {
      return {answer:message+'The graph was updated, but the PDF could not download. Choose Download PDF to retry.',applied,agent};
    }
  }
  return {answer:message+(download?'Choose Download PDF to save the current figure.':''),applied,agent};
}
