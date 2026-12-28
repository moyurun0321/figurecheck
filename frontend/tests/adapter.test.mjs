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

test('help opens outside the graph form, preserves questions until cleared and restores focus', async () => {
  const page = await fixture('<form id="plot"><button type="button" class="tab-button active" data-tab="fit">Fit</button><a data-help-chat href="/tutorial">?</a></form>');
  try {
    const { document, flush } = page;
    const opener = document.querySelector('[data-help-chat]');
    assert.equal(document.querySelector('dialog'), null);
    opener.click();
    await flush();
    const dialog = document.querySelector('dialog[open]');
    assert.ok(dialog);
    assert.ok(!document.getElementById('plot').contains(dialog));
    dialog.querySelector('.help-welcome button').click();
    await flush();
    assert.match(dialog.querySelector('.help-video').href, /choosing-a-curve-fit/);
    let copied;
    Object.defineProperty(page.window.navigator, 'clipboard', {value:{writeText: async text => { copied = text; }}});
    const question = dialog.querySelector('.help-question').textContent;
    dialog.querySelector('[aria-label="Copy prompt"]').click();
    await flush();
    assert.equal(copied, question);
    dialog.querySelector('[aria-label="Copy response"]').click();
    await flush();
    assert.equal(copied, dialog.querySelector('.help-turn p').textContent);
    dialog.querySelector('[aria-label="Copy conversation"]').click();
    await flush();
    assert.ok(copied.includes(question) && copied.includes('FigureCheck:'));
    dialog.querySelector('[aria-label="Edit prompt"]').click();
    await flush();
    assert.equal(dialog.querySelector('.help-edit textarea').value, question);
    dialog.querySelector('.help-edit button').click();
    await flush();
    assert.equal(dialog.querySelector('.help-question').textContent, question);
    const field = dialog.querySelector('.help-compose textarea');
    const change = Object.getOwnPropertyDescriptor(page.window.HTMLTextAreaElement.prototype, 'value').set;
    change.call(field, 'A question in progress');
    field.dispatchEvent(new page.window.Event('input', { bubbles:true }));
    await flush();
    dialog.querySelector('[aria-label="Minimize chat"]').click();
    await flush();
    assert.equal(dialog.open, false);
    assert.equal(document.querySelectorAll('.help-restore').length, 1);
    document.querySelector('.help-restore').click();
    await flush();
    assert.equal(dialog.open, true);
    assert.equal(dialog.querySelector('.help-compose textarea').value, 'A question in progress');
    assert.equal(document.querySelector('.help-restore'), null);
    assert.equal(dialog.querySelectorAll('.help-turn').length, 1);
    dialog.querySelector('[aria-label="Close help chat"]').click();
    await flush();
    assert.equal(document.activeElement === opener, true);
    opener.click();
    await flush();
    assert.equal(document.querySelectorAll('.help-turn').length, 1);
    dialog.querySelector('[aria-label="Clear chat"]').click();
    await flush();
    assert.equal(document.querySelectorAll('.help-turn').length, 0);
  } finally { await page.close(); }
});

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
    const renders = [];
    window.HTMLFormElement.prototype.submit = () => assert.fail('must not navigate');
    window.fetch = async (url, init) => {
      renders.push({ url, init });
      return { ok: false };
    };
    window.eval(appJS);
    const [title, axis] = document.querySelectorAll('.fc-react-owned input');
    title.focus(); title.value = 'New title';
    title.dispatchEvent(new window.Event('input', { bubbles: true }));
    axis.focus();
    await delay(500);
    assert.equal(renders.length, 0, 'a prior change must not interrupt the next edit');
    axis.value = 'Time';
    axis.dispatchEvent(new window.Event('input', { bubbles: true }));
    axis.dispatchEvent(new window.KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }));
    await delay(500);
    assert.equal(renders.length, 1);
    assert.equal(renders[0].url, '/refresh');
    assert.equal(renders[0].init.method, 'POST');
    assert.equal(renders[0].init.body.get('title'), 'New title');
    assert.equal(renders[0].init.body.get('x_label'), 'Time');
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
    await delay(500);
    assert.equal(submits, 0);
  } finally { await page.close(); }
});

