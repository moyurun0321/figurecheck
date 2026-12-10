"""Blue material fallbacks for the official interactive Liquid Glass renderer."""

from pathlib import Path


def load_glass_asset(filename: str) -> tuple[bytes, str] | None:
    types = {
        "glass.js": "text/javascript; charset=utf-8",
        "glass.css": "text/css; charset=utf-8",
        "glass.js.LEGAL.txt": "text/plain; charset=utf-8",
        "LICENSE.txt": "text/plain; charset=utf-8",
    }
    if filename not in types:
        return None
    return (Path(__file__).with_name("static") / "glass" / filename).read_bytes(), types[filename]

GLASS_CSS = r"""
:root {
    color-scheme: light;
    --bg: #edf0f5; --surface: #f6f7fa; --panel: #ffffff;
    --panel-soft: #f1f3f7; --text: #202630; --muted: #58616d;
    --line: #dce2eb; --line-strong: #c6cfdb;
    --accent: #1267b3; --accent-hover: #0e5b9f; --accent-soft: #e8f3fd;
    --focus: #2778c4; --blue: #1267b3; --blue-soft: #e8f3fd;
    --green: #16855b; --danger: #a53834; --danger-bg: #fceeea;
    --glass: rgba(255,255,255,.8); --glass-edge: rgba(255,255,255,.94);
    --glass-shine: rgba(255,255,255,.8); --glass-low: rgba(255,255,255,.28);
    --canvas-end: #e5eaec; --shadow: 0 12px 36px rgba(28,43,37,.1);
    --button-shadow: inset 0 1px 0 var(--glass-edge), 0 2px 5px rgba(28,43,37,.07);
    --selected: #ffffff;
}
html[data-theme="dark"] {
    color-scheme: dark;
    --bg: #191c21; --surface: #22262d; --panel: #282e37;
    --panel-soft: #232831; --text: #f0f3f8; --muted: #b4bdca;
    --line: #3c4450; --line-strong: #566170;
    --accent: #8cc8f4; --accent-hover: #a6d8ff; --accent-soft: #20374c;
    --focus: #88c4f4; --blue: #8cc8f4; --blue-soft: #20374c; --green: #83d8ae;
    --danger: #ffb9ad; --danger-bg: #452c2a;
    --glass: rgba(39,45,55,.88); --glass-edge: rgba(255,255,255,.19);
    --glass-shine: rgba(255,255,255,.08); --glass-low: rgba(255,255,255,.02);
    --canvas-end: #232830; --shadow: 0 12px 36px rgba(0,0,0,.22);
    --button-shadow: inset 0 1px 0 var(--glass-edge), 0 2px 5px rgba(0,0,0,.18);
    --selected: #344153;
}
@media (prefers-color-scheme: dark) {
    html[data-theme="system"] {
        color-scheme: dark;
        --bg: #191c21; --surface: #22262d; --panel: #282e37;
        --panel-soft: #232831; --text: #f0f3f8; --muted: #b4bdca;
        --line: #3c4450; --line-strong: #566170;
        --accent: #8cc8f4; --accent-hover: #a6d8ff; --accent-soft: #20374c;
        --focus: #88c4f4; --blue: #8cc8f4; --blue-soft: #20374c; --green: #83d8ae;
        --danger: #ffb9ad; --danger-bg: #452c2a;
        --glass: rgba(39,45,55,.88); --glass-edge: rgba(255,255,255,.19);
        --glass-shine: rgba(255,255,255,.08); --glass-low: rgba(255,255,255,.02);
        --canvas-end: #232830; --shadow: 0 12px 36px rgba(0,0,0,.22);
        --button-shadow: inset 0 1px 0 var(--glass-edge), 0 2px 5px rgba(0,0,0,.18);
        --selected: #344153;
    }
}
body {
    background: linear-gradient(135deg,var(--bg),var(--canvas-end));
    background-color: var(--bg);
    font-family: "Segoe UI Variable", "Segoe UI", Arial, sans-serif;
    -webkit-font-smoothing: antialiased;
}
button, .button, .icon-button, .toolbar-button, select, input, textarea {
    transition: background-color 150ms ease, border-color 150ms ease, box-shadow 150ms ease;
}
:where(button,a,input,select,textarea):focus-visible {
    outline: 2px solid var(--focus); outline-offset: 3px;
}
.app-shell { gap: 12px; padding: 12px; }
.controls {
    border: 1px solid var(--glass-edge); border-radius: 8px;
    background: var(--glass); box-shadow: var(--shadow);
    backdrop-filter: blur(18px) saturate(125%); -webkit-backdrop-filter: blur(18px) saturate(125%);
}
.controls-inner { padding: 18px 18px 14px; }
.brand-row { display: grid; grid-template-columns: minmax(0,1fr) auto auto auto auto; gap: 9px 7px; margin-bottom: 18px; }
.brand-row .brand-title { grid-column: 1 / 4; }
.brand-row .version-badge { grid-column: 4 / 6; justify-self: end; }
.brand-row .brand-spacer { display: none; }
.brand-row .autosave-state { grid-column: 1 / 3; }
.brand-row #saves-button { grid-column: 3; }
.brand-row .tutorial-guide-button { grid-column: 1 / 3; grid-row: 2; }
.brand-row:has(.tutorial-guide-button) #saves-button { grid-column: 3; }
.brand-title { font-size: 20px; font-weight: 650; }
.brand-mark { width: 28px; height: 28px; flex-basis: 28px; object-fit: contain; }
.version-badge, html[data-theme] .version-badge {
    background: var(--accent-soft); color: var(--accent); border: 1px solid var(--line);
    border-radius: 999px; padding: 2px 8px; font-size: 11px;
}
.control-tabs, .stats-subtabs, .workspace-tabs, .mode-switch {
    gap: 3px; padding: 4px; min-height: 42px; border: 1px solid var(--line);
    border-radius: 999px; background: var(--panel-soft); box-shadow: inset 0 1px 3px rgba(0,0,0,.035);
}
.control-tabs { margin-bottom: 5px; }
.tab-button, .stats-subtab, .workspace-tab {
    min-height: 32px; padding: 6px 12px; border: 1px solid transparent;
    border-radius: 999px; color: var(--muted); background: transparent; white-space: nowrap;
}
.tab-button:hover, .workspace-tab:hover, .stats-subtab:hover { background: var(--glass-low); color: var(--text); }
.tab-button.active, .workspace-tab.active, .stats-subtab.active, .mode-switch input:checked + span {
    border-color: var(--glass-edge); background: var(--selected); color: var(--accent);
    box-shadow: var(--button-shadow); font-weight: 650;
}
.mode-switch span { border: 1px solid transparent; border-radius: 999px; }
.mode-switch input:focus-visible + span, .mode-choice input:focus-visible + span {
    outline: 2px solid var(--focus); outline-offset: 3px;
}
.control-page { padding-top: 16px; }
.control-section {
    border: 0; border-bottom: 1px solid var(--line); border-radius: 0;
    padding: 0 0 18px; margin: 0 0 18px; background: transparent;
}
.control-section legend, html[data-theme] .control-section legend {
    padding: 0 0 12px; color: var(--text); font-size: 13px; font-weight: 650;
}
.field-row { gap: 14px; margin-bottom: 12px; }
.field-row > label, .stack-field > label { font-size: 12px; color: var(--muted); }
input[type="text"], input[type="number"], select, textarea, .field input, .field textarea {
    min-height: 38px; padding-block: 8px; border-radius: 8px; border-color: var(--line-strong);
    background: var(--glass); color: var(--text); box-shadow: inset 0 1px 2px rgba(0,0,0,.025);
}
select { background-color: var(--panel); }
select option { background: var(--panel); color: var(--text); }
input::placeholder, textarea::placeholder { color: var(--muted); opacity: .85; }
.button, button.toolbar-button, .icon-button, .workspace-add-pane, .download-button,
.public-actions .button, .tutorial-header-actions .button, button.primary {
    border: 1px solid var(--line-strong); border-radius: 999px; color: var(--text);
    background: linear-gradient(165deg,var(--glass-shine),var(--glass-low)),var(--glass);
    box-shadow: var(--button-shadow); font-weight: 600;
}
.button { min-height: 38px; padding: 9px 14px; }
.button:hover, .icon-button:hover, .toolbar-button:hover, .workspace-add-pane:hover, .download-button:hover {
    border-color: var(--accent); background-color: var(--accent-soft); color: var(--accent);
}
.button:active, .icon-button:active, .toolbar-button:active { box-shadow: inset 0 2px 4px rgba(0,0,0,.12); }
.button.primary, button.primary, .download-button.primary {
    background: linear-gradient(175deg,rgba(255,255,255,.18),transparent),#1267b3;
    border-color: #0e5b9f; color: #fff; box-shadow: inset 0 1px 0 rgba(255,255,255,.28),0 3px 8px rgba(18,103,179,.16);
}
.button.primary:hover, button.primary:hover { background-color: #0e5b9f; color: #fff; }
.button.danger { color: var(--danger); border-color: color-mix(in srgb,var(--danger) 35%,var(--line)); background: var(--danger-bg); }
.button:disabled, button:disabled, .button[aria-disabled="true"] {
    opacity: .5; cursor: not-allowed; box-shadow: none;
}
.icon-button { width: 36px; height: 36px; min-width: 36px; }
.check-row { gap: 9px; margin: 10px 0; line-height: 1.5; }
.check-row input { accent-color: var(--accent); }
.checks { border-radius: 8px; background: var(--panel-soft); }
.dual-range-track { height: 6px; border-radius: 999px; }
.dual-range input[type="range"]::-webkit-slider-thumb {
    background: var(--selected); border: 2px solid var(--accent); box-shadow: var(--button-shadow);
}
.dual-range input[type="range"]::-moz-range-thumb { background: var(--selected); border-color: var(--accent); }
.workspace { background: transparent; gap: 12px; }
.workspace-toolbar {
    min-height: 58px; gap: 12px; padding: 7px 10px; border: 1px solid var(--glass-edge);
    border-radius: 8px; background: var(--glass); box-shadow: var(--shadow);
    backdrop-filter: blur(18px) saturate(125%); -webkit-backdrop-filter: blur(18px) saturate(125%);
}
.workspace-tabs { min-height: 40px; align-self: center; }
.workspace-tab { min-height: 30px; font-size: 12px; }
.workspace-page { padding: 14px; background: var(--surface); }
.workspace-pane-grid { border: 1px solid var(--line); border-radius: 8px; background: var(--surface); }
.workspace-pane-grid.multi-pane { gap: 10px; border: 0; background: transparent; }
.workspace-pane-grid.multi-pane .workspace-page.active { background: var(--surface); border: 1px solid var(--line); border-radius: 8px; }
.workspace-pane-header { align-self: stretch; background: var(--glass); margin: -14px -14px 14px; }
.figure-surface img { background: #fff; }
.status-card, .fit-card, .review-card, .stats-card, .point-card {
    padding: 14px 0; border: 0; border-top: 1px solid var(--line); border-radius: 0; background: transparent;
}
.fit-card[data-state], .review-card { border-left: 3px solid var(--line-strong); padding: 10px 12px; border-radius: 0 8px 8px 0; }
.stats-card .metric { padding: 9px 0; border: 0; border-bottom: 1px solid var(--line); border-radius: 0; background: transparent; }
.metric b { font-weight: 500; color: var(--muted); }
.metric span { font-size: 16px; font-variant-numeric: tabular-nums; }
.table-toolbar { border-radius: 8px 8px 0 0; padding: 9px 10px; background: var(--glass); }
.table-wrap { border-radius: 0 0 8px 8px; background: var(--panel); }
.formula-bar input { border: 0; border-radius: 0; background: transparent; box-shadow: none; }
.data-table .table-cell-input, .data-table .table-header-input {
    border: 0; border-radius: 0; min-height: 30px; padding: 5px 8px; box-shadow: none;
}
.data-table thead th, .sheet-row-header, .cell-reference, .sheet-highlight-cell { background: var(--panel-soft); }
.sheet-column-selector, .sheet-row-header button { border-radius: 0; box-shadow: none; }
.save-manager, .workspace-pane-dialog, .figure-context-menu, .tutorial-tour-popover, .busy-box {
    border: 1px solid var(--glass-edge); border-radius: 8px; background: var(--glass); box-shadow: var(--shadow);
    backdrop-filter: blur(22px) saturate(125%); -webkit-backdrop-filter: blur(22px) saturate(125%);
}
.save-manager-layer, .workspace-pane-dialog-layer, .busy-overlay { background: rgba(12,23,19,.28); backdrop-filter: blur(5px); }
.save-manager-header, .save-status { background: var(--panel); }
.save-entry, .workspace-pane-choices > button { border-radius: 8px; background: var(--panel-soft); }
.workspace-pane-choices > button:hover { background: var(--accent-soft); border-color: var(--accent); }
.upload-page { background: transparent; }
.startup { width: min(820px,100%); margin-top: 4vh; }
.startup-brand { padding-bottom: 20px; border-bottom: 1px solid var(--line); }
.startup-brand .brand-title { font-size: 28px; }
.startup-brand .brand-mark { width: 42px; height: 42px; flex-basis: 42px; }
.startup-card { padding: 12px 0; border: 0; border-radius: 0; box-shadow: none; background: transparent; }
.mode-choice span { border-radius: 8px; background: var(--glass); box-shadow: var(--button-shadow); }
.mode-choice input:checked + span { background: var(--accent-soft); border-color: var(--accent); box-shadow: inset 0 1px 0 var(--glass-edge); }
.tutorial-page, .tutorial-shell, .public-shell { max-width: 1180px; }
.public-header, .tutorial-header { background: transparent; }
.tutorial-header-actions .button, .public-actions .button { width: auto; }
.tutorial-content > h1, .tutorial-hero h1, .public-hero h1, .article-hero h1 { font-size: 40px; letter-spacing: 0; }
.tutorial-section, .tutorial-content section, .science-category, .editorial-note, .source-panel {
    border: 0; border-radius: 0; padding: 20px 0; background: transparent; box-shadow: none;
}
.tutorial-card, .tool-card, .guide-card { border-radius: 8px; background: var(--glass); box-shadow: var(--button-shadow); }
.tutorial-card:hover, .tool-card:hover, .guide-card:hover { border-color: var(--accent); }
.tutorial-practice, .tutorial-next, .tutorial-cta { border-radius: 0; border-width: 1px 0; background: transparent; }
.tutorial-nav-group a.active, .tutorial-nav-home.active { border-radius: 999px; }
@supports not (backdrop-filter: blur(1px)) {
    .controls, .workspace-toolbar, .save-manager, .workspace-pane-dialog, .figure-context-menu, .tutorial-tour-popover, .busy-box { background: var(--panel); }
}
@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after { animation: none !important; transition: none !important; scroll-behavior: auto !important; }
}
@media (forced-colors: active) {
    .controls, .workspace-toolbar, .save-manager, .workspace-pane-dialog { background: Canvas; border: 1px solid CanvasText; }
    .tab-button.active, .stats-subtab.active, .workspace-tab.active { border: 2px solid Highlight; }
}
@media (max-width: 1050px) {
    .app-shell { gap: 8px; padding: 8px; }
    .controls-inner { padding: 14px 12px; }
    .brand-row { gap: 6px; }
    .tab-button { padding-inline: 10px; }
}
@media (max-width: 760px) {
    .app-shell { gap: 10px; }
    .workspace-toolbar { gap: 6px; padding: 6px; }
    .workspace-tabs { max-width: calc(100vw - 128px); }
    .workspace-tab { padding-inline: 9px; }
    .control-tabs { width: 100%; }
    .workspace-page { padding: 10px; }
    .workspace-pane-header { margin: -10px -10px 10px; }
    .tutorial-content > h1, .tutorial-hero h1, .public-hero h1, .article-hero h1 { font-size: 32px; }
    .save-create-row, .save-account-row { flex-wrap: wrap; }
}
"""
