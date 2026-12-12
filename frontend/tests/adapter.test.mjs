import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { setTimeout as delay } from 'node:timers/promises';
import { build } from 'esbuild';
import { Window } from 'happy-dom';

// Run the same form handlers that are embedded in the server-rendered page.
const ui = readFileSync(new URL('../../src/figurecheck/web/ui.py', import.meta.url), 'utf8');
const appJS = ui.split('APP_JS = r"""')[1].split('"""')[0];

// Keep React and the adapter real; replace only GPU components for DOM unit tests.
const mockGlass = `
import React from 'react';
export const getGlassEngine = () => ({});
export const GlassLayer = () => <canvas data-test-layer="" />;
export const GlassLens = () => <canvas data-test-lens="" />;
export const GlassSelect = ({label, options, value, onValueChange, disabled}) =>
  <select aria-label={label.props.children} value={value} disabled={disabled}
    onChange={e => onValueChange(e.target.value)}>
    {options.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
  </select>;
export const Checkbox = ({checked, onChange, disabled}) =>
  <button type="button" role="checkbox" aria-checked={checked} disabled={disabled}
    onClick={() => onChange(!checked)} />;
export const GlassInput = ({value, onValueChange, onBlur, onKeyDown, disabled, ...props}) =>
  <input type="text" aria-label={props['aria-label']} value={value} disabled={disabled}
    onChange={() => {}} onInput={e => onValueChange(e.target.value)} onBlur={onBlur} onKeyDown={onKeyDown} />;
`;
const bundle = await build({
  entryPoints: ['src/main.tsx'], bundle: true, write: false, format: 'iife', jsx: 'automatic',
  define: { 'process.env.NODE_ENV': '"production"' },
  plugins: [{ name: 'gpu-stubs', setup(builder) {
    builder.onResolve({ filter: /vendor\/liquid-glass/ }, () => ({ path: 'glass', namespace: 'test-glass' }));
    builder.onLoad({ filter: /.*/, namespace: 'test-glass' }, () => ({ contents: mockGlass, loader: 'tsx', resolveDir: process.cwd() }));
  } }],
});

async function fixture(markup) {
  const window = new Window({ url: 'http://localhost/' });
  window.document.body.innerHTML = markup;
  let scans = 0;
  const queryAll = window.document.querySelectorAll.bind(window.document);
  window.document.querySelectorAll = selector => {
    if (selector === '.control-tabs, .workspace-tabs, .stats-subtabs') scans += 1;
    return queryAll(selector);
  };
  const frames = new Map();
  let id = 0;
  window.requestAnimationFrame = callback => { frames.set(++id, callback); return id; };
  window.cancelAnimationFrame = key => frames.delete(key);
  window.eval(bundle.outputFiles[0].text);
  async function flush(rounds = 12) {
    for (let round = 0; round < rounds; round += 1) {
      await delay(5);
      const pending = [...frames.values()]; frames.clear();
      pending.forEach(callback => callback(round * 16));
    }
  }
  await flush();
  return { window, document: window.document, flush, scans: () => scans,
    pendingFrames: () => frames.size, close: () => window.happyDOM.close() };
}

test('slider initialization stays bounded across rendering and unrelated mutations', async () => {
  const page = await fixture(`<form><div class="controls"><div class="dual-range">
    <input type="range" min="0" max="100" value="20">
    <input type="range" min="0" max="100" value="80">
    </div><button type="button" class="button">Save</button></div>
    <div class="table-wrap"><table><tbody><tr><td>1</td></tr></tbody></table></div></form>`);
  try {
    assert.equal(page.document.querySelectorAll('.fc-range-thumb').length, 2);
    const original = [...page.document.querySelectorAll('.fc-range-thumb')];
    for (let update = 0; update < 10; update += 1) {
      page.document.querySelector('td').textContent = String(update);
      const notice = page.document.createElement('p'); notice.textContent = 'Saved';
      page.document.body.append(notice); notice.remove();
      await page.flush(2);
    }
    assert.deepEqual([...page.document.querySelectorAll('.fc-range-thumb')], original);
    assert.equal(page.document.querySelectorAll('.fc-range-thumb canvas').length, 2);
    assert.equal(page.pendingFrames(), 0, 'the adapter must become idle after rendering');
    const range = page.document.querySelector('.dual-range');
    range.remove();
    await page.flush();
    assert.equal(page.document.querySelectorAll('.fc-range-thumb').length, 0);
    page.document.querySelector('.controls').append(range);
    await page.flush();
    assert.equal(page.document.querySelectorAll('.fc-range-thumb').length, 2);
    const clone = range.cloneNode(true);
    page.document.querySelector('.controls').append(clone); await page.flush();
    assert.equal(page.document.querySelectorAll('.fc-range-thumb').length, 4);
    const copiedInput = clone.querySelector('input'); copiedInput.value = '50';
    copiedInput.dispatchEvent(new page.window.Event('input', { bubbles: true }));
    await page.flush(2);
    assert.ok(clone.querySelector('.fc-range-thumb').style.left.includes('0.5'), 'copied sliders need their own live handlers');
  } finally { await page.close(); }
});