test('phone navigation, two-finger magnification, zoom bounds and reset', async () => {
  const page = await fixture(`<form id="figure-form">
    <div class="workspace-tabs">
      <button type="button" class="workspace-tab" data-workspace-tab="figure">Figure</button>
      <button type="button" class="workspace-tab" data-workspace-tab="data">Table</button>
    </div>
    <nav class="phone-nav">
      <button type="button" data-phone-view="figure">Figure</button>
      <button type="button" data-phone-view="data">Sheet</button>
      <button type="button" data-phone-view="controls">Tools</button>
    </nav>
    <div class="phone-plot-tools">
      <button type="button" data-zoom="out"></button><button type="button" data-zoom="reset">100%</button>
      <button type="button" data-zoom="in"></button>
    </div>
    <section class="workspace-page figure-workspace" data-workspace-page="figure">
      <div class="figure-surface"><img class="plot-preview" data-live-src="/plot?sid=test"></div>
    </section>
    <section class="workspace-page" data-workspace-page="data"></section>
  </form>`);
  const {window,document} = page;
  try {
    window.happyDOM.setViewport({width:390,height:844});
    // Happy DOM treats comma-separated media queries as AND instead of OR.
    const media = window.matchMedia.bind(window);
    window.matchMedia = query => media(query.split(',')[0]);
    window.eval(appJS);
    const view = name => document.querySelector(`[data-phone-view="${name}"]`);
    view('controls').click();
    assert.equal(document.querySelector('form').hasAttribute('data-tools'), true);
    view('data').click();
    assert.equal(view('data').getAttribute('aria-current'), 'page');
    view('figure').click();
    assert.equal(document.querySelector('form').hasAttribute('data-tools'), false);
    const surface = document.querySelector('.figure-surface');
    surface.setPointerCapture = () => {};
    const point = (type, id, x) => surface.dispatchEvent(new window.PointerEvent(type, {
      pointerType:'touch', pointerId:id, clientX:x, clientY:80, button:0,
    }));
    const reset = document.querySelector('[data-zoom=reset]');
    point('pointerdown', 1, 20);
    point('pointerdown', 2, 50);
    point('pointermove', 2, 80);
    assert.equal(reset.textContent, '200%');
    point('pointermove', 2, 380);
    assert.equal(reset.textContent, '800%');
    point('pointercancel', 2, 380);
    point('pointerup', 1, 20);
    reset.click();
    assert.equal(reset.textContent, '100%');
    assert.ok(document.querySelector('[data-zoom=out]').disabled);
    assert.match(surface.querySelector('img').src, /preview=portrait/);
  } finally { await page.close(); }
});

test('the spreadsheet uncertainty action targets the chosen Y series and leaves other assignments alone', async () => {
  const page = await fixture(`<form id="figure-form">
    <select name="x_col"><option>X</option><option>Err B</option></select>
    <select name="y_col"><option>A</option></select><input type="checkbox" name="y_cols" value="B" checked>
    <select name="yerr_col"><option>Err A</option><option>Err B</option></select>
    <select data-error-series="B" name="yerr_for:B"><option></option><option>Err B</option></select>
    <select name="graph_type"><option>Scatter</option><option>Error bar</option></select>
    <div class="table-editor" data-total-rows="1" data-row-limit="30" data-next-row="1">
      <button type="button" data-sheet-role="uncertainty">Use as uncertainty</button>
      <div class="table-wrap"><table class="data-table"><thead><tr><th data-sheet-column-header="0">
        <button type="button" data-sheet-column-select="0"><span class="sheet-column-letter">A</span></button>
        <input class="table-header-input" value="Err B">
      </th></tr></thead><tbody><tr data-row-id="0"><th><button type="button">1</button><input type="hidden"></th><td class="sheet-cell">
        <input data-sheet-cell data-sheet-row="0" data-sheet-column="0" value="0.15">
      </td></tr></tbody></table></div>
    </div></form>`);
  const {window, document} = page;
  try {
    window.HTMLDialogElement.prototype.showModal = function () { this.open = true; };
    window.HTMLDialogElement.prototype.close = function (value) {
      this.returnValue = value;
      this.dispatchEvent(new window.Event('close'));
    };
    window.eval(appJS);
    document.querySelector('[data-sheet-column-select]').click();
    const assign = async name => {
      document.querySelector('[data-sheet-role]').click();
      await new Promise(resolve => setTimeout(resolve, 0));
      [...document.querySelectorAll('.sheet-error-target button')].find(el => el.textContent === name).click();
      await new Promise(resolve => setTimeout(resolve, 0));
    };
    await assign('Cancel');
    assert.equal(document.querySelector('[data-error-series]').value, '');
    await assign('B');
    assert.equal(document.querySelector('[data-error-series]').value, 'Err B');
    assert.equal(document.querySelector('[name=yerr_col]').value, 'Err A');
    assert.equal(document.querySelector('[name=graph_type]').value, 'Error bar');
  } finally { await page.close(); }
});

