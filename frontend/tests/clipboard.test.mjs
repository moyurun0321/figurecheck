import assert from 'node:assert/strict';
import test from 'node:test';
import { build } from 'esbuild';
import { Window } from 'happy-dom';

const source = await build({entryPoints:['src/clipboard.ts'], format:'iife',
  globalName:'clipboard', bundle:true, write:false});
function heading(t) {
  const window = new Window();
  t.after(()=>window.happyDOM.close());
  const {clipboardBlock,tableHeadings} = window.eval(source.outputFiles[0].text + '\nclipboard;');
  return text=>tableHeadings(clipboardBlock(text).rows)?.join('|') ?? null;
}

test('paste detects headers above numeric data and formulas, including gaps or mixed labels', t=>{
  const detect=heading(t);
  assert.equal(detect('\uFEFFRank\tCode\tTheory\tAward\r\n1\tUSA\t246\tGold\r\n'),'Rank|Code|Theory|Award');
  assert.equal(detect('Name,"Value, corrected"\nNorth,8\nSouth,5'),'Name|Value, corrected');
  assert.equal(detect('Time\t\tX\tX\n5\t12\t2\t3'),'Time||X|X');
  assert.equal(detect('Value\tSquare\n\t\n4\t=A2^2'),'Value|Square');
  assert.equal(detect('Trial\n=RAND()\n=RAND()'),'Trial');
});

test('paste never consumes a first row of readings, formulas or uncertain labels', t=>{
  const detect=heading(t);
  for (const item of ['1','0','-2.3','3.5e4','12.0%','1,240','N/A','#N/A','12/18/2026',
    '2026-12-18','true','=SUM(A1:A5)','-']) {
    assert.equal(detect('North\t'+item+'\nSouth\t7'),null,item);
  }
  assert.equal(detect('Gold\nSilver\nBronze'),null);
  assert.equal(detect('Time\tDistance'),null);
});
