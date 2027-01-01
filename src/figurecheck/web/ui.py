from __future__ import annotations

from html import escape
import json
import os
from pathlib import Path

from figurecheck import __build_timestamp__, __version__
from figurecheck.web import help_chat, private_workspaces
from figurecheck.web.lessons import MEDIA_REVISION
from figurecheck.web.appearance import GLASS_CSS, PHONE_CSS, SHEET_CSS
from figurecheck.web.persistence_ui import (
    PERSISTENCE_CSS,
    PERSISTENCE_JS,
    persistence_head_html,
    save_manager_html,
    supabase_browser_config,
)


GOOGLE_TAG = """<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-G0658477EP"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());

  gtag('config', 'G-G0658477EP', {page_location: location.origin + location.pathname, page_referrer: document.referrer.split('?')[0]});
  if(location.pathname === '/' && !new URLSearchParams(location.search).has('sid')) gtag('event','homepage_visit');
</script>"""

PUBLIC_CSS = r"""
:root{color-scheme:light dark;--bg:#f6f8fb;--surface:#fff;--text:#172033;--muted:#5b677a;--line:#d8e0ea;--blue:#1677c8;--blue-soft:#e9f4ff;--green:#16855b;--shadow:0 8px 24px rgba(23,32,51,.08)}
@media (prefers-color-scheme: dark){html[data-theme="system"]{--bg:#101720;--surface:#18222e;--text:#edf4fb;--muted:#a9b9ca;--line:#304153;--blue:#58aef0;--blue-soft:#172d40;--green:#63d2a4;--shadow:0 8px 24px rgba(0,0,0,.24)}}
html[data-theme="dark"]{--bg:#101720;--surface:#18222e;--text:#edf4fb;--muted:#a9b9ca;--line:#304153;--blue:#58aef0;--blue-soft:#172d40;--green:#63d2a4;--shadow:0 8px 24px rgba(0,0,0,.24)}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:calc(16px * var(--ui-scale))/1.6 Inter,Segoe UI,sans-serif}a{color:var(--blue)}img{max-width:100%;height:auto}.tutorial-page,.tutorial-shell,.public-shell{max-width:1180px;margin:auto;padding:20px}.tutorial-header,.public-header{padding:12px 0 20px;border-bottom:1px solid var(--line)}.public-header,.tutorial-header-inner{display:flex;align-items:center;gap:10px}.brand-title,.tutorial-brand,.public-brand{display:flex;align-items:center;gap:9px;color:var(--text);font-size:1.15rem;font-weight:750;text-decoration:none}.brand-mark,.tutorial-brand img,.public-brand img{width:30px;height:30px;object-fit:contain}.version-badge{padding:2px 7px;border-radius:5px;background:var(--blue-soft);color:var(--blue);font-size:.78rem;font-weight:700}.tutorial-header-actions,.public-actions{display:flex;gap:8px;margin-left:auto;flex-wrap:wrap}.button,button{display:inline-flex;align-items:center;justify-content:center;min-height:40px;padding:8px 14px;border:1px solid var(--line);border-radius:6px;background:var(--surface);color:var(--text);font:inherit;text-decoration:none;cursor:pointer}.button.primary,button.primary{border-color:var(--blue);background:var(--blue);color:#fff}.compact{min-height:34px;padding:5px 11px}.tutorial-layout{display:grid;grid-template-columns:245px minmax(0,1fr);gap:26px;padding-top:24px}.tutorial-nav{position:sticky;top:16px;align-self:start;max-height:calc(100vh - 32px);overflow:auto}.tutorial-nav-home,.tutorial-index-nav a,.tutorial-nav-group a{display:block;padding:7px 9px;border-radius:5px;color:var(--muted);text-decoration:none}.tutorial-nav-home.active,.tutorial-nav-group a.active{background:var(--blue-soft);color:var(--blue);font-weight:700}.tutorial-nav-group{margin-top:10px;border:0}.tutorial-nav-group summary{cursor:pointer;font-weight:700;color:var(--text)}.tutorial-nav-group strong{display:block;margin:0 9px 4px;font-size:.82rem;text-transform:uppercase;color:var(--muted)}.tutorial-main,.public-main{min-width:0}.tutorial-content>h1{margin:.1em 0;font-size:clamp(2rem,5vw,3.25rem);line-height:1.08}.tutorial-lead{color:var(--muted);font-size:1.08rem}.tutorial-hero,.public-hero{padding:34px 0 22px}.tutorial-hero h1,.public-hero h1{max-width:850px;margin:0 0 10px;font-size:clamp(2rem,5vw,3.5rem);line-height:1.08}.tutorial-hero p,.public-hero p{max-width:760px;color:var(--muted);font-size:1.08rem}.tutorial-search{width:100%;padding:11px 13px;border:1px solid var(--line);border-radius:6px;background:var(--surface);color:var(--text)}.tutorial-search input{width:100%;margin-top:6px;padding:10px;border:1px solid var(--line);border-radius:5px;background:var(--bg);color:var(--text)}.tutorial-hub-section,.tutorial-section{margin:30px 0}.tutorial-hub-section-heading{display:flex;align-items:end;justify-content:space-between;gap:12px}.tutorial-hub-grid,.tutorial-grid,.tool-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px}.tutorial-card,.tool-card,.tutorial-content section,.practice-card,.public-card{display:block;padding:18px;border:1px solid var(--line);border-radius:7px;background:var(--surface);box-shadow:var(--shadow);text-decoration:none}.tutorial-card strong,.tool-card a{display:block;color:var(--text);font-weight:750;text-decoration:none}.tutorial-card-kicker,.tutorial-eyebrow,.tutorial-practice-kicker{color:var(--blue);font-weight:700}.tutorial-card-description{display:block;margin-top:8px;color:var(--muted)}.tutorial-card p,.tool-card p,.note{color:var(--muted)}.tutorial-content{min-width:0}.tutorial-content h2,.tutorial-content h3{margin-top:0}.tutorial-figure{margin:18px 0}.tutorial-figure img{display:block;border:1px solid var(--line);border-radius:7px}.tutorial-practice,.tutorial-next,.tutorial-cta{display:flex;align-items:center;justify-content:space-between;gap:14px;margin:24px 0;padding:16px;border:1px solid var(--line);border-radius:7px;background:var(--surface)}.tutorial-related{margin-top:24px}.tutorial-related li{margin-bottom:12px}.tutorial-related p{margin:2px 0;color:var(--muted)}.public-grid{display:grid;grid-template-columns:1.35fr .65fr;gap:24px}.field{display:grid;gap:5px;margin:12px 0}.field input,.field textarea{width:100%;padding:10px;border:1px solid var(--line);border-radius:5px;background:var(--bg);color:var(--text);font:inherit}.result{min-height:52px;padding:12px;border-left:4px solid var(--green);background:var(--blue-soft)}.eyebrow{color:var(--blue);font-weight:700}.breadcrumbs{padding-top:18px;color:var(--muted);font-size:.9rem}.public-footer{margin-top:42px;padding:24px 0;border-top:1px solid var(--line);color:var(--muted)}
.tutorial-nav-group summary{display:flex;align-items:center;justify-content:space-between;gap:8px}.tutorial-nav-count,.tutorial-section-count{display:inline-flex;align-items:center;justify-content:center;min-width:24px;padding:1px 6px;border-radius:4px;background:var(--blue-soft);color:var(--blue);font-size:.78rem}
.guide-search{display:block;padding:14px;border:1px solid var(--line);border-radius:7px;background:var(--surface);font-weight:700}.guide-search input{display:block;width:100%;margin-top:7px;padding:11px;border:1px solid var(--line);border-radius:5px;background:var(--bg);color:var(--text);font:inherit}.search-status{min-height:25px;color:var(--muted)}.science-category{margin:34px 0}.section-heading{display:flex;align-items:end;justify-content:space-between;gap:16px;margin-bottom:10px;color:var(--muted)}.guide-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:14px}.guide-card{padding:18px;border:1px solid var(--line);border-radius:7px;background:var(--surface);box-shadow:var(--shadow)}.guide-card[hidden],.science-category[hidden]{display:none}.guide-card h2{margin:7px 0;font-size:1.08rem;line-height:1.35}.guide-card h2 a{color:var(--text);text-decoration:none}.guide-card p{color:var(--muted)}.guide-category{font-size:.78rem;font-weight:750;text-transform:uppercase;color:var(--blue)}.text-link{font-weight:700}.editorial-note,.answer-box,.source-panel{margin:24px 0;padding:18px;border:1px solid var(--line);border-radius:7px;background:var(--surface)}.answer-box{border-left:5px solid var(--blue);background:var(--blue-soft);font-size:1.06rem}.answer-box p{margin-bottom:0}.article-hero{max-width:900px;padding:34px 0 18px}.article-hero h1{margin:4px 0 10px;font-size:clamp(2rem,5vw,3.35rem);line-height:1.1}.article-hero>p{font-size:1.1rem;color:var(--muted)}.article-byline{font-size:.86rem;color:var(--muted)}.science-figure{margin:24px 0}.science-figure img{display:block;width:100%;max-height:620px;object-fit:contain;border:1px solid var(--line);border-radius:7px;background:#fff}.science-figure figcaption{margin-top:7px;color:var(--muted);font-size:.86rem}.article-copy{max-width:820px}.article-copy section{margin:30px 0}.article-copy h2,.source-panel h2,.related-guides h2{margin-bottom:8px;line-height:1.25}.worked-example{padding:18px;border-left:5px solid var(--green);border-radius:6px;background:var(--surface);box-shadow:var(--shadow)}.worked-example .eyebrow{color:var(--green)}.source-panel li{margin:8px 0}.related-guides{margin-top:36px}
@media(max-width:760px){.tutorial-layout,.public-grid{grid-template-columns:1fr}.tutorial-nav{position:static;max-height:none}.tutorial-header-inner,.public-header{align-items:flex-start;flex-wrap:wrap}.tutorial-header-actions,.public-actions{margin-left:0}.tutorial-practice,.tutorial-next,.tutorial-cta{align-items:flex-start;flex-direction:column}.public-actions{width:100%}.public-actions .button{flex:1 1 auto}.section-heading{align-items:flex-start;flex-direction:column;gap:2px}}
"""

PUBLIC_CSS += """
.tutorial-hub-grid .tutorial-card { padding: 0; overflow: hidden; }
.tutorial-card[hidden], .tutorial-hub-section[hidden], .lesson-chapters[hidden] { display: none; }
.lesson-guide { display: block; padding: 16px; text-decoration: none; }
.lesson-guide:hover strong { text-decoration: underline; }
.lesson-poster { display: block; position: relative; background: #0753ea; }
.lesson-poster img { display: block; width: 100%; height: auto; aspect-ratio: 16/9; }
.lesson-poster span {
    position: absolute; right: 9px; bottom: 9px; display: flex; align-items: center;
    gap: 7px; background: #071834e6; border-radius: 5px; color: white;
    padding: 4px 8px; font-size: 13px; font-weight: 600;
}
.lesson-poster span::before {
    content: ""; border: 5px solid transparent; border-left: 8px solid currentColor; border-right: 0;
}
.lesson-poster:focus-visible, .lesson-guide:focus-visible { outline: 3px solid var(--blue); outline-offset: -3px; }
"""

LESSON_CSS = """
.lesson { margin: 22px 0; scroll-margin-top: 18px; }
.lesson video { display: block; width: 100%; height: auto; aspect-ratio: 16/9; background: #071834; border-radius: 8px; }
.lesson .lesson-instruction { display: none; }
.lesson-chapters { display: grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 6px; margin-top: 10px; }
.lesson-chapters button {
    display: block; font: inherit; font-size: 14px; font-weight: 600; text-align: left;
    color: var(--text); background: transparent; border: 0; border-top: 3px solid var(--line);
    padding: 8px 10px; cursor: pointer; overflow-wrap: anywhere; line-height: 1.35;
}
.lesson-chapters button span { display: block; color: var(--muted); font-size: 13px; margin-bottom: 2px; }
.lesson-chapters button:hover, .lesson-chapters button[aria-current] {
    background: var(--blue-soft); color: var(--blue); border-color: var(--blue);
}
.lesson-links { display: flex; align-items: baseline; justify-content: space-between; gap: 12px; margin-top: 12px; font-size: 14px; }
.lesson-links > a { flex-shrink: 0; }
.lesson-links summary { cursor: pointer; font-weight: 600; }
.lesson-links li { margin-bottom: 8px; }
@media(max-width:760px) {
    .lesson .lesson-instruction:not([hidden]) { display: block; margin: 12px 0; min-height: 4.5em; line-height: 1.5; font-size: 16px; }
    .lesson-chapters { grid-template-columns: repeat(2,minmax(0,1fr)); }
    .lesson-links { flex-wrap: wrap; }
    .tutorial-content .tutorial-practice { flex-direction: column; }
}
"""


PUBLIC_CSS += """
@media(max-width:760px) {
    .tutorial-layout .tutorial-nav { grid-row: 2; }
    main.tutorial-page { padding: 14px; }
    .tutorial-page .tutorial-header-actions .button { font-size: 13px; min-height: 40px; padding: 6px 10px; }
    .tutorial-page .tutorial-header-actions { gap: 6px; }
    .tutorial-layout .tutorial-content > h1 { font-size: 27px; }
    .tutorial-page .tutorial-lead { font-size: 16px; }
}
"""

PUBLIC_JS = r"""
document.addEventListener("click",function(event){var target=event.target.closest("[data-analytics-event]");if(!target||typeof window.gtag!=="function")return;window.gtag("event",target.dataset.analyticsEvent,{event_category:"engagement",event_label:target.dataset.analyticsLabel||location.pathname});});
"""


def load_favicon_png() -> bytes:
    return (Path(__file__).with_name("static") / "favicon.png").read_bytes()


THEME_BOOTSTRAP = """<script>
(function () {
  var root = document.documentElement;
  if (root.dataset.theme !== "system") return;
  try {
    var saved = JSON.parse(localStorage.getItem("figurecheck-preferences") || "{}");
    var theme = String(saved.theme || "System").toLowerCase();
    if (theme === "light" || theme === "dark") root.dataset.theme = theme;
  } catch (_) {}
})();
</script>"""


