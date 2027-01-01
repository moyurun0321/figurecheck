import React, {useId, useLayoutEffect, useRef, useState} from 'react';
import type {Token, Tokens} from 'marked';
import type {Reply} from './assistant';

type Tools = typeof import('./answerTools');
type Copy = React.ComponentType<{label:string;value:()=>string}>;
let loaded: Promise<Tools> | undefined;

function Formula({text, display, tools}: {text:string;display:boolean;tools:Tools}) {
  const ref = useRef<HTMLSpanElement>(null);
  useLayoutEffect(()=>{
    const el=ref.current!;
    try {tools.typeset(el,text,display);}
    catch {el.textContent=text;}
  },[text,display,tools]);
  return <span className={display?'answer-formula display':'answer-formula'} ref={ref}/>;
}

function Diagram({source,tools}: {source:string;tools:Tools}) {
  const arrow = 'arrow'+useId().replace(/\W/g,'');
  let drawing;
  try { drawing = tools.diagram(source); } catch { /* Show the original text instead. */ }
  if (!drawing) return <pre>{source}</pre>;
  const {width,height,nodes,edges}=drawing;
  return <div className="answer-scroll" tabIndex={0}>
    <svg className="answer-diagram" role="img" aria-label={source} viewBox={'0 0 '+width+' '+height}
      width={width} height={height} style={{minWidth:width*.84}}>
      <defs><marker id={arrow} markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto">
        <path d="M0 0L6 3L0 6Z" fill="var(--accent)"/></marker></defs>
      {edges.map((e,i)=><g key={i}>
        <polyline fill="none" stroke="var(--accent)" strokeWidth={1.6} strokeLinejoin="round"
          markerEnd={'url(#'+arrow+')'} points={e.points.map(p=>p.x+','+p.y).join(' ')}/>
        {e.label && <text x={e.x} y={e.y+4} className="edge-label">{e.label}</text>}
      </g>)}
      {nodes.map((n,i)=><g key={i} transform={'translate('+n.x+','+n.y+')'}>
        <rect x={-n.width/2} y={-n.height/2} width={n.width} height={n.height} rx={7}
          stroke="var(--line-strong)" fill={i===0?'var(--accent-soft)':'var(--panel)'}/>
        {n.lines.map((line,j)=><text key={j} y={5+18*(j-(n.lines.length-1)/2)}>{line}</text>)}
      </g>)}
    </svg>
  </div>;
}

function cited(text:string, sources:Reply['sources']) {
  if (!sources?.length) return text;
  return text.split(/(\[\d+\])/).map((part,i)=>{
    if (i%2===0) return part;
    const source=sources[Number(part.slice(1,-1))-1];
    if (!source || !/^https?:\/\//i.test(source.url)) return part;
    try {
      return <a className="help-cite" key={i} href={source.url} target="_blank" rel="noopener noreferrer"
        title={source.title} aria-label={source.title}>{part} {new URL(source.url).hostname.replace(/^www\./, '')}</a>;
    } catch {return part;}
  });
}

// Render a small allowlist of tokens as React nodes. No generated HTML, image requests or arbitrary links.
export const AnswerText = React.memo(function AnswerText({reply,CopyButton}:{reply:Reply;CopyButton:Copy}) {
  const rich = /[|*_$#\x60]|\\[([]|^(?:[-+>]|\d+\.) /m.test(reply.answer);
  const [tools,setTools] = useState<Tools>();
  useLayoutEffect(()=>{
    if (!rich) return;
    let active=true;
    const script=document.querySelector<HTMLScriptElement>('script[src*="/static/glass/glass.js"]');
    const url='/static/glass/answer-tools.js'+(script ? new URL(script.src).search : '');
    loaded ??= import(url);
    loaded.then(t=>{if (active) setTools(t);}).catch(()=>{loaded=undefined;});
    return ()=>{active=false;};
  },[rich]);
  const plain=<p>{cited(reply.answer,reply.sources)}</p>;
  if (!rich || !tools || reply.answer.length>100000) return plain;
  const render = (tokens:Token[],depth=0):React.ReactNode => tokens.map((token,i)=>{
    if (depth>18) return token.raw;
    const nested = () => 'tokens' in token && token.tokens ? render(token.tokens,depth+1)
      : cited('text' in token ? token.text : token.raw,reply.sources);
    switch(token.type) {
      case 'space': return null;
      case 'br': return <br key={i}/>;
      case 'hr': return <hr key={i}/>;
      case 'heading': return <h4 key={i}>{nested()}</h4>;
      case 'paragraph': return <p key={i}>{nested()}</p>;
      case 'strong': return <strong key={i}>{nested()}</strong>;
      case 'em': return <em key={i}>{nested()}</em>;
      case 'del': return <del key={i}>{nested()}</del>;
      case 'codespan': return <code key={i}>{token.text}</code>;
      case 'formula': return <Formula key={i} tools={tools} text={token.text} display={token.display}/>;
      case 'blockquote': return <blockquote key={i}>{nested()}</blockquote>;
      case 'list': {
        const tag = token.ordered ? 'ol' : 'ul';
        return React.createElement(tag,{key:i,start:token.start||undefined},token.items.map((item:Tokens.ListItem,j:number)=>
          <li key={j}>{render(item.tokens,depth+1)}</li>));
      }
      case 'table': {
        const table=token as Tokens.Table;
        const asText=()=>[table.header,...table.rows].map(row=>row.map(c=>c.text).join('\t')).join('\n');
        return <div key={i} className="answer-block">
          <div className="answer-scroll" tabIndex={0}><table><thead><tr>
            {table.header.map((c,j)=><th key={j} scope="col" data-align={table.align[j]}>{render(c.tokens,depth+1)}</th>)}
          </tr></thead><tbody>{table.rows.map((row,j)=><tr key={j}>
            {row.map((c,k)=><td key={k} data-align={table.align[k]}>{render(c.tokens,depth+1)}</td>)}
          </tr>)}</tbody></table></div>
          <CopyButton label="Copy table" value={asText}/>
        </div>;
      }
      case 'code': {
        const language=token.lang?.trim().toLowerCase();
        if (language==='mermaid' || language==='diagram') return <Diagram key={i} tools={tools} source={token.text}/>;
        if (/^(?:latex|tex|math)$/.test(language ?? '') && token.text.length<=2048)
          return <Formula key={i} tools={tools} text={token.text} display/>;
        return <div className="answer-block" key={i}><pre><code>{token.text}</code></pre>
          {window.figurecheckPlot && /^(?:python|py|figurecheck)?$/.test(language ?? '') && /^\s*ax\./m.test(token.text)
            && !/^\s*(?:import|from)\s/m.test(token.text) && <button type="button" className="open-graph-code"
              onClick={()=>document.dispatchEvent(new CustomEvent("figurecheck-code",{detail:{source:token.text}}))}>Open in editor</button>}
          <CopyButton label="Copy code" value={()=>token.text}/></div>;
      }
      case 'html': case 'image': return token.raw;
      default: return <React.Fragment key={i}>{nested()}</React.Fragment>;
    }
  });
  try {return <div className="answer-rich">{render(tools.tokenize(reply.answer))}</div>;}
  catch {return plain;}
});
