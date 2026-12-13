import Papa from 'papaparse';

type Block = { rows: string[][]; delimiter: ',' | '\t' | '' };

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
  interface Window { figurecheckClipboard?:typeof clipboardBlock }
}