APP_CSS = r"""
:root {
    color-scheme: light;
    --ui-scale: 1;
    --bg: #eef3f8;
    --surface: #f8fafc;
    --panel: #ffffff;
    --panel-soft: #f5f8fb;
    --text: #182230;
    --muted: #526071;
    --line: #d7e0ea;
    --line-strong: #c7d4e2;
    --accent: #1267b3;
    --accent-hover: #0e5b9f;
    --accent-soft: #e8f3fd;
    --focus: #2f6fb3;
    --danger: #a63b32;
    --danger-bg: #fff7f6;
    --success: #147346;
    --success-bg: #eaf7f0;
    --warning: #875700;
    --warning-bg: #fff6dc;
    --shadow: 0 8px 28px rgba(33, 52, 72, 0.12);
}

html[data-theme="dark"] {
    color-scheme: dark;
    --bg: #0f151d;
    --surface: #141c25;
    --panel: #202832;
    --panel-soft: #19222d;
    --text: #d9e1ea;
    --muted: #9aa8b8;
    --line: #2b3949;
    --line-strong: #344153;
    --accent: #2385d0;
    --accent-hover: #3297e4;
    --accent-soft: #20374c;
    --focus: #52a8ee;
    --danger: #ffaaa2;
    --danger-bg: #352425;
    --success: #83d8ae;
    --success-bg: #183428;
    --warning: #ffd27b;
    --warning-bg: #382f1e;
    --shadow: 0 8px 28px rgba(0, 0, 0, 0.28);
}

@media (prefers-color-scheme: dark) {
    html[data-theme="system"] {
        color-scheme: dark;
        --bg: #0f151d;
        --surface: #141c25;
        --panel: #202832;
        --panel-soft: #19222d;
        --text: #d9e1ea;
        --muted: #9aa8b8;
        --line: #2b3949;
        --line-strong: #344153;
        --accent: #2385d0;
        --accent-hover: #3297e4;
        --accent-soft: #20374c;
        --focus: #52a8ee;
        --danger: #ffaaa2;
        --danger-bg: #352425;
        --success: #83d8ae;
        --success-bg: #183428;
        --warning: #ffd27b;
        --warning-bg: #382f1e;
        --shadow: 0 8px 28px rgba(0, 0, 0, 0.28);
    }
}

* { box-sizing: border-box; }
html, body { height: 100%; }
body {
    margin: 0;
    overflow: hidden;
    background: var(--bg);
    color: var(--text);
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: calc(14px * var(--ui-scale));
    letter-spacing: 0;
}
button, input, select, textarea { font: inherit; letter-spacing: 0; }
button, select, input[type="checkbox"], input[type="radio"], input[type="range"] { cursor: pointer; }
h1, h2, h3, p { margin-top: 0; }
h1 { font-size: 20px; margin-bottom: 4px; }
h2 { font-size: 15px; margin-bottom: 10px; }
h3 { color: var(--muted); font-size: 12px; margin: 12px 0 7px; }

.app-shell {
    display: grid;
    grid-template-columns: clamp(430px, 29vw, 540px) minmax(0, 1fr);
    height: 100vh;
    min-height: 0;
}
.controls {
    display: flex;
    min-height: 0;
    flex-direction: column;
    overflow-x: hidden;
    overflow-y: auto;
    background: var(--surface);
    border-right: 1px solid var(--line);
    scrollbar-gutter: auto;
}
.controls-inner { display: flex; min-height: 100%; flex-direction: column; padding: 14px 16px 12px; }
.brand-row { display: flex; min-height: 38px; flex: 0 0 auto; align-items: center; gap: 8px; margin-bottom: 2px; }
.brand-title { display: inline-flex; align-items: center; gap: 7px; color: var(--text); font-size: 20px; font-weight: 700; text-decoration: none; }
.brand-mark { width: 24px; height: 24px; flex: 0 0 24px; border-radius: 4px; object-fit: cover; }
.brand-title:hover { color: var(--accent); }
.brand-title:focus-visible { border-radius: 3px; outline: 2px solid var(--focus); outline-offset: 3px; }
.version-badge {
    padding: 3px 7px;
    border-radius: 6px;
    background: #dceeff;
    color: #0f5fa8;
    font-size: 12px;
    font-weight: 700;
}
html[data-theme="dark"] .version-badge { background: #203b54; color: #8cc8f4; }
@media (prefers-color-scheme: dark) {
    html[data-theme="system"] .version-badge { background: #203b54; color: #8cc8f4; }
}
.brand-spacer { flex: 1; }
.icon-button {
    display: inline-grid;
    width: 34px;
    height: 34px;
    min-width: 34px;
    place-items: center;
    padding: 0;
    border: 1px solid var(--line-strong);
    border-radius: 4px;
    background: var(--panel);
    color: var(--muted);
    font-size: 19px;
    line-height: 1;
    text-decoration: none;
}
.icon-button:hover { border-color: #78aee0; background: var(--accent-soft); color: var(--accent); }
.back-button { font-family: Arial, sans-serif; font-size: 22px; }

.control-tabs { display: flex; min-height: 41px; flex: 0 0 auto; overflow-x: auto; border-bottom: 1px solid var(--line); scrollbar-width: none; }
.control-tabs::-webkit-scrollbar { display: none; }
.tab-button {
    min-height: 40px;
    flex: 0 0 auto;
    padding: 9px 12px;
    border: 0;
    border-bottom: 2px solid transparent;
    background: transparent;
    color: var(--muted);
}
.tab-button:hover { background: var(--panel-soft); color: var(--accent); }
.tab-button.active { border-bottom-color: #1683d8; color: var(--accent); font-weight: 700; }
.control-page { display: none; flex: 0 0 auto; padding-top: 12px; }
.control-page.active { display: block; }
.settings-page { display: none; flex: 0 0 auto; padding-top: 10px; }
.settings-page.active { display: block; }
.settings-header { display: flex; align-items: center; gap: 10px; margin-bottom: 10px; }
.settings-header h2 { margin: 0; }

.control-section {
    margin: 0 0 10px;
    padding: 10px;
    border: 1px solid var(--line);
    border-radius: 6px;
    background: var(--panel);
}
.control-section legend { padding: 0 5px; color: #344055; font-weight: 700; }
html[data-theme="dark"] .control-section legend { color: var(--text); }
@media (prefers-color-scheme: dark) {
    html[data-theme="system"] .control-section legend { color: var(--text); }
}
.field-row { display: grid; grid-template-columns: minmax(110px, 0.8fr) minmax(170px, 1.5fr); align-items: center; gap: 12px; margin-bottom: 9px; }
.field-row:last-child { margin-bottom: 0; }
.field-row > label, .field-label { color: var(--text); font-size: 13px; }
.stack-field { display: grid; gap: 5px; margin-bottom: 9px; }
.stack-field > label { font-size: 13px; }
input[type="text"], input[type="number"], select, textarea {
    width: 100%;
    min-width: 0;
    min-height: 36px;
    padding: 6px 38px 6px 9px;
    border: 1px solid var(--line-strong);
    border-radius: 4px;
    outline: 0;
    background: var(--panel);
    color: var(--text);
}
input[type="text"], textarea { padding-right: 9px; cursor: text; }
input[type="number"] { padding-right: 7px; }
select:hover, input:hover, textarea:hover { border-color: #8ea8c3; }
select:focus, input:focus, textarea:focus { border-color: var(--focus); box-shadow: 0 0 0 2px color-mix(in srgb, var(--focus) 18%, transparent); }
select { appearance: auto; }
textarea { min-height: 110px; resize: vertical; }

.button {
    display: inline-flex;
    width: 100%;
    min-height: 36px;
    align-items: center;
    justify-content: center;
    gap: 7px;
    margin-bottom: 9px;
    padding: 8px 10px;
    border: 1px solid var(--line-strong);
    border-radius: 4px;
    background: var(--panel);
    color: var(--text);
    text-decoration: none;
}
.button:hover { border-color: #78aee0; background: var(--accent-soft); }
.button.primary { border-color: var(--accent); background: var(--accent); color: #fff; font-weight: 700; }
.button.primary:hover { border-color: var(--accent-hover); background: var(--accent-hover); }
.button.danger { border-color: #e8b8b3; background: var(--danger-bg); color: var(--danger); font-weight: 700; }
.button.compact { width: auto; min-height: 32px; margin: 0; padding: 6px 10px; }

.check-row { display: flex; align-items: flex-start; gap: 8px; margin: 7px 0; font-size: 13px; line-height: 1.35; }
.check-row input { width: 17px; height: 17px; flex: 0 0 auto; margin: 1px 0 0; accent-color: var(--accent); }
#control-search { margin:10px 0 0; }
.controls-inner:has(.settings-page.active) #control-search { display:none; }
#control-search input { background:var(--panel); border:1px solid var(--line); color:var(--text); padding:9px 12px; font:inherit; font-size:14px; width:100%; border-radius:8px; }
#control-hits > * { display:block; text-align:left; width:100%; font:inherit; font-size:14px; padding:9px 8px; cursor:pointer; background:transparent; border:0; border-bottom:1px solid var(--line); color:var(--accent); }
#control-hits > *:hover { background:var(--accent-soft); }
#fit-guide { display:inline-block; color:var(--accent); font-size:13px; margin:0 0 10px; }
[data-found] { outline:2px solid var(--accent); outline-offset:3px; }
#preview-state {
    position:absolute; right:14px; bottom:16px; z-index:8; pointer-events:none; max-width:85%;
    background:var(--panel); color:var(--text); padding:7px 12px; font-size:13px;
    border:1px solid var(--line); border-left:3px solid var(--accent); border-radius:6px;
}
#preview-state[data-error] { border-left-color:var(--danger); }
#series-editor [hidden], [data-part="filter"]:empty, #extra-series-list:empty { display:none !important; }
#series-editor summary { cursor:pointer; margin:9px 0; font-size:13px; }
#series-editor #add-series { color:var(--accent); font-weight:600; width:100%; }
#series-choices .checks { margin-bottom:6px; max-height:190px; }
#extra-series-list { display:flex; gap:6px; flex-wrap:wrap; margin-bottom:8px; }
#extra-series-list button { background:var(--panel-soft); color:inherit; padding:5px 9px; border:1px solid var(--line); border-radius:6px; cursor:pointer; overflow-wrap:anywhere; }
.checks { max-height: 132px; overflow: auto; padding: 6px 8px; border: 1px solid var(--line); border-radius: 4px; background: var(--panel-soft); }
.muted, .note { color: var(--muted); }
.note { margin: 7px 0 10px; font-size: 12px; line-height: 1.45; }
.download-error { color: var(--danger); font-weight: 700; }
.status-card, .fit-card, .review-card, .stats-card, .point-card {
    padding: 10px 11px;
    border: 1px solid var(--line);
    border-radius: 6px;
    background: var(--panel);
    line-height: 1.45;
}
.fit-card[data-state="good"] { border-color: #7dc7a2; background: var(--success-bg); color: var(--success); }
.fit-card[data-state="warning"] { border-color: #e3ba60; background: var(--warning-bg); color: var(--warning); }
.fit-card[data-state="danger"] { border-color: #e2a49d; background: var(--danger-bg); color: var(--danger); }
.status-card { margin-top: auto; color: var(--muted); font-size: 12px; }
.status-card strong { color: var(--text); }
.fit-card p, .stats-card p, .review-card p { margin: 0 0 6px; }
.fit-card p:last-child, .stats-card p:last-child, .review-card p:last-child { margin-bottom: 0; }
.fit-card .fit-equation { overflow-wrap: anywhere; margin-top: 8px; }
.review-list { margin: 0; padding-left: 18px; }
.review-list li { margin-bottom: 9px; }
.review-list li:last-child { margin-bottom: 0; }

.mode-switch { display: grid; grid-template-columns: 1fr 1fr; gap: 1px; padding: 2px; border: 1px solid var(--line-strong); border-radius: 6px; background: var(--bg); }
.mode-switch label { position: relative; }
.mode-switch input { position: absolute; opacity: 0; pointer-events: none; }
.mode-switch span { display: block; padding: 7px 9px; border-radius: 4px; color: var(--muted); text-align: center; cursor: pointer; }
.mode-switch input:checked + span { background: var(--panel); color: var(--accent); font-weight: 700; }

.range-line { display: grid; grid-template-columns: 42px 1fr 78px; align-items: center; gap: 8px; margin: 7px 0; }
input[type="range"] { width: 100%; min-height: 20px; accent-color: var(--accent); }
.range-value { color: var(--accent); font-size: 12px; font-weight: 700; text-align: right; }
.axis-range + .axis-range { margin-top: 15px; padding-top: 13px; border-top: 1px solid var(--line); }
.axis-range-heading { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; }
.axis-range-heading span { color: var(--muted); font-size: 11px; }
.fit-complexity[hidden] { display: none !important; }
.fit-model-options[hidden] { display: none !important; }
.dual-range { position: relative; height: 32px; margin: 5px 4px 2px; }
.dual-range-track { position: absolute; top: 13px; right: 0; left: 0; height: 5px; border-radius: 3px; background: linear-gradient(to right, var(--line-strong) 0 var(--range-start), var(--accent) var(--range-start) var(--range-end), var(--line-strong) var(--range-end) 100%); }
.dual-range input[type="range"] { position: absolute; inset: 0; height: 32px; margin: 0; pointer-events: none; appearance: none; background: transparent; }
.dual-range input[type="range"]::-webkit-slider-runnable-track { height: 5px; background: transparent; }
.dual-range input[type="range"]::-webkit-slider-thumb { width: 18px; height: 18px; margin-top: -7px; border: 2px solid var(--panel); border-radius: 50%; appearance: none; background: var(--accent); box-shadow: 0 0 0 1px var(--accent); pointer-events: auto; }
.dual-range input[type="range"]::-moz-range-track { height: 5px; background: transparent; }
.dual-range input[type="range"]::-moz-range-thumb { width: 16px; height: 16px; border: 2px solid var(--panel); border-radius: 50%; background: var(--accent); box-shadow: 0 0 0 1px var(--accent); pointer-events: auto; }
.range-bound-inputs { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
.range-bound-inputs label { display: grid; grid-template-columns: auto minmax(0, 1fr); align-items: center; gap: 6px; color: var(--muted); font-size: 11px; }
.range-bound-inputs input { min-width: 0; min-height: 32px; padding: 5px 7px; color: var(--text); }
.color-line { display: grid; grid-template-columns: 1fr 46px; gap: 8px; }
input[type="color"] { width: 46px; min-height: 36px; padding: 3px; border: 1px solid var(--line-strong); border-radius: 4px; background: var(--panel); }

.stats-subtabs { display: flex; margin: 0 0 10px; border-bottom: 1px solid var(--line); }
.stats-subtab { width: auto; min-height: 34px; padding: 7px 10px; border: 0; border-bottom: 2px solid transparent; background: transparent; color: var(--muted); }
.stats-subtab.active { border-bottom-color: var(--accent); color: var(--accent); font-weight: 700; }
.stats-subpage { display: none; }
.stats-subpage.active { display: block; }
.metric-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
.metric { padding: 8px; border: 1px solid var(--line); border-radius: 4px; background: var(--panel-soft); }
.metric b { display: block; margin-bottom: 2px; font-size: 12px; }
.metric span { color: var(--accent); font-size: 15px; font-weight: 700; }

.workspace { position: relative; display: flex; min-width: 0; min-height: 0; flex-direction: column; overflow: hidden; background: var(--bg); }
.workspace-toolbar { display: flex; align-items: center; min-height: 43px; padding: 0 12px; border-bottom: 1px solid var(--line); background: var(--surface); }
.workspace-tabs { display: flex; min-width: 0; align-self: stretch; align-items: stretch; overflow-x: auto; }
.workspace-toolbar-spacer { flex: 1; }
.workspace-add-pane { min-height: 32px; flex: 0 0 auto; padding: 6px 10px; border: 1px solid var(--line-strong); border-radius: 4px; background: var(--panel); color: var(--text); font-size: 12px; font-weight: 700; }
.workspace-add-pane:hover { border-color: var(--accent); background: var(--accent-soft); color: var(--accent); }
.workspace-tab { min-height: 42px; padding: 9px 12px; border: 0; border-bottom: 2px solid transparent; background: transparent; color: var(--muted); }
.workspace-tab[hidden] { display: none !important; }
.workspace-tab:hover { background: var(--accent-soft); color: var(--accent); }
.workspace-tab.active { border-bottom-color: var(--accent); color: var(--accent); font-weight: 700; }
.workspace-tab.pane-open:not(.active) { color: var(--text); }
.workspace-tab.figure-frozen::after { display: inline-block; width: 7px; height: 7px; margin-left: 6px; border-radius: 50%; background: #7c3aed; content: ""; }
.workspace-pane-grid { display: grid; min-width: 0; min-height: 0; flex: 1; grid-template-columns: minmax(0, 1fr); overflow: hidden; }
.workspace-pane-grid.multi-pane { grid-template-columns: repeat(var(--pane-count), minmax(0, 1fr)); gap: 1px; background: var(--line); }
.workspace-pane-grid.four-panes { grid-template-columns: repeat(2, minmax(0, 1fr)); grid-template-rows: repeat(2, minmax(0, 1fr)); }
.workspace-page { display: none; min-width: 0; min-height: 0; flex: 1; flex-direction: column; overflow: auto; padding: 16px; }
.workspace-page.active { display: flex; }
.workspace-pane-grid.multi-pane .workspace-page.active { min-width: 0; background: var(--bg); }
.workspace-pane-header { display: none; min-height: 35px; flex: 0 0 auto; align-items: center; gap: 8px; margin: -16px -16px 14px; padding: 7px 10px; border-bottom: 1px solid var(--line); background: var(--surface); }
.workspace-pane-grid.multi-pane .workspace-pane-header { display: flex; }
.workspace-pane-header strong { min-width: 0; flex: 1; overflow: hidden; color: var(--text); font-size: 12px; text-overflow: ellipsis; white-space: nowrap; }
.workspace-pane-header button { display: grid; width: 24px; height: 24px; place-items: center; padding: 0; border: 0; border-radius: 3px; background: transparent; color: var(--muted); font-size: 17px; }
.workspace-pane-header button:hover { background: var(--danger-bg); color: var(--danger); }
.workspace-pane-dialog-layer { position: fixed; inset: 0; z-index: 90; display: grid; place-items: center; padding: 18px; background: rgba(10, 18, 28, .48); }
.workspace-pane-dialog-layer[hidden] { display: none; }
.workspace-pane-dialog { width: min(580px, 100%); padding: 18px; border: 1px solid var(--line-strong); border-radius: 7px; background: var(--panel); box-shadow: var(--shadow); }
.workspace-pane-dialog > header { display: flex; align-items: flex-start; gap: 12px; margin-bottom: 14px; }
.workspace-pane-dialog > header > div { min-width: 0; flex: 1; }
.workspace-pane-dialog h2 { margin: 0 0 3px; font-size: 19px; }
.workspace-pane-dialog p { margin: 0; color: var(--muted); font-size: 12px; }
.workspace-pane-choices { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.workspace-pane-choices > button { min-height: 76px; padding: 12px; border: 1px solid var(--line-strong); border-radius: 5px; background: var(--panel-soft); color: var(--text); text-align: left; }
.workspace-pane-choices > button:hover { border-color: var(--accent); background: var(--accent-soft); }
.workspace-pane-choices strong, .workspace-pane-choices span { display: block; }
.workspace-pane-choices span { margin-top: 4px; color: var(--muted); font-size: 11px; line-height: 1.35; }
.workspace-pane-dialog-status { min-height: 18px; margin-top: 10px !important; color: var(--warning) !important; }
.figure-context-menu { position: fixed; z-index: 96; display: grid; width: 250px; padding: 5px; border: 1px solid var(--line-strong); border-radius: 5px; background: var(--panel); box-shadow: 0 12px 30px rgba(15, 23, 42, .24); }
.figure-context-menu[hidden] { display: none; }
.figure-context-menu button { min-height: 34px; padding: 7px 9px; border: 0; border-radius: 3px; background: transparent; color: var(--text); text-align: left; }
.figure-context-menu button:hover:not(:disabled) { background: var(--accent-soft); color: var(--accent); }
.figure-context-menu button:disabled { color: var(--muted); opacity: .55; }
.figure-context-menu span { min-height: 0; padding: 4px 9px; color: var(--muted); font-size: 11px; line-height: 1.35; }
.figure-workspace { align-items: stretch; justify-content: flex-start; }
.figure-surface { position: relative; display: flex; width: 100%; min-height: 320px; flex: 1; align-items: center; justify-content: center; }
.figure-surface img { display: block; width: 100%; height: auto; max-height: calc(100vh - 80px); object-fit: contain; background: #fff; }
.workspace-empty { width: 100%; padding: 50px 20px; color: var(--muted); text-align: center; }
.table-workspace, .reference-workspace, .results-workspace { display: none; align-items: flex-start; }
.table-workspace.active, .reference-workspace.active, .results-workspace.active { display: flex; }
.table-wrap { width: 100%; max-height: calc(100vh - 180px); overflow: auto; border: 1px solid var(--line-strong); background: var(--panel); }
.data-table { width: max-content; min-width: 100%; border-collapse: separate; border-spacing: 0; table-layout: fixed; white-space: nowrap; font-size: 12px; }
.data-table th, .data-table td { height: 31px; padding: 0; border-right: 1px solid var(--line); border-bottom: 1px solid var(--line); text-align: left; }
.data-table thead th { position: sticky; top: 0; z-index: 4; background: var(--panel-soft); }
.data-table input[type="checkbox"] { width: 15px; height: 15px; accent-color: var(--accent); }
.table-editor { width: 100%; min-width: 0; }
.table-toolbar { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; min-height: 44px; padding: 6px 8px; border: 1px solid var(--line); border-bottom: 0; background: var(--surface); }
.table-toolbar .button { width: auto; min-height: 30px; flex: 0 0 auto; margin: 0; padding: 5px 9px; }
.table-toolbar-spacer { flex: 1 1 20px; }
.table-save-state { color: var(--muted); font-size: 12px; font-weight: 700; }
.table-editor.dirty .table-save-state { color: #b56600; }
.table-editor.saving .table-save-state { color: var(--accent); }
.table-inline-error { max-width: 360px; color: #b42318; font-size: 12px; font-weight: 700; white-space: normal; }
.button-row { display: flex; flex-wrap: wrap; gap: 7px; margin-top: 8px; }
.button-row .button { width: auto; flex: 1 1 150px; margin: 0; }
.secondary-danger { background: transparent !important; color: var(--danger) !important; }
.range-control { display: grid; min-width: 0; grid-template-columns: minmax(100px, 1fr) auto; align-items: center; gap: 8px; }
.range-control input { min-width: 0; }
.range-control output { min-width: 58px; color: var(--text); font-weight: 700; text-align: right; }
.removed-outlier-list { max-height: 190px; overflow-y: auto; }
.removed-outlier-row span, .removed-outlier-row small { display: block; min-width: 0; }
.removed-outlier-row small { margin-top: 2px; overflow: hidden; color: var(--muted); font-size: 10px; text-overflow: ellipsis; white-space: nowrap; }
.sheet-column-actions {
    display: flex;
    min-height: 42px;
    align-items: center;
    gap: 7px;
    overflow-x: auto;
    padding: 6px 8px;
    border: 1px solid var(--line);
    border-bottom: 0;
    background: var(--panel-soft);
}
.sheet-column-actions[hidden] { display: none; }
.sheet-error-target { width: min(360px, 92vw); max-height: 80dvh; overflow: auto; background: var(--panel); color: var(--text); border: 1px solid var(--line); border-radius: 8px; padding: 16px; box-shadow: var(--shadow); }
.sheet-error-target::backdrop { background: rgba(10, 18, 28, .48); }
.sheet-error-target h2 { font-size: 16px; margin: 0 0 12px; overflow-wrap: anywhere; }
.sheet-error-target button { width: 100%; min-height: 40px; margin-top: 6px; white-space: normal; overflow-wrap: anywhere; }
.sheet-column-actions strong { min-width: 150px; margin-right: auto; color: var(--text); font-size: 12px; white-space: nowrap; }
.sheet-column-actions .button { width: auto; min-height: 29px; flex: 0 0 auto; margin: 0; padding: 5px 9px; }
.formula-bar { display: grid; grid-template-columns: minmax(70px,auto) 30px minmax(0, 1fr); min-height: 36px; border: 1px solid var(--line); border-bottom: 0; background: var(--panel); }
.formula-bar i { align-self: center; text-align: center; color: var(--muted); font: italic 16px Georgia, serif; }
.cell-reference { display: flex; align-items: center; justify-content: center; border-right: 1px solid var(--line); background: var(--panel-soft); color: var(--muted); font-size: 12px; font-weight: 700; }
.formula-bar input { min-height: 34px; padding: 5px 9px; border: 0; border-radius: 0; background: transparent; color: var(--text); }
.formula-bar input:focus { box-shadow: inset 0 0 0 2px var(--focus); }
.table-note { margin: 7px 2px 9px; }
.sheet-corner-header, .sheet-row-header { left: 0; width: 46px; min-width: 46px; text-align: center !important; }
.sheet-corner-header { z-index: 6 !important; }
.sheet-row-header { position: sticky; z-index: 3; background: var(--panel-soft); }
.sheet-row-header button { width: 100%; height: 30px; padding: 0; border: 0; border-radius: 0; background: transparent; color: var(--muted); font-size: 12px; }
.sheet-row-header button:hover, .data-table tr.sheet-row-selected .sheet-row-header button { background: var(--accent-soft); color: var(--accent); font-weight: 700; }
.sheet-corner-header button { width: 100%; height: 100%; border: 0; background: transparent; display: grid; place-items: center; }
.sheet-corner-header button::before { content: ""; border: 7px solid transparent; border-right-color: var(--muted); border-bottom-color: var(--muted); }
.sheet-corner-header button:hover { background: var(--accent-soft); }
.sheet-column-header { width: 138px; min-width: 138px; }
.sheet-column-selector {
    display: flex;
    width: 100%;
    height: 22px;
    align-items: center;
    justify-content: center;
    gap: 6px;
    padding: 0 5px;
    border: 0;
    border-bottom: 1px solid var(--line);
    border-radius: 0;
    background: transparent;
    color: var(--muted);
    font-size: 10px;
}
.sheet-column-selector:hover { background: var(--accent-soft); color: var(--accent); }
.sheet-column-letter { font-weight: 800; }
.sheet-column-role { color: var(--accent); font-size: 9px; font-weight: 800; }
.sheet-column-header.sheet-column-selected .sheet-column-selector { background: var(--accent); color: #fff; }
.sheet-column-header.sheet-column-selected .sheet-column-role { color: #fff; }
.sheet-cell { position: relative; width: 138px; min-width: 138px; background: var(--panel); }
.sheet-cell.sheet-cell-selected { box-shadow: inset 0 0 0 2px var(--focus); }
.sheet-cell.sheet-cell-in-range { background: color-mix(in srgb, var(--accent-soft) 48%, var(--panel)); }
.sheet-cell.sheet-fill-preview { background: color-mix(in srgb, var(--accent-soft) 72%, var(--panel)); }
.sheet-fill-handle {
    position: absolute;
    right: -5px;
    bottom: -5px;
    z-index: 5;
    display: none;
    width: 11px;
    height: 11px;
    border: 1px solid var(--panel);
    border-radius: 1px;
    background: var(--focus);
    cursor: crosshair;
}
.sheet-cell.sheet-fill-source .sheet-fill-handle { display: block; }
.data-table .table-header-input,
.data-table .table-cell-input {
    width: 100%;
    min-width: 138px;
    min-height: 30px;
    padding: 4px 7px;
    border: 0;
    border-radius: 0;
    background: transparent;
    color: var(--text);
    cursor: cell;
}
.data-table .table-header-input { min-height: 30px; font-weight: 700; text-align: center; }
.data-table .table-cell-input[data-cell-formula] { color: var(--accent); font-style: italic; }
.data-table .table-header-input:hover,
.data-table .table-cell-input:hover { background: color-mix(in srgb, var(--accent-soft) 45%, var(--panel)); }
.data-table .table-header-input:focus,
.data-table .table-cell-input:focus { outline: 0; background: var(--panel); box-shadow: inset 0 0 0 2px var(--focus); }
.reference-image { display: block; max-width: 100%; max-height: calc(100vh - 100px); margin: 0 auto; object-fit: contain; background: #fff; }

.busy-overlay { position: fixed; inset: 0; z-index: 100; display: none; align-items: center; justify-content: center; background: rgba(15, 21, 29, 0.28); backdrop-filter: blur(1px); }
.busy-overlay.active { display: flex; }
.busy-box { min-width: 230px; padding: 18px; border: 1px solid var(--line-strong); border-radius: 6px; background: var(--panel); box-shadow: var(--shadow); text-align: center; font-weight: 700; }
.busy-line { height: 5px; margin-top: 12px; overflow: hidden; border-radius: 2px; background: var(--line); }
.busy-line::after { display: block; width: 40%; height: 100%; content: ""; background: var(--accent); animation: busy 1.1s ease-in-out infinite; }
@keyframes busy { from { transform: translateX(-110%); } to { transform: translateX(280%); } }

.tutorial-guide-button { border-color: #6f56c7; color: #5f46b8; font-weight: 700; }
.brand-row:has(.tutorial-guide-button) .autosave-state { display: none; }
.tutorial-guide-button:hover { border-color: #6f56c7; background: #f1edff; color: #49339a; }
html[data-theme="dark"] .tutorial-guide-button { color: #c9bcff; }
@media (prefers-color-scheme: dark) {
    html[data-theme="system"] .tutorial-guide-button { color: #c9bcff; }
}
.tutorial-tour[hidden] { display: none; }
.tutorial-tour-backdrop { position:fixed; inset:0; z-index:1000; background:rgba(9,14,22,.52); }
.tutorial-tour-popover {
    position:fixed; z-index:1003; width:min(390px,calc(100vw - 24px));
    max-height:calc(100dvh - 24px); overflow:auto; overscroll-behavior:contain;
    padding:18px; border:1px solid var(--line-strong); border-radius:8px;
    background:var(--panel); box-shadow:0 14px 44px rgba(6,10,18,.22);
    font:15px/1.4 var(--fc-font); color:var(--text);
}
.tutorial-tour-popover h2 { margin: 8px 0; color: var(--text); font-size: 18px; }
.tutorial-tour-popover p { margin: 0 0 16px; color: var(--muted); line-height: 1.55; }
.tutorial-tour-header { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.tutorial-tour-progress { color:var(--accent); font-size:13px; font-weight:650; }
.tutorial-tour-skip { padding: 3px 0; border: 0; background: transparent; color: var(--muted); font-size: 12px; text-decoration: underline; }
.tutorial-tour-skip:hover { color: var(--text); }
.tutorial-tour-actions { display:flex; flex-wrap:wrap; align-items:center; justify-content:flex-end; gap:8px; }
.tutorial-tour-actions .button { width:auto; min-height:38px; min-width:74px; margin:0; }
.tutorial-tour-actions .plain-action { color:var(--accent); margin-right:auto; padding-inline:4px; }
.tutorial-tour-target { outline:3px solid var(--accent)!important; outline-offset:2px; }
#tutorial-point {
    position:fixed; z-index:1002; width:34px; height:34px; min-height:0;
    padding:0; border:0; background:transparent; cursor:pointer;
    transform:translate(-50%,-50%); border-radius:50%;
}
#tutorial-point:not([hidden]) + .tutorial-tour-spot { border-radius:50%; }
.tutorial-tour-spot {
    position:fixed; z-index:1001; pointer-events:none; border:3px solid var(--accent);
    border-radius:8px; box-shadow:0 0 0 200vmax rgba(9,14,22,.55);
}
.tutorial-tour-spot:not([hidden]) + .tutorial-tour-backdrop { background:transparent; }

.upload-page { min-height: 100vh; overflow: auto; padding: 28px; background: var(--bg); }
.startup { width: min(760px, 100%); margin: 5vh auto 0; }
.startup-brand { display: flex; align-items: center; gap: 10px; margin-bottom: 22px; }
.startup-brand .brand-mark { width: 30px; height: 30px; flex-basis: 30px; }
.startup-card { padding: 22px; border: 1px solid var(--line); border-radius: 8px; background: var(--panel); box-shadow: var(--shadow); }
.startup-intro { color: var(--muted); line-height: 1.5; }
.tutorial-start-button { margin: 2px 0 12px; border-color: var(--accent); color: var(--accent); font-weight: 700; }
.mode-choices { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 16px 0; }
.mode-choice { position: relative; }
.mode-choice input { position: absolute; opacity: 0; pointer-events: none; }
.mode-choice span { display: block; min-height: 96px; padding: 16px; border: 1px solid var(--line-strong); border-radius: 6px; background: var(--panel-soft); cursor: pointer; }
.mode-choice strong { display: block; margin-bottom: 6px; font-size: 17px; }
.mode-choice small { color: var(--muted); line-height: 1.45; }
.mode-choice input:checked + span { border-color: var(--accent); background: var(--accent-soft); box-shadow: 0 0 0 2px color-mix(in srgb, var(--accent) 16%, transparent); }
.startup-grid { display: grid; grid-template-columns: 1fr 1.4fr; gap: 12px; align-items: end; }
.startup-divider { display: flex; align-items: center; gap: 12px; margin: 13px 0; color: var(--muted); font-size: 12px; }
.startup-divider::before, .startup-divider::after { height: 1px; flex: 1; content: ""; background: var(--line); }
.download-panel { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: center; gap: 16px; padding: 13px; border: 1px solid var(--line); border-radius: 6px; background: var(--panel-soft); }
.download-panel strong, .download-panel small { display: block; }
.download-panel small { margin-top: 3px; color: var(--muted); line-height: 1.4; }
.download-button { width: auto; min-width: 205px; margin: 0; border-color: var(--accent); color: var(--accent); font-weight: 700; }
.alert { margin: 12px 0; padding: 10px 11px; border: 1px solid #dc6a6a; border-radius: 5px; background: var(--danger-bg); color: var(--danger); white-space: pre-wrap; }
.build-note { margin: 12px 0 0; color: var(--muted); font-size: 12px; text-align: center; }

.tutorial-page { height: 100vh; overflow: auto; background: var(--bg); }
.tutorial-header { border-bottom: 1px solid var(--line); background: var(--surface); }
.tutorial-header-inner {
    display: flex;
    width: min(1120px, calc(100% - 40px));
    min-height: 66px;
    margin: 0 auto;
    align-items: center;
    gap: 10px;
}
.tutorial-header .brand-title { font-size: 18px; }
.tutorial-header-actions { display: flex; margin-left: auto; align-items: center; gap: 8px; }
.tutorial-layout {
    display: grid;
    width: min(1120px, calc(100% - 40px));
    margin: 0 auto;
    grid-template-columns: 220px minmax(0, 1fr);
    gap: 34px;
}
.tutorial-nav {
    position: sticky;
    top: 0;
    max-height: calc(100vh - 66px);
    align-self: start;
    overflow-y: auto;
    padding: 28px 0;
}
.tutorial-nav strong { display: block; margin-bottom: 10px; color: var(--muted); font-size: 12px; text-transform: uppercase; }
.tutorial-nav a {
    display: block;
    margin-bottom: 3px;
    padding: 9px 10px;
    border-left: 3px solid transparent;
    color: var(--muted);
    text-decoration: none;
}
.tutorial-nav a:hover { background: var(--panel-soft); color: var(--accent); }
.tutorial-nav a.active { border-left-color: var(--accent); background: var(--accent-soft); color: var(--accent); font-weight: 700; }
.tutorial-nav-home { margin-bottom: 10px !important; }
.tutorial-index-nav { display: grid; gap: 3px; }
.tutorial-nav-group {
    margin-bottom: 7px;
    border: 1px solid var(--line);
    border-radius: 6px;
    background: var(--panel);
}
.tutorial-nav-group summary {
    display: flex;
    min-height: 42px;
    padding: 9px 10px;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    color: var(--text);
    cursor: pointer;
    font-size: 13px;
    font-weight: 700;
    list-style: none;
}
.tutorial-nav-group summary::-webkit-details-marker { display: none; }
.tutorial-nav-group summary:hover { background: var(--panel-soft); color: var(--accent); }
.tutorial-nav-group[open] summary { border-bottom: 1px solid var(--line); color: var(--accent); }
.tutorial-nav-count, .tutorial-section-count {
    display: inline-grid;
    min-width: 24px;
    height: 24px;
    padding: 0 6px;
    place-items: center;
    border-radius: 4px;
    background: var(--panel-soft);
    color: var(--muted);
    font-size: 11px;
    font-weight: 700;
}
.tutorial-nav-links { padding: 5px; }
.tutorial-nav-links a { margin: 0; padding: 7px 8px 7px 12px; font-size: 13px; }
.tutorial-content { min-width: 0; padding: 34px 0 54px; }
.tutorial-eyebrow { margin-bottom: 7px; color: var(--accent); font-size: 12px; font-weight: 700; text-transform: uppercase; }
.tutorial-content h1 { max-width: 760px; margin-bottom: 10px; font-size: 30px; }
.tutorial-lead { max-width: 760px; color: var(--muted); font-size: 16px; line-height: 1.6; }
.tutorial-section { max-width: 820px; padding: 27px 0; border-bottom: 1px solid var(--line); }
.tutorial-section h2 { margin-bottom: 10px; font-size: 20px; }
.tutorial-section h3 { margin: 20px 0 6px; color: var(--text); font-size: 15px; }
.tutorial-section p, .tutorial-section li { line-height: 1.65; }
.tutorial-section ul, .tutorial-section ol { padding-left: 24px; }
.tutorial-section li { margin-bottom: 7px; }
.tutorial-steps { display: grid; margin-top: 18px; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
.tutorial-step { padding: 14px; border: 1px solid var(--line); border-radius: 6px; background: var(--panel); }
.tutorial-step strong { display: block; margin-bottom: 5px; }
.tutorial-step-number {
    display: inline-grid;
    width: 26px;
    height: 26px;
    margin-bottom: 9px;
    place-items: center;
    border-radius: 50%;
    background: var(--accent-soft);
    color: var(--accent);
    font-weight: 700;
}
.tutorial-note { padding: 12px 14px; border-left: 3px solid var(--accent); background: var(--accent-soft); line-height: 1.55; }
.tutorial-warning { border-left-color: var(--warning); background: var(--warning-bg); }
.tutorial-next { display: flex; max-width: 820px; padding-top: 26px; align-items: center; justify-content: space-between; gap: 16px; }
.tutorial-related { max-width: 820px; margin-top: 34px; padding-top: 24px; border-top: 1px solid var(--border); }
.tutorial-related h2 { margin: 0 0 14px; font-size: 20px; }
.tutorial-related ul { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); margin: 0; padding: 0; gap: 10px; list-style: none; }
.tutorial-related li { padding: 13px 14px; border: 1px solid var(--border); border-radius: 6px; background: var(--panel); }
.tutorial-related a { color: var(--text); font-weight: 700; text-decoration: none; }
.tutorial-related a:hover { color: var(--accent); text-decoration: underline; }
.tutorial-related p { margin: 5px 0 0; color: var(--muted); font-size: 12px; line-height: 1.45; }
.tutorial-figure { max-width: 820px; margin: 22px 0 5px; }
.tutorial-figure a { display: block; }
.tutorial-figure img {
    display: block;
    width: 100%;
    height: auto;
    border: 1px solid var(--line);
    border-radius: 6px;
    background: #ffffff;
}
.tutorial-figure figcaption { margin-top: 8px; color: var(--muted); font-size: 13px; line-height: 1.5; }
.tutorial-practice {
    display: grid;
    max-width: 820px;
    margin: 24px 0 2px;
    padding: 18px;
    border: 1px solid color-mix(in srgb, var(--accent) 45%, var(--line));
    border-left: 4px solid var(--accent);
    border-radius: 6px;
    background: var(--accent-soft);
    grid-template-columns: minmax(0, 1fr) auto;
    align-items: center;
    gap: 18px;
}
.tutorial-practice h2 { margin: 0 0 6px; font-size: 19px; }
.tutorial-practice p { margin: 0; line-height: 1.55; }
.tutorial-practice small { display: block; margin-top: 7px; color: var(--muted); }
.tutorial-practice-kicker { margin-bottom: 4px !important; color: var(--accent); font-size: 11px; font-weight: 700; text-transform: uppercase; }
.tutorial-practice form { margin: 0; }
.tutorial-practice .button { min-width: 190px; }
.tutorial-search {
    display: grid;
    max-width: 820px;
    margin: 24px 0 8px;
    grid-template-columns: minmax(0, 1fr) auto;
    align-items: end;
    gap: 5px 12px;
}
.tutorial-search label { grid-column: 1 / -1; color: var(--text); font-size: 13px; font-weight: 700; }
.tutorial-search input {
    width: 100%;
    min-height: 42px;
    padding: 9px 12px;
    border: 1px solid var(--line-strong);
    border-radius: 5px;
    background: var(--panel);
    color: var(--text);
}
.tutorial-search input:focus { border-color: var(--focus); outline: 2px solid color-mix(in srgb, var(--focus) 25%, transparent); }
.tutorial-search span { min-width: 88px; padding-bottom: 11px; color: var(--muted); font-size: 12px; text-align: right; }
.tutorial-search-empty { max-width: 820px; padding: 20px; border: 1px dashed var(--line-strong); color: var(--muted); text-align: center; }
.tutorial-hub-section { max-width: 900px; padding: 27px 0; border-bottom: 1px solid var(--line); scroll-margin-top: 18px; }
.tutorial-hub-section-heading { display: flex; margin-bottom: 14px; align-items: start; justify-content: space-between; gap: 16px; }
.tutorial-hub-section-heading h2 { margin: 0 0 4px; font-size: 20px; }
.tutorial-hub-section-heading p { max-width: 660px; margin: 0; color: var(--muted); line-height: 1.5; }
.tutorial-hub-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
.tutorial-card {
    display: block;
    min-width: 0;
    padding: 16px;
    border: 1px solid var(--line);
    border-radius: 6px;
    background: var(--panel);
    color: var(--text);
    text-decoration: none;
}
.tutorial-card:hover { border-color: var(--accent); background: var(--accent-soft); }
.tutorial-card strong { display: block; margin-bottom: 6px; font-size: 16px; }
.tutorial-card .tutorial-card-kicker { display: block; margin-bottom: 7px; color: var(--accent); font-size: 11px; font-weight: 700; text-transform: uppercase; }
.tutorial-card .tutorial-card-description { color: var(--muted); line-height: 1.5; }

.simple-mode .pro-only { display: none !important; }
.simple-mode .pro-tab { display: none !important; }

@media (max-width: 980px) {
    body { overflow: auto; }
    .app-shell { width: 100%; min-width: 0; grid-template-columns: 1fr; height: auto; min-height: 100vh; }
    .controls { width: 100%; min-width: 0; max-height: none; overflow: visible; border-right: 0; border-bottom: 1px solid var(--line); }
    .controls-inner { width: 100%; min-width: 0; min-height: 0; }
    .control-page, .control-section, .stats-subpage, .workspace { min-width: 0; }
    .workspace { width: 100%; min-height: 62vh; }
    .workspace-pane-grid.multi-pane { grid-template-columns: repeat(var(--pane-count), minmax(320px, 1fr)); overflow-x: auto; }
    .workspace-page { min-height: 56vh; }
    .figure-surface img { max-height: none; }
}

@media (max-width: 560px) {
    .controls-inner { padding: 12px; }
    .brand-row { flex-wrap: wrap; }
    .brand-row .brand-spacer { height: 0; flex-basis: 100%; }
    .field-row { grid-template-columns: 1fr; gap: 5px; }
    .mode-choices, .startup-grid, .metric-grid, .download-panel { grid-template-columns: 1fr; }
    .tutorial-header-inner, .tutorial-layout { width: min(100% - 24px, 680px); }
    .tutorial-layout { display: block; }
    .tutorial-nav { position: static; max-height: none; overflow: visible; padding: 16px 0 0; }
    .tutorial-nav strong { margin-bottom: 5px; }
    .tutorial-nav a { display: block; margin: 0 0 4px; border: 1px solid var(--line); border-radius: 4px; }
    .tutorial-nav a.active { border-color: var(--accent); }
    .tutorial-index-nav { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 5px; }
    .tutorial-nav-group { margin-bottom: 5px; }
    .tutorial-nav-links a { border: 0; border-left: 3px solid transparent; }
    .tutorial-content { padding-top: 24px; }
    .tutorial-content h1 { font-size: 25px; }
    .tutorial-steps, .tutorial-hub-grid { grid-template-columns: 1fr; }
    .tutorial-search { grid-template-columns: 1fr; }
    .tutorial-search span { padding: 0; text-align: left; }
    .tutorial-practice { grid-template-columns: 1fr; }
    .tutorial-practice .button { width: 100%; min-width: 0; }
    .tutorial-related ul { grid-template-columns: 1fr; }
    .download-button { width: 100%; }
    .tab-button { padding-inline: 9px; }
    .workspace-toolbar { padding-inline: 8px; }
    .workspace-page { padding: 10px; }
    .workspace-pane-header { margin: -10px -10px 10px; }
    .workspace-pane-choices { grid-template-columns: 1fr; }
    .tutorial-tour-popover { padding:14px; }
}
"""