test('spreadsheet growth, block undo and queued saves preserve the latest edit', async () => {
  const page = await fixture(`<form id="figure-form"><div class="table-editor" data-total-rows="1" data-row-limit="30" data-next-row="1">
    <button type="button" data-icon="undo">Undo</button><button type="button" data-icon="redo">Redo</button>
    <span id="table-inline-error" hidden></span><span id="sheet-summary"></span>
    <button type="button" class="phone-range">Range</button>
    <div class="table-wrap"><table class="data-table"><thead><tr><th></th>
    ${['X', 'Y', ''].map((name, i) => `<th data-sheet-column-header="${i}"><button type="button" data-sheet-column-select="${i}">
      <span class="sheet-column-letter">A</span></button><input class="table-header-input" value="${name}"></th>`).join('')}
    </tr></thead><tbody><tr data-row-id="0"><th><button type="button">1</button><input type="hidden"></th>
    ${[0,1,2].map(i => `<td class="sheet-cell"><input data-sheet-cell data-sheet-row="0" data-sheet-column="${i}"></td>`).join('')}
    </tr></tbody></table></div></div></form>`);
  const { window, document } = page;
  try {
    const posts = [];
    let finish;
    window.fetch = async (_, request) => {
      posts.push(new URLSearchParams(request.body));
      if (posts.length === 1) await new Promise(resolve => { finish = resolve; });
      return {ok:true, json:async () => ({ok:true, renames:{}})};
    };
    window.eval(appJS);
    const first = document.querySelector('[data-sheet-cell]');
    function paste(text) {
      const event = new window.Event('paste', { bubbles:true, cancelable:true });
      event.clipboardData = { getData: () => text };
      first.dispatchEvent(event);
    }
    first.focus();
    paste('Time\tValue\tError\tTrial\n' + Array(28).fill('1\t2\t3\t4').join('\n'));
    const last = document.querySelector('[data-sheet-row="27"][data-sheet-column="3"]');
    assert.equal(last.value, '4');
    assert.match(document.querySelector('#sheet-summary').textContent, /Count 112/);
    document.querySelector('[data-icon="undo"]').click();
    assert.equal(last.value, '');
    assert.equal(first.value, '');
    document.querySelector('[data-icon="redo"]').click();
    assert.equal(first.value, '1');
    const saving = window.figurecheckSaveTableOnly();
    assert.deepEqual(posts[0].getAll('table_column'), ['Time','Value','Error','Trial']);
    assert.equal(posts[0].getAll('table_cell').length, 112);
    last.focus(); last.value = '42';
    last.dispatchEvent(new window.Event('input', { bubbles: true }));
    const queued = window.figurecheckSaveTableOnly();
    assert.equal(posts.length, 1);
    finish();
    assert.equal(await saving, true);
    assert.equal(await queued, true);
    assert.equal(posts[1].getAll('table_cell').at(-1), '42');
    const editor = document.querySelector('.table-editor');
    editor.setPointerCapture = () => {};
    const pointer = (element, type) => element.dispatchEvent(new window.PointerEvent(type, {
      pointerId: 10, pointerType: 'touch', button: 0, bubbles: true, cancelable: true,
    }));
    pointer(first, 'pointerdown');
    pointer(editor, 'pointerup');
    const range = document.querySelector('.phone-range');
    range.click();
    pointer(last, 'pointerdown');
    pointer(editor, 'pointercancel');
    assert.equal(document.querySelector('#sheet-summary').textContent, '');
    pointer(last, 'pointerdown');
    pointer(editor, 'pointerup');
    assert.match(document.querySelector('#sheet-summary').textContent, /Count 112/);
    assert.equal(range.getAttribute('aria-pressed'), 'false');
    const rowButton = i => document.querySelector(`[data-sheet-row-select="${i}"]`);
    rowButton(1).dispatchEvent(new window.MouseEvent('pointerdown', {bubbles:true, buttons:1}));
    rowButton(3).dispatchEvent(new window.MouseEvent('pointerover', {bubbles:true, buttons:1}));
    rowButton(3).dispatchEvent(new window.MouseEvent('pointerup', {bubbles:true}));
    assert.match(document.querySelector('#sheet-summary').textContent, /Count 12 /);
    rowButton(1).dispatchEvent(new window.KeyboardEvent('keydown', {key:'Delete', bubbles:true}));
    assert.equal(document.querySelector('[data-sheet-row="2"][data-sheet-column="0"]').value, '');
    assert.equal(first.value, '1');
    rowButton(1).dispatchEvent(new window.KeyboardEvent('keydown', {key:'z', ctrlKey:true, bubbles:true}));
    assert.equal(document.querySelector('[data-sheet-row="2"][data-sheet-column="0"]').value, '1');
    first.focus();
    paste(Array(31).fill('99').join('\n'));
    assert.equal(first.value, '1');
    assert.match(document.querySelector('#table-inline-error').textContent, /Nothing was pasted/);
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

test('Fit and Stats switch together without sharing models, colors or exclusions', async () => {
  const options = `<option value='["y","A"]'>A</option><option value='["y","B"]'>B</option>`;
  const defaults = { fit_model:'None', degree:2, fit_color:'', fit_label:'', excluded_fit_rows:[] };
  const saved = [['y','B','source',{fit_model:'Polynomial', degree:4, fit_color:'#442299', excluded_fit_rows:['12']}]];
  const page = await fixture(`<form id="figure-form">
    <input type="hidden" name="series_fits" data-fit-defaults='${JSON.stringify(defaults)}' value='${JSON.stringify(saved)}'>
    <select name="analysis_series" id="fit-series">${options}</select>
    <select name="analysis_series" id="stats-series">${options}</select>
    <input name="group_col" value="source">
    <select name="fit_model"><option>None</option><option selected>Linear</option><option>Polynomial</option></select>
    <input type="number" name="degree" value="2"><input name="fit_label" value="Standards">
    <input type="color" name="data_color" value="#336699">
    <input type="color" name="fit_color" value="#336699" data-auto-color="1">
    <div data-part="excluded"><input type="hidden" name="excluded_fit_rows" value="7"></div>
    <button data-copy-fit type="button">Copy</button>
  </form>`);
  try {
    const { document, window } = page;
    const form = document.querySelector('form');
    const field = key => form.querySelector('[name="' + key + '"]');
    window.eval(readFileSync(new URL('../../src/figurecheck/web/static/glass/series-fits.js', import.meta.url), 'utf8'));
    const select = (id, group) => {
      const el = document.getElementById(id);
      el.value = JSON.stringify(['y', group]);
      el.dispatchEvent(new window.Event('change', {bubbles:true}));
      assert.equal(document.getElementById('fit-series').value, document.getElementById('stats-series').value);
    };
    select('fit-series', 'B');
    assert.equal(field('fit_model').value, 'Polynomial');
    assert.equal(field('degree').value, '4');
    assert.equal(field('fit_color').value, '#442299');
    assert.equal(field('fit_label').value, '');
    assert.equal(field('excluded_fit_rows').value, '12');
    assert.ok(form.querySelector('[data-copy-fit]').disabled);
    field('degree').value = '3';
    select('stats-series', 'A');
    assert.equal(field('fit_model').value, 'Linear');
    assert.equal(field('fit_color').dataset.autoColor, '1');
    assert.equal(field('fit_label').value, 'Standards');
    assert.equal(field('excluded_fit_rows').value, '7');
    const event = new window.Event('formdata');
    // happy-dom's FormData.set leaves duplicates. Use the real implementation for serialization.
    event.formData = new FormData();
    for (const [key, value] of new window.FormData(form)) event.formData.append(key, value);
    form.dispatchEvent(event);
    assert.deepEqual(Array.from(event.formData.getAll('analysis_series')), ['["y","A"]']);
    assert.ok(!event.formData.has('fit_color'));
    assert.equal(JSON.parse(event.formData.get('series_fits'))[0][3].degree, 3);
    select('fit-series', 'B');
    assert.equal(field('degree').value, '3');
  } finally { await page.close(); }
});

test('table sharing starts selected but requires consent, respects opt-out, and resets approval on clear', async () => {
  const page = await fixture('<form id="figure-form"><input name="sid" value="test"><a data-help-chat href="/tutorial">?</a></form>');
  try {
    const {window,document,flush}=page;
    document.body.setAttribute('data-ai-help','');
    const sent=[];
    window.figurecheckPlot={
      history:()=>({undo:false,redo:false}),
      prepare:async()=>({state:'y_col=period',settings:{},stamp:'saved',revision:1}),
      stamp:()=>'saved'
    };
    window.fetch=async (url,options)=>{
      sent.push(JSON.parse(options.body));
      return Response.json({answer:'Analysis complete.',mode:'luna',agent:{steps:[],edits:{},readOnly:true}});
    };
    document.querySelector('[data-help-chat]').click();
    await flush();
    const dialog=document.querySelector('.help-chat');
    const selected=()=>dialog.querySelector('.help-share input[type=checkbox]');
    const button=async text=>{
      const target=[...dialog.querySelectorAll('button')].find(b=>b.textContent.trim()===text);
      assert.ok(target,text);
      target.click();await flush();
    };
    const send=async text=>{
      const field=dialog.querySelector('.help-compose textarea');
      Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set.call(field,text);
      field.dispatchEvent(new window.Event('input',{bubbles:true}));
      await flush();
      dialog.querySelector('[aria-label="Send question"]').click();
      await flush();
    };
    assert.equal(selected().checked,true);
    await send('Analyze my data');
    assert.match(dialog.querySelector('.help-plan').textContent,/for this chat/);
    await button('Cancel');
    assert.equal(sent.length,0);
    await send('Analyze my data');
    await button('Share and send');
    await send('Compare my data');
    assert.equal(sent.length,2);
    assert.ok(sent.every(d=>d.table==='test' && d.consent && d.state));
    assert.equal(sent[1].history[0].question,'Analyze my data');
    dialog.querySelector('[aria-label="Web search"]').click();
    await flush();
    assert.equal(selected().disabled,false);
    assert.equal(selected().checked,true);
    await send('Compare my table with published measurements');
    assert.equal(sent.at(-1).intent,'research_table');
    assert.equal(sent.at(-1).table,'test');
    assert.equal(sent.at(-1).consent,true);
    assert.deepEqual(sent.at(-1).history,[]);
    selected().click();
    await flush();
    assert.equal(dialog.querySelector('[aria-label="Web search"]').getAttribute('aria-pressed'),'true');
    await send('Look up gravity');
    assert.equal(sent.at(-1).intent,'research');
    assert.equal(sent.at(-1).table,undefined);
    assert.equal(sent.at(-1).consent,undefined);
    selected().click();
    await flush();
    assert.deepEqual(sent.at(-1).history,[]);
    dialog.querySelector('[aria-label="Clear chat"]').click();
    await flush();
    const globe=dialog.querySelector('[aria-label="Web search"]');
    assert.equal(globe.getAttribute('aria-pressed'),'true');
    assert.equal(window.sessionStorage.getItem('fc-web-search'),'on');
    globe.click();
    await flush();
    assert.equal(window.sessionStorage.getItem('fc-web-search'),'off');
    assert.equal(selected().checked,true);
    await send('Analyze my data');
    await button('Cancel');
    assert.equal(sent.length,4);
    selected().click();
    await flush();
    assert.equal(selected().checked,false);
    await send('Analyze my data');
    assert.match(dialog.querySelector('.help-plan').textContent,/just once/);
    await button('Share and send');
    await send('Analyze my data');
    await button('Cancel');
    assert.equal(sent.length,5);
    assert.equal(selected().checked,false);
  } finally {await page.close();}
});