test('spreadsheet and status updates do not rescan the whole document', async () => {
  const page = await fixture(`<button class="button">Save</button><p id="status">Saved</p>
    <div class="table-wrap"><table><tbody><tr><td>1</td></tr></tbody></table></div>`);
  try {
    const initial = page.scans();
    for (let update = 0; update < 10; update += 1) {
      page.document.querySelector('td').textContent = String(update);
      page.document.querySelector('#status').textContent = 'Saving ' + update;
      const row = page.document.createElement('tr');
      row.innerHTML = '<td>New cell</td>';
      page.document.querySelector('tbody').append(row);
      await page.flush(2);
    }
    assert.equal(page.scans(), initial);
    const button = page.document.createElement('button'); button.className = 'button'; button.textContent = 'Added pane';
    page.document.body.append(button); await page.flush();
    assert.ok(button.querySelector('canvas'), 'new application controls still receive glass');
    button.textContent = 'Updated action'; await page.flush();
    assert.equal(button.querySelectorAll('canvas').length, 1, 'replacing an action label must retain exactly one canvas');
    assert.equal(button.firstElementChild.tagName, 'CANVAS');
  } finally { await page.close(); }
});

test('text fields commit only changed values and do not submit during typing', async () => {
  const page = await fixture(`<form><div class="field-row"><label>Title</label>
    <input type="text" name="title" value="Original"></div></form>`);
  try {
    const source = page.document.querySelector('input[name="title"]');
    const visible = page.document.querySelector('.fc-react-owned input');
    let changes = 0;
    source.addEventListener('change', () => changes += 1);
    visible.focus(); visible.blur(); await page.flush(2);
    assert.equal(changes, 0, 'focusing an unchanged text field must not redraw the figure');
    visible.focus(); visible.value = 'Updated';
    visible.dispatchEvent(new page.window.Event('input', { bubbles: true }));
    await page.flush(2);
    assert.equal(source.value, 'Updated'); assert.equal(changes, 0);
    visible.blur(); await page.flush(2);
    assert.equal(changes, 1);
    visible.focus(); visible.blur(); await page.flush(2);
    assert.equal(changes, 1);
  } finally { await page.close(); }
});

test('moving between graph inputs defers the refresh until editing finishes', async () => {
  const page = await fixture(`<form id="figure-form">
    <div class="field-row"><label>Title</label><input type="text" name="title" value="Original"></div>
    <div class="field-row"><label>X label</label><input type="text" name="x_label" value="X"></div>
    </form>`);
  const { window, document } = page;
  try {
    let submits = 0;
    window.HTMLFormElement.prototype.submit = () => { submits += 1; };
    window.eval(appJS);
    const [title, axis] = document.querySelectorAll('.fc-react-owned input');
    title.focus(); title.value = 'New title';
    title.dispatchEvent(new window.Event('input', { bubbles: true }));
    axis.focus();
    await delay(500);
    assert.equal(submits, 0, 'a prior change must not interrupt the next edit');
    axis.value = 'Time';
    axis.dispatchEvent(new window.Event('input', { bubbles: true }));
    axis.dispatchEvent(new window.KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }));
    await delay(500);
    assert.equal(submits, 1);
    assert.equal(document.querySelector('[name="title"]').value, 'New title');
    assert.equal(document.querySelector('[name="x_label"]').value, 'Time');
  } finally { await page.close(); }
});