APP_JS = r"""
(function () {
    const html = document.documentElement;
    const body = document.body;
    const form = document.getElementById("figure-form");
    const busy = document.getElementById("busy-overlay");
    const busyText = document.getElementById("busy-text");
    let submitTimer = null;
    const workspaceSessionId = form?.querySelector("input[name='sid']")?.value || "session";
    const workspacePaneStorageKey = "figurecheck-open-workspace-panes:" + workspaceSessionId;
    const frozenFigureStorageKey = "figurecheck-frozen-figure:" + workspaceSessionId + ":"
        + (form?.elements.namedItem("figure_id")?.value || "main");
    let openWorkspacePanes = [];
    let focusedWorkspacePane = "figure";
    let contextFigurePane = "figure";
    const phoneLayout = window.matchMedia("(max-width: 860px), (max-width: 980px) and (max-height: 540px) and (pointer: coarse)");
    const phoneNav = form?.querySelector(".phone-nav");
    const compactLayout = window.matchMedia("(max-width:1090px)");

    function showTools(open) {
        if (!phoneNav) return;
        form.toggleAttribute("data-tools", phoneLayout.matches && open);
        const view = form.hasAttribute("data-tools") ? "controls" : workspacePaneKind(focusedWorkspacePane);
        for (const button of phoneNav.querySelectorAll("button")) {
            if (button.dataset.phoneView === view) button.setAttribute("aria-current", "page");
            else button.removeAttribute("aria-current");
        }
    }

    function setupPhoneLayout() {
        if (!phoneNav) return;
        phoneNav.addEventListener("click", async event => {
            const button = event.target.closest("[data-phone-view]");
            if (!button) return;
            const name = button.dataset.phoneView;
            if (name === "controls") {
                if (form.hasAttribute("data-tools")) return;
                showTools(true);
                // Refresh the statistics and column lists after spreadsheet edits.
                if (window.figurecheckCommitTable && !await window.figurecheckCommitTable(focusedWorkspacePane, true)) {
                    showTools(false);
                    activateWorkspaceTab("data");
                }
                return;
            }
            document.querySelector('[data-workspace-tab="' + name + '"]')?.click();
        });
        const viewport = window.visualViewport;
        function resize() {
            const editing = document.activeElement?.matches("input:not([type=range],[type=checkbox],[type=radio]), textarea");
            const keyboard = phoneLayout.matches && editing && viewport && viewport.scale === 1 &&
                window.innerHeight - viewport.height > 90;
            form.toggleAttribute("data-keyboard", Boolean(keyboard));
            if (!keyboard) {
                form.style.removeProperty("--phone-height");
                form.style.removeProperty("--phone-top");
                return;
            }
            form.style.setProperty("--phone-height", viewport.height + "px");
            form.style.setProperty("--phone-top", viewport.offsetTop + "px");
            document.activeElement.scrollIntoView?.({block:"nearest", inline:"nearest"});
        }
        phoneLayout.addEventListener("change", () => { showTools(false); resize(); refreshPreviews(); });
        window.matchMedia("(orientation: portrait)").addEventListener("change", refreshPreviews);
        compactLayout.addEventListener("change", refreshPreviews);
        viewport?.addEventListener("resize", resize);
        viewport?.addEventListener("scroll", resize);
        form.addEventListener("focusin", resize);
        form.addEventListener("focusout", () => {
            if (form.hasAttribute("data-keyboard")) requestAnimationFrame(resize);
        });
        resize();
        showTools(false);
        setupPlotZoom();
    }

    function setupPlotZoom() {
        const toolbar = form.querySelector(".phone-plot-tools");
        if (!toolbar) return;
        const minus = toolbar.querySelector('[data-zoom="out"]');
        const plus = toolbar.querySelector('[data-zoom="in"]');
        const reset = toolbar.querySelector('[data-zoom="reset"]');
        const pointers = new Map();
        let scale = 1, x = 0, y = 0;
        const current = () => form.querySelector(".figure-workspace.pane-focused .figure-surface");
        function draw(surface) {
            if (!surface) return;
            const image = surface.querySelector("img");
            const fit = Math.min(surface.clientWidth / image.naturalWidth, surface.clientHeight / image.naturalHeight);
            const limit = (dimension, size) => Math.max(0, (dimension * fit * scale - size) / 2) || 0;
            const maxX = limit(image.naturalWidth, surface.clientWidth);
            const maxY = limit(image.naturalHeight, surface.clientHeight);
            x = Math.max(-maxX, Math.min(maxX, x));
            y = Math.max(-maxY, Math.min(maxY, y));
            image.style.setProperty("--magnification", scale);
            image.style.setProperty("--pan-x", x + "px");
            image.style.setProperty("--pan-y", y + "px");
            reset.textContent = Math.round(scale * 100) + "%";
            minus.disabled = scale === 1;
            plus.disabled = scale === 8;
        }
        function zoom(surface, next, before, after) {
            const previous = scale;
            scale = Math.min(8, Math.max(1, next));
            // Keep the same image coordinate under the midpoint of the fingers.
            x = after.x - (before.x - x) * scale / previous;
            y = after.y - (before.y - y) * scale / previous;
            draw(surface);
        }
        const center = {x: 0, y: 0};
        minus.addEventListener("click", () => zoom(current(), scale / 1.5, center, center));
        plus.addEventListener("click", () => zoom(current(), scale * 1.5, center, center));
        reset.addEventListener("click", () => zoom(current(), 1, center, center));
        function gesture() {
            const [a, b = a] = pointers.values();
            return {x: (a.x+b.x)/2, y: (a.y+b.y)/2, distance: Math.hypot(a.x-b.x, a.y-b.y)};
        }
        function position(event) {
            const box = event.currentTarget.getBoundingClientRect();
            return {x:event.clientX-box.left-box.width/2, y:event.clientY-box.top-box.height/2};
        }
        form.querySelectorAll(".figure-surface").forEach(surface => {
            surface.addEventListener("pointerdown", event => {
                if (!phoneLayout.matches || event.button !== 0 || pointers.size >= 2) return;
                event.preventDefault();
                pointers.set(event.pointerId, position(event));
                surface.setPointerCapture(event.pointerId);
            });
            surface.addEventListener("pointermove", event => {
                if (!pointers.has(event.pointerId)) return;
                const before = gesture();
                pointers.set(event.pointerId, position(event));
                const after = gesture();
                zoom(surface, before.distance ? scale * after.distance / before.distance : scale, before, after);
            });
            for (const type of ["pointercancel", "pointerup", "lostpointercapture"]) {
                surface.addEventListener(type, event => pointers.delete(event.pointerId));
            }
            surface.querySelector("img").addEventListener("load", () => {
                if (surface === current()) draw(surface);
            });
        });
        window.addEventListener("resize", () => {
            pointers.clear();
            if (phoneLayout.matches) draw(current());
        });
        phoneNav.addEventListener("click", () => draw(current()));
    }

    function showBusy(message) {
        if (!busy) return;
        if (busyText && message) busyText.textContent = message;
        busy.classList.add("active");
    }

    function hideBusy() {
        if (busy) busy.classList.remove("active");
    }

    function setTheme(value) {
        html.dataset.theme = (value || "System").toLowerCase();
    }

    function setScale(value) {
        const numeric = Math.max(50, Math.min(200, Number(value) || 100));
        html.style.setProperty("--ui-scale", String(numeric / 100));
    }

    function readStoredWorkspacePanes() {
        try {
            const stored = JSON.parse(sessionStorage.getItem(workspacePaneStorageKey) || "[]");
            return Array.isArray(stored) ? stored.map(String) : [];
        } catch (_) {
            return [];
        }
    }

    function writeStoredWorkspacePanes(panes) {
        try { sessionStorage.setItem(workspacePaneStorageKey, JSON.stringify(panes)); } catch (_) {}
    }

    function workspacePanelIsAvailable(button) {
        return Boolean(button) && !(body.classList.contains("simple-mode") && button.classList.contains("pro-only"));
    }

    function availableWorkspaceButtons() {
        return Array.from(document.querySelectorAll(".workspace-tab")).filter(function (button) {
            return workspacePanelIsAvailable(button);
        });
    }

    function workspacePaneKind(name) {
        return String(name || "").startsWith("figure-") ? "figure" : String(name || "");
    }

    function workspacePaneIsAvailable(name, available) {
        if (name === "chat") return !phoneLayout.matches && Boolean(form?.querySelector(".chat-workspace"));
        if (name === "editor") return !phoneLayout.matches && Boolean(form?.querySelector(".editor-workspace"));
        return available.includes(workspacePaneKind(name)) &&
            (name === "figure" || !name.startsWith("figure-") || /^figure-[234]$/.test(name));
    }

    const isContentPane = name => name !== "chat" && name !== "editor";

    function placeEditor(dock) {
        const editor = document.getElementById("chart-editor");
        if (!editor || dock === form.hasAttribute("data-editor-pane")) return;
        // Reuse the live form controls, including their event handlers and scroll position.
        const top = editor.scrollTop;
        if (dock) form.querySelector(".editor-workspace").append(editor);
        else form.querySelector(".workspace").before(editor);
        form.toggleAttribute("data-editor-pane", dock);
        form.removeAttribute("data-editor-closed");
        form.setAttribute("data-editor-open", "");
        editor.scrollTop = top;
    }

    function renderWorkspacePanes(panes, focused, persist) {
        const available = availableWorkspaceButtons().map(function (button) { return button.dataset.workspaceTab; });
        const unique = Array.from(new Set((panes || []).filter(function (name) {
            return workspacePaneIsAvailable(name, available);
        }))).slice(0, 4);
        if (!unique.some(isContentPane)) unique.unshift(available[0] || "figure");
        openWorkspacePanes = unique;
        focusedWorkspacePane = unique.includes(focused) ? focused : unique[unique.length - 1];
        const grid = document.getElementById("workspace-pane-grid");
        if (grid) {
            grid.classList.toggle("multi-pane", unique.length > 1);
            grid.classList.toggle("four-panes", unique.length === 4);
            grid.style.setProperty("--pane-count", String(unique.length));
        }
        syncViewTabs();
        document.querySelectorAll(".workspace-page").forEach(function (page) {
            page.style.order = String(unique.indexOf(page.dataset.workspacePage));
            page.classList.toggle("active", unique.includes(page.dataset.workspacePage));
            page.classList.toggle("pane-focused", page.dataset.workspacePage === focusedWorkspacePane);
        });
        if (grid && unique.length > 1) {
            const focusedPage = grid.querySelector(".workspace-page.pane-focused");
            if (focusedPage && grid.scrollHeight > grid.clientHeight) {
                grid.scrollTop += focusedPage.getBoundingClientRect().top - grid.getBoundingClientRect().top;
            }
        }
        const active = document.getElementById("active-workspace");
        if (form) {
            const sheetOnly = unique.length === 1 && focusedWorkspacePane === "data";
            if (sheetOnly !== form.hasAttribute("data-sheet-only")) {
                form.toggleAttribute("data-sheet-only", sheetOnly);
                form.removeAttribute("data-editor-open");
            }
            placeEditor(unique.includes("editor"));
        }
        if (active) active.value = isContentPane(focusedWorkspacePane) ? focusedWorkspacePane : unique.find(isContentPane);
        showTools(form?.hasAttribute("data-tools"));
        try { sessionStorage.setItem("figurecheck-workspace-tab", focusedWorkspacePane); } catch (_) {}
        if (persist !== false) writeStoredWorkspacePanes(unique);
        document.dispatchEvent(new Event("figurecheck-chat-pane"));
    }

    if (form?.querySelector(".chat-workspace")) {
        window.figurecheckViews = {
            focused: () => focusedWorkspacePane,
            names: () => [...openWorkspacePanes],
            focus(name) {
                if (openWorkspacePanes.includes(name)) renderWorkspacePanes(openWorkspacePanes, name, true);
                else if (workspacePaneKind(name) !== "figure" || name === "figure") {
                    form.querySelector(".workspace-tab[data-workspace-tab='" + name + "']")?.click();
                }
            },
            move(name, anchor, after) {
                if (name === anchor || !openWorkspacePanes.includes(anchor)) return;
                const adding = !openWorkspacePanes.includes(name);
                const next = openWorkspacePanes.filter(pane => pane !== name);
                if (next.length >= 4) {
                    openWorkspacePaneDialog();
                    const status = document.getElementById("workspace-pane-dialog-status");
                    if (status) status.textContent = "Close a pane before opening a fifth one.";
                    return;
                }
                next.splice(next.indexOf(anchor) + Number(after), 0, name);
                renderWorkspacePanes(next, name, true);
                if (!adding) return;
                if (workspacePaneKind(name) === "figure") syncFrozenFigure(name);
                if (name !== "data" && next.includes("data")) window.figurecheckCommitTable?.(name, true);
            },
            restore(panes, name) {
                renderWorkspacePanes(panes, name, true);
                if (workspacePaneKind(name) === "figure") syncFrozenFigure(name);
                if (name !== "data") window.figurecheckCommitTable?.(name, true);
            },
            detach(name) {
                if (!openWorkspacePanes.includes(name)) return;
                const rest = openWorkspacePanes.filter(page => page !== name);
                if (!rest.some(isContentPane)) rest.unshift(name === "data" ? "figure" : "data");
                renderWorkspacePanes(rest, rest[0], true);
                if (name === "data") window.figurecheckCommitTable?.(rest[0], true);
            },
        };
        window.figurecheckChatPane = {
            canDock: () => !phoneLayout.matches && (openWorkspacePanes.includes("chat") || openWorkspacePanes.length < 4),
            toggle(open) {
                if (open === openWorkspacePanes.includes("chat")) return;
                const others = openWorkspacePanes.filter(name => name !== "chat");
                renderWorkspacePanes(open ? [...others, "chat"] : others, focusedWorkspacePane, true);
            },
        };
        phoneLayout.addEventListener("change", () => {
            if (phoneLayout.matches && openWorkspacePanes.some(name => !isContentPane(name))) {
                renderWorkspacePanes(openWorkspacePanes.filter(isContentPane), focusedWorkspacePane, true);
            }
        });
    }

    function syncViewTabs() {
        if (!form) return;
        for (const button of form.querySelectorAll(".workspace-tab")) {
            const name = button.dataset.workspaceTab;
            const active = name === workspacePaneKind(focusedWorkspacePane);
            const open = openWorkspacePanes.some(pane => workspacePaneKind(pane) === name);
            const available = name === "reference" ? !!form.querySelector(".reference-image") :
                name === "results" ? !!form.querySelector("[data-copy-fit]")?.dataset.copyFit ||
                    !!form.querySelector(".all-results table") : true;
            button.hidden = !workspacePanelIsAvailable(button) || !(available || open);
            button.classList.toggle("active", active);
            button.classList.toggle("pane-open", open);
            const phone = form.querySelector('[data-phone-view="' + name + '"]');
            if (phone) phone.hidden = button.hidden;
        }
    }

    function syncWorkspacePanelVisibility() {
        renderWorkspacePanes(openWorkspacePanes.length ? openWorkspacePanes : readStoredWorkspacePanes(), focusedWorkspacePane, true);
    }

    function showWorkspacePanel(name) {
        const button = document.querySelector(".workspace-tab[data-workspace-tab='" + name + "']");
        if (workspacePanelIsAvailable(button)) button.hidden = false;
    }

    function setMode(value) {
        const mode = String(value || "Simple").toLowerCase() === "pro" ? "Pro" : "Simple";
        body.classList.toggle("simple-mode", mode === "Simple");
        body.classList.toggle("pro-mode", mode === "Pro");
        if (mode === "Simple" && document.querySelector(".stats-subtab.pro-tab.active")) {
            document.querySelector("[data-stats-tab='overview']")?.click();
        }
        syncWorkspacePanelVisibility();
    }

    function revealSetting(target) {
        if (target?.closest(".controls")) {
            form.removeAttribute("data-editor-closed");
            form.setAttribute("data-editor-open", "");
            showTools(true);
        }
        for (let el = target; el; el = el.parentElement) {
            if (el.matches("details")) el.open = true;
        }
    }

    function activateControlTab(name) {
        if (name === "review") {
            name = "export";
            const review = document.getElementById("figure-review");
            if (review) review.open = true;
        }
        if (form?.dataset.hasData === "0" || (name === "fit" && form?.dataset.chartLayout !== "xy")) name = "data";
        if (document.getElementById("active-tab")?.value !== name) {
            document.querySelector(".controls")?.scrollTo(0, 0);
        }
        document.querySelectorAll(".tab-button").forEach(function (button) {
            button.classList.toggle("active", button.dataset.tab === name);
        });
        document.querySelectorAll(".control-page").forEach(function (page) {
            page.classList.toggle("active", page.dataset.page === name);
        });
        const active = document.getElementById("active-tab");
        if (active) active.value = name;
        const video = form?.querySelector("[data-editor-video]");
        if (video) video.dataset.lesson = ({
            data: "select-chart-range", graph: "edit-chart-labels", fit: "first-trend-line",
            stats: "inspect-measurements", export: "exporting",
        })[name] || "getting-started";
        try { sessionStorage.setItem("figurecheck-control-tab", name); } catch (_) {}
    }

    function activateWorkspaceTab(name) {
        let target = document.querySelector(".workspace-tab[data-workspace-tab='" + name + "']");
        if (!workspacePanelIsAvailable(target)) {
            target = availableWorkspaceButtons()[0] || null;
            name = target?.dataset.workspaceTab || "figure";
        }
        renderWorkspacePanes([name], name, true);
    }



    function resetAxisRanges() {
        form.querySelectorAll("[data-axis-range]").forEach(function (control) {
            control.dataset.rangeAuto = "true";
        });
    }

    function spreadsheetColumnName(column) {
        let name = "";
        let value = Number(column) + 1;
        while (value > 0) {
            const remainder = (value - 1) % 26;
            name = String.fromCharCode(65 + remainder) + name;
            value = Math.floor((value - 1) / 26);
        }
        return name;
    }

    // Only update a binding when its measurement or suggestion changes. A saved "None"
    // or hand-picked column must survive normal redraws and edits to measurement values.
    let errorHints = JSON.parse(form?.dataset.errorHints || '{"columns":[],"matches":{}}');
    const chartType = form?.querySelector("#chart-type");
    const styleType = form?.querySelector("#style-chart-type");
    const distribution = type => ["Histogram","Box plot","Violin plot"].includes(type);
    const barChart = type => ["Column","Bar","Stacked column","Stacked bar"].includes(type);
    const lineWithErrors = type => type === "Area" || type === "Step";
    const chartLayout = type => distribution(type) ? "distribution" : barChart(type) ? "bars" : "xy";
    const chartPurpose = {
        "Scatter": "Each dot pairs two measurements from the same row.",
        "Line": "Connect measurements in order of X, for example over time.",
        "Area": "Shade below the line to emphasize how much a value changes over time.",
        "Step": "Keep a value until the next reading, like a price that changes on certain dates.",
        "Error bar": "Show the uncertainty around each measurement.",
        "Column": "Compare values side by side, one column per row.",
        "Bar": "Compare values horizontally. Long category names fit on the left.",
        "Stacked column": "Show a total and its parts. Add a series for each part, using the same units.",
        "Stacked bar": "Show parts of a total horizontally. Add a series for each part, using the same units.",
        "Histogram": "Group numbers into equal intervals. Bar height shows how often values occur.",
        "Box plot": "Compare the median and spread of one or more columns.",
        "Violin plot": "Compare how values are distributed. Wider sections show where readings cluster.",
    };
    function assignControl(control, value) {
        if (!control || control.value === value) return;
        control.value = value;
        control.dispatchEvent(new Event("input", {bubbles:true}));
    }
    function chartColumns() {
        const all = Array.from(form.querySelector("[name=group_col]").options, option => option.value).filter(Boolean);
        const numeric = JSON.parse(form.dataset.numeric || "[]");
        return {all, numeric};
    }
    function updateCategoryOptions(prefer) {
        const x = form.elements.namedItem("x_col"), y = form.elements.namedItem("y_col");
        const {all, numeric} = chartColumns();
        const bars = barChart(chartType.value);
        const options = all;
        const firstLabel = all.find(name => !numeric.includes(name) && name !== form.elements.namedItem("group_col").value);
        const value = prefer && bars && firstLabel ? firstLabel : options.includes(x.value) ? x.value :
            options.find(name => name !== y.value && !errorHints.columns.includes(name)) || options[0];
        if (options.length !== x.length || options.some((name,i)=>x.options[i].value !== name)) {
            x.replaceChildren(...options.map(name=>new Option(name,name)));
            x.dispatchEvent(new Event("input", {bubbles:true}));
        }
        assignControl(x, value);
    }
    function chartText(kind, x, y) {
        const extras = form.querySelectorAll('input[name=y_cols]:checked, input[type=hidden][name=y_cols]');
        if (extras.length && chartLayout(kind) !== "xy") {
            const names = [y, ...Array.from(extras, el=>el.value)];
            const unit = names[0].match(/\s*(\([^()]+\)|\[[^\[\]]+\])$/)?.[1];
            y = names.every(name=>unit && name.endsWith(unit)) ? "Values " + unit : "Values";
        }
        if (kind === "Histogram") return ["Distribution of " + y, y, form.elements.namedItem("histogram_percent").checked ? "Percent" : "Count"];
        if (distribution(kind)) return ["Distribution of " + y, "", y];
        if (barChart(kind)) {
            if (x === y) x = "Row";
            return [y+" by "+x, ...(kind === "Bar" || kind === "Stacked bar" ? [y,x] : [x,y])];
        }
        return [y+" vs "+x, x, y];
    }
    let previousText;
    function syncChartType(changed=false) {
        if (!chartType) return;
        const kind = chartType.value;
        const old = form.dataset.chartKind;
        const layout = chartLayout(kind);
        if (changed && layout !== chartLayout(old)) {
            resetAxisRanges();
            form.querySelector("[name=series_visibility_present]").disabled = true;
        }
        form.dataset.chartKind = kind;
        const markerSetting = form.querySelector("[data-marker-setting]");
        if (markerSetting) markerSetting.hidden = kind !== "Line" && !lineWithErrors(kind);
        form.dataset.chartLayout = layout;
        assignControl(styleType, kind);
        const x = form.elements.namedItem("x_col"), y = form.elements.namedItem("y_col");
        const label = form.querySelector("label[for=x-column]");
        const yLabel = form.querySelector("label[for=y-column]");
        const setText = (el,text) => { if (el && el.textContent !== text) el.textContent=text; };
        setText(label,barChart(kind) ? (x.value === y.value ? "Labels by row" :
            (kind === "Bar" || kind === "Stacked bar" ? "Category labels" : "Category labels (X)")) : "Horizontal (X)");
        setText(yLabel,layout === "xy" ? "Vertical (Y)" : "Values");
        setText(form.querySelector("[data-chart-purpose]"),chartPurpose[kind]);
        setText(form.querySelector("[data-no-pairs]"),form.dataset.chartError || (layout === "xy" ?
            "Choose two columns with numbers on the same rows, or check the visible range in Style." :
            "Choose a column with numbers and check that at least one series is visible in Style."));
        setText(form.querySelector("[data-chart-empty]"), layout === "xy" ? "Start with measurements" :
            "Choose a column of values");
        setText(form.querySelector("[data-series-hint]"),layout === "xy" ?
            "Each Y column gets its own color and can have its own fit." : "Choose measurements in the same units.");
        const next = chartText(kind,layout === "xy" ? axisNames.x || x.value : x.value,axisNames.y || y.value);
        if (changed && previousText) {
            ["title","x_label","y_label"].forEach((key,i)=>{
                const field = form.elements.namedItem(key);
                const normalize = s => s.replaceAll("_"," ").trim().toLowerCase();
                if (normalize(field.value) === normalize(previousText[i])) assignControl(field,next[i]);
            });
        }
        previousText = next;
        if (layout !== "xy" && form.querySelector('[data-tab="fit"].active')) activateControlTab("data");
    }
    styleType?.addEventListener("change",()=>{
        chartType.value = styleType.value;
        chartType.dispatchEvent(new Event("change",{bubbles:true}));
    });
    function errorBindings(hints) {
        if (!form) return [];
        const value = name => form.elements.namedItem(name)?.value || "";
        const selected = name => Array.from(form.querySelectorAll("input[name='" + name + "']"))
            .filter(input => input.checked || input.type === "hidden").map(input => input.value);
        const xs = [value("x_col"), ...selected("x_cols")];
        const ys = [value("y_col"), ...selected("y_cols")];
        const blocked = new Set([...xs, ...ys, value("group_col")]);
        const binding = (axis, col, field, fallback) => {
            const raw = [value(axis + "_transform"), value(axis + "_calc_op")].every(v => !v || v === "None");
            const suggested = Object.hasOwn(hints.matches, col) ? hints.matches[col] : fallback;
            const error = raw && !blocked.has(suggested) && (axis === "y" || xs.length === 1) ? suggested || "" : "";
            return {col, field, error};
        };
        return [binding("x", xs[0], "xerr_col", hints.x), ...ys.map((col, i) => binding("y", col,
            i ? "yerr_for:" + col : "yerr_col", i ? "" : hints.y || (ys.length === 1 ? hints.generic : "")))];
    }
    let priorBindings = errorBindings(errorHints);
    function matchErrorColumns(next = errorHints, renames = {}) {
        if (!form || !next) return;
        errorHints = next;
        const bindings = errorBindings(next);
        const oldName = name => Object.hasOwn(renames, name) ? renames[name] : name;
        let added = false;
        const write = (control, value) => {
            if (!control || control.value === value) return;
            control.value = value;
            control.dispatchEvent(new Event("input", {bubbles:true}));
        };
        for (const {col, field, error} of bindings) {
            const old = priorBindings.find(b => b.field === field ||
                (field.startsWith("yerr_for:") && b.field.startsWith("yerr_for:") && oldName(b.col) === col));
            let control = form.elements.namedItem(field);
            const same = old && oldName(old.col) === col;
            if (same && (oldName(old.error) === error || (control?.value && control.value !== oldName(old.error)))) continue;
            if (!control && error && field.startsWith("yerr_for:")) {
                // Extra-series selectors arrive with the next render. Include the binding in that request.
                control = document.createElement("input");
                control.type = "hidden";
                control.name = field;
                control.dataset.sheetGeneratedRole = "series-error";
                form.append(control);
            }
            if (!same) write(form.elements.namedItem(field === "xerr_col" ? "xerr_upper" :
                field === "yerr_col" ? "yerr_upper" : "yerr_plus:" + col), "");
            write(control, error);
            if (error && control?.value === error) added = true;
        }
        priorBindings = bindings;
        const kind = form.elements.namedItem("graph_type");
        if (added && chartLayout(kind?.value) === "xy" && !lineWithErrors(kind?.value)) {
            write(kind, "Error bar");
            syncChartType();
            const panel = document.getElementById("error-columns");
            if (panel) {
                panel.open = true;
                if (form.elements.namedItem("xerr_col")?.value) panel.querySelector(".analysis-fold").open = true;
            }
        } else if (kind?.value === "Error bar" && !bindings.some(b => form.elements.namedItem(b.field)?.value)) {
            write(kind, "Scatter");
        }
    }

    function setupSpreadsheet() {
        const editor = document.querySelector(".table-editor");
        const formula = document.getElementById("sheet-formula-input");
        if (formula) {
            const example = formula.placeholder;
            const sizePlaceholder = () => formula.placeholder = phoneLayout.matches ? "Value or formula" : example;
            formula.title = example;
            sizePlaceholder();
            phoneLayout.addEventListener("change", sizePlaceholder);
        }
        const reference = document.getElementById("sheet-cell-reference");
        const saveState = document.getElementById("table-save-state");
        const inlineError = document.getElementById("table-inline-error");
        const columnActions = document.getElementById("sheet-column-actions");
        const columnSelectionLabel = document.getElementById("sheet-column-selection");
        if (!editor || !form) return;

        let activeCell = null;
        let selectionAnchor = null;
        let selectionFocus = null;
        let selecting = false;
        let filling = false;
        let fillSource = null;
        let fillTarget = null;
        let copiedRange = null;
        const copyFormat = "application/x-figurecheck-range";
        let pasteValues = false;
        let editBlock = null;
        let tabStart = null;
        let editRevision = 0;
        let savedRevision = 0;
        let saveTimer = null;
        let savePromise = null;

        let saveQueued = false;
        const tableSaveDelay = 2000;
        let lastTableEditAt = 0;
        let graphLocation = "";
        let firstPasteWidth = 0;
        let selectedColumns = [];
        let columnSelectionAnchor = null;

        const grid = [];
        const headers = Array.from(editor.querySelectorAll("[data-sheet-column-header]"));
        const table = editor.querySelector(".data-table");
        const rowLimit = Number(editor.dataset.rowLimit || 250);
        const pageSize = Number(editor.dataset.pageSize || 250);
        const pages = editor.querySelector("[data-sheet-pages]");
        const sentValues = new WeakMap();
        let firstRow = 0;
        let sheetVersion = editor.dataset.sheetVersion || "";
        let loadingRows = false;
        const growthLimit = Number(editor.dataset.growthLimit || 12000);
        let nextRowId = BigInt(editor.dataset.nextRow || 0);
        let savedRows = Number(editor.dataset.totalRows || 0);
        let savedColumns = Math.max(0, headers.length - 1);
        const markedField = editor.querySelector("[name='marked_rows']");
        const plottedField = form.querySelector("[name='plot_rows']");
        function readRows(field) {
            const keys = new Set();
            for (const value of JSON.parse(field?.value || "[]")) {
                if (Array.isArray(value)) {
                    for (let i = value[0]; i <= value[1]; i++) keys.add(String(i));
                } else keys.add(String(value));
            }
            return keys;
        }
        const marked = readRows(markedField);
        const plotted = readRows(plottedField);
        const markButton = editor.querySelector("[data-mark-rows]");
        const chartButton = editor.querySelector("[data-sheet-role='chart']");
        const summary = editor.querySelector("#sheet-summary");
        const undo = editor.querySelector("[data-icon='undo']");
        const redo = editor.querySelector("[data-icon='redo']");
        const undoStack = [], redoStack = [];
        const lastValue = new WeakMap();
        let editing = null;
        let historyTarget = null;
        let rowAnchor = null;
        let rowDrag = null;
        let columnDrag = null;
        const rangeButton = editor.querySelector(".phone-range");
        let pickEnd = false;
        function pickRangeEnd(active) {
            pickEnd = active;
            if (!rangeButton) return;
            rangeButton.setAttribute("aria-pressed", String(active));
            rangeButton.firstChild.nodeValue = active ? "Tap end" : "Range";
        }
        rangeButton?.addEventListener("click", () => pickRangeEnd(!pickEnd));
        const raw = cell => cell.dataset.cellFormula || cell.value;
        function alignValue(cell) {
            const value = cell.value.trim();
            cell.classList.toggle("numeric", value !== "" && Number.isFinite(Number(value)));
        }
        const rowOf = row => grid[row]?.[0]?.closest("tr");
        const rowId = row => rowOf(row)?.dataset.rowId;
        const columnHeader = position => headers[position];
        const fieldAt = position => headers[position]?.querySelector(".table-header-input");
        const columnName = position => fieldAt(position)?.value.trim() || "";
        const cellAt = (row, column) => grid[row]?.[column];

        editor.querySelectorAll("[data-sheet-cell]").forEach(cell => {
            const { row, column } = coordinates(cell);
            (grid[row] ||= [])[column] = cell;
            lastValue.set(cell, raw(cell));
            sentValues.set(cell, raw(cell));
            alignValue(cell);
        });
        headers.forEach((header, i) => lastValue.set(fieldAt(i), columnName(i)));
        if (!savedRows) savedRows = grid.length;

        function updateHistory() {
            if (undo) undo.disabled = !undoStack.length;
            if (redo) redo.disabled = !redoStack.length;
        }

        function remember(changes) {
            changes.start = firstRow;
            for (const change of changes) {
                if (change.field.matches("[data-sheet-cell]")) change.address = coordinates(change.field);
            }
            undoStack.push(changes);
            if (undoStack.length > 60) undoStack.shift();
        }

        function record(fields, typing = false) {
            const changes = [];
            for (const field of fields) {
                const before = lastValue.get(field) ?? "";
                const after = raw(field);
                if (before !== after) changes.push({ field, before, after });
                lastValue.set(field, after);
            }
            if (!changes.length) return;
            const target = typing && changes.length === 1 ? changes[0].field : null;
            if (target && target === historyTarget && undoStack.length) {
                undoStack.at(-1)[0].after = changes[0].after;
            } else remember(changes);
            historyTarget = target;
            updateHistoryAfterEdit();
            markDirty();
        }

        function updateHistoryAfterEdit() {
            redoStack.length = 0;
            updateHistory();
        }

        async function replay(from, to, key) {
            const changes = from.at(-1);
            if (!changes || loadingRows) return;
            if (changes.receipt) {
                try {
                    const result = await sheetAction({operation:"restore", receipt:changes.receipt});
                    from.pop();
                    to.push({...changes,receipt:result.receipt});
                    updateHistory();
                    const row = Math.min(changes.row,result.rows-1);
                    const col = Math.min(changes.column,result.columns.length-1);
                    await jump(row,col,row,col);
                } catch(error) { showInlineError(error.message); }
                return;
            }
            if (changes.start !== firstRow && !await loadRows(changes.start)) return;
            if (changes !== from.at(-1)) return;
            const lastRow = Math.max(...changes.map(change=>change.address?.row ?? 0));
            if (lastRow >= grid.length && !grow(lastRow+1,headers.length)) return;
            const fields = changes.map(({field,address})=>address ? cellAt(address.row, address.column) : field);
            if (fields.some(field=>!field)) {
                showInlineError("This edit spans more rows than are currently loaded. Reopen its original range.");
                return;
            }
            from.pop();
            changes.forEach((change,i)=>change.field=fields[i]);
            historyTarget = editing = null;
            changes.forEach(({ field, [key]: value }) => {
                const header = field.closest("[data-sheet-column-header]");
                const fallback = header ? "Column " + spreadsheetColumnName(Number(header.dataset.sheetColumnHeader)) : "";
                const restored = value || (header?.dataset.columnName ? fallback : "");
                setCellValue(field, restored);
                lastValue.set(field, restored);
            });
            to.push(changes);
            updateHistory();
            const cell = changes.find(change => change.field.matches("[data-sheet-cell]"))?.field;
            if (cell) focusCell(cell, false);
            markDirty();
        }

        function newCell(row, column) {
            const td = cellAt(0, 0).closest("td").cloneNode(true);
            td.className = "sheet-cell";
            const cell = td.querySelector("input");
            cell.value = cell.defaultValue = "";
            cell.classList.remove("numeric");
            delete cell.dataset.cellFormula;
            delete cell.dataset.result;
            for (const key of ["aria-controls","aria-autocomplete","aria-activedescendant","aria-describedby"]) cell.removeAttribute(key);
            cell.dataset.sheetRow = firstRow + row;
            cell.dataset.sheetColumn = column;
            cell.setAttribute("aria-label", "Row " + (firstRow + row + 1) + ", " + (columnName(column) || spreadsheetColumnName(column)));
            grid[row][column] = cell;
            return td;
        }

        function grow(rows, columns, quiet = false) {
            rows = Math.max(rows, grid.length);
            columns = Math.max(columns, headers.length);
            if (rows <= grid.length && columns <= headers.length) return true;
            if (savedRows > firstRow + grid.length && rows > grid.length && !loadingRows) {
                if (!quiet) showInlineError("Open the next rows first. This change would overlap unloaded measurements.");
                return false;
            }
            if (!table || !grid.length || rows > rowLimit ||
                (!loadingRows && (rows * columns > Math.max(growthLimit, grid.length * headers.length) ||
                (columns - savedColumns) * savedRows > Math.max(growthLimit, savedRows)))) {
                if (!quiet) showInlineError("This block exceeds the editor limit (" + rowLimit + " rows or " +
                    growthLimit.toLocaleString() + " cells). Import the full file instead. Nothing was pasted.");
                return false;
            }
            while (headers.length < columns) {
                const column = headers.length;
                const header = headers.at(-1).cloneNode(true);
                const letter = spreadsheetColumnName(column);
                header.className = "sheet-column-header sheet-new-column";
                header.style.removeProperty("width");
                const edge = header.querySelector(".column-edge");
                if (edge) {
                    edge.setAttribute("aria-label", "Resize column " + letter);
                    edge.setAttribute("aria-valuenow", phoneLayout.matches ? "108" : "138");
                }
                header.dataset.sheetColumnHeader = column;
                header.dataset.columnName = "";
                header.querySelector(".sheet-column-letter").textContent = letter;
                header.querySelector(".sheet-column-role")?.remove();
                const button = header.querySelector("button");
                button.dataset.sheetColumnSelect = column;
                button.setAttribute("aria-label", "Select column " + letter);
                const field = header.querySelector("input");
                field.value = field.defaultValue = "";
                field.removeAttribute("title");
                field.removeAttribute("placeholder");
                field.setAttribute("aria-label", "Column " + (column + 1) + " name");
                headers[0].parentNode.append(header);
                headers.push(header);
                grid.forEach((line, row) => rowOf(row).append(newCell(row, column)));
            }
            const fragment = document.createDocumentFragment();
            while (grid.length < rows) {
                const row = grid.length;
                const tr = document.createElement("tr");
                tr.dataset.rowId = String(nextRowId++);
                const th = rowOf(0).querySelector("th").cloneNode(true);
                th.title = "Source row: " + tr.dataset.rowId;
                const button = th.querySelector("button");
                button.dataset.sheetRowSelect = row;
                button.textContent = String(firstRow + row + 1);
                button.setAttribute("aria-label", "Select row " + (firstRow + row + 1));
                th.querySelector("input").value = firstRow + row;
                tr.append(th);
                grid.push([]);
                for (let col = 0; col < columns; col++) tr.append(newCell(row, col));
                fragment.append(tr);
            }
            table.tBodies[0].append(fragment);
            return true;
        }

        let sizeHeadings = () => {};
        if (table) {
            const widthKey = "fc-column-widths:" + workspaceSessionId;
            const widths = {};
            const widthOf = edge => Math.round(edge.parentElement.getBoundingClientRect().width);
            function resizeColumn(edge, width, commit = true) {
                if (!Number.isFinite(width)) return;
                const header = edge.parentElement;
                const size = Math.max(66, Math.min(600, Math.round(width)));
                table.classList.add("sheet-sized");
                header.style.width = size + "px";
                edge.setAttribute("aria-valuenow", size);
                if (commit) {
                    widths[header.dataset.sheetColumnHeader] = size;
                    try { sessionStorage.setItem(widthKey, JSON.stringify(widths)); } catch {}
                }
            }
            function fitColumn(edge) {
                const column = Number(edge.parentElement.dataset.sheetColumnHeader);
                const context = document.createElement("canvas").getContext("2d");
                if (!context || !grid.length) return;
                context.font = getComputedStyle(fieldAt(column)).font;
                let width = Math.max(context.measureText(columnName(column)).width, context.measureText(edge.parentElement.textContent).width);
                context.font = getComputedStyle(grid[0][column]).font;
                for (const line of grid) width = Math.max(width, context.measureText(line[column].value.slice(0,200)).width);
                resizeColumn(edge, width + 26);
            }
            try {
                const saved = JSON.parse(sessionStorage.getItem(widthKey) || "{}");
                headers.forEach((header, i) => {
                    const edge = header.querySelector(".column-edge");
                    if (!edge) return;
                    if (Number.isFinite(saved[i])) resizeColumn(edge, widths[i] = saved[i], false);
                    else if (phoneLayout.matches) edge.setAttribute("aria-valuenow", "108");
                });
            } catch {}
            // Fit the headings only, without scanning the table or overriding a dragged edge.
            const heading = document.createElement("canvas").getContext("2d");
            sizeHeadings = () => {
                if (!heading || !headers.length) return;
                const mobile = phoneLayout.matches;
                const normal = mobile ? 108 : 138;
                const style = getComputedStyle(fieldAt(0));
                heading.font = style.fontWeight + " " + style.fontSize + " " + style.fontFamily;
                headers.forEach((header,i) => {
                    if (Number.isFinite(widths[i]) || header === resizing?.edge.parentElement) return;
                    const field = fieldAt(i);
                    field.title = columnName(i);
                    const needed = Math.ceil(heading.measureText(field.value.slice(0,100)).width)+24;
                    const edge = header.querySelector(".column-edge");
                    if (needed > normal) resizeColumn(edge, Math.min(mobile ? 206 : 280, needed), false);
                    else if (header.style.width) {
                        header.style.removeProperty("width");
                        edge.setAttribute("aria-valuenow", normal);
                    }
                });
            };
            let resizing = null;
            if (document.fonts?.ready) document.fonts.ready.then(sizeHeadings);
            else sizeHeadings();
            phoneLayout.addEventListener("change", sizeHeadings);
            table.addEventListener("pointerdown", event => {
                const edge = event.target.closest(".column-edge");
                if (!edge || event.button !== 0) return;
                event.preventDefault();
                event.stopPropagation();
                edge.setPointerCapture(event.pointerId);
                resizing = { edge, start:event.clientX, width:widthOf(edge), id:event.pointerId };
            });
            table.addEventListener("pointermove", event => {
                if (resizing?.id !== event.pointerId) return;
                resizeColumn(resizing.edge, resizing.width + event.clientX - resizing.start, false);
            });
            table.addEventListener("lostpointercapture", event => {
                if (resizing?.id !== event.pointerId) return;
                if (resizing.edge.parentElement.style.width) resizeColumn(resizing.edge, widthOf(resizing.edge));
                resizing = null;
            });
            table.addEventListener("dblclick", event => {
                if (event.target.matches(".column-edge")) fitColumn(event.target);
            });
            table.addEventListener("keydown", event => {
                const edge = event.target.closest(".column-edge");
                if (!edge || !["Enter","ArrowLeft","ArrowRight"].includes(event.key)) return;
                event.preventDefault();
                if (event.key === "Enter") fitColumn(edge);
                else resizeColumn(edge, widthOf(edge) + (event.key === "ArrowLeft" ? -10 : 10));
            });
        }

        function usedRows() {
            let count = grid.length;
            while (count > savedRows - firstRow && !grid[count - 1].some(cell => raw(cell).trim())) count--;
            return count;
        }

        function ensureSpace(cell) {
            if (!table) return;
            const { row, column } = coordinates(cell);
            if (row === grid.length - 1 && grid.length < rowLimit) grow(Math.min(rowLimit, grid.length + 8), headers.length, true);
            if (column === headers.length - 1) grow(grid.length, column + 2, true);
        }

        if (table) {
            const spareColumns = Math.min(20, Math.max(8, Math.ceil(innerWidth / 133)));
            grow(Math.max(Math.min(32, rowLimit), grid.length), Math.max(spareColumns, headers.length), true);
        }
        function updatePages() {
            if (!pages) return;
            const end = Math.min(savedRows,firstRow+grid.length);
            pages.hidden = !firstRow && end >= savedRows;
            pages.querySelector("span").textContent = (firstRow+1).toLocaleString() + "–" +
                end.toLocaleString() + " of " + savedRows.toLocaleString() + " rows";
            pages.querySelector('[data-sheet-page="-1"]').disabled = !firstRow;
            pages.querySelector('[data-sheet-page="1"]').disabled = end >= savedRows;
        }
        function showRows(result) {
            const start = result.start;
            const count = result.cells.length;
            if (count > grid.length && !grow(count, headers.length, true)) {
                throw new Error("This table is too wide to display. Try fewer columns.");
            }
            if (count < grid.length) {
                for (const line of grid.splice(count)) line[0].closest("tr").remove();
            }
            firstRow = start;
            editor.dataset.rowOffset = firstRow;
            const formulas = new Map(result.formulas.map(([r,c,value])=>[r+":"+c,value]));
            grid.forEach((line,r) => {
                const tr = rowOf(r), label = firstRow+r+1;
                tr.dataset.rowId = result.ids[r];
                const button = tr.querySelector("[data-sheet-row-select]");
                button.setAttribute("aria-label", "Select row " + label);
                button.textContent = label;
                tr.querySelector("th").title = "Source row: " + result.ids[r];
                tr.querySelector("input[type=hidden]").value = label-1;
                line.forEach((cell,c)=>{
                    const value = result.cells[r][c] ?? "", expression = formulas.get(r+":"+c);
                    cell.dataset.sheetRow = label-1;
                    cell.setAttribute("aria-label", "Row " + label + ", " + (columnName(c) || spreadsheetColumnName(c)));
                    cell.value = cell.defaultValue = value;
                    alignValue(cell);
                    if (expression) cell.dataset.cellFormula = expression;
                    else delete cell.dataset.cellFormula;
                    delete cell.dataset.result;
                    lastValue.set(cell,raw(cell));
                    sentValues.set(cell,raw(cell));
                });
            });
            tabStart = null;
            nextRowId = BigInt(result.nextRow);
            if (count < 32 && firstRow + count === savedRows) grow(32,headers.length,true);
            if (copiedRange?.cut) cancelCopy();
            editor.querySelectorAll(".sheet-copy").forEach(item=>item.classList.remove("sheet-copy"));
            historyTarget = editing = null;
            editBlock = null;
            clearInlineError();
            selectCell(cellAt(0,0),false);
            paintMarks();
            updatePages();
            editor.querySelector(".table-wrap").scrollTop = 0;
        }

        async function sheetAction(params) {
            if (!table || loadingRows) throw Error("Wait until this table finishes loading.");
            loadingRows = true;
            editor.inert = true;
            try {
                if (!await saveTableNow()) throw Error(inlineError?.textContent || "Check your last edit first.");
                if (saveState) saveState.textContent = params.operation === "find" ? "Searching..." : "Updating table...";
                const response = await fetch("/analysis", {
                    method:"POST", headers:{"Content-Type":"application/json"},
                    body:JSON.stringify({...params, action:"sheet", query:figureValues().toString(),
                        start:firstRow, version:sheetVersion})
                });
                const result = await response.json();
                if (!response.ok || result.error) throw Error(result.error || "Could not update the table.");
                if (params.operation === "find" || result.unchanged) return result;
                cancelCopy();
                const oldWidth = savedColumns;
                savedRows = result.rows;
                savedColumns = result.columns.length;
                if (savedColumns < oldWidth) {
                    for (let i=savedColumns;i<oldWidth;i++) {
                        const header = headers[i], field = fieldAt(i);
                        header.dataset.columnName = "";
                        header.classList.add("sheet-new-column");
                        header.querySelector("button").setAttribute("aria-label", "Select column " + spreadsheetColumnName(i));
                        field.value = "";
                        lastValue.set(field,"");
                    }
                }
                if (savedColumns >= headers.length) {
                    // Drop padded rows first so the new columns fit even on wide tables.
                    for (const line of grid.splice(result.cells.length)) line[0].closest("tr").remove();
                    grow(grid.length, savedColumns + 1, true);
                }
                savedRevision = ++editRevision;
                applyRenames(result.renames);
                syncSavedSheet(result);
                showRows(result);
                syncSheetPreview();
                document.dispatchEvent(new CustomEvent("figurecheck-project-changed"));
                return result;
            } finally {
                editor.inert = false;
                loadingRows = false;
                if (saveState && savedRevision >= editRevision) saveState.textContent = "Saved automatically";
            }
        }

        function sheetSelection(target) {
            const cell = target?.closest("[data-sheet-cell]");
            const row = target?.closest("[data-sheet-row-select]");
            const col = target?.closest("[data-sheet-column-select]");
            const range = selectedRange();
            if (col && !selectedColumns.includes(Number(col.dataset.sheetColumnSelect))) {
                selectColumn(Number(col.dataset.sheetColumnSelect), {});
            } else if (row && (rowAnchor == null || Number(row.dataset.sheetRowSelect) < range.top ||
                         Number(row.dataset.sheetRowSelect) > range.bottom)) {
                selectRows(Number(row.dataset.sheetRowSelect), Number(row.dataset.sheetRowSelect));
            } else if (cell) {
                const ptr = coordinates(cell);
                if (!range || ptr.row<range.top || ptr.row>range.bottom || ptr.column<range.left || ptr.column>range.right) {
                    selectCell(cell,false);
                }
            }
            const {top, bottom, left, right} = selectedRange();
            return {
                top:top+firstRow, left, name:columnName(left), label:spreadsheetColumnName(left),
                rows:rowAnchor != null ? bottom-top+1 : 1, columns:selectedColumns.length || 1,
                rowHeader:rowAnchor != null, columnHeader:!!selectedColumns.length,
                contiguous:!selectedColumns.length || selectedColumns.length===right-left+1,
                rowCount:savedRows, width:savedColumns, position:(top+firstRow)*savedColumns+left,
            };
        }

        if (table && sheetVersion) window.figurecheckSheet = {
            selection:sheetSelection,
            editFromPane(cell, before, value) {
                if (loadingRows || !table.contains(cell) || cell.disabled || cell.readOnly ||
                    !cell.matches("[data-sheet-cell]") || raw(cell) !== before) return false;
                selectCell(cell, false);
                if (/[\r\n\t]/.test(value)) {
                    const clipboardData = new DataTransfer();
                    clipboardData.setData("text/plain", value);
                    cell.dispatchEvent(new ClipboardEvent("paste",{clipboardData,bubbles:true,cancelable:true}));
                    return true;
                }
                setCellValue(cell, value);
                record([cell]);
                updateFormulaBar(cell);
                ensureSpace(cell);
                return true;
            },
            showRow(row) { return jump(row, 0, row, 0); },
            selectCell(cell) { selectCell(cell, false); },
            cancel() { if (activeCell && !phoneLayout.matches) activeCell.focus({preventScroll:true}); },
            clear:clearSelection,
            async find(text,position,previous) {
                const result = await sheetAction({operation:"find",text,position,previous});
                if (result.match) {
                    const [row,col] = result.match;
                    await jump(row,col,row,col);
                    return {count:result.count, address:spreadsheetColumnName(col)+(row+1)};
                }
                return {count:0};
            },
            async change(operation,index,count) {
                const selection = sheetSelection();
                const result = await sheetAction({operation,index,count});
                if (result.unchanged) return;
                const record = {receipt:result.receipt, row:selection.top, column:selection.left};
                undoStack.push(record);
                if (undoStack.length > 60) undoStack.shift();
                updateHistoryAfterEdit();
                const row = Math.min(selection.top,result.rows-1);
                const col = Math.min(selection.left,result.columns.length-1);
                await jump(row,col,row,col);
            }
        };

        async function loadRows(start) {
            if (loadingRows || !table || start < 0 || start >= savedRows) return false;
            loadingRows = true;
            editor.inert = true;
            try {
                if (!await saveTableNow()) return false;
                if (saveState) saveState.textContent = "Loading rows...";
                const response = await fetch("/table/window", {
                    method:"POST", headers:{"Content-Type":"application/json"},
                    body:JSON.stringify({sid:workspaceSessionId, start, version:sheetVersion})
                });
                const result = await response.json();
                if (!response.ok || result.start !== start || !result.cells?.length) {
                    throw new Error(result.error || "Could not open these rows. Try again.");
                }
                showRows(result);
                return true;
            } catch (error) {
                showInlineError(error instanceof Error ? error.message : "Could not load rows.");
                return false;
            } finally {
                editor.inert = false;
                loadingRows = false;
                if (saveState && savedRevision >= editRevision) saveState.textContent = "Saved automatically";
            }
        }
        async function jump(top, left, bottom, right) {
            const min = Math.min(top,bottom), max = Math.max(top,bottom);
            if ((min < firstRow || (max >= firstRow+grid.length && firstRow+grid.length < savedRows))
                && min < savedRows) {
                if (max-min >= pageSize) {
                    showInlineError("For a selection across multiple pages, use a formula such as SUM(A1:A500).");
                    return;
                }
                const start = Math.floor(min/pageSize)*pageSize;
                if (!await loadRows(max >= start+pageSize ? min : start)) return;
            }
            if (min < firstRow || !grow(max-firstRow+1, Math.max(left,right)+1)) return;
            clearInlineError();
            focusCell(cellAt(top-firstRow,left), false);
            if (top !== bottom || left !== right) selectBlock(cellAt(top-firstRow,left),cellAt(bottom-firstRow,right));
        }
        pages?.addEventListener("click", async event=>{
            const direction = Number(event.target.closest("button")?.dataset.sheetPage);
            if (direction && await loadRows(direction < 0 ? Math.max(0,firstRow-pageSize) : firstRow+grid.length)) {
                if (!phoneLayout.matches) focusCell(cellAt(0,0), false);
            }
        });
        updatePages();

        function rowKeys(range) {
            const keys = [];
            for (let row = range.top; row <= range.bottom; row++) {
                const id = rowId(row);
                if (id != null && grid[row].some(cell => raw(cell).trim())) keys.push(id);
            }
            return keys;
        }

        function packRows(keys) {
            const packed = [];
            for (const key of keys) {
                const id = Number(key);
                const last = packed.at(-1);
                if (String(id) !== key || !Number.isSafeInteger(id)) packed.push(key);
                else if (Array.isArray(last) && last[1] + 1 === id) last[1] = id;
                else if (typeof last === "number" && last + 1 === id) packed[packed.length - 1] = [last, id];
                else packed.push(id);
            }
            return JSON.stringify(packed);
        }

        function paintMarks() {
            grid.forEach((line, row) => {
                const tr = rowOf(row);
                tr?.classList.toggle("sheet-marked", marked.has(tr.dataset.rowId));
                tr?.classList.toggle("sheet-plotted", plotted.has(tr.dataset.rowId));
            });
            if (markedField) markedField.value = packRows(marked);
        }
        paintMarks();

        function selectedColumnNames() {
            return selectedColumns.map(columnName).filter(Boolean);
        }

        function paintColumnSelection() {
            document.querySelectorAll("[data-sheet-column-header]").forEach(function (header) {
                header.classList.toggle(
                    "sheet-column-selected",
                    selectedColumns.includes(Number(header.dataset.sheetColumnHeader)),
                );
            });
            if (!columnActions || !columnSelectionLabel) return;
            columnActions.hidden = selectedColumns.length === 0;
            if (!selectedColumns.length) return;
            const references = selectedColumns.map(function (position) {
                const name = columnName(position);
                return spreadsheetColumnName(position) + (name ? " (" + name + ")" : "");
            });
            columnSelectionLabel.textContent = references.join(", ") + " selected";
        }

        function selectColumn(position, event) {
            rowAnchor = null;
            const multiple = event.ctrlKey || event.metaKey;
            if (event.shiftKey && columnSelectionAnchor !== null) {
                const first = Math.min(columnSelectionAnchor, position);
                const last = Math.max(columnSelectionAnchor, position);
                selectedColumns = [];
                for (let column = first; column <= last; column += 1) selectedColumns.push(column);
            } else if (multiple) {
                if (selectedColumns.includes(position)) {
                    selectedColumns = selectedColumns.filter(function (column) { return column !== position; });
                } else {
                    selectedColumns.push(position);
                }
                columnSelectionAnchor = position;
            } else {
                selectedColumns = [position];
                columnSelectionAnchor = position;
            }
            paintColumnSelection();
            if (selectedColumns.length) {
                selectionAnchor = cellAt(0, selectedColumns[0]);
                selectionFocus = cellAt(Math.max(0, usedRows() - 1), selectedColumns.at(-1));
                paintSelection();
                updateFormulaBar(selectionAnchor);
            } else if (selectionAnchor) selectCell(selectionAnchor, false);
        }

        function selectControl(name) {
            return form.querySelector("select[name='" + name + "']");
        }

        function setSelectValue(name, value) {
            const select = selectControl(name);
            if (!select || !Array.from(select.options).some(function (option) { return option.value === value; })) {
                return false;
            }
            select.value = value;
            select.dispatchEvent(new Event("input", { bubbles: true }));
            return true;
        }

        function selectedMultiValues(name) {
            return Array.from(form.querySelectorAll("input[name='" + name + "']"))
                .filter(function (input) { return input.type === "hidden" || input.checked; })
                .map(function (input) { return input.value; });
        }

        function setMultiValues(name, values) {
            const unique = Array.from(new Set(values.filter(Boolean)));
            form.querySelectorAll("[data-sheet-generated-role='" + name + "']").forEach(function (input) {
                input.remove();
            });
            const checkboxes = Array.from(form.querySelectorAll("input[type='checkbox'][name='" + name + "']"));
            checkboxes.forEach(function (input) { input.checked = unique.includes(input.value); });
            unique.forEach(function (value) {
                if (checkboxes.some(function (input) { return input.value === value; })) return;
                const input = document.createElement("input");
                input.type = "hidden";
                input.name = name;
                input.value = value;
                input.dataset.sheetGeneratedRole = name;
                form.appendChild(input);
            });
        }

        function updateAxisText(axis, previousColumn, nextColumn) {
            const label = form.querySelector("input[name='" + axis + "_label']");
            if (label && (!label.value.trim() || label.value.trim() === previousColumn)) label.value = nextColumn;
        }

        function updateAutomaticTitle(previousX, previousY, nextX, nextY) {
            const title = form.querySelector("input[name='title']");
            if (!title) return;
            const current = title.value.trim();
            if (!current || current === previousY + " vs " + previousX) title.value = nextY + " vs " + nextX;
        }

        let numericNames = new Set(form.dataset.numeric ? JSON.parse(form.dataset.numeric) :
            Array.from(form.querySelectorAll("select[name=yerr_col] option"), option => option.value));

        function chooseErrorTarget(column, series) {
            if (series.length === 1) return series[0];
            const dialog = document.createElement("dialog");
            dialog.className = "sheet-error-target";
            dialog.setAttribute("aria-labelledby", "sheet-error-title");
            const heading = document.createElement("h2");
            heading.id = "sheet-error-title";
            heading.textContent = "Use " + column + " as uncertainty for:";
            dialog.append(heading);
            return new Promise(resolve => {
                for (const name of [...series, null]) {
                    const option = document.createElement("button");
                    option.type = "button";
                    option.className = "button";
                    option.textContent = name ?? "Cancel";
                    option.disabled = name === column;
                    option.addEventListener("click", () => dialog.close(name ?? ""));
                    dialog.append(option);
                }
                dialog.addEventListener("close", () => {
                    dialog.remove();
                    resolve(dialog.returnValue);
                }, {once: true});
                document.body.append(dialog);
                dialog.showModal();
            });
        }

        async function applyColumnRole(role) {
            const range = selectedRange();
            const fromCells = !selectedColumns.length && range && rangeCellCount(range) > 1;
            const keys = fromCells ? rowKeys(range) : [];
            if (!await saveTableNow()) return;
            const xSelect = selectControl("x_col");
            const ySelect = selectControl("y_col");
            const previousX = xSelect?.value || "";
            const previousY = ySelect?.value || "";
            let names = selectedColumnNames();
            if (role === "chart") {
                const reserved = new Set([...errorHints.columns, ...Array.from(form.querySelectorAll(
                    "select[name$='err_col'],select[name$='err_upper'],select[data-error-series],select[name='group_col']"
                ), field => field.value).filter(Boolean)]);
                if (names.length) {
                    names = names.filter(name => !reserved.has(name));
                    if (!names.length) {
                        showInlineError("Select measurement columns. Error sizes are shown as bars, not separate lines.");
                        return;
                    }
                } else {
                    const positions = headers.map((header, index) => index).filter(col =>
                        (!fromCells || (col >= range.left && col <= range.right)) &&
                        columnName(col) && !reserved.has(columnName(col)) &&
                        grid.some((line, row) => (!fromCells || (row >= range.top && row <= range.bottom)) && line[col].value.trim()));
                    names = positions.map(columnName);
                }
                const numbers = names.filter(name => numericNames.has(name));
                const categories = names.filter(name => !numericNames.has(name));
                if (!numbers.length || (fromCells && !keys.length)) {
                    showInlineError("Choose at least one column containing numbers.");
                    return;
                }
                const keepDistribution = distribution(chartType.value) && !categories.length;
                let kind = chartType.value;
                if (categories.length && (names.length === 2 || selectedColumns.length || fromCells || numbers.length === 1)) {
                    if (categories.length > 1 && (selectedColumns.length || fromCells)) {
                        showInlineError("Select one column of category labels and one or more columns of values.");
                        return;
                    }
                    kind = barChart(kind) ? kind : "Column";
                    names = [categories[0], ...numbers];
                } else if (numbers.length === 1 || keepDistribution) {
                    kind = keepDistribution ? kind : "Histogram";
                    names = [previousX || numbers[0], ...numbers];
                } else {
                    names = numbers;
                    if (distribution(kind)) kind = "Scatter";
                }
                assignControl(chartType,kind);
                updateCategoryOptions(false);
            }
            if (!names.length) {
                showInlineError("Enter data or a name in the selected column first.");
                return;
            }
            if (role === "x" && !numericNames.has(names[0]) && !barChart(chartType.value)) {
                assignControl(chartType, "Column");
                updateCategoryOptions(false);
            }
            if (role !== "group" && role !== "chart" && !(role === "x" && barChart(chartType.value)) &&
                !names.every(name => numericNames.has(name))) {
                showInlineError("Choose numbers for values, or a column of names for the categories of a bar chart.");
                return;
            }

            if (role === "chart") {
                setSelectValue("x_col", names[0]);
                setSelectValue("y_col", names[1]);
                setMultiValues("x_cols", []);
                setMultiValues("y_cols", names.slice(2));
                // Spare blank rows should not turn a full paste into a permanent row filter.
                const subset = fromCells && (firstRow > 0 || savedRows > grid.length ||
                    grid.some((line, row) => (row < range.top || row > range.bottom) && line.some(cell => raw(cell).trim())));
                if (plottedField) plottedField.value = subset ? packRows(keys) : "";
                if (chartLayout(chartType.value) === "xy" && form.dataset.chartLayout === "xy") {
                    updateAxisText("x", previousX, names[0]);
                    updateAxisText("y", previousY, names[1]);
                    updateAutomaticTitle(previousX, previousY, names[0], names[1]);
                }
                syncAxisMath(false);
                syncChartType(true);
            } else if (role === "x") {
                if (names[0] === previousY) {
                    showInlineError("X and Y must be different. Select X and Y together, then choose Make chart.");
                    return;
                }
                setSelectValue("x_col", names[0]);
                setMultiValues("y_cols", selectedMultiValues("y_cols").filter(function (name) { return name !== names[0]; }));
                if (chartLayout(chartType.value) === "xy") {
                    updateAxisText("x", previousX, names[0]);
                    updateAutomaticTitle(previousX, previousY, names[0], previousY);
                }
            } else if (role === "y") {
                if (names[0] === previousX && !distribution(chartType.value)) {
                    showInlineError("X and Y must be different. Select X and Y together, then choose Make chart.");
                    return;
                }
                setSelectValue("y_col", names[0]);
                setMultiValues("y_cols", selectedMultiValues("y_cols").filter(function (name) { return name !== names[0]; }));
                if (form.dataset.chartLayout === "xy") {
                    updateAxisText("y", previousY, names[0]);
                    updateAutomaticTitle(previousX, previousY, previousX, names[0]);
                }
            } else if (role === "series") {
                const additions = names.filter(name => (distribution(chartType.value) || name !== previousX) && name !== previousY);
                setMultiValues("y_cols", selectedMultiValues("y_cols").concat(additions));
            } else if (role === "uncertainty") {
                if (names.length !== 1) {
                    showInlineError("Select one uncertainty column at a time.");
                    return;
                }
                const series = [previousY, ...selectedMultiValues("y_cols")].filter(Boolean);
                if (!series.length) {
                    showInlineError("Choose a Y column first.");
                    return;
                }
                const target = await chooseErrorTarget(names[0], series);
                if (!target) return;
                const control = target === ySelect.value ? selectControl("yerr_col") :
                    Array.from(form.querySelectorAll("select[data-error-series]")).find(s => s.dataset.errorSeries === target);
                if (!control || target === names[0] || !Array.from(control.options).some(o => o.value === names[0])) {
                    showInlineError("Choose a separate numeric error column for a plotted series.");
                    return;
                }
                control.value = names[0];
                control.dispatchEvent(new Event("input", {bubbles:true}));
                if (chartLayout(chartType?.value) === "xy" && !lineWithErrors(chartType?.value)) setSelectValue("graph_type", "Error bar");
            } else if (role === "group") {
                if (selectControl("group_col").value !== names[0]) clearGroupLabels();
                setSelectValue("group_col", names[0]);
            }

            syncAxisMath(false);
            syncChartType(true);
            if (role !== "uncertainty") {
                matchErrorColumns();
                resetAxisRanges();
                const visibilityFlag = form.querySelector("input[name='series_visibility_present']");
                if (visibilityFlag) visibilityFlag.disabled = true;
            }
            showTools(false);
            form.removeAttribute("data-editor-closed");
            if (role === "chart") activateControlTab("data");
            const pane = openWorkspacePanes.find(name => workspacePaneKind(name) === "figure" && !readFrozenFigure(name));
            if (pane) renderWorkspacePanes(openWorkspacePanes, pane, true);
            else if (openWorkspacePanes.length <= 1) activateWorkspaceTab("figure");
            else if (openWorkspacePanes.length < 4) {
                const fresh = ["figure", "figure-2", "figure-3", "figure-4"].find(name => !openWorkspacePanes.includes(name));
                renderWorkspacePanes([...openWorkspacePanes, fresh], fresh, true);
            }
            syncSeriesEditor();
            scheduleSubmit("Updating graph from selected columns...");
        }

        function coordinates(cell) {
            return {
                row: Number(cell.dataset.sheetRow) - firstRow,
                column: Number(cell.dataset.sheetColumn),
            };
        }

        function orderedRange(first, last) {
            const start = coordinates(first);
            const end = coordinates(last);
            return {
                top: Math.min(start.row, end.row),
                bottom: Math.max(start.row, end.row),
                left: Math.min(start.column, end.column),
                right: Math.max(start.column, end.column),
            };
        }

        function rangeCellCount(range) {
            return (range.bottom - range.top + 1) * (range.right - range.left + 1);
        }

        function selectedRange() {
            return selectionAnchor && selectionFocus ? orderedRange(selectionAnchor, selectionFocus) : null;
        }

        function clearInlineError() {
            if (!inlineError) return;
            inlineError.hidden = true;
            inlineError.textContent = "";
        }

        function showInlineError(message) {
            if (!inlineError) return;
            inlineError.textContent = message;
            inlineError.hidden = false;
        }

        function scheduleTableSave(delay) {
            window.clearTimeout(saveTimer);
            const elapsed = Date.now() - lastTableEditAt;
            const idleRemaining = Math.max(0, tableSaveDelay - elapsed);
            const remaining = delay === undefined ? idleRemaining : Math.max(delay, idleRemaining);
            saveTimer = window.setTimeout(function () {
                const idleFor = Date.now() - lastTableEditAt;
                if (idleFor < tableSaveDelay) {
                    scheduleTableSave(tableSaveDelay - idleFor);
                    return;
                }
                // Wait for Enter, Tab or leaving the cell before evaluating a partial expression.
                if (editing && raw(editing).trimStart().startsWith("=")) return;
                saveTableNow();
            }, remaining);
        }

        function markDirty() {
            editRevision += 1;
            lastTableEditAt = Date.now();
            // Finish in-flight writes in order. Aborting fetch cannot cancel a server-side write.
            editor.classList.add("dirty");
            editor.classList.remove("saving");
            if (saveState) saveState.textContent = "Waiting for pause...";
            clearInlineError();
            scheduleTableSave();
        }

        function commitFinishedEdit() {
            const revision = editRevision;
            window.clearTimeout(saveTimer);
            saveTimer = window.setTimeout(() => {
                if (revision === editRevision && !editing) saveTableNow();
                else if (savedRevision < editRevision) scheduleTableSave();
            }, 100);
        }

        function cellsInRange(range) {
            const cells = [];
            for (let row = range.top; row <= range.bottom; row += 1) {
                for (const column of selectedColumns.length ? selectedColumns : grid[row].keys()) {
                    if (!selectedColumns.length && (column < range.left || column > range.right)) continue;
                    const cell = cellAt(row, column);
                    if (cell) cells.push(cell);
                }
            }
            return cells;
        }

        function paintSelection() {
            editor.querySelectorAll(".sheet-cell-selected, .sheet-cell-in-range, .sheet-fill-source")
                .forEach(item => item.classList.remove("sheet-cell-selected", "sheet-cell-in-range", "sheet-fill-source"));
            const range = selectedRange();
            if (!range) return;
            const cells = cellsInRange(range);
            headers.forEach((header, col) => header.classList.toggle("axis-active",
                selectedColumns.length ? selectedColumns.includes(col) : col >= range.left && col <= range.right));
            let count = 0, numeric = 0, sum = 0;
            cells.forEach(cell => {
                cell.closest(".sheet-cell")?.classList.add("sheet-cell-in-range");
                const value = cell.value.trim();
                if (!value) return;
                count++;
                if (Number.isFinite(Number(value))) {
                    sum += Number(value);
                    numeric++;
                }
            });
            selectionFocus?.closest(".sheet-cell")?.classList.add("sheet-cell-selected");
            if (!selectedColumns.length) cellAt(range.bottom, range.right)?.closest(".sheet-cell")?.classList.add("sheet-fill-source");
            const status = editor.querySelector("[data-selection-status]");
            if (status) {
                const size = range.bottom - range.top + 1;
                const width = selectedColumns.length || range.right - range.left + 1;
                status.textContent = cells.length < 2 ? "" : selectedColumns.length
                    ? width + (width === 1 ? " column selected" : " columns selected")
                    : size + (size === 1 ? " row" : " rows") + " × " + width + (width === 1 ? " column" : " columns");
            }
            if (summary) {
                const format = n => n.toLocaleString(undefined, { maximumSignificantDigits: 8 });
                summary.textContent = cells.length < 2 ? "" : "Count " + count +
                    (numeric ? "    Sum " + format(sum) + "    Average " + format(sum / numeric) : "");
            }
            if (markButton) {
                const keys = rowKeys(range);
                const on = keys.length > 0 && keys.every(key => marked.has(key));
                markButton.disabled = !keys.length;
                markButton.setAttribute("aria-pressed", String(on));
                markButton.title = on ? "Remove highlight from selection" : "Highlight selected rows on the figure";
            }
            if (chartButton) {
                chartButton.title = selectedColumns.length ? "Plot selected columns" :
                    cells.length > 1 ? "Plot selected cells" : "Plot populated columns";
            }
        }

        function updateFormulaBar(cell) {
            activeCell = cell;
            const range = selectedRange();
            if (reference) {
                const start = range
                    ? spreadsheetColumnName(range.left) + (firstRow + range.top + 1)
                    : spreadsheetColumnName(cell.dataset.sheetColumn) + (Number(cell.dataset.sheetRow) + 1);
                const end = range && rangeCellCount(range) > 1
                    ? ":" + spreadsheetColumnName(range.right) + (firstRow + range.bottom + 1)
                    : "";
                reference.value = start + end;
            }
            if (formula) formula.value = cell.dataset.cellFormula || cell.value;
        }

        function selectCell(cell, extend) {
            if (selectedColumns.length) {
                selectedColumns = [];
                columnSelectionAnchor = null;
                paintColumnSelection();
            }
            if (cell !== activeCell) historyTarget = null;
            rowAnchor = null;
            if (!extend || !selectionAnchor) selectionAnchor = cell;
            selectionFocus = cell;
            paintSelection();
            updateFormulaBar(cell);
        }

        function focusCell(cell, extend) {
            if (!cell) return;
            selectCell(cell, extend);
            cell.focus({ preventScroll: true });
            cell.select();
            cell.scrollIntoView?.({ block: "nearest", inline: "nearest" });
        }

        function advance(cell, key, direction) {
            const {column, row} = coordinates(cell);
            if (key === "Tab") {
                if (!tabStart || tabStart.row !== row) tabStart = {column, row};
                moveFrom(cell, 0, direction);
            } else {
                const left = tabStart?.row === row ? tabStart.column : column;
                tabStart = null;
                moveFrom(cell, direction, left-column);
            }
        }

        function moveFrom(cell, rowDelta, columnDelta, extend = false) {
            const row = Math.max(0, Number(cell.dataset.sheetRow) + rowDelta);
            const column = Math.max(0, Number(cell.dataset.sheetColumn) + columnDelta);
            if (!extend && row < savedRows && (row < firstRow || row >= firstRow + grid.length)) {
                jump(row, column, row, column);
                return;
            }
            const local = Math.max(0, row - firstRow);
            if (cellAt(local, column) || grow(local + 1, column + 1)) focusCell(cellAt(local, column), extend);
        }

        function setCellValue(cell, value) {
            delete cell.dataset.result;
            cell.value = value;
            if (!cell.matches("[data-sheet-cell]")) return;
            alignValue(cell);
            const entered = value.trim();
            if (entered.startsWith("=")) cell.dataset.cellFormula = entered;
            else delete cell.dataset.cellFormula;
        }

        function spreadsheetColumnIndex(name) {
            let value = 0;
            String(name).toUpperCase().split("").forEach(function (character) {
                value = value * 26 + character.charCodeAt(0) - 64;
            });
            return value - 1;
        }

        function shiftFormula(value, rowDelta, columnDelta) {
            if (window.figurecheckShiftReferences) return window.figurecheckShiftReferences(value, rowDelta, columnDelta);
            if (!value.trim().startsWith("=")) return value;
            // The no-glass fallback must also leave quoted text, functions and locked coordinates alone.
            return value.replace(/"(?:[^"]|"")*"|(?<![\w.$])(\$?)([a-z]{1,4})(\$?)([1-9]\d*)(?![\w.$]|\s*\()/gi,
                (text, cLock, letters, rLock, rowNumber) => {
                    if (!letters) return text;
                    const col = spreadsheetColumnIndex(letters) + (cLock ? 0 : columnDelta);
                    const row = Number(rowNumber) + (rLock ? 0 : rowDelta);
                    return col < 0 || row < 1 ? "#REF!" : cLock + spreadsheetColumnName(col) + rLock + row;
                });
        }

        function beginCellEdit(cell) {
            if (editing === cell) return;
            const range = selectedRange();
            editBlock = range && rangeCellCount(range) > 1 && cellsInRange(range).includes(cell) ?
                { cells: cellsInRange(range), first: selectionAnchor, last: selectionFocus } : null;
            editing = cell;
        }

        // Ctrl+Enter copies the typed value across the selection as one undo operation.
        function commitSelection(cell) {
            if (!cell || editing !== cell) return;
            const block = editBlock;
            if (block) {
                const origin = coordinates(cell), value = raw(cell);
                const changes = historyTarget === cell && undoStack.length ? undoStack.pop() : [];
                for (const target of block.cells) {
                    if (target === cell) continue;
                    const { row, column } = coordinates(target);
                    const before = raw(target);
                    const after = shiftFormula(value, row - origin.row, column - origin.column);
                    if (before === after) continue;
                    setCellValue(target, after);
                    changes.push({field: target, before, after});
                    lastValue.set(target, after);
                }
                if (changes.length) {
                    remember(changes);
                    redoStack.length = 0;
                    updateHistory();
                    markDirty();
                }
            }
            document.activeElement?.blur();
            focusCell(cell, false);
            if (block) selectBlock(block.first, block.last);
        }

        function fillSelection(down) {
            const range = selectedRange();
            if (!range || (down ? range.top === range.bottom : range.left === range.right)) return;
            const changed = [];
            for (const cell of cellsInRange(range)) {
                const {row, column} = coordinates(cell);
                const origin = down ? cellAt(range.top, column) : cellAt(row, range.left);
                if (!origin || origin === cell) continue;
                setCellValue(cell, shiftFormula(raw(origin), down ? row - range.top : 0, down ? 0 : column - range.left));
                changed.push(cell);
            }
            record(changed);
            paintSelection();
            updateFormulaBar(selectionFocus);
        }

        function jumpToEdge(cell, key, extend) {
            let {row, column} = coordinates(cell);
            const [dr, dc] = {arrowdown:[1,0], arrowup:[-1,0], arrowright:[0,1], arrowleft:[0,-1]}[key];
            const filled = field => !!field && raw(field).trim().length > 0;
            const block = filled(cell) && filled(cellAt(row + dr, column + dc));
            while (cellAt(row + dr, column + dc)) {
                const next = filled(cellAt(row + dr, column + dc));
                if (block && !next) break;
                row += dr;
                column += dc;
                if (!block && next) break;
            }
            focusCell(cellAt(row, column), extend);
        }

        function snapshotRange(range) {
            const values = [];
            for (let row = range.top; row <= range.bottom; row += 1) {
                const line = [];
                const columns = selectedColumns.length ? selectedColumns :
                    Array.from({ length: range.right - range.left + 1 }, (_, i) => range.left + i);
                for (const column of columns) {
                    const cell = cellAt(row, column);
                    line.push({
                        row: row,
                        column: column,
                        value: cell?.dataset.cellFormula || cell?.value || "",
                        displayed: cell?.dataset.result ?? cell?.value ?? "",
                    });
                }
                values.push(line);
            }
            return {
                range: range,
                values: values,
                text: values.map(function (line) {
                    return line.map(function (item) { return item.displayed; }).join("\t");
                }).join("\n"),
            };
        }

        function cancelCopy() {
            if (!copiedRange) return;
            copiedRange = null;
            editor.querySelectorAll(".sheet-copy").forEach(item => item.classList.remove("sheet-copy"));
        }

        function copyBlock(event) {
            if (!event.target.closest("[data-sheet-cell], [data-sheet-row-select], [data-sheet-column-select], [data-select-all]")) return;
            if (editing || !event.clipboardData) return;
            event.preventDefault();
            cancelCopy();
            const range = selectedRange(), moving = event.type === "cut";
            if (moving && (savedRows > grid.length || selectedColumns.some((c,i) => c !== range.left+i))) {
                showInlineError("Cut needs one continuous block and all rows in view. Copy is available instead.");
                return;
            }
            copiedRange = snapshotRange(range);
            copiedRange.start = firstRow;
            copiedRange.cut = moving;
            copiedRange.revision = editRevision;
            copiedRange.id = crypto.getRandomValues(new Uint32Array(4)).join("-");
            // Only visible values go outside the sheet. The private token expires on Escape or the next cut.
            event.clipboardData.setData("text/plain", copiedRange.text);
            event.clipboardData.setData(copyFormat, copiedRange.id);
            cellsInRange(range).forEach(c=>c.closest(".sheet-cell")?.classList.add("sheet-copy"));
        }

        function moveBlock(snapshot, row, col) {
            if (snapshot.revision !== editRevision) {
                cancelCopy();
                showInlineError("The sheet changed after Cut. Select the cells again to move them.");
                return;
            }
            const source = snapshot.range;
            const dr = row - source.top, dc = col - source.left;
            const height = snapshot.values.length, width = snapshot.values[0].length;
            const changed = new Set();
            const moved = value => window.figurecheckMoveReferences?.(value, source, dr, dc) ?? value;
            for (const line of snapshot.values) for (const item of line) {
                const cell = cellAt(item.row,item.column);
                changed.add(cell);
                setCellValue(cell, "");
            }
            for (const line of snapshot.values) for (const item of line) {
                const target = cellAt(item.row+dr,item.column+dc);
                changed.add(target);
                setCellValue(target, moved(item.value));
            }
            for (const field of editor.querySelectorAll("[data-cell-formula]")) {
                if (changed.has(field)) continue;
                const before = raw(field), next = moved(before);
                if (next === before) continue;
                changed.add(field);
                setCellValue(field, next);
            }
            cancelCopy();
            editing = null;
            selectBlock(cellAt(row,col), cellAt(row+height-1,col+width-1));
            record(changed);
        }

        function pasteShape(height, width, range) {
            if (!range || selectedColumns.length) return [height, width];
            const rows = range.bottom - range.top + 1, cols = range.right - range.left + 1;
            return rows % height || cols % width ? [height, width] : [rows, cols];
        }

        function applyExternalGrid(startRow, startColumn, values, targetRange) {
            const widest = Math.max(...values.map(row => row.length));
            const [rowCount, columnCount] = pasteShape(values.length, widest, targetRange);
            let finalCell = null;
            for (let rowOffset = 0; rowOffset < rowCount; rowOffset += 1) {
                for (let columnOffset = 0; columnOffset < columnCount; columnOffset += 1) {
                    const value = values[rowOffset % values.length][columnOffset % widest] ?? "";
                    const target = cellAt(startRow + rowOffset, startColumn + columnOffset);
                    if (target) {
                        setCellValue(target, value);
                        finalCell = target;
                    }
                }
            }
            return finalCell;
        }

        function applyCopiedRange(startRow, startColumn, snapshot, targetRange) {
            const sourceHeight = snapshot.values.length;
            const sourceWidth = snapshot.values[0]?.length || 1;
            const [rowCount, columnCount] = pasteShape(sourceHeight, sourceWidth, targetRange);
            let finalCell = null;
            for (let rowOffset = 0; rowOffset < rowCount; rowOffset += 1) {
                for (let columnOffset = 0; columnOffset < columnCount; columnOffset += 1) {
                    const source = snapshot.values[rowOffset % sourceHeight][columnOffset % sourceWidth];
                    const target = cellAt(startRow + rowOffset, startColumn + columnOffset);
                    if (target) {
                        setCellValue(
                            target,
                            shiftFormula(
                                source.value,
                                firstRow + startRow + rowOffset - source.row - snapshot.start,
                                startColumn + columnOffset - source.column
                            )
                        );
                        finalCell = target;
                    }
                }
            }
            return finalCell;
        }

        function paintFillPreview(range) {
            document.querySelectorAll(".sheet-fill-preview").forEach(function (item) {
                item.classList.remove("sheet-fill-preview");
            });
            if (!range) return;
            cellsInRange(range).forEach(function (cell) {
                cell.closest(".sheet-cell")?.classList.add("sheet-fill-preview");
            });
        }

        function extendFillTo(cell) {
            if (!fillSource) return;
            const {row,column} = coordinates(cell);
            const range = fillSource.range;
            const vertical = Math.max(range.top-row, row-range.bottom);
            const horizontal = Math.max(range.left-column, column-range.right);
            fillTarget = {...range};
            if (vertical >= horizontal) {
                fillTarget.top = Math.min(row,range.top);
                fillTarget.bottom = Math.max(row,range.bottom);
            } else {
                fillTarget.left = Math.min(column,range.left);
                fillTarget.right = Math.max(column,range.right);
            }
            paintFillPreview(fillTarget);
        }

        function seriesValue(line, index) {
            if (line.length < 2 || !line.every(s=>s.value.trim() && Number.isFinite(Number(s.value)))) return null;
            const first = Number(line[0].value);
            const step = Number(line[1].value) - first;
            if (!line.every((s,i)=>Math.abs(Number(s.value) - (first + i*step)) <=
                Number.EPSILON * 8 * Math.max(1, Math.abs(first), Math.abs(i*step)))) return null;
            const result = first + index*step;
            return Number.isFinite(result) ? String(Number(result.toPrecision(15))) : null;
        }

        function sheetCellFromTarget(target) {
            if (!(target instanceof Element)) return null;
            if (target.matches("[data-sheet-cell]")) return target;
            return target.closest(".sheet-cell")?.querySelector("[data-sheet-cell]") || null;
        }

        function applyFill() {
            paintFillPreview(null);
            if (!fillSource || !fillTarget || rangeCellCount(fillTarget) <= rangeCellCount(fillSource.range)) return;
            const {range, values} = fillSource;
            const down = fillTarget.top !== range.top || fillTarget.bottom !== range.bottom;
            const mod = (n, by) => (n % by + by) % by;
            for (let row = fillTarget.top; row <= fillTarget.bottom; row += 1) {
                for (let column = fillTarget.left; column <= fillTarget.right; column += 1) {
                    if (row >= range.top && row <= range.bottom && column >= range.left && column <= range.right) continue;
                    const ri = row - range.top, ci = column - range.left;
                    const source = values[mod(ri, values.length)][mod(ci, values[0].length)];
                    const target = cellAt(row, column);
                    if (target) {
                        const series = down ? values.map(line => line[ci]) : values[ri];
                        setCellValue(target, seriesValue(series, down ? ri : ci) ??
                            shiftFormula(source.value, row - source.row, column - source.column));
                    }
                }
            }
            selectionAnchor = cellAt(fillTarget.top, fillTarget.left);
            selectionFocus = cellAt(fillTarget.bottom, fillTarget.right);
            if (selectionFocus) updateFormulaBar(selectionFocus);
            paintSelection();
            record(cellsInRange(fillTarget));
        }

        function applyRenames(renames) {
            if (!renames || !Object.keys(renames).length) return;
            form.dispatchEvent(new CustomEvent("figurecheck-renames", {detail:renames}));
            const x = selectControl("x_col")?.value, y = selectControl("y_col")?.value;
            const nextX = Object.hasOwn(renames, x) ? renames[x] : x;
            const nextY = Object.hasOwn(renames, y) ? renames[y] : y;
            if (chartLayout(chartType?.value) === "xy") {
                updateAxisText("x", x, nextX);
                updateAxisText("y", y, nextY);
                updateAutomaticTitle(x, y, nextX, nextY);
                previousText = [nextY + " vs " + nextX, nextX, nextY];
            }
            form.querySelectorAll("select[data-error-series]").forEach(select => {
                if (Object.hasOwn(renames, select.dataset.errorSeries)) {
                    select.dataset.errorSeries = renames[select.dataset.errorSeries];
                    select.name = "yerr_for:" + select.dataset.errorSeries;
                }
            });
            for (const select of form.querySelectorAll("select[name^='yerr_plus:']")) {
                const col = select.name.slice("yerr_plus:".length);
                if (Object.hasOwn(renames, col)) select.name = "yerr_plus:" + renames[col];
            }
            form.querySelectorAll("select[name$='_col'] option, select[name$='err_upper'] option, select[name^='yerr_plus:'] option, select[data-error-series] option, input[name='x_cols'], input[name='y_cols']").forEach(function (option) {
                const replacement = Object.hasOwn(renames, option.value) ? renames[option.value] : null;
                if (!replacement) return;
                const old = option.value;
                option.value = replacement;
                if (option.tagName === "OPTION" && option.textContent.trim() === old) option.textContent = replacement;
            });
        }

        function appendTableFields(payload, pending) {
            if (!table) {
                editor.querySelectorAll("[data-table-name]").forEach(field => payload.append(field.dataset.tableName, raw(field)));
                return;
            }
            const count = usedRows();
            let width = headers.length;
            while (width > savedColumns && !columnName(width - 1) && !grid.some(line => raw(line[width - 1]).trim())) width--;
            if (sheetVersion) {
                const cells = [];
                for (let row=0;row<count;row++) {
                    for (let col=0;col<width;col++) {
                        const cell = grid[row][col], value = raw(cell);
                        if (value !== (sentValues.get(cell) ?? "")) {
                            cells.push([firstRow+row,col,value]);
                            pending.push([cell,value]);
                        }
                    }
                }
                payload.set("sheet_start",firstRow);
                payload.set("sheet_height",count);
                payload.set("sheet_patch",JSON.stringify({
                    version:sheetVersion, start:firstRow, height:count, cells,
                    columns:Array.from({length:width},(_,col)=>columnName(col))
                }));
                return;
            }
            for (let col = 0; col < width; col++) payload.append("table_column", columnName(col));
            for (let row = 0; row < count; row++) {
                payload.append("table_row_position", row);
                for (let col = 0; col < width; col++) payload.append("table_cell", raw(grid[row][col]));
            }
        }

        function syncSavedSheet(result) {
            if (!result.columns) return;
            savedRows = result.rows;
            savedColumns = result.columns.length;
            if (result.version) sheetVersion = result.version;
            updatePages();
            const size = document.querySelector("[data-table-size]");
            if (size) size.textContent = savedRows.toLocaleString() + (savedRows === 1 ? " row, " : " rows, ") +
                savedColumns + (savedColumns === 1 ? " column" : " columns");
            result.columns.forEach((name, col) => {
                const field = fieldAt(col);
                if (!field || field === document.activeElement) return;
                field.value = name;
                lastValue.set(field, name);
                if (headers[col].dataset.columnName !== name) {
                    grid.forEach((line, row) => line[col].setAttribute("aria-label", "Row " + (firstRow + row + 1) + ", " + name));
                }
                headers[col].dataset.columnName = name;
                headers[col].classList.remove("sheet-new-column");
                headers[col].querySelector("button").setAttribute("aria-label", "Select column " + spreadsheetColumnName(col) + ": " + name);
            });
            sizeHeadings();
            for (const [row, col, value] of result.results || []) {
                const cell = cellAt(row-firstRow, col);
                if (!cell?.dataset.cellFormula) continue;
                cell.dataset.result = value;
                if (cell !== editing) {
                    cell.value = value;
                    alignValue(cell);
                }
            }
            const x = selectControl("x_col").value, y = selectControl("y_col").value;
            numericNames = new Set(result.numeric);
            form.dataset.numeric = JSON.stringify(result.numeric);
            const candidates = result.numeric.length >= 2 ? result.numeric : result.columns;
            const measurements = candidates.filter(col => !result.error_hints?.columns.includes(col));
            const axes = measurements.length >= 2 ? measurements : candidates;
            const keep = col => axes.includes(col) || (candidates.includes(col) && errorHints.columns.includes(col));
            // A pasted block can be a list, names and values, or numeric pairs.
            // Do this only on the first paste, not while a user is typing individual readings.
            const first = result.columns.slice(0, firstPasteWidth);
            firstPasteWidth = 0;
            const numbers = first.filter(c => numericNames.has(c) && !result.error_hints?.columns.includes(c));
            const category = first.find(c => !numericNames.has(c) && !result.error_hints?.columns.includes(c));
            const single = numbers.length === 1 && chartType && form.dataset.chartLayout === "xy";
            if (single) assignControl(chartType, category && result.rows <= 500 ? "Column" : "Histogram");
            const bars = barChart(chartType?.value);
            const nextX = single ? (bars ? category : numbers[0]) :
                (bars && result.columns.includes(x)) || keep(x) ? x : axes[0];
            const nextY = single ? numbers[0] : !keep(y) || (!distribution(chartType?.value) && nextX === y && !bars) ?
                axes.find(name => name !== nextX) || axes[0] : y;
            for (const select of form.querySelectorAll("select[name$='_col'], select[name$='err_upper'], select[name^='yerr_plus:'], select[data-error-series]")) {
                const allowed = new Set(select.name === "group_col" || select.name === "x_col" ?
                    result.columns : candidates);
                allowed.delete(select.dataset.errorSeries);
                for (const option of Array.from(select.options)) {
                    if (option.value && !allowed.has(option.value)) option.remove();
                    else allowed.delete(option.value);
                }
                for (const value of allowed) select.add(new Option(value, value));
                if (select.name === "x_col") select.value = nextX;
                if (select.name === "y_col") select.value = nextY;
                select.dispatchEvent(new Event("input", {bubbles:true}));
            }
            if (x !== nextX || y !== nextY) {
                if (chartLayout(chartType?.value) === "xy") {
                    updateAxisText("x", x, nextX);
                    updateAxisText("y", y, nextY);
                    updateAutomaticTitle(x, y, nextX, nextY);
                }
                resetAxisRanges();
                form.querySelector("[name=series_visibility_present]").disabled = true;
            }
            matchErrorColumns(result.error_hints, result.renames);
            syncAxisMath(true);
            syncChartType(true);
            paintSelection();
        }

        function syncSheetPreview() {
            graphLocation = "";
            scheduleSubmit("Refreshing graph from the spreadsheet...");
        }

        function tablePayload(pending) {
            const payload = new URLSearchParams();
            new FormData(form).forEach(function (value, key) {
                if (typeof value === "string") payload.append(key, value);
            });
            // The graph form submits by GET. Never attach cell names or raw formulas to it.
            appendTableFields(payload, pending);
            payload.set("table_action", "apply");
            return payload;
        }

        async function saveTableNow(options) {
            const keepalive = Boolean(options?.keepalive);
            window.clearTimeout(saveTimer);
            if (savedRevision >= editRevision) return true;
            if (savePromise) {
                saveQueued = true;
                const activeSave = savePromise;
                return activeSave.then(function (saved) {
                    if (!saved) return false;
                    return savedRevision < editRevision ? saveTableNow(options) : true;
                });
            }
            const revision = editRevision;

            editor.classList.add("saving");
            if (saveState) saveState.textContent = "Saving...";
            clearInlineError();
            const pending = [];
            savePromise = fetch("/table/autosave", {
                method: "POST",
                credentials: "same-origin",
                headers: { "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8" },
                body: tablePayload(pending).toString(),
                keepalive: keepalive,

            }).then(async function (response) {
                const result = await response.json().catch(function () { return {}; });
                if (!response.ok || !result.ok) {
                    throw new Error(result.error || "FigureCheck could not save these table edits.");
                }
                savedRevision = Math.max(savedRevision, revision);
                if (result.version) sheetVersion = result.version;
                for (const [cell,value] of pending) sentValues.set(cell,value);
                if (result.columns && revision < editRevision) {
                    // Keep generated column names when a second edit starts before the first save returns.
                    result.columns.forEach((name,i)=>{
                        const header = fieldAt(i);
                        if (i >= savedColumns && header && !header.value && !headers[i].dataset.columnName) {
                            header.value = name;
                            lastValue.set(header,name);
                        }
                    });
                }
                graphLocation = result.location || window.location.href;
                applyRenames(result.renames);
                if (result.location) {
                    const location = new URL(result.location, window.location.origin);
                    for (const name of location.searchParams.has("plot_state") || location.searchParams.has("view") ? [] : ["x_label", "y_label", "title"]) {
                        const input = form.querySelector("input[name='" + name + "']");
                        if (input) location.searchParams.set(name, input.value);
                    }
                    graphLocation = location.pathname + location.search;
                    window.history.replaceState(null, "", graphLocation);
                }
                if (savedRevision >= editRevision) {
                    syncSavedSheet(result);
                    if (result.has_data) form.dataset.hasData = "1";
                    syncSheetPreview();
                    editor.classList.remove("dirty");
                    if (saveState) saveState.textContent = "Saved automatically";
                }
                if (result.has_data) window.figurecheckMetric?.("data_entered");
                document.dispatchEvent(new CustomEvent("figurecheck-project-changed"));
                return true;
            }).catch(function (error) {
                editor.classList.add("dirty");
                if (error instanceof DOMException && error.name === "AbortError") return false;
                if (saveState) saveState.textContent = "Save paused";
                showInlineError(error instanceof Error ? error.message : String(error));
                return false;
            }).finally(function () {
                editor.classList.remove("saving");
                savePromise = null;
                if (saveQueued || revision < editRevision) {
                    saveQueued = false;
                    scheduleTableSave();
                }
            });
            return savePromise;
        }

        window.figurecheckSaveTableOnly = saveTableNow;
        // Resolve addresses against the same grid and raw formula values used by
        // native spreadsheet undo. Never create or discard rows from a model plan.
        const atAddress = address => {
            const match = /^([A-Z]{1,3})([1-9]\d{0,6})$/.exec(address);
            const cell = match && cellAt(Number(match[2]) - firstRow - 1, spreadsheetColumnIndex(match[1]));
            if (!cell) throw new Error("Cell " + address + " is no longer visible.");
            return cell;
        };
        let lastAssistedEdit = null;
        window.figurecheckCells = {
            revision: () => editRevision,
            async changeColumn({request, stamp, token}, removing) {
                if (savedRevision !== editRevision || savePromise || !table || !grid.length) {
                    throw new Error("Save pending table edits and try again.");
                }
                const col = savedColumns - (removing ? 1 : 0);
                if (removing) {
                    if (!token || columnName(col) !== request.name) throw new Error("The table changed. Undo stopped.");
                } else if (!grow(grid.length, col + 1, true) || columnName(col) || grid.some(row => raw(row[col]).trim())) {
                    throw new Error("An empty column is not available.");
                }
                const payload = new URLSearchParams({sid:workspaceSessionId,sheet_start:String(firstRow),sheet_height:String(grid.length)});
                calculationParams(payload, {request, stamp, token}, removing);
                // Nothing from the preview grid is posted: the server calculates the full column.
                editor.inert = true;
                try {
                    const response = await fetch("/table/autosave", {method:"POST", body:payload});
                    const result = await response.json();
                    if (!response.ok || !result.ok || (removing ? result.columns?.length !== col : result.columns?.[col] !== request.name)) {
                        throw new Error(result.error || "Table changed. Reopen the sheet before retrying.");
                    }
                    if (removing) {
                        const header = headers[col];
                        header.dataset.columnName = "";
                        header.classList.add("sheet-new-column");
                        header.querySelector("button").setAttribute("aria-label", "Select column " + spreadsheetColumnName(col));
                        fieldAt(col).value = "";
                        lastValue.set(fieldAt(col), "");
                        for (const select of form.querySelectorAll("select[name$='_col']")) {
                            for (const option of Array.from(select.options)) {
                                if (option.value === request.name) option.remove();
                            }
                        }
                    }
                    grid.forEach((line, row) => {
                        const cell = line[col];
                        setCellValue(cell, result.values[row] ?? "");
                        if (removing) cell.setAttribute("aria-label", "Row " + (firstRow + row + 1) + ", " + spreadsheetColumnName(col));
                        lastValue.set(cell, cell.value);
                        sentValues.set(cell, cell.value);
                    });
                    syncSavedSheet(result);
                    grow(grid.length, col + 2, true);
                    savedRevision = ++editRevision;
                    return result.undo;
                } finally {
                    editor.inert = false;
                }
            },
            async preview(changes) {
                const rows = Object.keys(changes).map(address => Number(address.replace(/^[A-Z]+/, ""))-1);
                const min = Math.min(...rows), max = Math.max(...rows);
                if (min < firstRow || max >= firstRow+grid.length) {
                    if (min < 0 || max >= savedRows) throw Error("Choose an existing row in this table.");
                    if (max-min >= pageSize) throw Error("Review distant edits separately, within " + pageSize + " rows at a time.");
                    const start = Math.floor(min/pageSize)*pageSize;
                    if (!await loadRows(max >= start+pageSize ? min : start)) throw Error("Could not open the requested rows.");
                }
                return Object.entries(changes).map(([address, after]) => ({
                    address, before:raw(atAddress(address)), after,
                }));
            },
            async undo(receipt) {
                if (!lastAssistedEdit || lastAssistedEdit.id !== receipt ||
                    undoStack.at(-1) !== lastAssistedEdit.record || savedRevision !== editRevision) {
                    throw new Error("The table changed. Use spreadsheet Undo to review newer edits first.");
                }
                await replay(undoStack, redoStack, "before");
                if (redoStack.at(-1) !== lastAssistedEdit.record) throw Error("Could not reopen these rows to undo the edit.");
                lastAssistedEdit = null;
                if (!await saveTableNow()) throw Error("Check the table. Undo could not be saved.");
            },
            async commit(changes) {
                if (!changes.length || !changes.some(item => item.before !== item.after)) {
                    throw new Error("Those cells already contain the requested values.");
                }
                const fields = changes.map(({address, before, after}) => {
                    const field = atAddress(address);
                    if (raw(field) !== before || !after.trim() || !Number.isFinite(Number(after)) || Math.abs(Number(after)) > 1e100) {
                        throw new Error("A cell changed. Ask for a fresh proposal.");
                    }
                    return field;
                });
                fields.forEach((field, i) => setCellValue(field, changes[i].after));
                record(fields);
                const change = {id:crypto.randomUUID(),record:undoStack.at(-1)};
                if (!await saveTableNow()) {
                    throw new Error("Save paused. Review the table or use its Undo button.");
                }
                lastAssistedEdit=change;
                return change.id;
            },
        };
        window.figurecheckCommitTable = async function (workspaceName, preservePanes) {
            const saved = await saveTableNow();
            if (!saved) return false;
            if (graphLocation) syncSheetPreview();
            if (!preservePanes) activateWorkspaceTab(workspaceName || "figure");
            return true;
        };

        function selectBlock(first, last) {
            if (!first || !last) return;
            selectedColumns = [];
            columnSelectionAnchor = null;
            paintColumnSelection();
            selectionAnchor = first;
            selectionFocus = last;
            paintSelection();
            updateFormulaBar(first);
        }

        function clearSelection() {
            const range = selectedRange();
            if (!range) return;
            const cells = cellsInRange(range);
            cells.forEach(cell => setCellValue(cell, ""));
            record(cells);
            paintSelection();
            updateFormulaBar(selectionAnchor);
        }

        function selectRows(first, last) {
            rowAnchor = first;
            const right = headers.findLastIndex((header, i) => columnName(i) ||
                grid.slice(Math.min(first, last), Math.max(first, last) + 1).some(line => raw(line[i]).trim()));
            selectBlock(cellAt(first, 0), cellAt(last, Math.max(0, right)));
        }

        // Preserve one-finger scrolling. Only the corner handle captures a drag.
        let handlePointer = null;
        let touchTap = null;
        editor.addEventListener("pointermove", event => {
            if (touchTap && Math.hypot(event.clientX - touchTap.x, event.clientY - touchTap.y) > 9) touchTap = null;
            if (event.pointerId !== handlePointer) return;
            const target = sheetCellFromTarget(document.elementFromPoint(event.clientX, event.clientY));
            if (target && target !== selectionFocus) selectCell(target, true);
        });
        editor.addEventListener("pointerup", event => {
            if (event.pointerId === handlePointer) {
                handlePointer = null;
                return;
            }
            if (touchTap?.pointer !== event.pointerId) return;
            const { cell, extend } = touchTap;
            touchTap = null;
            selectCell(cell, extend);
            pickRangeEnd(false);
        });
        editor.addEventListener("pointercancel", () => {
            touchTap = handlePointer = rowDrag = columnDrag = null;
            if (filling) paintFillPreview(null);
            filling = selecting = false;
            fillSource = fillTarget = null;
        });

        editor.addEventListener("focusin", event => {
            const cell = sheetCellFromTarget(event.target);
            if (cell && selectionFocus !== cell) selectCell(cell, false);
        });

        editor.addEventListener("focusout", event => {
            const field = event.target;
            if (field.matches("[data-sheet-cell], .table-header-input, #sheet-formula-input")) {
                const wasFormula = editing && raw(editing).trimStart().startsWith("=");
                editBlock = null;
                historyTarget = null;
                editing = null;
                if (wasFormula && savedRevision < editRevision) commitFinishedEdit();
                if (field.matches("[data-sheet-cell]") && field.dataset.cellFormula && field.dataset.result != null) {
                    field.value = field.dataset.result;
                    alignValue(field);
                }
            }
        });

        editor.addEventListener("pointerdown", event => {
            if (event.button !== 0) return;
            tabStart = null;
            const cell = sheetCellFromTarget(event.target);
            if (event.target.closest("[data-fill-handle]")) {
                event.preventDefault();
                if (phoneLayout.matches || event.pointerType === "touch") {
                    document.activeElement?.blur();
                    pickRangeEnd(false);
                    const range = selectedRange();
                    selectionAnchor = cellAt(range.top, range.left);
                    handlePointer = event.pointerId;
                    editor.setPointerCapture(event.pointerId);
                    return;
                }
                filling = true;
                fillSource = snapshotRange(selectedRange());
                fillTarget = fillSource.range;
                return;
            }
            const header = event.target.closest("[data-sheet-column-select]");
            if (header) {
                columnDrag = Number(header.dataset.sheetColumnSelect);
                return;
            }
            const rowButton = event.target.closest("[data-sheet-row-select]");
            if (rowButton) {
                rowDrag = event.shiftKey && rowAnchor !== null ? rowAnchor : Number(rowButton.dataset.sheetRowSelect);
                return;
            }
            if (!cell) return;
            if (pickEnd || (event.pointerType === "touch" && (selectionFocus !== cell || selectionAnchor !== cell))) {
                event.preventDefault();
                document.activeElement?.blur();
                touchTap = { pointer: event.pointerId, cell, extend: pickEnd, x: event.clientX, y: event.clientY };
                editor.setPointerCapture(event.pointerId);
                return;
            }
            if (editing === cell) return;
            selecting = true;
            selectCell(cell, event.shiftKey);
        });
        editor.addEventListener("click", event => {
            const cell = sheetCellFromTarget(event.target);
            if (cell && !event.target.closest("[data-fill-handle]") && editing !== cell &&
                rangeCellCount(selectedRange()) === 1 && event.detail < 2) cell.select();
        });
        editor.addEventListener("dblclick", event => {
            const cell = sheetCellFromTarget(event.target);
            if (!cell) return;
            if (event.target.closest("[data-fill-handle]")) {
                const r = selectedRange();
                const adjacent = [r.left - 1, r.right + 1].find(col => cellAt(r.bottom,col) && raw(cellAt(r.bottom,col)).trim());
                if (adjacent === undefined || selectedColumns.length) return;
                let bottom = r.bottom;
                while (bottom+1 < grid.length && raw(cellAt(bottom+1, adjacent)).trim()
                    && grid[bottom+1].slice(r.left, r.right+1).every(target=>!raw(target).trim())) bottom++;
                if (bottom === r.bottom) return;
                fillSource = snapshotRange(r);
                fillTarget = {...r, bottom};
                applyFill();
                fillSource = fillTarget = null;
                return;
            }
            editing = cell;
            if (cell.dataset.cellFormula) {
                cell.dataset.result ??= cell.value;
                cell.value = raw(cell);
                cell.setSelectionRange(cell.value.length,cell.value.length);
                cell.dispatchEvent(new Event("figurecheck-formula-edit", {bubbles:true}));
            }
        });
        editor.addEventListener("pointerover", event => {
            if (event.buttons !== 1) return;
            const rowButton = event.target.closest("[data-sheet-row-select]");
            if (rowButton && rowDrag !== null) selectRows(rowDrag, Number(rowButton.dataset.sheetRowSelect));
            const header = event.target.closest("[data-sheet-column-select]");
            if (header && columnDrag !== null && Number(header.dataset.sheetColumnSelect) !== columnDrag) {
                columnSelectionAnchor = columnDrag;
                selectColumn(Number(header.dataset.sheetColumnSelect), { shiftKey: true });
            }
            const cell = sheetCellFromTarget(event.target);
            if (!cell) return;
            if (filling) extendFillTo(cell);
            else if (selecting && selectionFocus !== cell) selectCell(cell, true);
        });
        document.addEventListener("pointerup", () => {
            if (filling) applyFill();
            filling = selecting = false;
            fillSource = fillTarget = columnDrag = rowDrag = null;
        });
        editor.addEventListener("dragstart", event => event.preventDefault());
        editor.addEventListener("input", event => {
            const cell = event.target;
            if (cell.matches(".table-header-input")) {
                const pos = Number(cell.closest("th").dataset.sheetColumnHeader);
                if (pos === headers.length - 1) grow(grid.length, headers.length + 1, true);
                record([cell], true);
                return;
            }
            if (!cell.matches("[data-sheet-cell]")) return;
            beginCellEdit(cell);
            if (rangeCellCount(selectedRange()) > 1) selectCell(cell, false);
            delete cell.dataset.result;
            setCellValue(cell, cell.value);
            ensureSpace(cell);
            if (formula) formula.value = cell.value;
            record([cell], true);
            paintSelection();
        });

        editor.addEventListener("keydown", event => {
            if (event.isComposing || event.defaultPrevented) return;
            const field = event.target;
            const cell = field.matches("[data-sheet-cell]") ? field : null;
            const command = event.ctrlKey || event.metaKey;
            const key = event.key.toLowerCase();
            if (["arrowup","arrowdown","arrowleft","arrowright","home","end","escape"].includes(key)) tabStart = null;
            if (command && key === "v") pasteValues = event.shiftKey;
            if (key === "f9" && !editing && !event.repeat && window.figurecheckSheet) {
                event.preventDefault();
                window.figurecheckSheet.change("recalculate",0,1).catch(error => showInlineError(error.message));
                return;
            }
            if (command && key === "g" && cell && !editing && reference) {
                event.preventDefault();
                reference.focus();
                return;
            }
            if (command && key === "enter" && cell && editing === cell) {
                event.preventDefault();
                commitSelection(cell);
                return;
            }
            if (command && (key === "z" || key === "y")) {
                event.preventDefault();
                if (key === "y" || event.shiftKey) replay(redoStack, undoStack, "after");
                else replay(undoStack, redoStack, "before");
                return;
            }
            if (field.matches(".table-header-input") && event.key === "Enter") {
                event.preventDefault();
                focusCell(cellAt(0, field.closest("th").dataset.sheetColumnHeader), false);
                return;
            }
            if (!cell && !field.closest("[data-sheet-row-select], [data-sheet-column-select], [data-select-all]")) return;
            if (cell && !editing && event.altKey && key === "=") {
                event.preventDefault();
                const {row,column} = coordinates(cell);
                const numeric = item => item && item.value.trim() && Number.isFinite(Number(item.value));
                let top = row, left = column;
                while (top && numeric(cellAt(top-1,column))) top--;
                if (top === row) while (left && numeric(cellAt(row,left-1))) left--;
                if (top !== row || left !== column) {
                    const last = top !== row ? spreadsheetColumnName(column) + (firstRow+row) : spreadsheetColumnName(column-1) + (firstRow+row+1);
                    cell.value = "=SUM(" + spreadsheetColumnName(left) + (firstRow+top+1) + ":" + last + ")";
                    cell.dispatchEvent(new Event("input",{bubbles:true}));
                    cell.setSelectionRange(cell.value.length-1,cell.value.length-1);
                }
            } else if (cell && !editing && key === " " && (command || event.shiftKey)) {
                event.preventDefault();
                const {row,column} = coordinates(cell);
                if (command && event.shiftKey) selectAll();
                else if (command) selectColumn(column,{});
                else selectRows(row,row);
            } else if (cell && !editing && command && (key === "d" || key === "r")) {
                event.preventDefault();
                fillSelection(key === "d");
            } else if (cell && !editing && command && key.startsWith("arrow")) {
                event.preventDefault();
                jumpToEdge(selectionFocus || cell, key, event.shiftKey);
            } else if (cell && !editing && (key === "home" || key === "end")) {
                event.preventDefault();
                const end = key === "end";
                if (command && !event.shiftKey) {
                    if (!end && firstRow) return jump(0,0,0,0);
                    if (end && firstRow+grid.length < savedRows) {
                        return jump(savedRows-1,savedColumns-1,savedRows-1,savedColumns-1);
                    }
                }
                const row = command ? (end ? Math.max(0,grid.findLastIndex(line => line.some(item => raw(item).trim()))) : 0)
                    : coordinates(cell).row;
                const last = command ? headers.findLastIndex((_, i) => grid.some(line => raw(line[i]).trim()))
                    : grid[row].findLastIndex(item => raw(item).trim());
                focusCell(cellAt(row,end ? Math.max(0,last) : 0),event.shiftKey);
            } else if (command && key === "a" && !editing) {
                event.preventDefault();
                selectAll();
            } else if (event.key === "Escape") {
                event.preventDefault();
                cancelCopy();
                if (editing && historyTarget === editing) replay(undoStack, redoStack, "before");
                editing = null;
                focusCell(cell || selectionAnchor, false);
            } else if (cell && event.key === "F2") {
                event.preventDefault();
                editing = cell;
                if (cell.dataset.cellFormula) cell.dataset.result ??= cell.value;
                cell.value = raw(cell);
                cell.setSelectionRange(cell.value.length, cell.value.length);
            } else if (["Backspace", "Delete"].includes(event.key) && (!cell || editing !== cell)) {
                event.preventDefault();
                clearSelection();
            } else if (cell && !command && !event.altKey) {
                const direction = event.shiftKey ? -1 : 1;
                const movement = {
                    ArrowUp: [-1, 0], ArrowDown: [1, 0], ArrowLeft: [0, -1], ArrowRight: [0, 1],
                    Enter: [direction, 0], Tab: [0, direction],
                }[event.key];
                if (!movement || (editing === cell && ["ArrowLeft", "ArrowRight"].includes(event.key))) return;
                if (event.key === "Tab" && event.shiftKey && Number(cell.dataset.sheetColumn) === 0) return;
                event.preventDefault();
                if (event.key === "Enter" || event.key === "Tab") return advance(cell,event.key,direction);
                const extend = event.shiftKey && event.key.startsWith("Arrow");
                moveFrom(extend ? selectionFocus : cell, movement[0], movement[1], extend);
            }
        });

        function pastedHeadings(rows, startColumn) {
            const labels = window.figurecheckHeadings?.(rows);
            if (!labels || firstRow || savedRows > grid.length) return null;
            const end = startColumn + labels.length;
            const taken = new Set(headers.map((_,col) => {
                if (col < startColumn || col >= end || !labels[col-startColumn]) return columnName(col);
                return "";
            }));
            const names = [];
            for (const [offset,label] of labels.entries()) {
                const col = startColumn + offset;
                const current = columnName(col);
                const generic = !current || current === "Column " + spreadsheetColumnName(col) ||
                    (col === 0 && current === "X") || (col === 1 && current === "Y");
                // Do not silently replace custom names or promote data on an occupied sheet.
                if ((!generic && current !== label) || grid.some(line => line[col] && raw(line[col]).trim())) return null;
                let name = label;
                for (let n = 2; name && taken.has(name); n++) name = label + " " + n;
                if (name) taken.add(name);
                names.push(name);
            }
            return names;
        }

        editor.addEventListener("paste", event => {
            const cell = event.target.closest("[data-sheet-cell]");
            if (cell && cell === editing && !event.clipboardData?.getData("text/plain")?.match(/[\t\r\n]/)) return;
            if (!cell && !event.target.closest("[data-sheet-row-select], [data-sheet-column-select], [data-select-all]")) return;
            const text = event.clipboardData?.getData("text/plain");
            const local = !pasteValues && copiedRange && copiedRange.id === event.clipboardData?.getData(copyFormat);
            pasteValues = false;
            if (!text && !local) return;
            event.preventDefault();
            const range = selectedRange();
            const startRow = range.top, startColumn = range.left;
            if (local && copiedRange.cut) {
                if (grow(startRow + copiedRange.values.length, startColumn + copiedRange.values[0].length)) {
                    moveBlock(copiedRange, startRow, startColumn);
                }
                return;
            }
            const rows = window.figurecheckClipboard?.(text).rows ??
                text.replace(/\r/g, "").replace(/\n$/, "").split("\n").map(line => line.split("\t"));
            if (!rows.length || !rows[0].length) return;
            if (!local && rows.some(line=>line.some(item=>/[\r\n]/.test(item)))) {
                showInlineError("This block has multiple lines in one cell. Open the data file to keep the original text.");
                return;
            }
            const width = rows.reduce((max, row) => Math.max(max, row.length), 0);
            if (selectedColumns.length && selectedColumns.some((col, i) => col !== startColumn + i)) {
                showInlineError("Paste into a continuous selection or a single cell.");
                return;
            }
            const topPaste = !local && !firstRow && startRow === 0 && rows.length > 1;
            const fresh = topPaste && startColumn === 0 && savedRows <= grid.length &&
                !grid.some(line => line.some(item => raw(item).trim()));
            const headings = topPaste && pastedHeadings(rows, startColumn);
            const height = local ? copiedRange.values.length : rows.length - (headings ? 1 : 0);
            if (!grow(startRow + height, startColumn + (local ? copiedRange.values[0].length : width))) return;
            if (fresh) firstPasteWidth = width;
            const changedHeaders = [];
            if (headings) {
                rows.shift();
                headings.forEach((value, col) => {
                    if (!value) return;
                    const field = fieldAt(startColumn + col);
                    field.value = value;
                    changedHeaders.push(field);
                });
                sizeHeadings();
            }
            const finalCell = local ? applyCopiedRange(startRow, startColumn, copiedRange, range)
                : applyExternalGrid(startRow, startColumn, rows, headings ? null : range);
            if (!finalCell) return;
            editing = null;
            ensureSpace(finalCell);
            selectBlock(cellAt(startRow, startColumn), finalCell);
            record([...changedHeaders, ...cellsInRange(selectedRange())]);
            if (height > 1 || width > 1 || headings) commitFinishedEdit();
        });

        editor.addEventListener("copy", copyBlock);
        editor.addEventListener("cut", copyBlock);

        function selectAll() {
            const last = Math.max(0, headers.findLastIndex((header, i) => columnName(i) || grid.some(line => line[i]?.value)));
            selectBlock(cellAt(0, 0), cellAt(usedRows() - 1, last));
        }

        editor.addEventListener("click", event => {
            if (event.target.closest("[data-select-all]")) return selectAll();
            const header = event.target.closest("[data-sheet-column-select]");
            if (header) {
                if (pickEnd && columnSelectionAnchor === null) columnSelectionAnchor = coordinates(selectionAnchor).column;
                selectColumn(Number(header.dataset.sheetColumnSelect), pickEnd ? { shiftKey: true } : event);
                pickRangeEnd(false);
            }
            const rowButton = event.target.closest("[data-sheet-row-select]");
            if (rowButton) {
                const row = Number(rowButton.dataset.sheetRowSelect);
                const first = pickEnd ? rowAnchor ?? coordinates(selectionAnchor).row :
                    event.shiftKey && rowAnchor !== null ? rowAnchor : row;
                selectRows(first, row);
                pickRangeEnd(false);
            }
        });
        undo?.addEventListener("click", () => replay(undoStack, redoStack, "before"));
        redo?.addEventListener("click", () => replay(redoStack, undoStack, "after"));
        editor.querySelector("[data-icon='row']")?.addEventListener("click", () => {
            const row = usedRows();
            if (savedRows > firstRow+grid.length) {
                loadRows(Math.max(0,savedRows-pageSize+1)).then(ok=>{if (ok) jump(savedRows,0,savedRows,0);});
                return;
            }
            if (!grow(row + 1, headers.length)) return;
            savedRows = firstRow + row + 1;
            focusCell(cellAt(row, 0), false);
            markDirty();
        });
        editor.querySelector("[data-icon='column']")?.addEventListener("click", () => {
            const column = headers.findLastIndex((header, i) => columnName(i) || grid.some(line => line[i].value)) + 1;
            if (!grow(grid.length, column + 2)) return;
            fieldAt(column).focus();
            fieldAt(column).select();
        });
        markButton?.addEventListener("click", () => {
            const keys = rowKeys(selectedRange());
            const remove = keys.every(key => marked.has(key));
            keys.forEach(key => remove ? marked.delete(key) : marked.add(key));
            paintMarks();
            paintSelection();
            markDirty();
            saveTableNow();
        });
        editor.querySelectorAll("[data-sheet-role]").forEach(button => {
            button.addEventListener("click", () => applyColumnRole(button.dataset.sheetRole));
        });
        reference?.addEventListener("focus", () => reference.select());
        reference?.addEventListener("blur", () => {
            if (activeCell) updateFormulaBar(activeCell);
        });
        reference?.addEventListener("keydown", event => {
            if (event.key !== "Enter" && event.key !== "Escape") return;
            event.preventDefault();
            if (event.key === "Escape") return focusCell(activeCell, false);
            const match = /^([a-z]{1,4})([1-9]\d{0,5})(?::([a-z]{1,4})([1-9]\d{0,5}))?$/i.exec(reference.value.trim().replaceAll("$",""));
            if (!match) {
                showInlineError("Use a cell address like B2 or a range like A1:C5.");
                reference.select();
                return;
            }
            tabStart = null;
            const left = spreadsheetColumnIndex(match[1]), right = spreadsheetColumnIndex(match[3] || match[1]);
            const top = Number(match[2])-1, bottom = Number(match[4] || match[2])-1;
            jump(top,left,bottom,right);
        });
        formula?.addEventListener("input", function () {
            if (!activeCell) return;
            beginCellEdit(activeCell);
            setCellValue(activeCell, formula.value);
            ensureSpace(activeCell);
            record([activeCell], true);
        });
        formula?.addEventListener("keydown", function (event) {
            if (event.isComposing || event.defaultPrevented || !activeCell) return;
            if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
                event.preventDefault();
                commitSelection(activeCell);
            } else if (event.key === "Escape") {
                event.preventDefault();
                if (editing && historyTarget === editing) replay(undoStack, redoStack, "before");
                focusCell(activeCell, false);
            } else if (event.key === "Enter" || event.key === "Tab") {
                event.preventDefault();
                const step = event.shiftKey ? -1 : 1;
                advance(activeCell,event.key,step);
            }
        });

        form.addEventListener("click", event => {
            if (!event.target.closest("[data-clear-plot]")) return;
            plottedField.value = "";
            resetAxisRanges();
            scheduleSubmit("Updating figure...");
        });
        const firstCell = document.querySelector("[data-sheet-cell]");
        if (firstCell) selectCell(firstCell, false);

        window.addEventListener("pagehide", function () {
            if (savedRevision < editRevision) saveTableNow({ keepalive: true });
        });
    }

    function updateOutlierRemoveButton() {
        const button = document.getElementById("remove-outliers-button");
        if (!button) return;
        const count = document.querySelectorAll("input[data-outlier-choice]:checked").length;
        button.disabled = count === 0;
        button.textContent = count ? "Remove checked outliers (" + count + ")" : "Remove checked outliers";
        const excludeButton = document.getElementById("exclude-fit-button");
        if (excludeButton) excludeButton.disabled = count === 0;
    }

    function updateOutlierRestoreButton() {
        const button = document.getElementById("restore-outliers-button");
        if (!button) return;
        const count = document.querySelectorAll("input[data-restore-outlier-choice]:checked").length;
        button.disabled = count === 0;
        button.textContent = count ? "Restore checked (" + count + ")" : "Restore checked";
    }

    function openSettings() {
        showTools(true);
        document.querySelector(".controls")?.scrollTo(0, 0);
        document.querySelector(".control-tabs")?.setAttribute("hidden", "hidden");
        document.querySelectorAll(".control-page").forEach(function (page) { page.classList.remove("active"); });
        document.querySelector(".settings-page")?.classList.add("active");
        document.getElementById("settings-back")?.focus({ preventScroll: true });
        try { sessionStorage.setItem("figurecheck-settings-open", "1"); } catch (_) {}
    }

    function closeSettings() {
        if (!document.querySelector(".settings-page.active")) return;
        document.querySelector(".controls")?.scrollTo(0, 0);
        document.querySelector(".control-tabs")?.removeAttribute("hidden");
        document.querySelector(".settings-page")?.classList.remove("active");
        activateControlTab(document.getElementById("active-tab")?.value || "data");
        document.getElementById("settings-button")?.focus({ preventScroll: true });
        try { sessionStorage.removeItem("figurecheck-settings-open"); } catch (_) {}
    }

    function setupTutorialTour() {
        const dataElement = document.getElementById("tutorial-tour-data");
        const layer = document.getElementById("tutorial-tour");
        const popover = document.getElementById("tutorial-tour-popover");
        const progress = document.getElementById("tutorial-tour-progress");
        const title = document.getElementById("tutorial-tour-title");
        const text = document.getElementById("tutorial-tour-text");
        const back = document.getElementById("tutorial-tour-back");
        const next = document.getElementById("tutorial-tour-next");
        const skip = document.getElementById("tutorial-tour-skip");
        const trigger = document.getElementById("tutorial-guide-button");
        const spot = layer?.querySelector(".tutorial-tour-spot");
        if (!dataElement || !layer || !popover || !progress || !title || !text || !back || !next || !skip) return;

        let payload;
        try { payload = JSON.parse(dataElement.textContent || "{}"); } catch (_) { return; }
        const steps = Array.isArray(payload.steps) ? payload.steps : [];
        if (!steps.length) return;

        const storageKey = "figurecheck-tour-seen:" + String(payload.sid || payload.slug || "practice");
        let currentStep = 0;
        let currentTarget = null;
        let previousFocus = null;
        let marker = null;
        let pending = null;
        const point = layer.querySelector("#tutorial-point");
        const preview = document.getElementById("plot-preview");

        function clearTarget() {
            pending?.abort();
            pending = marker = null;
            point.hidden = true;
            currentTarget?.classList.remove("tutorial-tour-target");
            currentTarget = null;
            spot.hidden = true;
        }

        // Use the same axes and preview dimensions as a real point inspection.
        async function findPoint() {
            if (currentTarget !== point) return;
            pending?.abort();
            const request = pending = new AbortController();
            const values = new URL(previewUrl(preview.dataset.liveSrc), location.origin).searchParams;
            values.set("locate_row", "7");
            try {
                const response = await fetch("/inspect", {method:"POST", body:values, signal:request.signal});
                const result = await response.json();
                if (pending === request && result.kind === "location") {
                    marker = result;
                    positionPopover();
                }
            } catch (_) {
                // The guide still gives the row number if the preview can't be located.
            }
        }

        function positionPopover() {
            if (layer.hidden) return;
            if (currentTarget === point && marker && preview.naturalWidth) {
                const bounds = preview.getBoundingClientRect();
                const scale = Math.min(bounds.width/preview.naturalWidth, bounds.height/preview.naturalHeight);
                point.hidden = false;
                point.style.left = (bounds.left + bounds.width/2 + (marker.u-.5)*scale*preview.naturalWidth) + "px";
                point.style.top = (bounds.top + bounds.height/2 + (marker.v-.5)*scale*preview.naturalHeight) + "px";
            }
            const rect = currentTarget?.getBoundingClientRect();
            const gap = 14, edge = 12, width = window.innerWidth, height = window.innerHeight;
            popover.style.inset = "auto";
            popover.style.transform = "none";
            if (!rect?.width || rect.bottom < 0 || rect.top > height) {
                spot.hidden = true;
                popover.style.left = "50%";
                popover.style.top = "50%";
                popover.style.transform = "translate(-50%, -50%)";
                return;
            }
            const bound = (value, limit) => Math.max(edge, Math.min(limit - edge, value));
            const {width:w, height:h} = popover.getBoundingClientRect();
            spot.hidden = false;
            Object.assign(spot.style, {
                top:Math.max(1,rect.top-4)+"px", left:Math.max(1,rect.left-4)+"px",
                width:Math.min(width-2,rect.width+8)+"px", height:Math.min(height-2,rect.height+8)+"px"
            });
            let x = bound(rect.left, width - w), y = bound(rect.top, height - h);
            if (width < 570) x = (width - w) / 2;
            if (rect.bottom + gap + h <= height-edge) y = rect.bottom + gap;
            else if (rect.top - gap - h >= edge) y = rect.top - gap - h;
            else if (rect.right + gap + w <= width-edge) x = rect.right + gap;
            else if (rect.left - gap - w >= edge) x = rect.left - gap - w;
            else y = (rect.top > height - rect.bottom) ? edge : height - edge - h;
            popover.style.left = Math.round(x) + "px";
            popover.style.top = Math.round(y) + "px";
        }

        function activateStatsPage(name) {
            if (!name) return;
            const button = document.querySelector(".stats-subtab[data-stats-tab='" + name + "']");
            if (button) button.click();
        }

        function showStep(index) {
            currentStep = Math.max(0, Math.min(steps.length - 1, index));
            const step = steps[currentStep] || {};
            clearTarget();
            if (step.control_tab) activateControlTab(step.control_tab);
            if (step.workspace_tab) {
                showWorkspacePanel(step.workspace_tab);
                activateWorkspaceTab(step.workspace_tab);
            }
            if (step.stats_tab) activateStatsPage(step.stats_tab);
            layer.hidden = false;
            title.textContent = String(step.title || "FigureCheck guide");
            text.textContent = String(step.text || "");
            progress.textContent = "Step " + (currentStep + 1) + " of " + steps.length;
            back.disabled = currentStep === 0;
            next.textContent = currentStep === steps.length - 1 ? "Try it" : "Next";
            if (step.selector) {
                currentTarget = document.querySelector(step.selector);
                if (currentTarget?.matches("[data-compare-panel]")) currentTarget = currentTarget.querySelector("[data-compare-start]");
                if (currentTarget?.matches(".stats-subpage")) currentTarget = form.querySelector('[data-stats-tab="' + currentTarget.dataset.statsPage + '"]');
                if (currentTarget?.matches(".control-page[data-page=export]")) currentTarget = form.querySelector("#download-format");
                if (currentTarget?.matches("#gradient-uncertainty-card")) currentTarget = currentTarget.querySelector("[name=show_gradient_bounds]");
                if (phoneLayout.matches && currentTarget?.matches("#workspace-add-pane")) {
                    text.textContent = "On a phone, use Data table to edit B3 and Figure to check the dot. Split view is available on wider screens.";
                }
                if (phoneLayout.matches && currentTarget?.matches(".workspace-tab,#workspace-add-pane")) {
                    currentTarget = form.querySelector('[data-phone-view="' + (currentTarget.dataset.workspaceTab || "data") + '"]');
                }
                if (currentTarget) {
                    currentTarget = currentTarget.closest(".field-row, .check-row") || currentTarget;
                    revealSetting(currentTarget);
                    showTools(Boolean(currentTarget.closest(".controls")));
                    if (currentTarget.closest(".table-workspace")) form.removeAttribute("data-editor-open");
                    if (currentTarget.matches("[data-sheet-cell]")) window.figurecheckSheet?.selectCell(currentTarget);
                    currentTarget.scrollIntoView({ block: "center", inline: "nearest" });
                    currentTarget.classList.add("tutorial-tour-target");
                    if (currentTarget === point) findPoint();
                }
            }
            window.requestAnimationFrame(function () {
                positionPopover();
                next.focus({preventScroll:true});
            });
        }

        function openTour() {
            if (document.querySelector(".settings-page.active")) closeSettings();
            previousFocus = document.activeElement;
            form.inert = true;
            showStep(0);
        }

        function closeTour(remember, practice = false) {
            const target = practice && currentTarget?.matches("[data-sheet-cell]") ? currentTarget : previousFocus;
            clearTarget();
            layer.hidden = true;
            form.inert = false;
            if (remember) {
                try { sessionStorage.setItem(storageKey, "1"); } catch (_) {}
            }
            if (target instanceof HTMLElement) target.focus({preventScroll:true});
        }

        back.addEventListener("click", function () { showStep(currentStep - 1); });
        next.addEventListener("click", function () {
            if (currentStep >= steps.length - 1) closeTour(true, true);
            else showStep(currentStep + 1);
        });
        skip.addEventListener("click", function () { closeTour(true); });
        layer.querySelector("[data-lesson]").addEventListener("click", () => closeTour(true));
        trigger?.addEventListener("click", openTour);
        point.addEventListener("click", () => {
            const rect = point.getBoundingClientRect();
            closeTour(true);
            window.figurecheckStudio.inspectAt?.(preview, rect.left + rect.width/2, rect.top + rect.height/2);
        });
        preview.addEventListener("load", findPoint);
        window.addEventListener("resize", positionPopover);
        document.addEventListener("scroll", positionPopover, true);
        document.addEventListener("keydown", function (event) {
            if (layer.hidden) return;
            if (event.key === "Tab") {
                const first = point.hidden ? skip : point;
                if (!event.shiftKey && document.activeElement === next) {event.preventDefault();first.focus();}
                if (event.shiftKey && document.activeElement === first) {event.preventDefault();next.focus();}
            }
            if (event.key === "Escape") closeTour(true);
            if (event.key === "ArrowLeft" && currentStep > 0) showStep(currentStep - 1);
            if (event.key === "ArrowRight") {
                if (currentStep >= steps.length - 1) closeTour(true, true);
                else showStep(currentStep + 1);
            }
        });

        let hasSeenTour = false;
        try { hasSeenTour = sessionStorage.getItem(storageKey) === "1"; } catch (_) {}
        if (!hasSeenTour) window.setTimeout(openTour, 450);
    }

    function openWorkspacePaneDialog() {
        const layer = document.getElementById("workspace-pane-dialog");
        if (!layer) return;
        const status = document.getElementById("workspace-pane-dialog-status");
        const choices = Array.from(layer.querySelectorAll("[data-add-workspace-pane]"));
        const atLimit = openWorkspacePanes.length >= 4;
        choices.forEach(function (choice) {
            const alreadyOpen = openWorkspacePanes.includes(choice.dataset.addWorkspacePane);
            const canAddAnotherFigure = choice.dataset.addWorkspacePane === "figure" &&
                openWorkspacePanes.length < 4 &&
                openWorkspacePanes.filter(function (pane) { return workspacePaneKind(pane) === "figure"; }).length < 4;
            choice.hidden = choice.dataset.addWorkspacePane === "editor" && (phoneLayout.matches || form.dataset.hasData === "0");
            choice.disabled = choice.hidden || atLimit || (alreadyOpen && !canAddAnotherFigure);
            choice.title = atLimit ? "Close a pane first." : choice.disabled ? "This pane is already open." : "Add this pane beside the current panes.";
        });
        const availableChoices = choices.filter(function (choice) {
            return workspacePanelIsAvailable(choice) && !choice.disabled;
        });
        if (status) status.textContent = atLimit ? "Up to four panes can be open at once. Close one to continue."
            : availableChoices.length ? "Your open panes will stay in place." : "All available panes are already open.";
        layer.hidden = false;
        body.classList.add("modal-open");
        (availableChoices[0] || document.getElementById("workspace-pane-dialog-close"))?.focus();
    }

    function closeWorkspacePaneDialog() {
        const layer = document.getElementById("workspace-pane-dialog");
        if (!layer || layer.hidden) return;
        layer.hidden = true;
        body.classList.remove("modal-open");
        document.getElementById("workspace-add-pane")?.focus();
    }

    async function addWorkspacePane(name) {
        if (name === "editor" && !phoneLayout.matches) {
            closeWorkspacePaneDialog();
            form.querySelector("[data-dock-editor]").click();
            return;
        }
        if (name === "chat" && window.figurecheckChatPane?.canDock()) {
            closeWorkspacePaneDialog();
            window.figurecheckChatPane.toggle(true);
            return;
        }
        const button = document.querySelector(".workspace-tab[data-workspace-tab='" + name + "']");
        if (!workspacePanelIsAvailable(button)) return;
        let paneName = name;
        if (name === "figure" && openWorkspacePanes.includes("figure")) {
            paneName = ["figure-2", "figure-3", "figure-4"].find(function (candidate) {
                return !openWorkspacePanes.includes(candidate);
            }) || "";
        }
        if (!paneName) {
            const status = document.getElementById("workspace-pane-dialog-status");
            if (status) status.textContent = "All four Figure panes are already open.";
            return;
        }
        if (openWorkspacePanes.includes(paneName)) {
            renderWorkspacePanes(openWorkspacePanes, paneName, true);
            closeWorkspacePaneDialog();
            return;
        }
        if (openWorkspacePanes.length >= 4) {
            openWorkspacePaneDialog();
            const status = document.getElementById("workspace-pane-dialog-status");
            if (status) status.textContent = "Up to four panes can be open at once. Close one to continue.";
            return;
        }
        if (workspacePaneKind(paneName) === "figure") {
            sessionStorage.removeItem(frozenFigureKey(paneName));
        }
        const next = openWorkspacePanes.concat(paneName);
        renderWorkspacePanes(next, paneName, true);
        closeWorkspacePaneDialog();
        if (workspacePaneKind(paneName) === "figure") syncFrozenFigure(paneName);
        if (paneName !== "data" && next.includes("data") && typeof window.figurecheckCommitTable === "function") {
            const committed = await window.figurecheckCommitTable(paneName, true);
            if (!committed) renderWorkspacePanes(next.filter(function (pane) { return pane !== paneName; }), "data", true);
        }
    }

    async function closeWorkspacePane(name) {
        if (openWorkspacePanes.length <= 1) return;
        const next = openWorkspacePanes.filter(function (pane) { return pane !== name; });
        if (!next.some(isContentPane)) next.unshift(name === "data" ? "figure" : "data");
        const focused = next.includes(focusedWorkspacePane) ? focusedWorkspacePane : next[next.length - 1];
        renderWorkspacePanes(next, focused, true);
        if (name.startsWith("figure-")) sessionStorage.removeItem(frozenFigureKey(name));
        if (name === "data" && typeof window.figurecheckCommitTable === "function") {
            const committed = await window.figurecheckCommitTable(focused, true);
            if (!committed) renderWorkspacePanes(openWorkspacePanes.concat("data"), "data", true);
        }
    }

    function frozenFigureKey(paneName) {
        return paneName === "figure" ? frozenFigureStorageKey : frozenFigureStorageKey + ":" + paneName;
    }

    function readFrozenFigure(paneName) {
        try {
            const stored = JSON.parse(sessionStorage.getItem(frozenFigureKey(paneName || "figure")) || "null");
            return stored && stored.dataUrl && stored.location ? stored : null;
        } catch (_) {
            return null;
        }
    }

    function setFigureContextStatus(message) {
        const status = document.getElementById("figure-context-status");
        if (status) status.textContent = message || "";
    }

    function figurePreview(paneName) {
        const pane = document.querySelector("[data-workspace-page='" + paneName + "']");
        return pane?.querySelector(".plot-preview") || null;
    }

    function previewLayout() {
        if (phoneLayout.matches) return window.innerHeight >= window.innerWidth ? "portrait" : "landscape";
        return compactLayout.matches ? "compact" : "";
    }
    function previewUrl(source) {
        const size = previewLayout();
        if (!size) return source;
        const url = new URL(source, window.location.origin);
        url.searchParams.set("preview", size);
        return url.href;
    }

    let liveImage = "";
    function refreshPreviews() {
        if (form) scheduleSubmit();
    }

    function syncFrozenFigure(paneName) {
        const targetPane = paneName || "figure";
        const frozen = readFrozenFigure(targetPane);
        const preview = figurePreview(targetPane);
        const figureTab = document.querySelector(".workspace-tab[data-workspace-tab='figure']");
        if (preview && (frozen || liveImage || !form.dataset.chartError)) {
            preview.src = frozen?.dataUrl || liveImage || previewUrl(preview.dataset.liveSrc || preview.src);
        }
        document.querySelector("[data-workspace-page='" + targetPane + "']")?.classList.toggle("figure-frozen", Boolean(frozen));
        const anyFrozen = ["figure", "figure-2", "figure-3", "figure-4"].some(function (name) {
            return Boolean(readFrozenFigure(name));
        });
        figureTab?.classList.toggle("figure-frozen", anyFrozen);
        if (figureTab) figureTab.title = anyFrozen ? "A Figure pane is frozen. Right-click its header for options." : "Right-click for figure options.";
        const revert = document.querySelector("[data-figure-action='revert']");
        const follow = document.querySelector("[data-figure-action='follow']");
        if (revert) revert.disabled = !frozen;
        if (follow) follow.disabled = !frozen;
        setFigureContextStatus(frozen ? "Frozen figure is being shown." : "");
    }

    function imageBlobAsDataUrl(blob) {
        return new Promise(function (resolve, reject) {
            const reader = new FileReader();
            reader.onload = function () { resolve(String(reader.result || "")); };
            reader.onerror = function () { reject(reader.error || new Error("The figure could not be frozen.")); };
            reader.readAsDataURL(blob);
        });
    }

    async function freezeFigurePane(paneName) {
        const targetPane = paneName || "figure";
        const preview = figurePreview(targetPane);
        if (!preview) return false;
        setFigureContextStatus("Freezing figure...");
        try {
            let dataUrl = preview.src;
            const location = preview.dataset.liveSrc?.replace(/^\/plot\?/, "/app?") || window.location.href;
            if (!dataUrl.startsWith("data:image/")) {
                const response = await fetch(dataUrl, { credentials: "same-origin" });
                if (!response.ok) throw new Error("Figure image could not be read.");
                dataUrl = await imageBlobAsDataUrl(await response.blob());
            }
            sessionStorage.setItem(frozenFigureKey(targetPane), JSON.stringify({ dataUrl: dataUrl, location: location }));
            syncFrozenFigure(targetPane);
            setFigureContextStatus("Figure frozen. Settings can now change independently.");
            return true;
        } catch (error) {
            setFigureContextStatus(error instanceof Error ? error.message : String(error));
            return false;
        }
    }

    async function freezeCurrentFigure(paneName) {
        return freezeFigurePane(paneName || contextFigurePane || "figure");
    }

    async function revertToFrozenFigure(paneName) {
        const targetPane = paneName || contextFigurePane || "figure";
        const frozen = readFrozenFigure(targetPane);
        if (!frozen) return;
        if (typeof window.figurecheckSaveTableOnly === "function") {
            const saved = await window.figurecheckSaveTableOnly();
            if (!saved) {
                setFigureContextStatus("Table edits must be saved before settings can be reverted.");
                return;
            }
        }
        sessionStorage.removeItem(frozenFigureKey(targetPane));
        const destination = new URL(frozen.location, window.location.origin);
        destination.searchParams.set("workspace", "figure");
        renderWorkspacePanes(openWorkspacePanes, targetPane, true);
        showBusy("Restoring the frozen figure settings...");
        window.location.assign(destination.pathname + destination.search);
    }

    function followCurrentFigureSettings(paneName) {
        const targetPane = paneName || contextFigurePane || "figure";
        sessionStorage.removeItem(frozenFigureKey(targetPane));
        syncFrozenFigure(targetPane);
        setFigureContextStatus("Figure now follows the current settings.");
    }

    function openFigureContextMenu(event) {
        const menu = document.getElementById("figure-context-menu");
        const tab = document.querySelector(".workspace-tab[data-workspace-tab='figure']");
        if (!menu || !tab) return;
        event.preventDefault();
        const pane = event.currentTarget?.closest?.("[data-workspace-page]")?.dataset.workspacePage;
        contextFigurePane = pane && workspacePaneKind(pane) === "figure"
            ? pane
            : (workspacePaneKind(focusedWorkspacePane) === "figure" ? focusedWorkspacePane : "figure");
        syncFrozenFigure(contextFigurePane);
        menu.hidden = false;
        const rect = tab.getBoundingClientRect();
        const left = event.clientX || rect.left;
        const top = event.clientY || rect.bottom;
        const menuRect = menu.getBoundingClientRect();
        menu.style.left = Math.max(8, Math.min(left, window.innerWidth - menuRect.width - 8)) + "px";
        menu.style.top = Math.max(8, Math.min(top, window.innerHeight - menuRect.height - 8)) + "px";
        menu.querySelector("button:not(:disabled)")?.focus();
    }

    function closeFigureContextMenu() {
        const menu = document.getElementById("figure-context-menu");
        if (menu) menu.hidden = true;
    }

    let updatePending = false;
    let updateRevision = 0;
    const scrollKey = "figurecheck-controls-scroll:" + workspaceSessionId;
    function rememberScroll() {
        const controls = document.querySelector(".controls");
        if (!controls) return;
        try {
            sessionStorage.setItem(scrollKey, JSON.stringify({
                top: controls.scrollTop, tab: document.getElementById("active-tab")?.value,
                settings: Boolean(document.querySelector(".settings-page.active")),
                tools: form?.hasAttribute("data-tools"),
            }));
        } catch (_) {}
    }

    function setupControlSearch() {
        const search = document.querySelector("#control-search input");
        const hits = document.getElementById("control-hits");
        if (!search || !hits) return;
        const finder = search.closest("#control-search");
        const clearSearch = () => { clear(); finder.classList.remove("searching"); };
        search.addEventListener("focus", () => finder.classList.add("searching"));
        finder.addEventListener("focusout", event => {
            if (!finder.contains(event.relatedTarget)) clearSearch();
        });
        const entries = [
            ["data", "[data-figures]", "Project figures", "multiple plots graphs duplicate rename archive compare new second graph"],
            ["fit", "#fit-series", "Fit one series", "switch select groups different lines separate"],
            ["data", "#add-series", "Add another Y column", "more y columns measurements plot add series"],
            ["data", "#chart-type", "Chart type", "stacked column bar frequency count histogram violin box plot distribution scatter line area step"],
            ["sheet", "chart", "Make chart", "plot graph selection range insert chart"],
            ["sheet", "function", "Spreadsheet functions", "excel formulas autocomplete average sum insert fx"],
            ["sheet", "find", "Find in table", "search values match"],
            ["sheet", "sheet", "Sort or edit rows and columns", "ascending descending delete"],
            ["sheet", "row", "Add row", "new insert"],
            ["sheet", "column", "Add column", "new insert"],
            ["document", "rename", "Rename project", "name file title"],
            ["document", "saved", "Saved projects", "local cloud files save work"],
            ["document", "watch", "Watch a lesson", "tutorial help video"],
            ["document", "preferences", "Settings", "preferences language theme simple pro"],
            ["data", "[data-work-study=calculate]", "Process data", "trials means sd sem derivative velocity integral interpolation baseline normalize periodogram lomb-scargle phase bootstrap"],
            ["data", "[data-work-study=history]", "Analysis history", "previous calculations linked measurements"],
            ["data", "[name=group_col]", "Group by column", "split series colors categories", "pro"],
            ["data", "[name=yerr_col]", "Error bars", "uncertainty"],
            ["data", "[name=x_transform]", "X function", "transform sin cos log calculate x", "pro"],
            ["data", "[name=y_transform]", "Y function", "transform sin cos log calculate y", "pro"],
            ["data", "[name=x_calc_op]", "Calculate X from columns", "combine with add subtract multiply divide", "pro"],
            ["data", "[name=y_calc_op]", "Calculate Y from columns", "combine with add subtract multiply divide", "pro"],
            ["graph", "[name=title]", "Title and axis labels", "rename"],
            ["graph", "[name=legend_location]", "Legend position", "key"],
            ["graph", "[name=x_range_min]", "X and Y range", "zoom bounds"],
            ["graph", "[name=log_x]", "Logarithmic axes", "log scale"],
            ["graph", "[data-series-ink]", "Series colors", "data color fit line"],
            ["graph", "[name=width_px]", "Figure size", "pixels font width height"],
            ["graph", "[name=facet_by_group]", "Separate panels", "split groups", "pro"],
            ["fit", "[name=fit_model]", "Fit model", "spline polynomial degree fourier linear quadratic exponential gaussian manual function slope origin nonlinear custom regression weighted uncertainty"],
            ["fit", "[data-copy-fit]", "Copy fitted function", "equation"],
            ["fit", "[data-compare-panel] summary", "Compare models", "fit rmse aicc bic validation", "pro"],
            ["fit", "[data-band-options] summary", "Interval bands", "confidence prediction uncertainty"],
            ["data", "#xerr", "X and asymmetric errors", "uncertainty"],
            ["stats", "[name=simulate_measurements]", "Monte Carlo uncertainty", "simulation propagate", "pro"],
            ["fit", "[name=show_residuals]", "Show residuals", "errors"],
            ["stats", "[data-stats-tab=outliers]", "Outliers", "exclude restore remove"],
            ["stats", "[data-stats-tab=overview]", "Gradient uncertainty", "min max slope"],
            ["stats", "[data-stats-tab=compare]", "Compare series", "t test paired comparison", "pro"],
            ["export", "#figure-review", "Check before exporting", "figure reviewer quality"],
            ["document", "code", "Code editor", "python matplotlib customize graph code"],
            ["export", "#download-format", "Export figure", "download python pdf png jpeg svg"],
        ];
        const tabName = tab => ({sheet:"Data table",document:"File"})[tab] ||
            form.querySelector(".tab-button[data-tab=" + tab + "]")?.textContent.trim() || tab;
        function clear() { search.value = ""; hits.replaceChildren(); }
        search.addEventListener("input", () => {
            hits.replaceChildren();
            const query = search.value.trim();
            if (!query) return;
            const words = query.toLowerCase().split(/\s+/);
            for (const [tab, selector, label, aliases, pro] of entries) {
                const command = tab === "sheet" || tab === "document";
                if (!command && form.dataset.hasData === "0") continue;
                const text = [tab, tabName(tab), label, aliases].join(" ").toLowerCase();
                if (!words.every(word => text.includes(word))) continue;
                const button = document.createElement("button");
                button.type = "button";
                const locked = pro && body.classList.contains("simple-mode");
                button.textContent = tabName(tab) + " / " + label + (locked ? " (Pro settings)" : "");
                button.addEventListener("click", () => {
                    clearSearch();
                    if (locked) { openSettings(); return; }
                    if (form.querySelector(".settings-page.active")) closeSettings();
                    if (command) {
                        form.querySelector('[data-command="' + selector + '"]')?.click();
                        return;
                    }
                    activateControlTab(tab);
                    if (selector === "[data-figures]") {
                        document.querySelector(selector)?.click();
                        return;
                    }
                    const target = form.querySelector("[data-page=" + tab + "] " + selector);
                    if (!target) return;
                    const subtab = target.closest("[data-stats-page]")?.dataset.statsPage;
                    if (subtab) form.querySelector('[data-stats-tab="' + subtab + '"]')?.click();
                    revealSetting(target);
                    if (target.matches("[data-stats-tab], #add-series[aria-expanded=false]")) target.click();
                    const row = target.closest(".field-row, .check-row, .axis-range") || target;
                    row.scrollIntoView({block:"center"});
                    row.setAttribute("data-found", "");
                    window.setTimeout(() => row.removeAttribute("data-found"), 2000);
                    (row.querySelector("button, input:not(.fc-native-control)") || target).focus({preventScroll:true});
                });
                hits.append(button);
                if (hits.childElementCount === 6) break;
            }
            if (form.dataset.hasData === "0" && !hits.childElementCount) {
                const start = document.createElement("button");
                start.type = "button";
                start.textContent = "Watch: make your first graph";
                start.dataset.lesson = "getting-started";
                start.addEventListener("click", () => window.setTimeout(clearSearch,0));
                hits.append(start);
            }
            const link = document.createElement("a");
            link.href = "/tutorial?q=" + encodeURIComponent(query);
            link.target = "_blank";
            link.rel = "noopener noreferrer";
            link.textContent = "Search tutorials";
            hits.append(link);
        });
        search.addEventListener("keydown", event => {
            if (event.key === "Enter" && !event.isComposing) {
                event.preventDefault();
                hits.firstElementChild?.click();
            }
            if (event.key === "Escape") { clearSearch(); search.blur(); }
            if (event.key === "ArrowDown" && hits.firstElementChild) {
                event.preventDefault();
                hits.firstElementChild.focus();
            }
        });
        hits.addEventListener("keydown", event => {
            if (event.key === "Escape") { clear(); search.focus(); }
            if (event.key === "ArrowDown" || event.key === "ArrowUp") {
                event.preventDefault();
                const next = event.key === "ArrowDown" ? event.target.nextElementSibling : event.target.previousElementSibling;
                (next || search).focus();
            }
        });
        document.addEventListener("pointerdown", event => {
            if (!event.target.closest("#control-search") && hits.childElementCount) clear();
        });
    }
    setupControlSearch();

    const axisNames = {};
    function syncAxisMath(changed) {
        if (!form) return;
        const title = form.querySelector("input[name=title]");
        const old = {...axisNames};
        const before = {};
        const after = {};
        for (const math of form.querySelectorAll("[data-axis-math]")) {
            const axis = math.dataset.axisMath;
            const field = suffix => form.querySelector("[name=" + axis + "_" + suffix + "]");
            const column = field("col").value;
            const op = field("calc_op").value;
            const other = field("calc_col").value;
            const fn = field("transform").value;
            const combine = op !== "None";
            math.querySelector("[data-operand]").hidden = !combine;
            const pair = combine && other ? column + " " + ({"*":"×", "/":"÷", "-":"−"}[op] || op) + " " + other : column;
            const expression = fn === "None" ? pair : fn.replace(/x/g, () => combine && other ? "(" + pair + ")" : pair);
            const label = field("label");
            before[axis] = label.value;
            const raw = old[axis] || "";
            const plain = raw.replaceAll("_", " ").trim().toLowerCase();
            if (changed && chartLayout(chartType?.value) === "xy" && raw !== expression &&
                (label.value === raw || label.value === plain.charAt(0).toUpperCase() + plain.slice(1))) {
                label.value = expression;
                label.dispatchEvent(new Event("input", {bubbles:true}));
            }
            after[axis] = label.value;
            axisNames[axis] = expression;
            math.querySelector("[data-expression]").textContent = combine && !other ?
                "Choose a second column to finish the calculation. The graph is unchanged." :
                expression === column ? "Example: choose Distance, then Divide and Time to plot speed. Your table stays the same." :
                axis.toUpperCase() + " = " + expression + " for each row. " +
                (form.querySelector("input[name='" + axis + "_cols']:checked") ? "Applies to each " + axis.toUpperCase() + " column. " : "") +
                "Your table stays the same. Error bars must already be in the new units.";
        }
        if (changed && title && chartLayout(chartType?.value) === "xy" && title.value === before.y + " vs " + before.x) {
            title.value = after.y + " vs " + after.x;
            title.dispatchEvent(new Event("input", {bubbles:true}));
        }
    }

    function clearGroupLabels() {
        form.querySelector("[name=group_label]").value = "";
        form.querySelector("[name=group_names]").value = "[]";
        form.querySelectorAll("[name=group_values]").forEach(input => input.checked = false);
    }

    function syncSeriesEditor() {
        const list = document.getElementById("extra-series-list");
        if (!list) return;
        syncAxisMath(false);
        form.querySelector("[data-primary-y]").textContent = form.querySelector("[name=y_col]").value;
        list.replaceChildren();
        form.querySelectorAll("input[name='y_cols']:checked").forEach(input => {
            const remove = document.createElement("button");
            remove.type = "button";
            remove.textContent = input.value + "  ×";
            remove.setAttribute("aria-label", "Remove series " + input.value);
            remove.addEventListener("click", () => input.click());
            list.append(remove);
        });
        const group = form.querySelector("[name=group_col]").value;
        document.getElementById("merge-series").hidden = !group;
        const panels = form.querySelector("[name=facet_by_group]");
        panels.disabled = !group;
        if (!group) panels.checked = false;
    }

    const addSeries = document.getElementById("add-series");
    addSeries?.addEventListener("click", () => {
        const choices = document.getElementById("series-choices");
        choices.hidden = !choices.hidden;
        addSeries.setAttribute("aria-expanded", String(!choices.hidden));
        if (!choices.hidden) choices.scrollIntoView({ block: "nearest" });
    });
    syncSeriesEditor();
    syncChartType();

    let rendering = false;
    let queued = false;
    let lastParts = {};
    function previewStatus(message, error = false) {
        const status = document.getElementById("preview-state");
        if (!status) return;
        status.hidden = !message;
        status.toggleAttribute("data-error", error);
        status.textContent = message;
    }

    function applyPreview(result, image) {
        const params = new URLSearchParams(result.query);
        params.set("active_tab", document.getElementById("active-tab").value);
        params.set("workspace", document.getElementById("active-workspace").value);
        const display = new URLSearchParams(result.short_query || result.query);
        display.set("active_tab",params.get("active_tab"));
        display.set("workspace",params.get("workspace"));
        const search = "?" + display.toString();
        const kind = params.get("graph_type");
        const roles = [
            [barChart(kind) ? "Label" : "X", distribution(kind) ? [] : [params.get("x_col"), ...params.getAll("x_cols")]],
            [chartLayout(kind) === "xy" ? "Y" : "Value", [params.get("y_col"), ...params.getAll("y_cols")]],
            ["Uncertainty", distribution(kind) ? [] : [params.get("yerr_col"), params.get("yerr_upper"),
                ...(barChart(kind) ? [] : [params.get("xerr_col"),params.get("xerr_upper")]),
                ...params.getAll("y_cols").flatMap(y => [params.get("yerr_for:" + y), params.get("yerr_plus:" + y)])]],
            ["Group", [params.get("group_col")]],
        ];
        for (const header of form.querySelectorAll("[data-sheet-column-header]")) {
            const name = header.dataset.columnName;
            const text = roles.filter(([,cols]) => name && cols.includes(name)).map(([role]) => role).join(" / ");
            const badge = header.querySelector(".sheet-column-role") || document.createElement("span");
            if (text === badge.textContent) continue;
            badge.className = "sheet-column-role";
            badge.textContent = text;
            if (text) header.querySelector("[data-sheet-column-select]")?.append(badge);
            else badge.remove();
        }
        for (const [name, options] of Object.entries(result.selectors)) {
            form.querySelectorAll("select[name='" + name + "']").forEach(select => {
                select.innerHTML = options;
                select.dispatchEvent(new Event("input", { bubbles:true }));
            });
        }
        form.dispatchEvent(new CustomEvent("figurecheck-fit-state", {detail:{
            fits:params.get("series_fits") || "[]", column:params.get("group_col") || null,
            controls:result.fit_controls,
        }}));
        for (const [part, html] of Object.entries(result.parts)) {
            if (html === lastParts[part] && !["visibility", "x-columns", "y-columns"].includes(part)) continue;
            form.querySelectorAll("[data-part='" + part + "']").forEach(container => {
                const top = container.scrollTop;
                const checked = new Set(Array.from(container.querySelectorAll("input[data-no-auto]:checked"), el => el.value));
                const focus = container.contains(document.activeElement) ? document.activeElement : null;
                const expanded = container.querySelector(".coefficient-report")?.open;
                container.innerHTML = html;
                const report = container.querySelector(".coefficient-report");
                if (report) report.open = expanded ?? !!container.closest(".all-results");
                for (const item of container.querySelectorAll("input")) {
                    if (item.dataset.noAuto && checked.has(item.value)) item.checked = true;
                    if (focus && focus.name === item.name && item.value === focus.value) item.focus({preventScroll:true});
                }
                container.scrollTop = top;
            });
        }
        if (lastParts.bounds !== result.parts.bounds) setupAxisRanges();
        lastParts = result.parts;
        form.querySelectorAll("[data-sheet-generated-role]").forEach(input => input.remove());
        form.querySelector("[name=series_visibility_present]").disabled = false;
        priorBindings = errorBindings(errorHints);
        form.dataset.chartError = "";
        syncSeriesEditor();
        syncChartType();
        syncFitComplexityControl();
        const check = form.querySelector(".fit-card[data-state]");
        check.dataset.state = result.state;
        check.textContent = result.check;
        const copy = form.querySelector("[data-copy-fit]");
        copy.dataset.copyFit = result.copy;
        copy.disabled = !result.copy;
        updateOutlierRemoveButton();
        form.querySelector("#remove-all-outliers-button").disabled = !form.querySelector("[data-outlier-choice]");
        form.querySelectorAll("[name=outlier_action][value^=restore_fit]").forEach(el => el.disabled = !result.can_include);
        for (const link of form.querySelectorAll("[data-download-link]")) {
            link.search = search;
            if (link.pathname !== "/download") continue;
            link.download = link.dataset.downloadName = result.filename;
            for (const node of (link.querySelector(".fc-glass-label") || link).childNodes) {
                if (node.nodeType === Node.TEXT_NODE) node.textContent = node.textContent.replace(/(PNG|JPEG|SVG|PDF)$/i, result.export_format);
            }
        }
        form.dataset.hasData = result.has_data ? "1" : "0";
        form.dataset.hasPoints = result.has_points ? "1" : "0";
        if (!result.has_data && !form.querySelector(".settings-page.active")) activateControlTab("data");
        syncViewTabs();
        syncExportFormat();
        liveImage = image.src;
        for (const preview of form.querySelectorAll(".plot-preview")) {
            preview.dataset.liveSrc = "/plot" + search;
            if (!preview.closest(".figure-frozen")) preview.src = liveImage;
        }
        window.history.replaceState(null, "", "/app" + search);
        document.dispatchEvent(new CustomEvent("figurecheck-rendered", {detail:{points:result.plotted?.length, fit:!!result.copy}}));
        document.dispatchEvent(new CustomEvent("figurecheck-project-changed"));
    }

    function editingFigure() {
        return (document.activeElement?.matches("input:not([type]), input[type='text'], input[type='number'], textarea")
            && form.contains(document.activeElement) && !document.activeElement.closest(".help-chat")
            && !document.activeElement.closest(".table-editor:not(.dirty):not(.saving)")) || body.classList.contains("modal-open");
    }

    function figureValues() {
        const values = new URLSearchParams();
        new FormData(form).forEach((value, name) => {
            if (typeof value === "string") values.append(name, value);
        });
        if (previewLayout()) values.set("preview", previewLayout());
        return values;
    }

    async function renderPreview(values, signal) {
        const response = await fetch("/refresh", {method:"POST", body:values, signal});
        if (!response.ok) throw new Error("Could not render the graph.");
        const result = await response.json();
        if (result.error) throw new Error(result.error);
        const image = new Image();
        image.src = "data:image/png;base64," + result.png;
        await image.decode();
        return {result, image};
    }

    function calculationParams(params, column, removing) {
        if (removing) params.set("undo_calculation", column.token);
        else {
            params.set("append_calculation", JSON.stringify(column.request));
            params.set("source_stamp", column.stamp);
        }
    }

    // Undo stores only affected settings and a receipt for an untouched generated column.
    if (form) {
        const back = [], forward = [];
        const graphFields = new Set([
            "title", "x_label", "y_label", "data_label", "fit_label", "legend_location",
            "x_col", "y_col", "yerr_col", "xerr_col", "group_col", "graph_type", "fit_model", "degree",
            "histogram_bins", "histogram_percent",
            "fit_point_x", "fit_point_y", "fit_slope", "force_fit_point", "force_fit_slope",
            "highlight_outliers", "stats_trend", "outlier_method", "gradient_mode", "show_gradient_bounds",
            "confidence_band", "prediction_band", "spline_boundaries", "outlier_iqr_multiplier",
            "x_transform", "y_transform", "x_calc_op", "y_calc_op", "guides", "plot_code", "custom_regression", "regression_method",
            "show_fit_point", "show_legend", "show_data_legend", "show_residuals", "show_sd", "show_95",
            "log_x", "log_y", "invert_y_axis", "width_px", "height_px", "font_size", "scale",
            "data_color", "data_colors", "fit_color", "outlier_color", "excluded_fit_color",
            "x_range_min", "x_range_max", "y_range_min", "y_range_max",
        ]);
        const inputs = key => Array.from(form.querySelectorAll("[name='" + key + "']"));
        const fitKeys = Object.keys(JSON.parse(inputs("series_fits")[0]?.dataset.fitDefaults || "{}"));
        const snapshot = (values, keys) => new Map(Array.from(keys, key => [key, values.getAll(key)]));
        const history = () => ({undo: !!back.length, redo: !!forward.length,
            undoCode:!!back.at(-1)?.before.has("plot_code"),
            redoCode:!!forward.at(-1)?.before.has("plot_code"),
            undoColumn:back.at(-1)?.column?.request.name, redoColumn:forward.at(-1)?.column?.request.name});
        const stamp = () => updateRevision + ":" + (window.figurecheckCells?.revision() || 0);
        async function editorRequest(values, signal) {
            const response = await fetch("/code", {method:"POST", body:values, signal});
            const type = response.headers.get("content-type") || "";
            if (response.ok && type.startsWith("text/x-python")) return response.text();
            if (!type.startsWith("application/json")) throw new Error("Could not load graph code. Try again.");
            const result = await response.json();
            if (!response.ok || result.error) throw new Error(result.error || "Could not read graph code.");
            return result;
        }
        window.figurecheckPlot = {
            history, stamp,
            async source(signal) {
                const result = await editorRequest(figureValues(), signal);
                return result.source;
            },
            async previewCode(source, revision, signal) {
                const values = figureValues();
                values.set("editor_source", source);
                const {edits} = await editorRequest(values, signal);
                try {
                    const draft = await this.apply(edits, revision, signal, [], [], null, true);
                    return {...draft, edits};
                } catch (error) {
                    if (error.message.startsWith("Line ")) throw new Error("Drawing line " + error.message.slice(5));
                    throw error;
                }
            },
            async download(format) {
                const target = format === "Statistics CSV" ? "/stats.csv" : format === "Python" ? "/code" : "/download";
                const link = Array.from(form.querySelectorAll("[data-download-link]")).find(el => el.pathname === target);
                if (!link) throw new Error("Export is unavailable.");
                await downloadLink(link, target === "/download" ? format : "");
            },
            async prepare(share) {
                if (window.figurecheckSaveTableOnly && !await window.figurecheckSaveTableOnly()) {
                    throw new Error("Save the table before continuing.");
                }
                const values = figureValues();
                const settings = {};
                for (const key of graphFields) {
                    if (["guides","plot_code","custom_regression","data_colors"].includes(key) || key.endsWith("_calc_op")) continue;
                    if (!share && (key.endsWith("_col") || key.endsWith("_label") || key === "title"
                        || key.includes("_range_") || key.startsWith("fit_point_") || key === "fit_slope"
                        || key === "spline_boundaries")) continue;
                    const control = inputs(key)[0];
                    if (control?.type === "checkbox") settings[key] = control.checked;
                    else if (values.has(key)) settings[key] = values.get(key).slice(0, 180);
                }
                // The server derives the local analysis scope, not the model.
                values.delete("sid");
                const series = Array.from(document.getElementById("fit-series").options)
                    .filter(option => option.value.startsWith("[")).map(option => JSON.parse(option.value)[0]);
                return {settings, revision:updateRevision, state:values.toString(), stamp:stamp(),
                    publication: JSON.parse(form.dataset.publication),
                    series: [...new Set(series)],
                    columns: Array.from(inputs("yerr_col")[0].options, option => option.value).filter(Boolean)};
            },
            async preview(action, revision, signal, expected, column) {
                const draft = await this.apply(action, revision, signal, [], expected, column, true);
                return draft.preview;
            },
            async apply(action, revision, signal, exclude = [], expected = [], column = null, previewOnly = false) {
                const initialStamp = stamp();
                const stale = () => revision !== updateRevision || initialStamp !== stamp() || signal.aborted;
                const waitUntil = Date.now() + 15000;
                while ((rendering || updatePending) && !stale() && Date.now() < waitUntil) {
                    await new Promise(resolve => setTimeout(resolve, 75));
                }
                if (stale() || updatePending || rendering) throw new Error("The plot changed. Try again.");
                const values = figureValues();
                const initial = new URLSearchParams(values);
                const keys = new Set();
                const restoring = typeof action === "string";
                const stack = action === "undo" ? back : forward;
                if (restoring) {
                    const entry = stack.at(-1);
                    if (!entry) throw new Error("There are no more changes to " + action + ".");
                    if (entry.series && entry.series !== values.get("analysis_series")) {
                        throw new Error("Switch back to " + entry.label + " in Fit to " + action + " this edit.");
                    }
                    column = entry.column;
                    for (const [key, previous] of entry.before) {
                        if (JSON.stringify(values.getAll(key)) !== JSON.stringify(entry.after.get(key))) {
                            throw new Error("A setting changed since this edit. Ask for a new change instead.");
                        }
                        keys.add(key);
                        values.delete(key);
                        for (const value of previous) values.append(key, value);
                    }
                } else {
                    const stage = {params:values, action, keys};
                    form.dispatchEvent(new CustomEvent("figurecheck-stage-series", {detail:stage}));
                    if (stage.error) throw new Error(stage.error);
                    if (["x_col", "y_col", "group_col"].some(k => k in action && action[k] !== values.get(k))) {
                        for (const key of ["series_visibility_present", "visible_series", "x_range_min",
                            "x_range_max", "y_range_min", "y_range_max", "x_cols", "y_cols", "analysis_series"]) {
                            keys.add(key);
                            if (!["x_cols", "y_cols", "analysis_series"].includes(key)) values.delete(key);
                        }
                        if ("group_col" in action && action.group_col !== values.get("group_col")) {
                            for (const key of ["group_label", "group_values", "group_names", "facet_by_group"]) {
                                keys.add(key); values.delete(key);
                            }
                        }
                    }
                    if (exclude.length) {
                        keys.add("excluded_fit_rows");
                        for (const row of exclude) {
                            if (!values.getAll("excluded_fit_rows").includes(row)) values.append("excluded_fit_rows", row);
                        }
                    }
                    if (Array.isArray(action.y_cols)) {
                        for (const key of ["y_range_min", "y_range_max", "series_visibility_present", "analysis_series",
                            ...Array.from(values.keys()).filter(k => k.startsWith("yerr_for:"))]) {
                            keys.add(key);
                        }
                        values.delete("y_range_min");
                        values.delete("y_range_max");
                        values.set("series_visibility_present", "1");
                    }
                    for (const [key, value] of Object.entries(action)) {
                        if (key === "y_cols" || key === "visible_series") {
                            if (!Array.isArray(value) || !value.every(item => typeof item === "string")) {
                                throw new Error("Invalid series selection.");
                            }
                            keys.add(key);
                            values.delete(key);
                            for (const item of value) values.append(key, item);
                            continue;
                        }
                        if (key.startsWith("yerr_for:") && typeof value === "string") {
                            if (!values.getAll("y_cols").includes(key.slice(9)) ||
                                (value && !Array.from(inputs("yerr_col")[0].options).some(o => o.value === value))) {
                                throw new Error("Choose a plotted series and a valid uncertainty column.");
                            }
                            keys.add(key);
                            values.set(key, value);
                            continue;
                        }
                        if (key === "analysis_series") {
                            if (!keys.has(key) || values.get(key) !== value) throw new Error("Check the target series.");
                            continue;
                        }
                        if (!graphFields.has(key) || typeof value !== "string") throw new Error("Unsupported change.");
                        const control = inputs(key)[0];
                        const addedAxis = column && key.endsWith("_col") && value === column.request.name;
                        const category = key === "x_col" && barChart(action.graph_type || chartType.value) && chartColumns().all.includes(value);
                        if (!control || (!addedAxis && !category && control.options && !Array.from(control.options).some(o => o.value === value))) {
                            throw new Error("That option isn't available for this graph.");
                        }
                        keys.add(key);
                        if (control.type === "checkbox") {
                            if (value === "true") values.set(key, control.value);
                            else values.delete(key);
                        } else values.set(key, value);
                    }
                }
                const removing = action === "undo" && !!column;
                if (column) {
                    if (removing && ["x_col","y_col","x_cols","y_cols","yerr_col","xerr_col","group_col","x_calc_col","y_calc_col",
                        ...Array.from(values.keys()).filter(k => k.startsWith("yerr_for:"))]
                        .some(key => values.getAll(key).includes(column.request.name))) {
                        throw new Error("That column is in use. Undo stopped to protect the current graph.");
                    }
                    calculationParams(values, column, removing);
                }
                if (previewOnly) values.set("preview_only", "1");
                const {result, image} = await renderPreview(values, signal);
                if (stale()) throw new Error("The plot changed. Try again.");
                if (expected.some(name => !result.plotted?.includes(name))) {
                    throw new Error("Some series have no visible points. Check your ranges and series selections.");
                }
                if (!restoring) {
                    const rendered = new URLSearchParams(result.query);
                    for (const [key, value] of Object.entries(action)) {
                        if (key === "analysis_series") {
                            const target = JSON.stringify([rendered.get("analysis_y_col"), rendered.get("analysis_group") || null]);
                            if (target !== value) throw new Error("The fit would affect a different series.");
                            continue;
                        }
                        if (key === "y_cols" && keys.has("plot_code") &&
                            JSON.stringify(value) !== JSON.stringify(rendered.getAll(key))) {
                            throw new Error("Use distinct Y columns from the current table.");
                        }
                        if (Array.isArray(value) || key === "guides") continue;
                        const control = graphFields.has(key) ? inputs(key)[0] : null;
                        const actual = rendered.get(key) ?? "";
                        const matches = control?.type === "checkbox" ? rendered.has(key) === (value === "true")
                            : ["range", "number"].includes(control?.type) || key.includes("_range_")
                            ? (key === "histogram_bins" && value === "" ? !actual : actual !== "" && Number(actual) === Number(value))
                            : control?.type === "color" ? actual.toLowerCase() === value.toLowerCase()
                            : actual === value;
                        if (!matches) throw new Error("The preview did not keep the requested " +
                            key.replaceAll("_", " ") + ". Check the series and settings.");
                    }
                }
                if ((keys.has("fit_model") || keys.has("excluded_fit_rows")) && values.get("fit_model") !== "None" && !result.copy) {
                    throw new Error("That fit could not be calculated with these values.");
                }
                if (previewOnly) return {preview:image.src, python:signal => {
                    const script = new URLSearchParams(values);
                    script.set("editor_action", "python");
                    return editorRequest(script, signal);
                }};
                if (column) {
                    const token = await window.figurecheckCells.changeColumn(column, removing);
                    column = {...column, token};
                }
                if (keys.has("graph_type")) {
                    assignControl(chartType, values.get("graph_type"));
                    updateCategoryOptions(false);
                }
                for (const key of keys) {
                    if (!graphFields.has(key) && !["group_label", "group_names", "facet_by_group"].includes(key)) continue;
                    for (const control of inputs(key)) {
                        if (key === "fit_color") {
                            control.dataset.autoColor = values.get(key) ? "0" : "1";
                            control.value = values.get(key) || values.get("data_color");
                        } else if (control.type === "checkbox") control.checked = values.has(key);
                        else if (values.has(key)) control.value = values.get(key);
                        else if (key === "data_colors") control.value = "[]";
                        else if (key === "group_names") control.value = "[]";
                        else if (key === "group_label" || key === "gradient_mode" || key === "plot_code") control.value = "";
                        control.dispatchEvent(new Event("change"));
                    }
                }
                syncFitComplexityControl();
                syncAxisMath(false);
                applyPreview(result, image);
                ++updateRevision;
                if (restoring) stack.pop();
                else forward.length = 0;
                const target = action === "undo" ? forward : back;
                const after = figureValues();
                const series = fitKeys.some(key => keys.has(key)) ? after.get("analysis_series") : null;
                const label = document.getElementById("fit-series")?.selectedOptions[0]?.text || "the previous series";
                target.push({before:snapshot(initial, keys), after:snapshot(after, keys), column, series, label});
                if (target.length > 20) target.shift();
                previewStatus("");
                showTools(false);
                const livePane = openWorkspacePanes.find(name => workspacePaneKind(name) === "figure" && !readFrozenFigure(name));
                if (!livePane && openWorkspacePanes.length < 4) {
                    const fresh = ["figure", "figure-2", "figure-3", "figure-4"].find(name => !readFrozenFigure(name));
                    if (fresh) {
                        const others = openWorkspacePanes.length > 1 && !phoneLayout.matches ? openWorkspacePanes : [];
                        renderWorkspacePanes([fresh, ...others], fresh, true);
                    }
                }
                return {...history(), plotted:result.plotted};
            },
        };
    }

    // At most one render runs at a time. Intermediate edits collapse into the newest revision.
    async function refreshFigure(revision, message) {
        if (!updatePending || revision !== updateRevision || editingFigure()) return;
        if (rendering) { queued = true; return; }
        rendering = true;
        const controller = new AbortController();
        const timeout = window.setTimeout(() => controller.abort(), 45000);
        try {
            if (window.figurecheckSaveTableOnly && !await window.figurecheckSaveTableOnly()) {
                if (revision === updateRevision) {
                    updatePending = false;
                    showTools(false);
                    activateWorkspaceTab("data");
                }
                return;
            }
            if (revision !== updateRevision || editingFigure()) return;
            updatePending = false;
            previewStatus(message || "Updating figure...");
            const {result, image} = await renderPreview(figureValues(), controller.signal);
            if (revision !== updateRevision) return;
            if (editingFigure()) { updatePending = true; return; }
            applyPreview(result, image);
            previewStatus("");
        } catch (error) {
            if (revision === updateRevision) {
                form.dataset.chartError = error.message || "Could not refresh.";
                previewStatus(form.dataset.chartError + (form.dataset.hasPoints === "1" ? " Showing the previous figure." : ""), true);
            }
        } finally {
            window.clearTimeout(timeout);
            rendering = false;
            if (updatePending) previewStatus("");
            if (queued) { queued = false; refreshFigure(updateRevision); }
        }
    }

    function scheduleSubmit(message) {
        if (!form) return;
        updatePending = true;
        queued = false;
        const revision = ++updateRevision;
        window.clearTimeout(submitTimer);
        // Coalesce bursts of committed controls; typing is gated separately by editingFigure.
        submitTimer = window.setTimeout(() => {
            submitTimer = null;
            refreshFigure(revision, message);
        }, 90);
    }

    function resumePreview() {
        if (updatePending && !submitTimer && !queued && !body.classList.contains("modal-open")) {
            scheduleSubmit();
        }
    }

    function setupAxisRanges() {
        document.querySelectorAll("[data-axis-range]").forEach(function (control) {
            const minimum = Number(control.dataset.rangeMin);
            const maximum = Number(control.dataset.rangeMax);
            const logarithmic = control.dataset.rangeLog === "true";
            const lowerHandle = control.querySelector("[data-range-handle='lower']");
            const upperHandle = control.querySelector("[data-range-handle='upper']");
            const lowerInput = control.querySelector("[data-range-bound='lower']");
            const upperInput = control.querySelector("[data-range-bound='upper']");
            const track = control.querySelector(".dual-range");
            if (!lowerHandle || !upperHandle || !lowerInput || !upperInput || !track) return;

            control.addEventListener("input", function () {
                control.dataset.rangeAuto = "false";
            });

            function valueFromPosition(position) {
                const ratio = Number(position) / 1000;
                if (logarithmic) {
                    const low = Math.log10(minimum);
                    return 10 ** (low + ratio * (Math.log10(maximum) - low));
                }
                return minimum + ratio * (maximum - minimum);
            }

            function positionFromValue(value) {
                const bounded = Math.min(maximum, Math.max(minimum, Number(value)));
                if (logarithmic) {
                    return 1000 * (Math.log10(bounded) - Math.log10(minimum)) /
                        (Math.log10(maximum) - Math.log10(minimum));
                }
                return 1000 * (bounded - minimum) / (maximum - minimum);
            }

            function formatValue(value) {
                return Number(value.toPrecision(8)).toString();
            }

            function paintTrack() {
                track.style.setProperty("--range-start", (Number(lowerHandle.value) / 10) + "%");
                track.style.setProperty("--range-end", (Number(upperHandle.value) / 10) + "%");
                lowerHandle.setAttribute("aria-valuetext", lowerInput.value);
                upperHandle.setAttribute("aria-valuetext", upperInput.value);
            }

            lowerHandle.addEventListener("input", function () {
                lowerHandle.value = String(Math.min(Number(lowerHandle.value), Number(upperHandle.value) - 1));
                lowerInput.value = formatValue(valueFromPosition(lowerHandle.value));
                paintTrack();
            });
            upperHandle.addEventListener("input", function () {
                upperHandle.value = String(Math.max(Number(upperHandle.value), Number(lowerHandle.value) + 1));
                upperInput.value = formatValue(valueFromPosition(upperHandle.value));
                paintTrack();
            });
            [lowerHandle, upperHandle].forEach(function (handle) {
                handle.addEventListener("change", function () { scheduleSubmit("Updating visible range..."); });
            });

            function syncTypedBounds() {
                const lower = lowerInput.valueAsNumber;
                const upper = upperInput.valueAsNumber;
                if (!Number.isFinite(lower) || !Number.isFinite(upper)) return;
                const validLower = logarithmic && lower <= 0 ? minimum : lower;
                const validUpper = logarithmic && upper <= 0 ? maximum : upper;
                lowerHandle.value = String(Math.min(positionFromValue(validLower), positionFromValue(validUpper)));
                upperHandle.value = String(Math.max(positionFromValue(validLower), positionFromValue(validUpper)));
                paintTrack();
            }
            lowerInput.addEventListener("input", syncTypedBounds);
            upperInput.addEventListener("input", syncTypedBounds);
            paintTrack();
        });
    }

    function syncFitComplexityControl() {
        if (!form) return;
        const fitModel = form.querySelector("select[name='fit_model']");
        const complexity = form.querySelector("[data-fit-complexity]");
        const splineOptions = form.querySelector("[data-spline-options]");
        const manualOptions = form.querySelector("[data-manual-function-options]");
        const pointToggle = form.querySelector("[data-fit-point-toggle]");
        const pointCheckbox = form.querySelector("input[name='force_fit_point']");
        const pointOptions = form.querySelector("[data-fit-point-options]");
        const slopeToggle = form.querySelector("[data-fit-slope-toggle]");
        const slopeCheckbox = form.querySelector("input[name='force_fit_slope']");
        const slopeOptions = form.querySelector("[data-fit-slope-options]");
        const label = complexity?.querySelector("[data-fit-complexity-label]");
        if (!fitModel || !complexity) return;
        const guide = document.getElementById("fit-guide");
        const purpose = {
            "None":"Choose Linear for a straight line or Polynomial, degree 2, for a simple bend.",
            "Linear":"A straight line. Its slope tells you how much Y changes for each extra unit of X.",
            "Polynomial":"Degree 2 gives a quadratic with one bend. Higher degrees allow more turns.",
            "Exponential":"Growth or decay by a constant factor over equal X steps.",
            "Logarithmic":"Equal ratios in positive X produce equal changes in Y.",
            "Log-log linear":"A straight line on log-log axes. X and Y must be positive. The slope is the power.",
            "Power":"Y changes with a power of X. For example, doubling X quadruples Y when the power is 2.",
            "Gaussian":"One bell-shaped peak. Its center locates the peak and its width describes the spread.",
            "Sine":"A repeating wave with one period, like a steady oscillation.",
            "Fourier":"A repeating pattern made of several waves. Start with a few terms.",
            "Cubic spline":"Smooth sections joined into one curve. Useful when the shape changes along X.",
            "Manual function":"Draw a known equation. Its numbers stay fixed. Choose Custom regression to estimate them.",
            "Custom regression":"Fit an equation you choose. FigureCheck estimates the unknown numbers from these points."
        }[fitModel.value];
        const series = form.querySelector("#fit-series");
        for (const selector of form.querySelectorAll("select[name=analysis_series]"))
            selector.closest(".field-row").hidden = selector.options.length < 2;
        form.querySelector("[data-compare-help]").hidden = series.options.length >= 2;
        form.querySelector("[data-compare-series]").hidden = series.options.length < 2;
        form.querySelector("[data-stats-page=compare] [data-part=comparison]").hidden = series.options.length < 2;
        form.querySelector("[data-has-fit]").hidden = fitModel.value === "None";
        form.querySelector(".fit-diagnostics").hidden = !["Polynomial", "Fourier"].includes(fitModel.value);
        document.getElementById("fit-purpose").textContent = (series?.options.length > 1 && series.selectedOptions.length ?
            "Only " + series.selectedOptions[0].textContent + " changes. " : "") + (purpose || "");
        const degree = complexity.querySelector("[name=degree]");
        degree.min = fitModel.value === "Polynomial" ? "2" : "1";
        if (fitModel.value === "Polynomial" && degree.value === "1") degree.value = "2";
        if (guide) {
            const slug = {
                "Linear": "linear-fit-slope", "Fourier": "fourier-curve-fitting-periodic-data",
                "Cubic spline": "cubic-spline-curve-fitting", "Manual function": "manual-function",
                "Log-log linear": "log-log-fit", "Logarithmic": "logarithmic-fit",
                "Power": "exponential-vs-power-law-fit", "Exponential": "exponential-vs-power-law-fit",
                "Gaussian": "gaussian-peak", "Sine": "sine-period",
            }[fitModel.value];
            guide.href = "/tutorial/" + (slug || "choosing-a-curve-fit") + "#watch";
            guide.textContent = "Watch: " + (slug ? fitModel.value + " fit" : "Choose a fit");
            if (fitModel.value === "Custom regression") {
                guide.textContent = "Worked example: nonlinear regression";
                guide.href = "/science/custom-nonlinear-regression";
            }
        }
        const applicable = fitModel.value === "Polynomial" || fitModel.value === "Fourier";
        complexity.hidden = !applicable;
        if (splineOptions) splineOptions.hidden = fitModel.value !== "Cubic spline";
        if (manualOptions) manualOptions.hidden = fitModel.value !== "Manual function";
        const constraintAvailable = !["None", "Custom regression"].includes(fitModel.value);
        if (pointToggle) pointToggle.hidden = !constraintAvailable;
        if (pointOptions) pointOptions.hidden = !constraintAvailable || !pointCheckbox?.checked;
        const slopeAvailable = pointCheckbox?.checked && ["Linear", "Polynomial", "Fourier", "Cubic spline"].includes(fitModel.value);
        if (slopeToggle) slopeToggle.hidden = !slopeAvailable;
        if (slopeOptions) slopeOptions.hidden = !slopeAvailable || !slopeCheckbox?.checked;
        if (label) {
            label.textContent = fitModel.value === "Fourier"
                ? complexity.dataset.fourierLabel
                : complexity.dataset.polynomialLabel;
        }
    }

    setupAxisRanges();
    syncFitComplexityControl();

    function syncExportFormat() {
        const picker = document.getElementById("download-format");
        if (!picker) return;
        const value = form.querySelector("[name=export_format]").value;
        if (picker.value !== value) {
            picker.value = value;
            picker.dispatchEvent(new Event("input", {bubbles:true}));
        }
        document.getElementById("format-hint").textContent = ({
            PNG:"A sharp image for slides, reports and the web.",
            PDF:"A scalable figure for printing or publication.",
            SVG:"Editable vector artwork for a design program.",
            JPEG:"A compressed image for smaller files. Fine lines may look softer.",
        })[value] || "";
    }
    document.getElementById("download-format")?.addEventListener("change", event => {
        const setting = form.querySelector("[name=export_format]");
        setting.value = event.target.value;
        setting.dispatchEvent(new Event("input", {bubbles:true}));
        setting.dispatchEvent(new Event("change", {bubbles:true}));
    });
    syncExportFormat();

    document.querySelectorAll(".tab-button").forEach(function (button) {
        button.addEventListener("click", function () {
            activateControlTab(button.dataset.tab);
            if (button.dataset.tab !== "data" && !phoneLayout.matches && openWorkspacePanes.length === 1 && focusedWorkspacePane === "data")
                form.querySelector("[data-workspace-tab=figure]").click();
        });
    });
    document.querySelectorAll(".workspace-tab").forEach(function (button) {
        button.addEventListener("click", function () {
            showTools(false);
            const name = button.dataset.workspaceTab;
            const matchingPane = openWorkspacePanes.find(function (pane) {
                return workspacePaneKind(pane) === name;
            });
            if (phoneLayout.matches && phoneNav) {
                // Show just the focused pane on phones without discarding other open panes.
                const target = workspacePaneKind(focusedWorkspacePane) === name ? focusedWorkspacePane : matchingPane || name;
                const panes = matchingPane ? openWorkspacePanes :
                    openWorkspacePanes.length > 1 && openWorkspacePanes.length < 4 ? [...openWorkspacePanes, name] : [name];
                renderWorkspacePanes(panes, target, true);
                if (name !== "data" && window.figurecheckCommitTable) {
                    window.figurecheckCommitTable(target, true).then(saved => {
                        if (!saved) activateWorkspaceTab("data");
                    });
                }
                return;
            }
            if (openWorkspacePanes.length > 1) {
                if (matchingPane) {
                    renderWorkspacePanes(openWorkspacePanes, matchingPane, true);
                    if (name !== "data" && typeof window.figurecheckCommitTable === "function") {
                        window.figurecheckCommitTable(name, true);
                    }
                } else {
                    addWorkspacePane(name);
                }
                return;
            }
            if (matchingPane) {
                renderWorkspacePanes(openWorkspacePanes, matchingPane, true);
                return;
            }
            if (name !== "data" && typeof window.figurecheckCommitTable === "function") {
                renderWorkspacePanes([name], name, true);
                window.figurecheckCommitTable(name, true).then(function (committed) {
                    if (!committed) activateWorkspaceTab("data");
                });
                return;
            }
            activateWorkspaceTab(name);
        });
    });
    document.querySelectorAll("[data-open-workspace]").forEach(function (button) {
        button.addEventListener("click", function () {
            showWorkspacePanel(button.dataset.openWorkspace);
            document.querySelector(".workspace-tab[data-workspace-tab='" + button.dataset.openWorkspace + "']")?.click();
            if (button.hasAttribute("data-start-entry")) {
                form.querySelector("[data-sheet-cell]")?.focus();
            }
        });
    });
    document.getElementById("workspace-add-pane")?.addEventListener("click", openWorkspacePaneDialog);
    document.getElementById("workspace-pane-dialog-close")?.addEventListener("click", closeWorkspacePaneDialog);
    document.getElementById("workspace-pane-dialog")?.addEventListener("click", function (event) {
        if (event.target === event.currentTarget) closeWorkspacePaneDialog();
    });
    document.querySelectorAll("[data-add-workspace-pane]").forEach(function (button) {
        button.addEventListener("click", function () { addWorkspacePane(button.dataset.addWorkspacePane); });
    });
    document.querySelectorAll("[data-close-workspace-pane]").forEach(function (button) {
        button.addEventListener("click", function () { closeWorkspacePane(button.dataset.closeWorkspacePane); });
    });
    const figureTab = document.querySelector(".workspace-tab[data-workspace-tab='figure']");
    document.querySelector("[data-plot-menu]")?.addEventListener("click", openFigureContextMenu);
    figureTab?.addEventListener("contextmenu", openFigureContextMenu);
    figureTab?.addEventListener("keydown", function (event) {
        if (event.key === "ContextMenu" || (event.shiftKey && event.key === "F10")) openFigureContextMenu(event);
    });
    document.querySelectorAll(".figure-workspace .workspace-pane-header").forEach(function (header) {
        header.addEventListener("contextmenu", openFigureContextMenu);
    });
    document.querySelectorAll("[data-figure-action]").forEach(function (button) {
        button.addEventListener("click", function () {
            const action = button.dataset.figureAction;
            if (action === "freeze") freezeCurrentFigure(contextFigurePane);
            if (action === "revert") revertToFrozenFigure(contextFigurePane);
            if (action === "follow") followCurrentFigureSettings(contextFigurePane);
        });
    });
    document.addEventListener("pointerdown", function (event) {
        const menu = document.getElementById("figure-context-menu");
        if (menu && !menu.hidden && !menu.contains(event.target) && event.target !== figureTab) closeFigureContextMenu();
    });
    document.addEventListener("keydown", function (event) {
        if (event.key !== "Tab" && event.key !== "Escape") return;
        if (event.defaultPrevented || document.querySelector("[data-glass-popup]")) return;
        if (event.key === "Tab" && body.classList.contains("modal-open")) {
            const openDialog = Array.from(document.querySelectorAll('[role="dialog"]')).find(item => item.getClientRects().length);
            const controls = openDialog && Array.from(openDialog.querySelectorAll("a[href],button:enabled,input:enabled"))
                .filter(item => item.tabIndex >= 0 && item.getClientRects().length);
            if (controls?.length) {
                const first = controls[0], last = controls[controls.length - 1];
                if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
                if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
            }
        }
        if (event.key !== "Escape" || document.activeElement?.matches("input,textarea")) return;
        if (!body.classList.contains("modal-open") && document.querySelector(".settings-page.active")) closeSettings();
        closeFigureContextMenu();
        if (!document.getElementById("workspace-pane-dialog")?.hidden) closeWorkspacePaneDialog();
    });
    document.getElementById("settings-button")?.addEventListener("click", openSettings);
    document.getElementById("settings-back")?.addEventListener("click", closeSettings);

    document.querySelectorAll(".stats-subtab").forEach(function (button) {
        button.addEventListener("click", function () {
            const name = button.dataset.statsTab;
            document.querySelectorAll(".stats-subtab").forEach(function (item) { item.classList.toggle("active", item === button); });
            document.querySelectorAll(".stats-subpage").forEach(function (page) { page.classList.toggle("active", page.dataset.statsPage === name); });
            try { sessionStorage.setItem("figurecheck-stats-tab", name); } catch (_) {}
        });
    });

    if (form) {
        form.querySelectorAll(".field-row").forEach(function (row) {
            const label = row.querySelector(":scope > label");
            const control = row.querySelector("input[type='number'], input[type='color'], input[type='range']");
            if (!label || !control?.name) return;
            if (!control.id) control.id = "field-" + control.name;
            label.htmlFor = control.id;
        });
        form.addEventListener("focusout", resumePreview);
        new MutationObserver(resumePreview).observe(body, { attributes: true, attributeFilter: ["class"] });
        form.addEventListener("keydown", function (event) {
            const target = event.target;
            if (
                event.key === "Enter"
                && !event.defaultPrevented && !event.isComposing
                && target instanceof HTMLInputElement
                && target.dataset.noAuto !== "true" && !target.closest(".fc-react-owned")
                && target.matches("input[type='text'], input[type='number']")
            ) {
                event.preventDefault();
                target.blur();
            }
        });
        form.addEventListener("change", function (event) {
            const target = event.target;
            if (!(target instanceof HTMLElement) || target.dataset.noAuto === "true" || target.closest(".fc-react-owned")) return;
            if (target.name === "histogram_bins" && target.value !== "") {
                target.value = String(Math.min(100,Math.max(1,Math.round(Number(target.value)))));
            }
            // A name chosen for X is a category, not a numeric measurement.
            if (target.name === "x_col" && chartType && form.dataset.numeric && chartLayout(chartType.value) === "xy" &&
                !chartColumns().numeric.includes(target.value)) {
                assignControl(chartType, "Column");
            }
            if (target === chartType || target.name === "histogram_percent") {
                if (target === chartType) {
                    updateCategoryOptions(barChart(chartType.value) && form.dataset.chartLayout !== "bars");
                    const x = form.elements.namedItem("x_col"), y = form.elements.namedItem("y_col");
                    const {numeric} = chartColumns();
                    if (chartLayout(chartType.value) === "xy" && (x.value === y.value || !numeric.includes(x.value))) {
                        const other = numeric.find(name => name !== y.value && !errorHints.columns.includes(name));
                        if (!other) {
                            assignControl(chartType, form.dataset.chartKind);
                            assignControl(styleType, form.dataset.chartKind);
                            updateCategoryOptions(true);
                            previewStatus("Add another numeric column in Data table to plot X against Y.",true);
                            return;
                        }
                        assignControl(x,other);
                    }
                    syncAxisMath(false);
                }
                syncChartType(true);
            }
            if (target.matches("select[name='x_col'], select[name='y_col'], select[name='group_col'], select[name='analysis_series'], input[name='x_cols'], input[name='y_cols'], input[name='visible_series'], select[name$='_transform'], select[name$='_calc_op'], select[name$='_calc_col']")) {
                const axis = target.closest("[data-axis-math]")?.dataset.axisMath;
                if (axis && target.name.endsWith("_calc_op") && target.value === "None") {
                    const second = form.querySelector("[name=" + axis + "_calc_col]");
                    second.value = "";
                    second.dispatchEvent(new Event("input", {bubbles:true}));
                }
                syncAxisMath(true);
                syncChartType(true);
                if (target.name !== "analysis_series" && target.name !== "visible_series") matchErrorColumns();
                if (target.name.endsWith("_calc_op") && target.value !== "None" &&
                    !form.querySelector("[name=" + axis + "_calc_col]").value) return;
                resetAxisRanges();
            }
            if (["x_col", "y_col", "x_cols", "y_cols", "group_col", "group_label", "group_values"].includes(target.name)) {
                const visibility = form.querySelector("[name=series_visibility_present]");
                if (visibility) visibility.disabled = true;
                if (target.name === "group_col") clearGroupLabels();
                syncSeriesEditor();
            }
            if (target.name === "language") {
                ++updateRevision;
                updatePending = false;
                rememberScroll();
                HTMLFormElement.prototype.submit.call(form);
                return;
            }
            if (target.name === "export_format") syncExportFormat();
            if (target.matches("input[name='workspace_mode']")) setMode(target.value);
            if (target.matches("select[name='theme']")) setTheme(target.value);
            if (target.matches("input[name='ui_scale']")) setScale(target.value);
            if (target.matches("select[name='fit_model'], input[name='degree']")) syncFitComplexityControl();
            if (target.matches("input[name='force_fit_point']")) syncFitComplexityControl();
            if (target.matches("input[name='force_fit_slope']")) syncFitComplexityControl();
            if (target.matches("select[name='yerr_col'], select[name='xerr_col'], select[data-error-series]") && target.value) {
                const graphType = form.querySelector("select[name='graph_type']");
                if (graphType && form.dataset.chartLayout === "xy") {
                    assignControl(graphType, "Error bar");
                    syncChartType();
                }
            }
            scheduleSubmit("Updating figure...");
        });
        form.addEventListener("input", function (event) {
            const target = event.target;
            if (!(target instanceof HTMLElement) || target.dataset.noAuto === "true") return;
            if (target.matches("input[name='ui_scale']")) setScale(target.value);
            if (target.matches("input[type='range']")) {
                const output = document.querySelector("[data-range-output='" + target.name + "']");
                if (output) {
                    const value = Number(target.value).toLocaleString(undefined, { maximumSignificantDigits: 6 });
                    output.textContent = target.name === "outlier_iqr_multiplier" ? value + " x IQR" : value;
                }
            }
        });
        // Spreadsheet values are sent separately by POST, never in graph URLs.
        form.addEventListener("formdata", function (event) {
            if (event.formData.get("group_names") === "[]") event.formData.delete("group_names");
            // Display auto bounds in the editor without locking them into future plots.
            form.querySelectorAll("[data-range-auto='true'] [data-range-bound]").forEach(function (input) {
                event.formData.delete(input.name);
            });

        });
        form.addEventListener("submit", function (event) {
            window.clearTimeout(submitTimer);
            updatePending = false;
            updateRevision += 1;
            const submitter = event.submitter;
            if (submitter instanceof HTMLElement && submitter.matches("[data-table-submit]")) {
                showBusy(submitter.dataset.showBusy || "Updating table...");
                return;
            }
            showBusy(submitter instanceof HTMLElement && submitter.dataset.showBusy ? submitter.dataset.showBusy : "Checking figure and fit...");
        });
    }

    document.querySelectorAll("[data-table-name]").forEach(function (field) {
        field.addEventListener("keydown", function (event) {
            if (event.key === "Enter" && !field.matches("[data-sheet-cell], .table-header-input")) event.preventDefault();
        });
    });
    setupSpreadsheet();
    if (form) window.figurecheckStudio = {
        go(tab, selector) {
            closeSettings();
            activateControlTab(tab);
            if (phoneLayout.matches) showTools(true);
            const node = selector ? form.querySelector(selector) : form.querySelector('[data-page="'+tab+'"]');
            if (node?.matches("[data-stats-tab]")) node.click();
            revealSetting(node);
            const row = node?.closest(".field-row,.check-row,.axis-range,.control-section") || node;
            row?.scrollIntoView({block:"center"});
            row?.setAttribute("data-found", "");
            if (row) setTimeout(() => row.removeAttribute("data-found"), 2000);
            (row?.querySelector("input:not(.fc-native-control,[type=hidden]),textarea,select:not(.fc-native-control),button:not([disabled])") || node)?.focus({preventScroll:true});
        },
        closeFigureContextMenu,
        values: figureValues,
        pending: () => rendering || updatePending,
        refresh: scheduleSubmit,
        selectWorkspace: activateWorkspaceTab,
    };

    form?.addEventListener("change", event => {
        if (event.target.matches("[data-outlier-choice]")) updateOutlierRemoveButton();
    });
    updateOutlierRemoveButton();
    document.querySelectorAll("input[data-restore-outlier-choice]").forEach(function (choice) {
        choice.addEventListener("change", updateOutlierRestoreButton);
    });
    updateOutlierRestoreButton();

    document.querySelectorAll("[data-download-link]").forEach(function (link) {
        link.addEventListener("click", function (event) {
            event.preventDefault();
            downloadLink(link, "").catch(() => {}); // The export panel already shows the error.
        });
    });

    async function downloadLink(link, format) {
        const status = document.getElementById("download-status");
        if (link.dataset.downloading === "true") throw new Error("Export already in progress.");
        link.dataset.downloading = "true";
        link.setAttribute("aria-disabled", "true");
        if (status) {
            status.classList.remove("download-error");
            status.textContent = "Preparing " + (link.dataset.downloadName || "download") + "...";
        }
        try {
            if (window.figurecheckSaveTableOnly && !await window.figurecheckSaveTableOnly()) {
                throw new Error("Resolve the spreadsheet error before exporting.");
            }
            if (rendering || updatePending) throw new Error("Finish updating the figure before exporting.");
            if (form.dataset.chartError) throw new Error(form.dataset.chartError);
            const url = new URL(link.href);
            if (format) url.searchParams.set("export_format", format);
            const response = await fetch(url.href, { credentials: "same-origin" });
            const contentType = response.headers.get("Content-Type") || "";
            if (!response.ok || contentType.includes("text/html")) {
                let message = await response.text();
                if (contentType.includes("text/html")) {
                    message = new DOMParser().parseFromString(message, "text/html").body.textContent || "";
                }
                throw new Error(message.trim() || "The server could not create this export.");
            }
            const disposition = response.headers.get("Content-Disposition") || "";
            const filenameMatch = disposition.match(/filename="?([^";]+)"?/i);
            const filename = filenameMatch?.[1] || link.dataset.downloadName || "figurecheck-export";
            const blob = await response.blob();
            const objectUrl = URL.createObjectURL(blob);
            const saveLink = document.createElement("a");
            saveLink.href = objectUrl;
            saveLink.download = filename;
            document.body.appendChild(saveLink);
            saveLink.click();
            if (url.pathname === "/download") {
                window.figurecheckMetric?.("figure_exported");
                form.dispatchEvent(new Event("figurecheck-exported"));
            }
            saveLink.remove();
            window.setTimeout(function () { URL.revokeObjectURL(objectUrl); }, 1000);
            if (status) status.textContent = "Downloaded " + filename + ".";
        } catch (error) {
            if (status) {
                status.classList.add("download-error");
                status.textContent = "Could not export: " + (error instanceof Error ? error.message : String(error));
            }
            throw error;
        } finally {
            delete link.dataset.downloading;
            link.removeAttribute("aria-disabled");
        }
    }

    document.querySelectorAll(".plot-preview").forEach(function (preview) {
        preview.addEventListener("load", hideBusy);
        preview.addEventListener("error", hideBusy);
    });
    document.querySelectorAll("[data-show-busy]").forEach(function (element) {
        element.addEventListener("click", function () { showBusy(element.dataset.showBusy || "Working..."); });
    });

    const savedControl = (function () { try { return sessionStorage.getItem("figurecheck-control-tab"); } catch (_) { return null; } })();
    const requestedControl = document.getElementById("active-tab")?.value;
    activateControlTab(requestedControl || savedControl || "data");
    const savedWorkspace = (function () { try { return sessionStorage.getItem("figurecheck-workspace-tab"); } catch (_) { return null; } })();
    const requestedWorkspace = document.getElementById("active-workspace")?.value;
    const storedWorkspacePanes = readStoredWorkspacePanes();
    if (storedWorkspacePanes.length) {
        renderWorkspacePanes(storedWorkspacePanes, requestedWorkspace || savedWorkspace || storedWorkspacePanes[0], true);
    } else {
        activateWorkspaceTab(requestedWorkspace || savedWorkspace || "figure");
    }
    setupPhoneLayout();
    const savedStats = (function () { try { return sessionStorage.getItem("figurecheck-stats-tab"); } catch (_) { return null; } })();
    const statsButton = Array.from(document.querySelectorAll(".stats-subtab")).find(button => button.dataset.statsTab === savedStats);
    if (statsButton && !statsButton.closest(".simple-mode .pro-tab")) statsButton.click();
    const settingsOpen = (function () { try { return sessionStorage.getItem("figurecheck-settings-open") === "1"; } catch (_) { return false; } })();
    if (settingsOpen) openSettings();

    const themeControl = document.querySelector("select[name='theme']");
    const scaleControl = document.querySelector("input[name='ui_scale']");
    const modeControl = document.querySelector("input[name='workspace_mode']:checked");
    if (themeControl) setTheme(themeControl.value);
    if (scaleControl) setScale(scaleControl.value);
    if (modeControl) setMode(modeControl.value);
    try {
        const saved = JSON.parse(sessionStorage.getItem(scrollKey) || "null");
        sessionStorage.removeItem(scrollKey);
        if (saved && saved.tab === requestedControl && saved.settings === settingsOpen) {
            if (saved.tools) showTools(true);
            requestAnimationFrame(function () {
                document.querySelector(".controls")?.scrollTo(0, saved.top);
            });
        }
    } catch (_) {}
    ["figure", "figure-2", "figure-3", "figure-4"].forEach(syncFrozenFigure);
    setupTutorialTour();

    form?.addEventListener("figurecheck-series-selected", () => {
        delete lastParts.excluded;
        delete lastParts.candidates;
        syncFitComplexityControl();
        updateOutlierRemoveButton();
    });

    document.addEventListener("click", event => {
        const button = event.target.closest("[data-info]");
        if (button) window.alert(button.dataset.info);
    });
    document.querySelectorAll("[data-copy-fit]").forEach(function (button) {
        button.addEventListener("click", async function () {
            const equation = button.dataset.copyFit || "";
            if (!equation) return;
            try {
                await navigator.clipboard.writeText(equation);
                const original = button.textContent;
                button.textContent = "Copied";
                window.setTimeout(function () { button.textContent = original; }, 1200);
            } catch (_) {
                window.prompt("Copy fitted function", equation);
            }
        });
    });

    const referenceInput = document.getElementById("reference-file");
    document.getElementById("reference-button")?.addEventListener("click", function () { referenceInput?.click(); });
    referenceInput?.addEventListener("change", async function () {
        if (!referenceInput.files || !referenceInput.files.length) return;
        showBusy("Opening reference graph...");
        const payload = new FormData();
        payload.append("referencefile", referenceInput.files[0]);
        const sid = document.querySelector("input[name='sid']")?.value || "";
        try {
            payload.append("sid", sid);
            const response = await fetch("/reference", { method: "POST", body: payload });
            if (!response.ok) throw new Error(await response.text());
            window.location.reload();
        } catch (error) {
            hideBusy();
            window.alert("The reference graph could not be opened. " + error);
        }
    });

    document.querySelectorAll(".startup-mode input").forEach(function (radio) {
        radio.addEventListener("change", function () {
            const target = document.getElementById("startup-mode");
            if (target) target.value = radio.value;
            const summary = document.getElementById("mode-summary");
            if (summary) summary.textContent = radio.parentElement.querySelector("strong").textContent;
        });
    });
    document.getElementById("startup-theme")?.addEventListener("change", function (event) { setTheme(event.target.value); });
    const chooser = document.getElementById("file-select");
    chooser?.addEventListener("change", () => {
        const file = chooser.files[0];
        if (!file) return;
        if (/\.figurecheck$/i.test(file.name)) {
            chooser.value="";
            window.figurecheckImport(file);
        } else chooser.form.requestSubmit();
    });
    document.getElementById("upload-form")?.addEventListener("submit", function (event) {
        const blank = event.submitter instanceof HTMLElement && event.submitter.dataset.startBlank === "true";
        showBusy(blank ? "Creating blank table..." : "Opening data file...");
    });
    document.addEventListener("click", function (event) {
        const target = event.target.closest("[data-analytics-event]");
        if (!target || typeof window.gtag !== "function") return;
        window.gtag("event", target.dataset.analyticsEvent, {
            event_category: "engagement",
            event_label: target.dataset.analyticsLabel || window.location.pathname
        });
    });

    window.addEventListener("pageshow", hideBusy);
})();
"""


