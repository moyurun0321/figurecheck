import { Marked, type Token } from 'marked';
import katex from 'katex';
import 'katex/contrib/mhchem';
import { Graph, layout, type Point } from '@dagrejs/dagre';

// Keep formulas intact before Markdown consumes escapes, subscripts or brackets.
const parser = new Marked({extensions: [{
  name:'formula', level:'inline',
  start: src => src.search(/\\[\[(]|\$/),
  tokenizer(src) {
    const found = /^(?:\\\[([\s\S]+?)\\\]|\$\$([\s\S]+?)\$\$|\\\((.+?)\\\)|\$(?![\s$])([^$\n]+?)(?<!\s)\$(?!\d))/.exec(src);
    if (found && found[0].length <= 2048) return {type:'formula', raw:found[0], display:!!(found[1] || found[2]),
      text:found[1] || found[2] || found[3] || found[4]};
  },
}]});

export function tokenize(text:string):Token[] {
  return parser.lexer(text);
}

export function typeset(element:HTMLElement, text:string, displayMode:boolean) {
  katex.render(text,element,{displayMode, output:'mathml', trust:false, maxSize:8, maxExpand:200,
    strict:'error', throwOnError:true});
}

type Node = {x:number; y:number; width:number; height:number; lines:string[]};
type Edge = {points:Point[]; x:number; y:number; label:string; width:number; height:number};
type Diagram = {width:number; height:number; nodes:Node[]; edges:Edge[]};

// Accept text and connections only. No directives, links, styles, HTML or externally loaded images.
export function diagram(source:string):Diagram | null {
  if (source.length > 4000) return null;
  const lines = source.split(/[;\n]/).map(s=>s.trim()).filter(Boolean);
  const header = /^(?:flowchart|graph) (LR|TD|TB|BT|RL)$/i.exec(lines.shift() || '');
  if (!header || !lines.length || lines.length > 32) return null;
  const graph = new Graph().setGraph({rankdir:header[1].toUpperCase(), marginx:10, marginy:10, nodesep:20, ranksep:32});
  const node = (part:string) => {
    const match = /^(\w{1,32})(?:\[([^\]]{1,86})\]|\((.{1,86})\)|\{([^}]{1,86})\})?$/.exec(part.trim());
    if (!match) throw Error();
    const id = 'n_'+match[1], label = (match[2] || match[3] || match[4] || '').trim().replace(/^"|"$/g,'');
    if (!graph.hasNode(id) || label) {
      const words = (label || match[1]).split(/\s+/);
      const lines:string[] = [];
      const width = (text:string) => Array.from(text).reduce((n,c)=>n+(/[^\x00-\x7f]/.test(c)?15:8),0);
      for (const word of words) {
        const last = lines.at(-1);
        if (last && width(last+' '+word)<=166) lines[lines.length-1] += ' '+word;
        else lines.push(word);
      }
      graph.setNode(id, {width:Math.max(68,...lines.map(s=>width(s)+28)),height:lines.length*18+20,lines});
    }
    return id;
  };
  for (const line of lines) {
    const parts = line.split(/\s*-->\s*(?:\|([^|]{1,24})\|\s*)?/);
    let from = node(parts[0]);
    for(let i=1;i<parts.length;i+=2) {
      const to = node(parts[i+1]), label = parts[i] || '';
      graph.setEdge(from,to,{label,width:label.length*10,height:label?20:0,labelpos:'c'});
      from = to;
    }
    if (graph.nodeCount() > 24 || graph.edgeCount() > 32) return null;
  }
  layout(graph);
  const {width,height} = graph.graph();
  return {width,height,nodes:graph.nodes().map(id=>graph.node(id)),edges:graph.edges().map(e=>graph.edge(e))};
}