test('Enter advances a cell and only table POSTs include formulas and values', async () => {
  const page = await fixture(`<form id="figure-form"><div class="table-editor">
    <div class="table-wrap"><table><tbody>
    <tr><td class="sheet-cell"><input type="text" data-sheet-cell data-table-name="table_cell"
      data-no-auto="true" data-sheet-row="0" data-sheet-column="0" data-cell-formula="=1+2" value="3"></td></tr>
    <tr><td class="sheet-cell"><input type="text" data-sheet-cell data-table-name="table_cell"
      data-no-auto="true" data-sheet-row="1" data-sheet-column="0" value="0"></td></tr>
    </tbody></table></div></div></form>`);
  const { window, document } = page;
  try {
    const requests = [];
    let submits = 0;
    window.HTMLFormElement.prototype.submit = () => { submits += 1; };
    window.fetch = async (url, options) => {
      requests.push({ url, method: options.method, cells: new URLSearchParams(options.body).getAll('table_cell') });
      return { ok: true, json: async () => ({ ok: true, renames: {} }) };
    };
    window.eval(appJS);
    const form = document.querySelector('form');
    const [first, second] = document.querySelectorAll('[data-sheet-cell]');
    first.focus();
    first.dispatchEvent(new window.KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }));
    assert.ok(document.activeElement === second);
    second.value = '42';
    second.dispatchEvent(new window.Event('input', { bubbles: true }));
    assert.equal(await window.figurecheckSaveTableOnly(), true);
    assert.deepEqual(requests, [{ url: '/table/autosave', method: 'POST', cells: ['=1+2', '42'] }]);
    assert.equal(first.value, '3', 'saving must not overwrite the displayed formula result');
    assert.equal(new window.FormData(form).has('table_cell'), false, 'no cells in graph URLs');
    const addRow = new window.Event('formdata');
    addRow.formData = new window.FormData();
    addRow.formData.set('table_action', 'add_row');
    form.dispatchEvent(addRow);
    assert.deepEqual([...addRow.formData.getAll('table_cell')], ['=1+2', '42']);
    await delay(500);
    assert.equal(submits, 0);
  } finally { await page.close(); }
});

test('only edited axis ranges are sent, and switching columns restores auto bounds', async () => {
  const axis = name => `<div data-axis-range data-range-auto="true" data-range-min="-1" data-range-max="2">
    <div class="dual-range">
      <input type="range" data-range-handle="lower" data-no-auto="true" min="0" max="1000" value="300">
      <input type="range" data-range-handle="upper" data-no-auto="true" min="0" max="1000" value="700">
    </div>
    <input name="${name}_range_min" type="number" data-range-bound="lower" value="-0.025">
    <input name="${name}_range_max" type="number" data-range-bound="upper" value="1.025">
    </div>`;
  const page = await fixture(`<form id="figure-form"><select name="x_col"><option>X</option><option>T</option></select>
    ${axis('x')}${axis('y')}</form>`);
  const { window, document } = page;
  try {
    window.eval(appJS);
    const form = document.querySelector('form');
    function bounds() {
      const event = new window.Event('formdata');
      event.formData = new window.FormData(form);
      form.dispatchEvent(event);
      return [...event.formData.keys()].filter(key => key.includes('_range_'));
    }
    assert.deepEqual(bounds(), []);
    const xLower = form.querySelector('[name="x_range_min"]');
    xLower.value = '0.5';
    xLower.dispatchEvent(new window.Event('input', { bubbles: true }));
    assert.deepEqual(bounds(), ['x_range_min', 'x_range_max']);
    const column = form.querySelector('select[name="x_col"]');
    column.value = 'T';
    column.dispatchEvent(new window.Event('change', { bubbles: true }));
    assert.deepEqual(bounds(), []);
    const yHandle = form.querySelectorAll('[data-range-handle="upper"]')[1];
    yHandle.value = '850';
    yHandle.dispatchEvent(new window.Event('input', { bubbles: true }));
    assert.deepEqual(bounds(), ['y_range_min', 'y_range_max']);
  } finally { await page.close(); }
});