def page(
    title: str,
    body: str,
    *,
    theme: str = "System",
    ui_scale: int = 100,
    mode: str = "Simple",
    description: str = "Create, review, and export clear scientific graphs with FigureCheck.",
    canonical_path: str | None = None,
    image_path: str | None = None,
    og_type: str = "article",
    robots: str = "index,follow,max-image-preview:large",
    structured_data: dict[str, object] | list[dict[str, object]] | None = None,
    lightweight: bool = False,
) -> str:
    safe_theme = theme.strip().lower() if theme.strip().lower() in {"system", "light", "dark"} else "system"
    safe_scale = max(50, min(200, int(ui_scale)))
    safe_mode = "pro-mode" if mode.strip().casefold() == "pro" else "simple-mode"
    origin = "https://figurecheck.app"
    canonical_url = f"{origin}{canonical_path}" if canonical_path else ""
    image_url = f"{origin}{image_path}" if image_path else ""
    metadata = [
        f'  <meta name="description" content="{escape(description, quote=True)}">',
        f'  <meta name="robots" content="{escape(robots, quote=True)}">',
        '  <meta property="og:site_name" content="FigureCheck">',
        f'  <meta property="og:title" content="{escape(title, quote=True)}">',
        f'  <meta property="og:description" content="{escape(description, quote=True)}">',
        f'  <meta property="og:type" content="{escape(og_type, quote=True)}">',
        '  <meta name="twitter:card" content="summary_large_image">',
    ]
    verification = os.environ.get("FIGURECHECK_GOOGLE_SITE_VERIFICATION", "").strip()
    if verification:
        metadata.append(
            f'  <meta name="google-site-verification" content="{escape(verification, quote=True)}">'
        )
    if canonical_url:
        metadata.extend(
            [
                f'  <link rel="canonical" href="{escape(canonical_url, quote=True)}">',
                f'  <meta property="og:url" content="{escape(canonical_url, quote=True)}">',
            ]
        )
    if image_url:
        metadata.extend(
            [
                f'  <meta property="og:image" content="{escape(image_url, quote=True)}">',
                f'  <meta name="twitter:image" content="{escape(image_url, quote=True)}">',
            ]
        )
    if structured_data is not None:
        encoded = json.dumps(structured_data, ensure_ascii=False, separators=(",", ":"))
        encoded = encoded.replace("</", "<\\/")
        metadata.append(f'  <script type="application/ld+json">{encoded}</script>')
    metadata_html = "\n".join(metadata)
    styles = "" if lightweight else APP_CSS + PERSISTENCE_CSS + GLASS_CSS + SHEET_CSS + PHONE_CSS
    public_style = f'<link rel="stylesheet" href="/static/glass/public.css?v={__version__}">' if lightweight else ""
    if lightweight and canonical_path and canonical_path.startswith("/tutorial/"):
        styles += LESSON_CSS
    offline = os.getenv("FIGURECHECK_OFFLINE") == "1"
    script = private_workspaces.script_tag()
    analytics = "" if offline or not lightweight else GOOGLE_TAG.replace("<script>", script)
    persistence_head = "" if lightweight else persistence_head_html()
    if lightweight and canonical_path == "/" and supabase_browser_config()["url"]:
        persistence_head = persistence_head_html(defer=True)
    editor_css = "" if lightweight else f'<link rel="stylesheet" href="/static/glass/document.css?v={__version__}">'
    if lightweight:
        footer = f'{script}{PUBLIC_JS}</script><script defer src="/static/glass/learning.js?v={__version__}"></script>'
    else:
        footer = f"""{save_manager_html()}
<aside id="release-notice" hidden role="status">
  <span></span><a rel="noopener"></a><button type="button" aria-label="Dismiss update">&times;</button>
</aside>
<script src="/static/glass/updates.js?v={__version__}" data-web="{__version__}" defer></script>
<script src="/static/glass/workbench.js?v={__version__}" data-web="{__version__}" defer></script>
<script src="/static/glass/document.js?v={__version__}" defer></script>
<script src="/static/glass/pane-resize.js?v={__version__}" defer></script>
<script src="/static/glass/pane-tabs.js?v={__version__}&amp;build={__build_timestamp__}" defer></script>
<script src="/static/glass/series-fits.js?v={__version__}" defer></script>
<script src="/static/glass/regression.js?v={__version__}" defer></script>
<script src="/static/glass/workflow.js?v={__version__}" defer></script>
<script src="/static/glass/figures.js?v={__version__}" defer></script>
<div class="busy-overlay" id="busy-overlay" role="status" aria-live="polite">
  <div class="busy-box"><span id="busy-text">Working...</span><div class="busy-line"></div></div>
</div>
{script}{APP_JS}</script>
{script}{PERSISTENCE_JS}</script>"""
    return f"""<!doctype html>
<html lang="en" data-theme="{safe_theme}" style="--ui-scale:{safe_scale / 100:.2f}">
<head>
{analytics}
{THEME_BOOTSTRAP.replace("<script>", script)}
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <link rel="icon" type="image/png" sizes="608x608" href="/favicon.png?v={escape(__version__, quote=True)}">
  <link rel="shortcut icon" type="image/png" href="/favicon.ico?v={escape(__version__, quote=True)}">
  <link rel="apple-touch-icon" href="/favicon.png?v={escape(__version__, quote=True)}">
{metadata_html}
  <title>{escape(title)}</title>
  {public_style}
  <style>{styles}</style>
  <link rel="stylesheet" href="/static/glass/glass.css?v={escape(__version__, quote=True)}">
  <link rel="stylesheet" href="/static/glass/{'learning' if lightweight else 'studio'}.css?v={__version__}">
  {editor_css}
  <link rel="stylesheet" href="/static/glass/guide.css?v={__version__}">
  <script defer src="/static/glass/guide.js?v={__version__}" data-version="{MEDIA_REVISION}"></script>
  <script defer src="/static/glass/glass.js?v={escape(__version__, quote=True)}"></script>
  {persistence_head}
</head>
<body class="{safe_mode}"{' data-offline' if offline else ''}{' data-ai-help' if help_chat.enabled() else ''}>
{body}
{footer}
</body>
</html>"""


