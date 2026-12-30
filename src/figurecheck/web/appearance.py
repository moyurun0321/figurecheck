"""Blue material fallbacks for the official interactive Liquid Glass renderer."""

from pathlib import Path


def load_glass_asset(filename: str) -> tuple[bytes, str] | None:
    if filename == "videos.json":
        from figurecheck.web.lessons import video_catalog

        return video_catalog(), "application/json; charset=utf-8"
    if filename == "public.css":
        from figurecheck.web.ui import PUBLIC_CSS

        return (PUBLIC_CSS + GLASS_CSS).encode(), "text/css; charset=utf-8"
    types = {
        "changelog.css": "text/css; charset=utf-8",
        "changelog.js": "text/javascript; charset=utf-8",
        "home.css": "text/css; charset=utf-8",
        "home.js": "text/javascript; charset=utf-8",
        "workbench.js": "text/javascript; charset=utf-8",
        "series-fits.js": "text/javascript; charset=utf-8",
        "regression.js": "text/javascript; charset=utf-8",
        "workflow.js": "text/javascript; charset=utf-8",
        "figures.js": "text/javascript; charset=utf-8",
        "learning.css": "text/css; charset=utf-8",
        "learning.js": "text/javascript; charset=utf-8",
        "studio.css": "text/css; charset=utf-8",
        "document.js": "text/javascript; charset=utf-8",
        "pane-resize.js": "text/javascript; charset=utf-8",
        "pane-tabs.js": "text/javascript; charset=utf-8",
        "guide.js": "text/javascript; charset=utf-8",
        "guide.css": "text/css; charset=utf-8",
        "dm-sans.woff2": "font/woff2",
        "dm-sans-LICENSE.txt": "text/plain; charset=utf-8",
        "document.css": "text/css; charset=utf-8",
        "updates.js": "text/javascript; charset=utf-8",
        "glass.js": "text/javascript; charset=utf-8",
        "answer-tools.js": "text/javascript; charset=utf-8",
        "cloud.js": "text/javascript; charset=utf-8",
        "cloud.js.LEGAL.txt": "text/plain; charset=utf-8",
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
    --bg: #101113; --surface: #191a1d; --panel: #242529;
    --panel-soft: #202125; --text: #f6f6f7; --muted: #bdc0c8;
    --line: #383a40; --line-strong: #555962;
    --accent: #92c5ff; --accent-hover: #a6d8ff; --accent-soft: #203451;
    --focus: #88c4f4; --blue: #92c5ff; --blue-soft: #203451; --green: #83d8ae;
    --danger: #ffb9ad; --danger-bg: #452c2a;
    --glass: rgba(35,36,40,.88); --glass-edge: rgba(255,255,255,.19);
    --glass-shine: rgba(255,255,255,.08); --glass-low: rgba(255,255,255,.02);
    --canvas-end: #1c1d21; --shadow: 0 12px 36px rgba(0,0,0,.22);
    --button-shadow: inset 0 1px 0 var(--glass-edge), 0 2px 5px rgba(0,0,0,.18);
    --selected: #2d4564;
}
@media (prefers-color-scheme: dark) {
    html[data-theme="system"] {
        color-scheme: dark;
        --bg: #101113; --surface: #191a1d; --panel: #242529;
        --panel-soft: #202125; --text: #f6f6f7; --muted: #bdc0c8;
        --line: #383a40; --line-strong: #555962;
        --accent: #92c5ff; --accent-hover: #a6d8ff; --accent-soft: #203451;
        --focus: #88c4f4; --blue: #92c5ff; --blue-soft: #203451; --green: #83d8ae;
        --danger: #ffb9ad; --danger-bg: #452c2a;
        --glass: rgba(35,36,40,.88); --glass-edge: rgba(255,255,255,.19);
        --glass-shine: rgba(255,255,255,.08); --glass-low: rgba(255,255,255,.02);
        --canvas-end: #1c1d21; --shadow: 0 12px 36px rgba(0,0,0,.22);
        --button-shadow: inset 0 1px 0 var(--glass-edge), 0 2px 5px rgba(0,0,0,.18);
        --selected: #2d4564;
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
body:has(.app-shell) { overflow: hidden; }
.app-shell { gap: 12px; padding: 12px; overflow: hidden; }
html[data-theme="dark"] .brand-mark { background: #eef6ff; }
@media (prefers-color-scheme: dark) {
    html[data-theme="system"] .brand-mark { background: #eef6ff; }
}
.controls {
    border: 1px solid var(--line); border-radius: 8px;
    background: var(--surface); box-shadow: none;
}
.controls { scrollbar-width: thin; scrollbar-color: var(--line-strong) transparent; scroll-padding-top: 124px; }
.controls-inner { min-width: 0; padding: 0 16px 12px; }
.controls-header {
    position: sticky; top: 0; z-index: 5; flex: none; min-width: 0;
    margin: 0 -16px; padding: 12px 16px 10px; background: var(--surface); border-bottom: 1px solid var(--line);
}
.brand-row {
    display: grid; grid-template-columns: auto auto minmax(0,1fr) auto auto auto;
    gap: 1px 7px; margin-bottom: 11px; align-items: center;
}
.brand-row .brand-title { grid-area: 1 / 1; }
.brand-row .version-badge { grid-area: 1 / 2; }
.brand-row .brand-spacer { display: none; }
.brand-row .autosave-state { grid-area: 2 / 1 / 3 / 4; display: block; padding-left: 33px; }
.brand-row #saves-button { grid-area: 1 / 4 / 3 / 5; padding: 4px 10px; font-size: 13px; white-space:nowrap; }
.brand-row .icon-button { grid-row: 1 / 3; }
.brand-row .tutorial-guide-button { grid-area: 2 / 1 / 3 / 4; justify-self: start; font-size: 12px; min-height: 28px; }
.brand-row .icon-button, .brand-row button.toolbar-button:not(.tutorial-guide-button) { min-height: 36px; height: 36px; }
.brand-row .icon-button { min-width: 36px; width: 36px; }
.brand-title { font-size: 18px; font-weight: 700; }
.brand-mark { width: 26px; height: 26px; flex-basis: 26px; object-fit: contain; }
.version-badge, html[data-theme] .version-badge {
    background: var(--accent-soft); color: var(--accent); border: 1px solid var(--line);
    border-radius: 999px; padding: 2px 8px; font-size: 11px;
}
.control-tabs, .stats-subtabs, .workspace-tabs, .mode-switch {
    gap: 3px; padding: 4px; min-height: 42px; border: 1px solid var(--line);
    border-radius: 999px; background: var(--panel-soft); box-shadow: inset 0 1px 3px rgba(0,0,0,.035);
}
.app-shell [hidden] { display: none !important; }
.control-tabs, .workspace-tabs, .stats-subtabs {
    overflow: visible; flex-wrap: wrap; border-radius: 22px;
}
.control-tabs .tab-button, .stats-subtabs .stats-subtab {
    flex: 1 0 auto; font-size: clamp(12px, .93em, 18px); padding-inline: 8px;
}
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
.field-row { gap: 12px; margin-bottom: 10px; }
.field-row > label, .stack-field > label { font-size: clamp(13px, .93em, 19px); color: var(--text); }
.field-row:focus-within > label { color: var(--accent); }
.data-actions { display:flex; flex-wrap:wrap; gap:8px; margin-bottom:14px; }
.data-actions .button { min-width:0; flex:1 1 145px; height:auto; margin:0; text-align:center; overflow-wrap:anywhere; }
.app-shell:has(.workspace-page.active[data-workspace-page="data"]) [data-open-workspace="data"] { display:none; }
.controls [data-page=data] > .control-section { padding-block:10px; margin-bottom:14px; border-bottom:1px solid var(--line); }
.controls [data-page=data] > .control-section legend { color:var(--accent); font-size:15px; }
.controls [data-page=data] .field-row:last-child { margin-bottom:0; }
.control-page, .control-section, .field-row > *, .stack-field, .stats-subpage, .metric, .checks {
    min-width: 0; overflow-wrap: anywhere;
}
.field-row:has(.color-line) { grid-template-columns: minmax(0,1fr); gap: 5px; }
.color-line { grid-template-columns: minmax(100px, .85fr) minmax(0, 1.4fr); }
.legend-controls:not(:has([name="show_legend"]:checked)) .check-row:has([name="show_data_legend"]),
.legend-controls:not(:has([name="show_legend"]:checked)) .field-row,
.legend-controls:not(:has([name="show_data_legend"]:checked)) .field-row:has([name="data_label"]),
.controls-inner:has(.settings-page.active) > .fit-card,
.controls-inner:has([name="fit_model"] option[value="None"]:checked) > .fit-card,
.controls-inner:not(:has([name="fit_model"] option:is([value="Polynomial"],[value="Fourier"]):checked)) .fit-diagnostics,
.settings-page:not(:has([name="export_format"] option[value="JPEG"]:checked)) .field-row:has([name="jpeg_quality"]) {
    display: none;
}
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
.button { min-height: 40px; padding: 10px 16px; }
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
.icon-button { width: 40px; height: 40px; min-width: 40px; }
.workspace-add-pane, button.toolbar-button { min-height: 40px; }
.check-row { gap: 9px; margin: 10px 0; line-height: 1.5; align-items: center; cursor: pointer; font-size: clamp(13px, .93em, 19px); }
.check-row:has(:disabled) { cursor: not-allowed; color: var(--muted); }
.check-row input { accent-color: var(--accent); }
.checks { border-radius: 8px; background: var(--panel-soft); }
.dual-range-track { height: 6px; border-radius: 999px; }
.dual-range input[type="range"]::-webkit-slider-thumb {
    background: var(--selected); border: 2px solid var(--accent); box-shadow: var(--button-shadow);
}
.dual-range input[type="range"]::-moz-range-thumb { background: var(--selected); border-color: var(--accent); }
.workspace { background: transparent; gap: 12px; container-type: inline-size; }
.workspace-toolbar {
    min-height: 60px; flex: none; gap: 8px; padding: 8px 12px; border: 1px solid var(--line);
    border-radius: 8px; background: var(--surface); box-shadow: none;
}
.workspace-tabs { min-height: 40px; align-self: center; }
.workspace-tab { min-height: 32px; font-size: clamp(13px, .93em, 18px); }
.workspace-add-pane { font-size: 13px; }
.workspace-page { padding: 14px; background: var(--surface); }
.workspace-pane-grid { border: 1px solid var(--line); border-radius: 8px; background: var(--surface); }
.workspace-pane-grid.multi-pane { gap: 10px; border: 0; background: transparent; }
.workspace-pane-grid.multi-pane .workspace-page.active { background: var(--surface); border: 1px solid var(--line); border-radius: 8px; }
.workspace-pane-header { align-self: stretch; background: var(--glass); margin: -14px -14px 14px; }
.workspace-pane-grid.multi-pane .workspace-page.pane-focused { border-color: var(--focus); }
.workspace-page.pane-focused > .workspace-pane-header strong { color: var(--accent); }
.figure-surface { min-height: 0; }
.figure-surface img { position: absolute; inset: 0; width: 100%; height: 100%; max-height: none; background: transparent; }
.workspace-page.figure-frozen .workspace-pane-header strong::after { content: "  (frozen)"; color: var(--accent); }
.workspace-pane-header button { width: 30px; height: 30px; }
.workspace-pane-dialog { max-height: calc(100dvh - 36px); overflow: auto; }
.workspace-pane-choices > button .fc-glass-label { margin: 0; color: var(--text); font-size: 14px; }
.workspace-pane-choices > button .fc-glass-label span { font-size: 12px; }
.workspace-pane-choices > button .fc-glass-label strong { color: var(--text); }
@container (max-width: 860px) {
    .workspace-pane-grid.multi-pane:not(.four-panes) {
        grid-template-columns: minmax(0,1fr); grid-auto-rows: minmax(260px, 1fr); overflow-y: auto;
    }
}
@container (max-width: 580px) {
    .workspace-pane-grid.four-panes { grid-template-columns: 1fr; grid-template-rows: repeat(4, minmax(260px, 1fr)); overflow: auto; }
    .workspace-toolbar { gap: 4px; padding: 6px; }
    .workspace-tab { padding-inline: 8px; }
}
.status-card, .fit-card, .review-card, .stats-card, .point-card {
    padding: 14px 0; border: 0; border-top: 1px solid var(--line); border-radius: 0; background: transparent;
}
.fit-card[data-state], .review-card { border-left: 3px solid var(--line-strong); padding: 10px 12px; border-radius: 0 8px 8px 0; }
.stats-card .metric { padding: 9px 0; border: 0; border-bottom: 1px solid var(--line); border-radius: 0; background: transparent; }
.metric b { font-weight: 500; color: var(--muted); }
.metric span { font-size: 16px; font-variant-numeric: tabular-nums; }
.status-card { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 4px 12px; overflow-wrap: anywhere; }
"""

SHEET_CSS = r"""
.table-editor { display: flex; flex-direction: column; min-height: 0; flex: 1; container-type: inline-size; }
.table-toolbar { gap: 6px; border-radius: 8px 8px 0 0; padding: 7px 9px; background: var(--panel-soft); }
.table-toolbar .icon-button { width: 32px; height: 32px; min-height: 32px; min-width: 32px; padding: 0; font-size: 10px; }
.table-toolbar .button { font-size: 13px; }
.sheet-divider { height: 20px; border-left: 1px solid var(--line-strong); margin: 0 4px; }
.table-toolbar [aria-pressed="true"] { color: var(--accent); background: var(--accent-soft); border-color: var(--accent); }
.sheet-filter, .sheet-footer { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 12px; }
.sheet-filter { background: var(--accent-soft); justify-content: space-between; padding: 6px 10px; margin: 8px 0; color: var(--accent); }
.sheet-footer { min-height: 25px; color: var(--muted); font-variant-numeric: tabular-nums; }
.sheet-footer .note { margin: 0; }
#sheet-summary { margin-left: auto; white-space: pre-wrap; }
.cell-reference { padding: 0 7px; }
.table-wrap { scroll-padding: 60px 0 0 48px; overscroll-behavior: contain; }
.data-table .sheet-marked .sheet-row-header { box-shadow: inset 4px 0 var(--accent); }
.data-table .sheet-marked td:not(.sheet-cell-in-range) { background: var(--accent-soft); }
.data-table .sheet-plotted .sheet-row-header button { color: var(--accent); font-weight: 700; }
.data-table .sheet-cell.sheet-cell-in-range { background: color-mix(in srgb, var(--accent) 16%, var(--panel)); }
.data-table .sheet-fill-handle { touch-action: none; bottom: 0; right: 0; width: 8px; height: 8px; }
.table-editor .data-table .sheet-cell input { font-variant-numeric: tabular-nums; }
.data-table .table-header-input { cursor: text; }
@container (max-width: 580px) {
    .table-toolbar { gap: 4px; padding: 5px; }
    .table-toolbar .button { padding-inline: 7px; font-size: 12px; }
    .table-toolbar-spacer, .sheet-divider { display: none; }
    .table-save-state { margin-left: auto; font-size: 11px; }
    .sheet-column-actions { flex-wrap: nowrap !important; overflow: auto !important; }
    .sheet-column-actions strong { display: none; }
}
@container (max-width: 375px) {
    .table-toolbar .button:has(svg) { width: 32px; padding: 0; gap: 0; }
    .table-toolbar .button:has(svg) .fc-glass-label { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
    .sheet-footer:has(#sheet-summary:empty):not(:has(.note)) { display: none; }
}
.table-toolbar, .formula-bar, .sheet-column-actions { flex-shrink: 0; }
.table-editor.dirty .table-save-state { color: var(--warning); }
.table-inline-error { color: var(--danger); overflow-wrap: anywhere; }
.sheet-column-actions { flex-wrap: wrap; overflow: visible; }
.sheet-column-actions strong { min-width: 0; white-space: normal; overflow-wrap: anywhere; }
.table-wrap { border-radius: 0 0 8px 8px; background: var(--panel); min-height: 110px; max-height: none; }
.data-table { font-size: clamp(13px, .93em, 18px); }
.sheet-column-selector { height: 26px; font-size: 12px; gap: 6px; }
.sheet-column-role { padding: 1px 5px; background: var(--accent-soft); border-radius: 4px; font-size: 10px; }
.sheet-column-header.sheet-column-selected .sheet-column-selector { background: #1267b3; color: #fff; }
.sheet-column-header.sheet-column-selected .sheet-column-role { background: #ffffff26; color: #fff; }
.sheet-cell:focus-within { z-index: 1; }
.data-table tr:last-child .sheet-fill-handle { bottom: 0; }
.data-table td:last-child .sheet-fill-handle { right: 0; }
.data-table tr:has(.sheet-cell-selected) .sheet-row-header { background: var(--accent-soft); }
.data-table tr:has(.sheet-cell-selected) .sheet-row-header button { color: var(--accent); font-weight: 700; }
.formula-bar input { border: 0; border-radius: 0; background: transparent; box-shadow: none; }
.data-table .table-cell-input, .data-table .table-header-input {
    border: 0; border-radius: 0; min-height: 30px; padding: 5px 8px; box-shadow: none;
}
.data-table thead th, .sheet-row-header, .cell-reference { background: var(--panel-soft); }
.sheet-column-selector, .sheet-row-header button { border-radius: 0; box-shadow: none; }
"""

PHONE_CSS = """
.phone-nav, .phone-plot-tools, .phone-range { display: none; }
@media (max-width: 860px), (max-width: 980px) and (max-height: 540px) and (pointer: coarse) {
    .app-shell {
        width: 100%; height: var(--phone-height, 100dvh); min-height: 0; padding: 0;
        grid-template: minmax(0, 1fr) auto / minmax(0, 1fr); gap: 0;
        padding-inline: env(safe-area-inset-left) env(safe-area-inset-right);
    }
    .app-shell .workspace, .app-shell .controls { grid-area: 1 / 1; min-height: 0; width: 100%; border: 0; border-radius: 0; }
    .app-shell .workspace { gap: 0; container-type: normal; }
    .app-shell .controls { overflow: hidden auto; overscroll-behavior: contain; }
    .app-shell:not([data-tools]) .controls, .app-shell[data-tools] .workspace,
    .workspace-toolbar, .workspace-pane-grid.multi-pane .workspace-page:not(.pane-focused),
    .workspace-pane-grid.multi-pane .workspace-pane-header { display: none; }
    .app-shell .workspace .workspace-pane-grid {
        grid-template: minmax(0,1fr) / minmax(0,1fr); gap: 0; overflow: hidden;
        border-radius: 0; border: 0;
    }
    .app-shell .workspace-pane-grid .workspace-page.active {
        min-height: 0; grid-area: 1 / 1; border: 0; border-radius: 0; padding: 0;
    }
    .workspace-page.reference-workspace.active, .workspace-page.results-workspace.active { padding: 10px; }
    .phone-nav, .phone-plot-tools {
        display: flex; background: var(--surface); align-items: center;
        gap: 4px; padding: 5px 8px; border-top: 1px solid var(--line);
    }
    .phone-nav { grid-area: 2 / 1; padding-bottom: max(6px, env(safe-area-inset-bottom)); }
    .phone-nav button, .phone-plot-tools button {
        appearance: none; border: 1px solid transparent; background: transparent; color: var(--muted);
        border-radius: 14px; min-height: 44px; margin: 0; display: flex; align-items: center; justify-content: center;
        font-weight: 600; touch-action: manipulation;
    }
    .phone-nav button {
        flex: 1 1 0; min-width: 0; padding: 6px 1px; font-size: 12px; line-height: 1.2;
        overflow-wrap: anywhere; flex-direction: column-reverse; gap: 4px;
    }
    .phone-nav button[aria-current="page"] {
        color: var(--accent); border-color: var(--glass-edge);
        background: var(--selected); box-shadow: inset 0 1px 0 var(--glass-shine);
    }
    .phone-nav button:active, .phone-plot-tools button:active { background: var(--accent-soft); }
    .phone-plot-tools { display: none; flex: none; border-top: 0; border-bottom: 1px solid var(--line); gap: 0; }
    .workspace:has(.figure-workspace.pane-focused) .phone-plot-tools { display: flex; }
    .phone-plot-tools .brand-title { margin-right: auto; font-size: 16px; }
    .phone-plot-tools button { width: 44px; padding: 0; font-size: 13px; color: var(--text); }
    .phone-plot-tools [data-zoom="reset"] { width: 54px; font-variant-numeric: tabular-nums; color: var(--accent); }
    .phone-plot-tools button:disabled { opacity: .42; }
    .figure-surface { overflow: hidden; touch-action: none; user-select: none; -webkit-touch-callout: none; }
    .figure-surface img { transform: translate(var(--pan-x, 0), var(--pan-y, 0)) scale(var(--magnification, 1)); }
    .figure-context-menu button { min-height: 44px; }
    .app-shell .control-tabs .tab-button, .app-shell .stats-subtab { min-height: 40px; }
    .app-shell .controls input:not([type=checkbox],[type=radio]), .app-shell .table-editor input { font-size: 16px; }
    .app-shell .data-table .table-cell-input, .app-shell .data-table .table-header-input,
    .app-shell .sheet-row-header button { height: 40px; }
    .app-shell .sheet-column-selector { height: 36px; font-size: 13px; }
    .app-shell .sheet-row-header, .app-shell .sheet-corner-header { min-width: 40px; width: 40px; }
    .app-shell .table-wrap { flex: 1; border-radius: 0; scroll-padding: 82px 4px 4px 42px; }
    .app-shell .table-toolbar { gap: 4px; padding: 5px 6px; border-radius: 0; }
    .app-shell .table-toolbar .icon-button, .app-shell .table-toolbar .button { min-height: 40px; min-width: 40px; }
    .app-shell .table-toolbar .button[data-icon=chart] {
        margin-left: auto; padding-inline: 10px; width: auto; gap: 5px; max-width: 44%;
    }
    .app-shell .table-toolbar [data-icon=chart]:has(svg) .fc-glass-label {
        position: static; width: auto; height: auto; clip-path: none; white-space: normal;
    }
    .app-shell .table-save-state { font-weight: 500; font-size: 12px; }
    .app-shell .sheet-footer { padding-inline: 8px; }
    .app-shell .sheet-column-actions { flex-wrap: nowrap; overflow-x: auto; }
    .app-shell .sheet-column-actions .button { min-height: 38px; }
    .app-shell .formula-bar { grid-template-columns: minmax(56px,auto) 26px minmax(0,1fr) auto; }
    .app-shell .formula-bar input { height: 40px; min-width: 0; }
    .phone-range {
        display: flex; flex-direction: row-reverse; align-items: center; gap: 5px;
        padding-inline: 9px; font-size: 13px; font-weight: 600; color: var(--accent);
        background: var(--panel-soft); border: 0; border-left: 1px solid var(--line);
    }
    .phone-range[aria-pressed=true] { color: white; background: #1267b3; }
    .phone-range svg { width: 17px; }
    .app-shell .sheet-cell.sheet-fill-source { z-index: 2; }
    .app-shell .sheet-cell .sheet-fill-handle {
        height: 18px; width: 18px; border-radius: 50%; right: -6px; bottom: -6px;
        border: 2px solid var(--panel); background: var(--accent); touch-action: none;
    }
    .app-shell .sheet-fill-handle::after { content: ""; position: absolute; inset: -11px; }
    .app-shell .data-table tr:last-child .sheet-fill-handle { bottom: 0; }
    .app-shell .data-table td:last-child .sheet-fill-handle { right: 0; }
    .app-shell[data-keyboard] .phone-nav, .app-shell[data-keyboard] .table-toolbar:not(:has([role=alert]:not([hidden]))),
    .app-shell[data-keyboard] .sheet-footer { display: none; }
    .app-shell[data-keyboard] { position: fixed; inset: var(--phone-top, 0) 0 auto; }
    .app-shell[data-keyboard] .controls-header { position: static; }
    @media (max-width: 560px) {
        .app-shell .table-save-state { flex-basis: 100%; text-align: right; }
        .app-shell .table-toolbar:has(.table-inline-error:not([hidden])) .table-save-state { display: none; }
    }
    @media (max-width: 359px) {
        .phone-nav { gap: 1px; padding-inline: 3px; }
        .phone-nav button { font-size: 11px; }
        .phone-plot-tools .brand-title { font-size: 0; }
        .app-shell .table-toolbar { gap: 2px; }
        .app-shell .table-toolbar [data-icon=chart]:has(svg) .fc-glass-label {
            position: absolute; clip-path: inset(50%); width: 1px; height: 1px;
        }
    }
    @media (orientation: landscape) and (max-height: 540px) {
        .app-shell { grid-template: minmax(0, 1fr) / minmax(0, 1fr) 82px; }
        .phone-nav { grid-area: 1 / 2; flex-direction: column; border: 0; border-left: 1px solid var(--line);
            padding: 4px; gap: 2px; overflow: auto; }
        .phone-nav button { flex: 1 0 48px; max-height: 85px; width: 100%; font-size: 11px; }
        .phone-plot-tools { padding-block: 0; }
        .app-shell .table-toolbar { padding-block: 3px; }
        .app-shell .table-save-state { flex-basis: auto; }
        .app-shell .table-workspace { overscroll-behavior: contain; }
        .app-shell .table-wrap { min-height: 142px; }
        .app-shell[data-keyboard] { grid-template-columns: 1fr; }
        .app-shell[data-keyboard] .data-table thead { visibility: collapse; }
        .app-shell[data-keyboard] .data-table thead:focus-within { visibility: visible; }
        .app-shell[data-keyboard] .table-wrap { min-height: 60px; scroll-padding-top: 0; }
    }
}
"""

GLASS_CSS += r"""
.save-manager, .workspace-pane-dialog, .figure-context-menu, .tutorial-tour-popover, .busy-box {
    border: 1px solid var(--glass-edge); border-radius: 8px; background: color-mix(in srgb, var(--surface) 96%, transparent); box-shadow: var(--shadow);
    backdrop-filter: blur(22px) saturate(125%); -webkit-backdrop-filter: blur(22px) saturate(125%);
}
.save-manager-layer, .workspace-pane-dialog-layer, .busy-overlay { background: rgba(12,23,19,.28); backdrop-filter: blur(5px); }
.save-manager-header, .save-status { background: var(--panel); }
.workspace-pane-dialog-status { color: var(--muted) !important; }
.save-manager, .workspace-pane-dialog { overflow-x: hidden; overscroll-behavior: contain; }
.save-privacy a { color: var(--accent); }
.save-create-row input { min-height: 38px; }
.save-entry, .workspace-pane-choices > button { border-radius: 8px; background: var(--panel-soft); }
.workspace-pane-choices > button:hover { background: var(--accent-soft); border-color: var(--accent); }
.upload-page { height: 100dvh; min-height: 0; padding: 24px; overflow-x: hidden; background: transparent; }
.startup { width: min(600px,100%); margin-top: clamp(0px, 5vh, 52px); }
.startup-brand { justify-content:space-between; padding-bottom: 20px; border-bottom: 1px solid var(--line); }
.startup-brand .button { width:auto; margin:0; }
.startup-brand .brand-title { font-size: 28px; }
.startup-brand .brand-mark { width: 42px; height: 42px; flex-basis: 42px; }
.startup-card { padding: 12px 0; border: 0; border-radius: 0; box-shadow: none; background: transparent; }
.startup-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.startup-upload {
    display: grid; grid-template-columns: minmax(0,1fr) auto; align-items: center; gap: 12px; margin-top: 10px;
    background: var(--panel); padding: 12px; border: 1px solid var(--line-strong); border-radius: 8px;
}
.startup-upload input { min-width: 0; width: 100%; color: var(--muted); }
.startup-upload input::file-selector-button {
    border: 1px solid var(--line); border-radius: 6px; padding: 8px 12px; cursor: pointer;
    color: var(--accent); background: var(--accent-soft); margin-right: 10px; font: inherit;
}
.startup-upload .button, .startup-save-actions .button { margin: 0; }
.startup-save-actions { gap: 12px; margin-top: 14px; }
.startup-resources { display: flex; flex-wrap: wrap; justify-content: center; gap: 10px 22px; margin: 22px 0; }
.startup-resources a { color: var(--accent); text-decoration: none; font-weight: 600; }
.startup-resources a:hover { text-decoration: underline; }
.upload-page .startup-upload { display:block; padding:0; border:0; background:none; }
.startup-upload label { position:relative; background:var(--accent-soft); min-height:124px; display:flex; flex-direction:column; justify-content:center; align-items:center; gap:6px; color:var(--accent); border:1px dashed var(--accent); border-radius:8px; }
.startup-upload label:focus-within,.startup-upload label:hover { outline:2px solid var(--accent); }
.startup-upload label input { position:absolute; inset:0; cursor:pointer; height:100%; opacity:0; }
.startup-upload label small { color:var(--muted); font-size:13px; }
.startup .workspace-options { margin:22px 0 0; }
.workspace-options summary { width:fit-content; color:var(--muted); font-size:14px; cursor:pointer; margin:auto; }
.workspace-options .startup-grid { margin-top:16px; }
.startup .startup-card h1 { font-size:25px; line-height:1.25; margin:0 0 18px; }
.startup .build-note { margin-top:0; }
#release-notice:not([hidden]) { position:fixed; bottom:18px; left:50%; transform:translateX(-50%); display:flex; align-items:center; gap:12px; width:max-content; max-width:94%; z-index:95; color:var(--text); background:var(--panel); border:1px solid var(--line); padding:10px 14px; border-radius:8px; box-shadow:var(--shadow); font-size:14px; }
#release-notice a { color:var(--accent); font-weight:600; }
#release-notice button { border:0; color:inherit; background:none; font-size:22px; cursor:pointer; min-width:32px; }
.download-panel { background: var(--surface); }
.mode-choice span { border-radius: 8px; background: var(--panel); box-shadow: none; }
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
    .controls-inner { padding: 0 12px 12px; }
    .controls-header { margin-inline: -12px; padding: 10px 12px; }
}
@media (min-width: 861px) and (max-width: 980px) {
    .app-shell { grid-template-columns: 400px minmax(0, 1fr); height: 100dvh; }
    .controls { overflow: hidden auto; }
}
@media (max-width: 980px) {
    .workspace, .workspace-page { min-height: 0; }
    .workspace-pane-grid.multi-pane { grid-template-columns: minmax(0,1fr); grid-template-rows: none; grid-auto-rows: minmax(250px, 1fr); overflow-y: auto; }
}
@media (max-width: 860px) {
    .app-shell { min-height: 0; height: 100dvh; grid-template-rows: minmax(0, 45fr) minmax(0, 55fr); }
    .workspace { grid-row: 1; gap: 6px; }
    .controls { overflow: hidden auto; }
    .controls-inner { min-height: 100%; }
    .workspace-pane-grid.multi-pane:not(.four-panes), .workspace-pane-grid.multi-pane.four-panes {
        grid-template-rows: none; grid-auto-rows: minmax(285px, 100%);
    }
    .workspace-toolbar { min-height: 0; }
    .controls-header { padding-block: 8px; }
    .brand-row { margin-bottom: 7px; }
    .upload-page { padding: 16px; }
    .startup { margin-top: 4px; }
}
@media (max-width: 560px) {
    .startup-grid, .startup-upload { grid-template-columns: minmax(0,1fr); gap: 8px; }
    .startup-brand { margin-bottom: 8px; }
    .startup-brand .brand-title { font-size: 23px; }
    .startup-brand .brand-mark { width: 34px; height: 34px; flex-basis: 34px; }
    .mode-choices { gap: 8px; margin: 12px 0; }
    .mode-choice span { min-height: 0; padding: 12px; }
    .field-row { gap: 5px; }
    .control-tabs .tab-button { padding-inline: 5px; font-size: 12px; }
    .brand-row { column-gap: 5px; }
    .brand-row .brand-title { font-size: 16px; }
    .brand-row .version-badge { padding-inline: 4px; font-size: 10px; }
    .brand-row #saves-button { padding-inline: 8px; }
    .controls-inner { padding-inline: 9px; }
    .controls-header { margin-inline: -9px; padding-inline: 9px; }
    .workspace-tabs { max-width: none; }
    .workspace-tab { font-size: 12px; }
    .sheet-row-header, .sheet-corner-header { min-width: 34px; width: 34px; }
    .sheet-column-header, .sheet-cell, .data-table .table-cell-input, .data-table .table-header-input { width: 108px; min-width: 108px; }
}
@media (max-height: 580px) {
    .controls-header { position: static; }
}
@media (max-width: 370px) {
    .brand-row .version-badge { display: none; }
    .control-tabs { border-radius: 16px; }
    .control-tabs .tab-button { flex-basis: 30%; }
}
@media (max-width: 760px) {
    .app-shell { gap: 10px; }
    .workspace-toolbar { gap: 6px; padding: 6px; }
    .workspace-tab { padding-inline: 9px; }
    .control-tabs { width: 100%; }
    .workspace-page { padding: 10px; }
    .workspace-pane-header { margin: -10px -10px 10px; }
    .tutorial-content > h1, .tutorial-hero h1, .public-hero h1, .article-hero h1 { font-size: 32px; }
    .save-create-row, .save-account-row { flex-wrap: wrap; }
}
"""
