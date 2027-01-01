import React, { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { createPortal } from 'react-dom';
import { ArrowLeft, ArrowRight, ArrowUpRight, CirclePlay, Menu, ChartScatter, CircleHelp, Columns2, Download, FilePlus2, Files,
  FolderOpen, Highlighter, Redo2, Settings, Sparkles, TableColumnsSplit, TableRowsSplit,
  ChartSpline, Search, Sigma, PanelRight, FileDown, BookOpen, TextCursorInput, MessageSquare,
  FileSpreadsheet, ChevronDown, ChevronUp, ChevronRight, ChevronLeft, Clock3, Plus, UploadCloud, Pencil,
  ArrowDownToLine, Flag, ListFilter, CircleCheck, PanelRightClose, Check, Play, Palette, Scaling, MoveVertical,
  ClipboardPaste, SquareArrowOutUpRight, ListVideo, PanelBottomClose, BookOpenCheck,
  ChartNoAxesColumn, Ellipsis, Image, Minus, SlidersHorizontal, SquareDashedMousePointer, Table2,
  CodeXml, Undo2, Upload, X, type LucideIcon } from 'lucide-react';
import { GlassLayer } from '../vendor/liquid-glass/glass-layer';
import { GlassLens } from '../vendor/liquid-glass/glass-lens';
import { getGlassEngine } from '../vendor/liquid-glass/engine';
import { GlassSelect } from '../vendor/liquid-glass/glass-select';
import { GlassInput } from '../vendor/liquid-glass/glass-input';
import { Checkbox } from '../vendor/liquid-glass/controls/Checkbox';
import { installHelpChat } from './HelpChat';
import { installCodeEditor } from './CodeEditor';
import { installGraphProgress } from './GraphProgress';
import { installSheetMenu } from './sheetMenu';
import { installFormulaEditor } from './formulaEditor';
import { clipboardBlock, tableHeadings } from './clipboard';

type Layer = { host: HTMLElement; kind: 'button' | 'field' | 'thumb'; input?: HTMLInputElement };
type Entry = { id: number; host: HTMLElement; node: React.ReactNode };
const entries = new Map<HTMLElement, Entry>();
const canvases = new WeakMap<HTMLElement, HTMLCanvasElement>();
let serial = 0;
const darkMedia = matchMedia('(prefers-color-scheme: dark)');
const dark = () => document.documentElement.dataset.theme === 'dark'
  || (document.documentElement.dataset.theme === 'system' && darkMedia.matches);

function labelFor(input: HTMLInputElement | HTMLSelectElement) {
  const row = input.closest('.field-row, .stack-field');
  const label = row?.querySelector('label')?.textContent?.trim();
  const section = input.closest('fieldset')?.querySelector('legend')?.textContent?.trim();
  return input.getAttribute('aria-label') || input.labels?.[0]?.textContent?.trim()
    || (input.name.endsWith('_calc_op') ? section + ' operation' : '')
    || (input.name.endsWith('_calc_col') ? section + ' second column' : '')
    || [section && !label?.startsWith(section) ? section : '', label].filter(Boolean).join(' ') || input.name || 'Control';
}

function NativeSelect({ input }: { input: HTMLSelectElement }) {
  const snapshot = () => ({ value: `fc:${input.value}`, disabled: input.disabled,
    options: Array.from(input.options, option => ({ value: `fc:${option.value}`, label: option.label.trim() || 'None', disabled: option.disabled })) });
  const [state, setState] = useState(snapshot);
  useEffect(() => {
    const sync = () => setState(snapshot());
    const observer = new MutationObserver(sync);
    observer.observe(input, { subtree: true, childList: true, attributes: true });
    input.addEventListener('change', sync);
    input.addEventListener('input', sync);
    return () => { observer.disconnect(); input.removeEventListener('change', sync); input.removeEventListener('input', sync); };
  }, [input]);
  return <GlassSelect label={<span className="sr-only">{labelFor(input)}</span>}
    className="w-full" tempo="quick" options={state.options} value={state.value} disabled={state.disabled}
    onValueChange={next => {
      if (next === null || next === 'fc:' + input.value) return;
      input.value = next.slice(3);
      setState(snapshot());
      input.dispatchEvent(new Event('change', { bubbles: true }));
    }} />;
}

function NativeCheckbox({ input, mount }: { input: HTMLInputElement; mount: HTMLElement }) {
  const [value, setValue] = useState(input.checked);
  const [disabled, setDisabled] = useState(input.disabled);
  const [theme, setTheme] = useState(dark() ? 'dark' : 'light');
  useEffect(() => {
    const sync = () => { setValue(input.checked); setDisabled(input.disabled); setTheme(dark() ? 'dark' : 'light'); };
    const observer = new MutationObserver(sync);
    observer.observe(input, { attributes: true });
    const themeObserver = new MutationObserver(sync);
    themeObserver.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
    input.addEventListener('change', sync);
    darkMedia.addEventListener('change', sync);
    return () => { observer.disconnect(); themeObserver.disconnect(); input.removeEventListener('change', sync); darkMedia.removeEventListener('change', sync); };
  }, [input]);
  useLayoutEffect(() => { mount.querySelector('[role="checkbox"]')?.setAttribute('aria-label', labelFor(input)); });
  return <Checkbox label="" checked={value} size="sm" disabled={disabled} theme={theme as 'light' | 'dark'} color="#1677d2"
    onChange={checked => { input.checked = checked; setValue(checked); input.dispatchEvent(new Event('change', { bubbles: true })); }} />;
}

const textOptics = { shadow: .45, shadowSoftness: .85, shadowOffset: .65, outlineAlpha: .19 };
function NativeText({ input }: { input: HTMLInputElement }) {
  const label = labelFor(input);
  const [value, setValue] = useState(input.value);
  const [disabled, setDisabled] = useState(input.disabled);
  const committedValue = useRef(input.value);
  useEffect(() => {
    const sync = () => { setValue(input.value); setDisabled(input.disabled); };
    const changed = () => { committedValue.current = input.value; sync(); };
    const observer = new MutationObserver(sync);
    observer.observe(input, { attributes: true });
    input.addEventListener('change', changed); input.addEventListener('input', sync);
    return () => { observer.disconnect(); input.removeEventListener('change', changed); input.removeEventListener('input', sync); };
  }, [input]);
  const commit = () => {
    if (input.value === committedValue.current) return;
    committedValue.current = input.value;
    input.dispatchEvent(new Event('change', { bubbles: true }));
  };
  return <GlassInput aria-label={label} size="md" material="tinted" className="w-full fc-text-control"
    value={value} disabled={disabled} placeholder={input.placeholder} clearable={false} optics={textOptics}
    maxLength={input.maxLength >= 0 ? input.maxLength : undefined}
    onValueChange={next => { input.value = next; setValue(next); input.dispatchEvent(new Event('input', { bubbles: true })); }}
    onBlur={commit} onKeyDown={event => {
      if (event.nativeEvent.isComposing) return;
      if (event.key === 'Enter') { event.preventDefault(); event.currentTarget.blur(); }
      if (event.key === 'Escape') {
        event.preventDefault();
        input.value = committedValue.current;
        setValue(input.value);
        event.currentTarget.blur();
      }
    }} />;
}

const icons: Record<string, LucideIcon> = {
  code: CodeXml,
  pencil: Pencil, contract: ChevronUp,
  previous: ArrowLeft, arrow: ArrowRight, open: ArrowUpRight, menu: Menu, upload: Upload, play: CirclePlay, close: X,
  'saves-button': Files, 'startup-saves-button': FolderOpen, 'settings-button': Settings,
  'settings-back': ArrowLeft, 'workspace-add-pane': Columns2, 'close-saves-button': X,
  'workspace-pane-dialog-close': X, tutorials: CircleHelp, download: Download,
  sparkles: Sparkles, new: FilePlus2, row: TableRowsSplit, column: TableColumnsSplit,
  chart: ChartScatter, highlight: Highlighter, undo: Undo2, redo: Redo2,
  minus: Minus, plus: Plus, more: Ellipsis, sheet: Table2, controls: SlidersHorizontal,
  results: ChartNoAxesColumn, reference: Image, range: SquareDashedMousePointer,
  search: Search, find: Search, function: Sigma, sum: Sigma, preferences: Settings, saved: FolderOpen,
  inspector: PanelRight, editor: PanelRight, collapse: PanelRightClose, uploadcloud: UploadCloud,
  table: Table2, figure: ChartSpline, sheetfile: FileSpreadsheet, rename: TextCursorInput, export: FileDown,
  split: Columns2, watch: CirclePlay, learn: BookOpen, report: Flag, help: MessageSquare, next: ChevronRight,
  back: ChevronLeft, expand: ChevronDown, clock: Clock3, savefile: ArrowDownToLine, sort: ListFilter,
  done: CircleCheck, check: Check, start: Play, style: Palette, resize: Scaling, error: MoveVertical,
  clipboard: ClipboardPaste, external: SquareArrowOutUpRight, listvideo: ListVideo, minimize: PanelBottomClose, practice: BookOpenCheck,
};

function Material({ host, kind, input }: Layer) {
  const [pulse, setPulse] = useState(0);
  const [disabled, setDisabled] = useState(host.matches(':disabled, [aria-disabled="true"]'));
  useLayoutEffect(() => placeCanvas(host));
  useEffect(() => {
    const observer = new MutationObserver(() => setDisabled(host.matches(':disabled, [aria-disabled="true"]')));
    observer.observe(host, { attributes: true, attributeFilter: ['disabled', 'aria-disabled'] });
    const press = () => setPulse(value => value + 1);
    input?.addEventListener('pointerdown', press);
    input?.addEventListener('input', press);
    return () => { observer.disconnect(); input?.removeEventListener('pointerdown', press); input?.removeEventListener('input', press); };
  }, [host, input]);
  const button = kind === 'button';
  const Icon = button && icons[host.dataset.icon || host.id];
  return <><GlassLayer material={kind === 'thumb' ? 'clear' : 'tinted'}
    backdrop={host.closest('.controls') ? '.controls' : undefined}
    except=".table-wrap"
    disabled={disabled} tint={kind === 'field' ? .74 : .35}
    blur={kind === 'field' ? 2 : 0}
    swell={button || kind === 'thumb'} pull={button} pulse={pulse} />
    {Icon && <Icon aria-hidden="true" size={host.classList.contains('icon-button') ? 18 : 16} strokeWidth={1.9} />}
  </>;
}

function Lens({ host }: { host: HTMLElement }) {
  const options = () => Array.from(host.querySelectorAll<HTMLElement>(':scope > button'));
  const current = () => options().findIndex(option => option.classList.contains('active'));
  const [value, setValue] = useState(current());
  useLayoutEffect(() => placeCanvas(host));
  useLayoutEffect(() => {
    host.dataset.glassTabs = '';
    host.setAttribute('role', 'tablist');
    const sync = () => {
      const selected = current();
      options().forEach((option, index) => {
        option.setAttribute('role', 'tab');
        const isSelected = index === selected;
        if (option.getAttribute('aria-selected') !== String(isSelected)) option.setAttribute('aria-selected', String(isSelected));
        option.tabIndex = isSelected ? 0 : -1;
        const highlight = option.querySelector('[data-glass-highlight]');
        if (isSelected && !highlight) {
          const span = document.createElement('span'); span.dataset.glassHighlight = ''; span.setAttribute('aria-hidden', 'true'); option.prepend(span);
        } else if (!isSelected) highlight?.remove();
      });
      setValue(selected);
    };
    sync();
    const observer = new MutationObserver(sync);
    observer.observe(host, { subtree: true, attributes: true, attributeFilter: ['class', 'hidden'] });
    const onKey = (event: KeyboardEvent) => {
      if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
      const all = options().filter(option => !option.hidden && !option.matches(':disabled')
        && !option.closest('.simple-mode .pro-tab, .simple-mode .pro-only'));
      const index = all.indexOf(document.activeElement as HTMLElement);
      if (index < 0) return;
      event.preventDefault();
      const next = event.key === 'Home' ? 0 : event.key === 'End' ? all.length - 1 : (index + (event.key === 'ArrowRight' ? 1 : -1) + all.length) % all.length;
      all[next]?.focus(); all[next]?.click();
    };
    host.addEventListener('keydown', onKey);
    return () => { observer.disconnect(); host.removeEventListener('keydown', onKey); };
  }, [host]);
  return <GlassLens value={value} />;
}

function remember(host: HTMLElement, node: React.ReactNode) {
  entries.set(host, { id: ++serial, host, node });
}

function layer(host: HTMLElement, kind: Layer['kind'], input?: HTMLInputElement) {
  if (entries.has(host)) return false;
  // Cloned panes must initialize their own canvases, never inherit a frozen copy.
  host.querySelectorAll(':scope > canvas').forEach(canvas => canvas.remove());
  canvases.delete(host);
  delete host.dataset.glassReady;
  host.dataset.fcGlass = kind;
  host.dataset.glassHost = '';
  if (kind === 'button' && !host.querySelector(':scope > .fc-glass-label')) {
    const label = document.createElement('span'); label.className = 'fc-glass-label';
    label.append(...Array.from(host.childNodes)); host.append(label);
  }
  remember(host, <Material host={host} kind={kind} input={input} />);
  return true;
}

const rootNode = document.createElement('div');
rootNode.hidden = true;
rootNode.id = 'figurecheck-glass-runtime';
document.body.append(rootNode);
const root = createRoot(rootNode);
const rangeUpdates = new Map<HTMLInputElement, { sync: () => void; thumb: HTMLElement }>();

function discover() {
  let changed = false;
  for (const [host] of entries) if (!host.isConnected) { entries.delete(host); changed = true; }
  for (const [input, { sync, thumb }] of rangeUpdates) {
    if (input.isConnected && thumb.isConnected) continue;
    input.removeEventListener('input', sync); input.removeEventListener('change', sync);
    delete input.dataset.fcRange;
    thumb.remove(); rangeUpdates.delete(input);
  }
  document.querySelectorAll<HTMLElement>('[data-phone-icon]').forEach(host => {
    const Icon = icons[host.dataset.phoneIcon!];
    if (!Icon || entries.has(host)) return;
    remember(host, <Icon aria-hidden="true" size={21} strokeWidth={1.9} />);
    changed = true;
  });
  document.querySelectorAll<HTMLElement>('.control-tabs, .workspace-tabs, .stats-subtabs').forEach(host => {
    if (!entries.has(host)) { remember(host, <Lens host={host} />); changed = true; }
  });
  document.querySelectorAll<HTMLElement>('.button, .icon-button, .toolbar-button, .workspace-add-pane, .download-button, .workspace-pane-choices > button').forEach(host => {
    if (host.closest('.fc-react-owned, .data-table')) return;
    // Keep dense toolbars lightweight and reserve the optical effect for primary actions.
    if (host.closest('.table-toolbar, .sheet-column-actions, .workspace-toolbar, .startup') && !host.matches('.primary')) {
      const Icon = icons[host.dataset.icon || host.id];
      if (Icon && !entries.has(host)) {
        if (!host.querySelector(':scope > .fc-glass-label')) {
          const label=document.createElement('span');
          label.className='fc-glass-label';
          label.append(...Array.from(host.childNodes)); host.append(label);
        }
        remember(host,<Icon aria-hidden="true" size={17} strokeWidth={1.9} />);
        changed=true;
      }
      return;
    }
    changed = layer(host, 'button') || changed;
  });
  document.querySelectorAll<HTMLSelectElement>('.field-row select, .stack-field select, .startup-grid select').forEach(input => {
    if (entries.has(input) || input.closest('.fc-react-owned')) return;
    const wrapper = document.createElement('span'); wrapper.className = 'fc-glass-select';
    const mount = document.createElement('span'); mount.className = 'fc-react-owned';
    input.before(wrapper); wrapper.append(input, mount);
    input.classList.add('fc-native-control'); input.tabIndex = -1; input.setAttribute('aria-hidden', 'true');
    entries.set(input, { id: ++serial, host: mount, node: <NativeSelect input={input} /> }); changed = true;
  });
  document.querySelectorAll<HTMLInputElement>('label.check-row > input[type="checkbox"]').forEach(input => {
    if (entries.has(input) || input.closest('.data-table') || !getGlassEngine()) return;
    // Long column and category lists need just one native checkbox per row, not a WebGL surface.
    if (input.closest('.checks')) return;
    const wrapper = document.createElement('span'); wrapper.className = 'fc-glass-check';
    const mount = document.createElement('span'); mount.className = 'fc-react-owned';
    input.before(wrapper); wrapper.append(input, mount);
    input.classList.add('fc-native-control'); input.tabIndex = -1; input.setAttribute('aria-hidden', 'true');
    entries.set(input, { id: ++serial, host: mount, node: <NativeCheckbox input={input} mount={mount} /> }); changed = true;
  });
  document.querySelectorAll<HTMLInputElement>('.field-row input[type="text"], .stack-field input[type="text"]').forEach(input => {
    if (entries.has(input) || input.closest('.fc-react-owned, .data-table')) return;
    const wrapper = document.createElement('span'); wrapper.className = 'fc-glass-text';
    const mount = document.createElement('span'); mount.className = 'fc-react-owned';
    input.before(wrapper); wrapper.append(input, mount);
    input.classList.add('fc-native-control'); input.tabIndex = -1; input.setAttribute('aria-hidden', 'true');
    entries.set(input, { id: ++serial, host: mount, node: <NativeText input={input} /> }); changed = true;
  });
  document.querySelectorAll<HTMLInputElement>('.field-row input[type="number"]').forEach(input => {
    if (input.closest('.fc-glass-field, .fc-react-owned, .data-table')) return;
    const wrapper = document.createElement('span'); wrapper.className = 'fc-glass-field';
    input.before(wrapper); wrapper.append(input); changed = layer(wrapper, 'field') || changed;
  });
  document.querySelectorAll<HTMLInputElement>('input[type="range"]').forEach(input => {
    if (rangeUpdates.has(input) || input.closest('.model-track') || !getGlassEngine()) return;
    input.dataset.fcRange = '';
    let host = input.closest<HTMLElement>('.dual-range');
    if (!host) { host = document.createElement('span'); input.before(host); host.append(input); }
    host.classList.add('fc-range-host');
    if (!Array.from(host.querySelectorAll<HTMLInputElement>('input[type="range"]')).some(range => rangeUpdates.has(range))) {
      host.querySelectorAll(':scope > .fc-range-thumb').forEach(thumb => thumb.remove());
    }
    const thumb = document.createElement('span'); thumb.className = 'fc-range-thumb'; thumb.setAttribute('aria-hidden', 'true'); host.append(thumb);
    const sync = () => {
      const min = Number(input.min || 0), max = Number(input.max || 100);
      const fraction = max > min ? Math.min(1, Math.max(0, (Number(input.value) - min) / (max - min))) : 0;
      thumb.style.left = `calc(10px + (100% - 20px) * ${fraction})`;
    };
    input.addEventListener('input', sync); input.addEventListener('change', sync); sync();
    rangeUpdates.set(input, { sync, thumb });
    changed = layer(thumb, 'thumb', input) || changed;
  });
  // Existing application code occasionally replaces a button's entire label.
  // Reattach its original optical canvas rather than replace or clone the button.
  for (const { host } of entries.values()) {
    if (host.dataset.fcGlass !== 'button') continue;
    const canvas = canvases.get(host);
    if (canvas && !host.contains(canvas)) host.prepend(canvas);
  }
  if (changed) root.render(<>{Array.from(entries.values(), entry => createPortal(entry.node, entry.host, String(entry.id)))}</>);
}

function placeCanvas(host: HTMLElement) {
  const canvas = canvases.get(host) || host.querySelector<HTMLCanvasElement>(':scope > canvas');
  if (!canvas || !host.isConnected) return;
  canvases.set(host, canvas);
  if (host.firstElementChild !== canvas) host.prepend(canvas);
}

function needsDiscovery(record: MutationRecord) {
  const target = record.target instanceof Element ? record.target : record.target.parentElement;
  if (target?.closest('.fc-react-owned, .table-wrap')) return false;
  return [...record.addedNodes, ...record.removedNodes].some(node => {
    if (!(node instanceof HTMLElement) || node.tagName === 'CANVAS') return false;
    if (!node.isConnected) return true;
    return !node.closest('.fc-react-owned, .fc-glass-select, .fc-glass-check, .fc-glass-text, .fc-glass-field, .fc-range-thumb');
  });
}

let queued = false;
const observer = new MutationObserver(records => {
  // Text/status updates and React's optical DOM do not add application controls.
  for (const record of records) {
    if (record.target instanceof HTMLElement && record.target.dataset.fcGlass === 'button') placeCanvas(record.target);
  }
  if (!records.some(needsDiscovery)) return;
  if (queued) return;
  queued = true;
  requestAnimationFrame(() => {
    queued = false;
    discover();
  });
});
observer.observe(document.body, { childList: true, subtree: true });
function syncTheme() { document.documentElement.classList.toggle('dark', dark()); }
syncTheme();
new MutationObserver(syncTheme).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
darkMedia.addEventListener('change', syncTheme);
document.documentElement.dataset.glassRuntime = 'official';
document.documentElement.dataset.glassRenderer = getGlassEngine() ? 'webgl2' : 'fallback';
discover();
installHelpChat();
installCodeEditor();
installGraphProgress();
window.figurecheckClipboard = clipboardBlock;
window.figurecheckHeadings = tableHeadings;
installFormulaEditor();
installSheetMenu();
document.addEventListener('input', event => {
  if (!(event.target instanceof HTMLInputElement) || !event.target.hasAttribute('data-range-bound')) return;
  event.target.closest('.axis-range')?.querySelectorAll<HTMLInputElement>('input[type="range"]')
    .forEach(input => rangeUpdates.get(input)?.sync());
});