def site_header(active: str = "") -> str:
    """One predictable route back to the app and learning library."""
    links = (("tutorial", "Video tutorials"), ("science", "Science guides"), ("tools", "Free tools"), ("about", "About"))
    nav = "".join(
        f'<a href="/{path}"' + (' aria-current="page"' if active == path else "") + f'>{label}</a>'
        for path, label in links
    )
    account = (
        '<a class="mast-account" href="/app?signin=account">Sign in</a>'
        if active == "home" and supabase_browser_config()["url"] else ""
    )
    opening = (
        '<button type="button" id="startup-saves-button" class="site-open" aria-label="Open saved work"><span data-phone-icon="saved"></span><span class="saved-long">Open saved work</span><span class="saved-compact">Saves</span></button>'
        if active == "app" else
        '<a class="site-open" href="/app" data-analytics-event="open_app">Open app <span data-phone-icon="arrow"></span></a>'
    )
    return f"""
    <header class="site-mast">
      <a class="brand-title" href="/" title="Return to FigureCheck home" aria-label="Return to FigureCheck home"><img class="brand-mark" src="/favicon.png?v={__version__}" alt="" aria-hidden="true">FigureCheck</a>
      <nav id="site-links" aria-label="Main">{nav}</nav>
      <div class="mast-actions">
        <a href="/tutorial" class="mast-help" data-help-chat aria-label="Help chat" title="Help chat" data-phone-icon="tutorials"></a>
        {account}
        {opening}
        <button type="button" class="mast-menu" aria-label="Navigation" aria-expanded="false" aria-controls="site-links" data-phone-icon="menu"></button>
      </div>
    </header>"""


