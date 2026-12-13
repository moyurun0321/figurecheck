import assert from 'node:assert/strict';
import test from 'node:test';
import { build } from 'esbuild';
import { Window } from 'happy-dom';

const source = await build({entryPoints:['src/formulaEditor.ts'], format:'iife',
  globalName:'sheetEditor', bundle:true, write:false});
const catalog = {
  AVERAGE:['number1, [number2, ...]', 'Average'], AVERAGEIF:['range, criteria', 'Conditional mean'],
  SUM:['number1, [number2, ...]', 'Add'], IF:['test, yes, no','Choose'], LOG10:['number','Log'],
};
function env(t) {
  const window = new Window();
  t.after(()=>window.happyDOM.close());
  const exports = window.eval(source.outputFiles[0].text + '\nsheetEditor;');
  return {window, document:window.document, ...exports};
}

test('autocomplete tracks the current argument, even with nested and quoted separators', t=>{
  const {expressionAt} = env(t);
  const context = text=>expressionAt(text,text.length,catalog);
  assert.equal(context('=IF(A1,"ab,cd'),null);
  assert.equal(context('text AVE'),null);
  assert.deepEqual([...context('=IF(A1,"a,b(",av').matches],['AVERAGE','AVERAGEIF']);
  assert.equal(context('=IF(A1,SUM(A2,B2),').call.index,2);
  assert.equal(context('=IF(A1,SUM(A2,B2').call.name,'SUM');
  assert.equal(context('=IF(A1,SUM(A2,B2').call.index,1);
  assert.equal(context('=A1+').acceptsCell,true);
  assert.equal(context('=SUM(A1)').acceptsCell,false);
});

test('copy and fill move only unlocked coordinates, not quoted names or LOG10',t=>{
  const {shiftReferences,lockReference} = env(t);
  assert.equal(shiftReferences('=IF(A1="C2",LOG10(Z9)+$A2+C$1+$B$2,SUM(A:$B))',1,2),
    '=IF(C2="C2",LOG10(AB10)+$A3+E$1+$B$2,SUM(C:$B))');
  assert.equal(shiftReferences('=A1+$C$2',-1,0),'=#REF!+$C$2');
  assert.equal(shiftReferences('=AVERAGE(B2:C3)',-1,2),'=AVERAGE(D1:E2)');
  assert.equal(shiftReferences('A1',4,2),'A1');
  assert.equal(shiftReferences('=SUM(2:3,$4:5,F:G)',3,1),'=SUM(5:6,$4:8,G:H)');
  assert.equal(lockReference('2:3'),'$2:$3');
  let ref = 'A1:B3';
  for(const target of ['$A$1:$B$3','A$1:B$3','$A1:$B3','A1:B3']) {
    ref=lockReference(ref);
    assert.equal(ref,target);
  }
});

test('function picker and keyboard suggestions stay inside the current formula transaction',t=>{
  const {window,document,installFormulaEditor} = env(t);
  document.body.innerHTML='<div class="table-editor"><button class="formula-list">fx</button>'+
    '<input id="sheet-formula-input"><table><tbody><tr><td></td>'+
    '<td class="sheet-cell"><input data-sheet-row="0" data-sheet-column="0" data-sheet-cell></td>'+
    '<td class="sheet-cell sheet-cell-selected"><input data-sheet-row="0" data-sheet-column="1" data-sheet-cell></td></tr></tbody></table></div>';
  const editor = document.querySelector('.table-editor');
  editor.dataset.formulaFunctions=JSON.stringify(catalog);
  editor.setPointerCapture=()=>{};
  const input=document.querySelector('#sheet-formula-input');
  input.getBoundingClientRect=()=>({width:300,left:20,top:40,bottom:70});
  const key=key=>input.dispatchEvent(new window.KeyboardEvent('keydown',{bubbles:true,cancelable:true,key}));
  const change=value=>{input.value=value;input.setSelectionRange(value.length,value.length);
    input.dispatchEvent(new window.Event('input',{bubbles:true}));};
  installFormulaEditor();
  input.focus();
  change('=av');
  assert.equal(document.querySelectorAll('[role=option]').length,2);
  key('ArrowDown');key('Tab');
  assert.equal(input.value,'=AVERAGEIF(');
  change('=AVERAGEIF(A1:A3,');
  assert.equal(document.querySelector('.function-hint strong').textContent,'criteria');
  change('');
  document.querySelector('.formula-list').click();
  [...document.querySelectorAll('.formula-option')].find(item=>item.textContent==='SUM').click();
  assert.equal(input.value,'=SUM(');
  const cell=document.querySelector('[data-sheet-cell]');
  let selected=false;
  editor.addEventListener('click',()=>{selected=true;});
  cell.dispatchEvent(new window.PointerEvent('pointerdown',{bubbles:true,cancelable:true,pointerId:1,pointerType:'touch',button:0}));
  editor.dispatchEvent(new window.PointerEvent('pointerup',{bubbles:true,pointerId:1}));
  cell.click();
  assert.equal(selected,false);
  assert.equal(input.value,'=SUM(A1');
  key('F4');
  assert.equal(input.value,'=SUM($A$1');
  key('Enter');
  assert.equal(input.value,'=SUM($A$1)');
  input.blur();
  assert.equal(document.querySelector('.sheet-assist').hidden,true);
});

test('only completes balanced, closed-string argument endings on commit',t=>{
  const {closeGroups} = env(t);
  assert.equal(closeGroups('=IF(A1="(",B1,SUM(C1:C5'), '=IF(A1="(",B1,SUM(C1:C5))');
  for (const value of ['(5', '=IF(A1,', '=SUM(A1+', '=IF(A1,"abc', '=A1)+SUM(B1', '=AVERAGE(C1:C2)']) {
    assert.equal(closeGroups(value),value);
  }
});

test('cut preserves references outside a block while redirecting complete $ references inside it', t=>{
  const {movedReferences} = env(t);
  const block={top:1,bottom:3,left:1,right:2};
  assert.equal(movedReferences('=SUM($B$2:C4,A2,B3:C6,4:5,A:B,LOG10(C4),"C4")',block,1,2),
    '=SUM($D$3:E5,A2,B3:C6,4:5,A:B,LOG10(E5),"C4")');
  assert.equal(movedReferences('=B2+$B4+A1',block,-1,-1),'=A1+$A3+A1');
});
