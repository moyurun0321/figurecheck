import assert from 'node:assert/strict';
import test from 'node:test';
import { setTimeout as delay } from 'node:timers/promises';
import { build } from 'esbuild';
import { Window } from 'happy-dom';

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