def _document_menus() -> str:
    groups = {
        "File": (("new", "New spreadsheet"), ("upload", "Open a file"), ("saved", "Saved projects"),
                 ("rename", "Rename"), ("download", "Download project"), ("export", "Export chart")),
        "Edit": (("undo", "Undo"), ("redo", "Redo"), ("find", "Find in table"),
                 ("sheet", "Sort or edit rows and columns")),
        "Insert": (("chart", "Chart"), ("function", "Function"), ("row", "Row"), ("column", "Column")),
        "View": (("table", "Data table"), ("figure", "Figure"), ("editor", "Chart editor"),
                 ("code", "Code editor"),
                 ("split", "Split view"), ("collapse", "Hide top bar"), ("preferences", "Settings")),
        "Help": (("search", "Find a tool"), ("watch", "Watch a quick lesson"),
                 ("tutorials", "All tutorials"), ("help", "Ask FigureCheck"), ("report", "Report a problem")),
    }
    shortcuts = {"undo": "Ctrl+Z", "redo": "Ctrl+Y", "find": "Ctrl+F", "search": "Alt+/"}
    menus = []
    for section, items in groups.items():
        choices = "".join(
            f'<button type="button" data-command="{key}" role="menuitem" tabindex="-1">'
            f'<span data-phone-icon="{key}"></span>{label}<kbd>{shortcuts.get(key, "")}</kbd></button>'
            for key, label in items
        )
        menus.append(
            f'<button type="button" data-menu="{section}" aria-haspopup="menu" aria-expanded="false" '
            f'aria-controls="menu-{section}">{section}</button>'
            f'<div id="menu-{section}" class="doc-menu" role="menu" aria-label="{section}" hidden>{choices}</div>'
        )
    return "".join(menus)


