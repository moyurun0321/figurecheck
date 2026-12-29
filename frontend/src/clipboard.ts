import Papa from 'papaparse';

type Block = { rows: string[][]; delimiter: ',' | '\t' | '' };

// A label above measurements is evidence of a header. Text alone (e.g. a list of
// names), a date, or a first row that already contains measurements is not.
export function tableHeadings(rows:string[][]):string[] | null {
  if (rows.length < 2) return null;
  const first = rows[0].map(s=>s.trim());
  const width = rows.reduce((n,row)=>Math.max(n,row.length),0);
  while (first.length < width) first.push('');
  const numeric = (s:string)=>s!=='' && Number.isFinite(Number(s));
  const data = (s:string)=>numeric(s) || /^[=']|^(?:n\/?a|nan|null|true|false|#n\/a|[-–—])$/i.test(s) ||
    /^[+-]?(?:\d[\d.,\s]*%?|\d{1,4}[-/:]\d{1,2}(?:[-/:]\d{1,4})?(?:\s.*)?)$/.test(s);
  if (first.some(data)) return null;
  const sample = rows.slice(1,21);
  if (!first.some((label,c)=>label && sample.some(row=>{
    const value = row[c]?.trim() || '';
    return numeric(value) || value.startsWith('=');
  }))) return null;
  return first;
}

export function clipboardBlock(text:string):Block {
  const source = text.replace(/^\uFEFF/, '').replace(/\r\n?/g,'\n').replace(/\n$/, '');
  const lines = source.split('\n');
  const single = ():Block => ({ rows: lines.map(l=>[l]), delimiter:'' });
  if (!source.includes('\t') && (!source.includes(',') || source.trimStart().startsWith('='))) return single();
  const delimiter = source.includes('\t') ? '\t' : ',';
  const parsed = Papa.parse<string[]>(source,{delimiter, newline:'\n', dynamicTyping:false});
  if (parsed.errors.length) return single();
  const rows = parsed.data;
  if (delimiter === ',') {
    // Commas in prose, formula arguments or one formatted value do not make it a CSV.
    if (!rows.length || rows[0].length < 2 || rows.some(r=>r.length!==rows[0].length) ||
        (rows.length===1 && (!rows[0].every(s=>s.trim() && Number.isFinite(Number(s))) ||
          /^[+-]?\d{1,3}(?:,\d{3})+(\.\d+)?$/.test(source)))) return single();
  }
  return {rows, delimiter};
}

declare global {
  interface Window {
    figurecheckClipboard?:typeof clipboardBlock;
    figurecheckHeadings?:typeof tableHeadings;
  }
}