def brand_row(
    settings_label: str = "Open settings",
    tutorial_label: str = "Open tutorials",
    extra_html: str = "",
    project_name: str = "Untitled table",
) -> str:
    name = escape(project_name.strip()[:120] or "Untitled table", quote=True)
    online = help_chat.enabled()
    return f"""
<header class="document-bar" id="document-bar">
  <a class="brand-title" href="/" title="Return to FigureCheck home" aria-label="Return to FigureCheck home"><img class="brand-mark" src="/favicon.png?v={escape(__version__, quote=True)}" alt="" aria-hidden="true"><span>FigureCheck</span></a>
  <div class="document-info">
    <div class="document-title">
      <input type="text" data-no-auto="true" id="project-title" maxlength="120" value="{name}"
             aria-label="Project name" title="Rename project" autocomplete="off" spellcheck="false">
      <span class="autosave-state" id="autosave-state" role="status">Saving locally</span>
    </div>
    <nav class="document-menus" aria-label="Project menu">{_document_menus()}</nav>
  </div>
  <div id="graph-progress"></div>
  <div id="control-search" role="search">
    <span data-phone-icon="search"></span>
    <input type="search" placeholder="Find a tool" aria-label="Find a setting or tutorial" data-no-auto="true" autocomplete="off" aria-controls="control-hits">
    <kbd>Alt+/</kbd>
    <div id="control-hits"></div>
  </div>
  <div class="document-actions">
    {extra_html}
    <button type="button" class="plain-action" id="saves-button" title="Saved projects" aria-label="Saves"><span data-phone-icon="saved"></span><span>Saves</span></button>
    <button type="button" class="plain-action doc-lessons" data-help-videos title="Video tutorials" aria-label="Video tutorials" data-phone-icon="tutorials"></button>
    <button type="button" class="plain-action" id="settings-button" title="{escape(settings_label)}" aria-label="{escape(settings_label)}" data-phone-icon="preferences"></button>
    <button type="button" class="plain-action doc-assist" data-help-chat title="Help chat &amp; {escape(tutorial_label)}">
      <span data-phone-icon="{'sparkles' if online else 'help'}"></span>{'Ask AI' if online else 'Get help'}</button>
    <button type="button" class="plain-action doc-export" data-doc-export title="Export chart" aria-label="Export chart">
      <span data-phone-icon="download"></span><span>Export</span></button>
    <button type="button" class="plain-action" data-toggle-navbar title="Hide top bar" aria-label="Hide top bar"
        aria-controls="document-bar" aria-expanded="true" data-phone-icon="contract"></button>
  </div>
</header>"""


def build_label() -> str:
    return f"v{escape(__version__)} ({escape(__build_timestamp__)})"
