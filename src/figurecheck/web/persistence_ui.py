from __future__ import annotations

import json
import os
import re

from figurecheck import __version__
from figurecheck.web.deployment import PRODUCTION_PROJECT, staging
from figurecheck.web.private_workspaces import script_tag


SUPABASE_SDK = f"/static/glass/cloud.js?v={__version__}"


def supabase_browser_config() -> dict[str, str]:
    url = os.getenv("FIGURECHECK_SUPABASE_URL", "").strip().rstrip("/")
    key = os.getenv("FIGURECHECK_SUPABASE_PUBLISHABLE_KEY", "").strip()
    if os.getenv("FIGURECHECK_OFFLINE") == "1" or not re.fullmatch(r"https://[a-z0-9-]+\.supabase\.co", url):
        return {"url": "", "publishableKey": ""}
    if staging() and url == f"https://{PRODUCTION_PROJECT}.supabase.co":
        return {"url": "", "publishableKey": ""}
    if not re.fullmatch(r"sb_publishable_[A-Za-z0-9_-]+", key):
        return {"url": "", "publishableKey": ""}
    return {"url": url, "publishableKey": key}


def persistence_head_html(*, defer: bool = False) -> str:
    config = supabase_browser_config()
    config_json = json.dumps(config, ensure_ascii=True).replace("</", "<\\/")
    sdk = f'<script{" defer" if defer else ""} src="{SUPABASE_SDK}"></script>' if config["url"] else ""
    return f"{sdk}{script_tag()}window.FIGURECHECK_SUPABASE={config_json};</script>"


def save_manager_html() -> str:
    offline = os.getenv("FIGURECHECK_OFFLINE") == "1"
    sign_in = '<button class="button compact" id="google-sign-in-button" type="button">Sign in with Google</button>'
    if staging() and supabase_browser_config()["url"]:
        sign_in = """
      <label id="dev-email-label">Test account email
        <input type="email" id="dev-sign-in-email" autocomplete="email" required maxlength="254" data-no-auto="true">
      </label>
      <button class="button compact" id="dev-sign-in-button" type="button">Send sign-in link</button>"""
    return (f"""
<div class="save-manager-layer" id="save-manager" hidden>
  <section class="save-manager" role="dialog" aria-modal="true" aria-labelledby="save-manager-title">
    <header class="save-manager-header">
      <div><h2 id="save-manager-title">Saved work</h2><p>Continue locally, open a recovery copy, or sync private saves with your account.</p></div>
      <button class="icon-button" id="close-saves-button" type="button" aria-label="Close saved work" title="Close">&#215;</button>
    </header>
    <div class="save-account-row">
      <div><strong id="save-account-name">Not signed in</strong><small id="save-account-detail">Local autosave is active in this browser.</small></div>
      {sign_in}
      <button class="button compact" id="sign-out-button" type="button" hidden>Sign out</button>
    </div>
    <details id="ai-pairing" hidden>
      <summary>Connect FigureCheck Offline for Windows</summary>
      <p>Allow the Windows app to use this account for online AI for 30 minutes. This does not give it access to your cloud saves.
      Only paste the code in your own FigureCheck app. A new code disconnects the previous app.</p>
      <button class="button compact" id="ai-pair" type="button">Create one-time code</button>
      <button class="button compact" id="ai-revoke" type="button">Revoke access</button>
      <p id="ai-code-status" role="status"></p>
      <input type="text" readonly hidden autocomplete="off" data-no-auto="true" aria-label="Windows pairing code" id="ai-code">
    </details>
    <div class="save-create-row">
      <input id="project-save-name" type="text" maxlength="120" placeholder="Project name" aria-label="Saved project name">
      <button class="button primary compact" id="save-project-button" type="button">Save now</button>
    </div>
    <div class="portable-row">
      <div><strong>Project file</strong><small>All rows, including removed points, figures and history</small></div>
      <input hidden type="file" id="project-file-select" accept=".figurecheck" aria-label="Open FigureCheck project">
      <button class="button compact" type="button" id="project-file-open">Open .figurecheck</button>
      <button class="button compact" type="button" id="project-file-download">Download .figurecheck</button>
    </div>
    <p class="save-status" id="save-manager-status" role="status">Changes are saved locally after the figure updates.</p>
    <div class="save-columns">
      <section><h3>On this browser</h3><div class="save-list" id="local-save-list"></div></section>
      <section><h3>Cloud saves</h3><div class="save-list" id="cloud-save-list"></div></section>
    </div>
    <p class="save-privacy">Browser saves remain after sign-out. Delete local and cloud copies separately. Keep a .figurecheck backup. <a href="/about#privacy" target="_blank" rel="noopener">Privacy and limits</a> · <a href="/tutorial/saving-work" target="_blank" rel="noopener">Learn about saves</a>.</p>
  </section>
</div>
""" if not offline else """
<div class="save-manager-layer" id="save-manager" hidden>
  <section class="save-manager local-only" role="dialog" aria-modal="true" aria-labelledby="save-manager-title">
    <header class="save-manager-header">
      <div><h2 id="save-manager-title">Saved work</h2><p>Offline edition. Saves stay in this browser.</p></div>
      <button class="icon-button" id="close-saves-button" type="button" aria-label="Close saved work">&#215;</button>
    </header>
    <div class="save-create-row">
      <input id="project-save-name" type="text" maxlength="120" placeholder="Project name" aria-label="Saved project name">
      <button class="button primary compact" id="save-project-button" type="button">Save now</button>
    </div>
    <div class="portable-row">
      <input hidden type="file" id="project-file-select" accept=".figurecheck" aria-label="Open FigureCheck project">
      <button class="button compact" type="button" id="project-file-open">Open .figurecheck</button>
      <button class="button compact" type="button" id="project-file-download">Download .figurecheck</button>
      <small>Files include all measurements, even removed rows, figures and analysis history.</small>
    </div>
    <p class="save-status" id="save-manager-status" role="status">Changes are saved in this browser.</p>
    <div class="save-columns"><section><h3>Offline projects</h3><div class="save-list" id="local-save-list"></div></section></div>
    <p class="save-privacy">Download a project file before clearing browser storage or changing devices.</p>
    <div class="portable-row">
      <div>
        <button type="button" class="button compact" id="offline-update">Check online for updates</button>
        <label class="check-row"><input id="offline-update-auto" type="checkbox">Check daily when open</label>
        <small>Checks the public release list at figurecheck.app. No project data is sent.</small>
        <small role="status" id="offline-update-status"></small>
        <a href="https://figurecheck.app/changelog" rel="noopener noreferrer" target="_blank">Release notes online</a>
      </div>
      <button type="button" class="button compact" id="quit-offline">Quit FigureCheck</button>
    </div>
  </section>
</div>""")


PERSISTENCE_CSS = r"""
.toolbar-button {
    min-height: 34px;
    padding: 6px 10px;
    border: 1px solid var(--line-strong);
    border-radius: 4px;
    background: var(--panel);
    color: var(--muted);
    font-weight: 700;
}
.toolbar-button:hover { border-color: #78aee0; background: var(--accent-soft); color: var(--accent); }
.autosave-state { color: var(--muted); font-size: 11px; white-space: nowrap; }
body.modal-open { overflow: hidden; }
.save-manager-layer {
    position: fixed;
    inset: 0;
    z-index: 80;
    display: grid;
    place-items: center;
    padding: 22px;
    background: rgba(10, 18, 28, 0.46);
}
.save-manager-layer[hidden] { display: none; }
.save-manager {
    width: min(880px, 100%);
    max-height: min(760px, calc(100vh - 44px));
    overflow: auto;
    border: 1px solid var(--line-strong);
    border-radius: 7px;
    background: var(--panel);
    box-shadow: var(--shadow);
}
.save-manager-header {
    position: sticky;
    top: 0;
    z-index: 2;
    display: flex;
    align-items: flex-start;
    gap: 14px;
    padding: 18px 20px 14px;
    border-bottom: 1px solid var(--line);
    background: var(--panel);
}
.save-manager-header > div { flex: 1; }
.save-manager-header h2 { margin: 0 0 3px; font-size: 19px; }
.save-manager-header p { margin: 0; color: var(--muted); font-size: 12px; }
.save-account-row, .save-create-row {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 14px 20px;
    border-bottom: 1px solid var(--line);
}
.save-account-row > div { min-width: 0; flex: 1; }
.save-account-row strong, .save-account-row small { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.save-account-row small { margin-top: 3px; color: var(--muted); }
.save-account-row .button[hidden] { display: none !important; }
#dev-email-label { font-size: 13px; min-width: 0; }
#dev-email-label[hidden] { display: none !important; }
#dev-sign-in-email { display: block; width: 100%; margin-top: 4px; }
.save-account-row:has(#dev-email-label) { flex-wrap: wrap; }
.save-account-row:has(#dev-email-label) small { white-space: normal; }
.save-create-row input { min-width: 0; flex: 1; }
#ai-pairing { margin: 10px 0; font-size: 14px; }
#ai-pairing summary { cursor: pointer; color:var(--accent); font-weight:600; }
#ai-pairing p { line-height:1.45; }
#ai-pairing input { width:100%; font-family:monospace; }
#ai-pairing [hidden] { display:none!important; }
.portable-row { display:flex; flex-wrap:wrap; gap:10px; padding:14px 20px; align-items:center; border-bottom:1px solid var(--line); }
.portable-row > div { flex:1 1 180px; }
.portable-row small { display:block; margin-top:4px; color:var(--muted); }
.portable-row a { color:var(--focus); text-underline-offset:3px; }
.portable-row a:hover { color:var(--text); }
#offline-update-status { margin-bottom:6px; }
#offline-update-status:empty { display:none; }
.portable-row button { flex:0 1 auto; width:auto; }
.portable-row [hidden], .save-create-row[hidden] { display:none!important; }
@media(max-width:600px){
  .portable-row { padding:12px; }
  .portable-row > div { flex-basis:100%; }
  .portable-row .button { width:100%; min-height:42px; }
}
.save-status { margin: 0; padding: 9px 20px; background: var(--panel-soft); color: var(--muted); font-size: 12px; }
.save-status.error { color: var(--danger); }
.save-columns { display: grid; grid-template-columns: 1fr 1fr; gap: 0; }
.local-only .save-columns { grid-template-columns:1fr; }
.save-columns > section { min-width: 0; padding: 16px 20px 20px; }
.save-columns > section + section { border-left: 1px solid var(--line); }
.save-columns h3 { margin-top: 0; color: var(--text); font-size: 14px; }
.save-list { display: grid; gap: 8px; }
.save-entry {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto auto;
    align-items: center;
    gap: 7px;
    padding: 10px;
    border: 1px solid var(--line);
    border-radius: 5px;
    background: var(--panel-soft);
}
.save-entry-name { min-width: 0; }
.save-entry-name strong, .save-entry-name small { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.save-entry-name small { margin-top: 3px; color: var(--muted); font-size: 11px; }
.save-empty { margin: 0; padding: 12px; border: 1px dashed var(--line-strong); color: var(--muted); font-size: 12px; text-align: center; }
.save-privacy { margin: 0; padding: 12px 20px 18px; border-top: 1px solid var(--line); color: var(--muted); font-size: 11px; }
.startup-save-actions { display: flex; align-items: center; gap: 12px; margin-top: 10px; }
.startup-save-actions .button { flex: 1; }
.startup-autosave-note { color: var(--muted); font-size: 11px; white-space: nowrap; }
@media (max-width: 720px) {
    .autosave-state { display: none; }
    .save-manager-layer { padding: 0; }
    .save-manager { width: 100%; max-height: 100vh; min-height: 100vh; border: 0; border-radius: 0; }
    .save-account-row, .save-create-row { align-items: stretch; flex-direction: column; }
    .save-account-row .button, .save-create-row .button { width: 100%; }
    .save-columns { grid-template-columns: 1fr; }
    .save-columns > section + section { border-top: 1px solid var(--line); border-left: 0; }
    .startup-save-actions { align-items: stretch; flex-direction: column; gap: 7px; }
    .startup-autosave-note { text-align: center; }
}
"""


PERSISTENCE_JS = r"""
(function () {
    const DB_NAME = "figurecheck-projects-v1";
    const STORE_NAME = "projects";
    const LEGACY_AUTO_ID = "autosave";
    const AUTO_PREFIX = "autosave:";
    const RECOVERY_PREFIX = "recovery:";
    const CLOUD_LIMIT_BYTES = 8 * 1024 * 1024;
    const AUTH_CALLBACK_PATH = "/auth/callback";
    const AUTH_RETURN_KEY = "figurecheck-auth-return-url";
    const AUTH_REOPEN_KEY = "figurecheck-auth-reopen-saves";
    const modal = document.getElementById("save-manager");
    const status = document.getElementById("save-manager-status");
    const localList = document.getElementById("local-save-list");
    const cloudList = document.getElementById("cloud-save-list");
    const accountName = document.getElementById("save-account-name");
    const accountDetail = document.getElementById("save-account-detail");
    const devEmail = document.getElementById("dev-sign-in-email");
    const signInButton = document.getElementById(devEmail ? "dev-sign-in-button" : "google-sign-in-button");
    const signOutButton = document.getElementById("sign-out-button");
    const saveButton = document.getElementById("save-project-button");
    const saveName = document.getElementById("project-save-name");
    const autosaveState = document.getElementById("autosave-state");
    const titleField = document.getElementById("project-title");
    if (titleField) {
        let name = titleField.value;
        const setTitle = () => {
            titleField.title = name;
            titleField.size = Math.max(10, Math.min(name.length + 2, 44));
            document.title = name + " | FigureCheck";
        };
        setTitle();
        titleField.addEventListener("focus", () => titleField.select());
        titleField.addEventListener("keydown", event => {
            if (event.isComposing || !["Enter", "Escape"].includes(event.key)) return;
            event.preventDefault();
            if (event.key === "Escape") titleField.value = name;
            titleField.blur();
        });
        titleField.addEventListener("blur", () => {
            titleField.value = titleField.value.trim() || name;
            if (name === titleField.value) return;
            if (saveName?.value === name) saveName.value = titleField.value;
            name = titleField.value;
            setTitle();
            document.dispatchEvent(new Event("figurecheck-project-changed"));
        });
    }
    const sid = document.querySelector("input[name='sid']")?.value || "";
    const requestedSid = new URLSearchParams(window.location.search).has("view") || new URLSearchParams(window.location.search).has("sid");
    let authSession = null;
    let cloudClient = null;
    let lastProject = null;
    let projectAutosaveTimer = null;
    let writing = null, queued = false, leaving = false;
    window.figurecheckLeaving = function () {
        leaving = true;
        window.clearTimeout(projectAutosaveTimer);
    };
    window.addEventListener("pageshow", () => { leaving = false; });

    function setStatus(message, isError) {
        if (!status) return;
        status.textContent = message;
        status.classList.toggle("error", Boolean(isError));
    }

    function safeAuthReturnUrl() {
        try {
            const stored = sessionStorage.getItem(AUTH_RETURN_KEY) || "/app";
            const destination = new URL(stored, window.location.origin);
            if (destination.origin !== window.location.origin || !["/", "/app", "/app/"].includes(destination.pathname)) return "/app";
            destination.hash = "";
            return destination.pathname + destination.search;
        } catch (_) {
            return "/app";
        }
    }

    function authErrorFromLocation() {
        const query = new URLSearchParams(window.location.search);
        const fragment = new URLSearchParams(window.location.hash.replace(/^#/, ""));
        return query.get("error_description") || fragment.get("error_description")
            || query.get("error") || fragment.get("error") || "";
    }

    function rememberAuthReturn() {
        const current = new URL(window.location.href);
        current.hash = "";
        try {
            const existing = sessionStorage.getItem(AUTH_RETURN_KEY);
            if (current.pathname !== AUTH_CALLBACK_PATH || !existing) {
                const destination = current.pathname === AUTH_CALLBACK_PATH ? "/app" : current.pathname + current.search;
                sessionStorage.setItem(AUTH_RETURN_KEY, destination);
            }
            sessionStorage.setItem(AUTH_REOPEN_KEY, "1");
        } catch (_) {}
    }

    function restoreSignInButton() {
        if (!signInButton) return;
        signInButton.disabled = false;
        signInButton.textContent = devEmail ? "Send sign-in link" : "Sign in with Google";
    }

    function openDatabase() {
        return new Promise(function (resolve, reject) {
            const request = indexedDB.open(DB_NAME, 1);
            request.onupgradeneeded = function () {
                const db = request.result;
                if (!db.objectStoreNames.contains(STORE_NAME)) {
                    db.createObjectStore(STORE_NAME, { keyPath: "id" });
                }
            };
            request.onsuccess = function () { resolve(request.result); };
            request.onerror = function () { reject(request.error || new Error("Browser storage is unavailable.")); };
        });
    }

    async function localOperation(mode, action, collect=false) {
        const db = await openDatabase();
        try {
            return await new Promise(function (resolve, reject) {
                const transaction = db.transaction(STORE_NAME, mode);
                const request = action(transaction.objectStore(STORE_NAME));
                let result = collect ? [] : undefined;
                request.onsuccess = function () {
                    if (!collect) { result = request.result; return; }
                    // Keep only the list fields, not a copy of every saved sheet in the page.
                    const cursor = request.result;
                    if (!cursor) return;
                    const {id, name, updated_at} = cursor.value;
                    result.push({id, name, updated_at});
                    cursor.continue();
                };
                request.onerror = function () { reject(request.error || new Error("The browser save could not be updated.")); };
                transaction.oncomplete = function () { resolve(result); };
                transaction.onerror = function () { reject(transaction.error || new Error("The browser save transaction failed.")); };
                transaction.onabort = function () { reject(transaction.error || new Error("The browser save transaction was cancelled.")); };
            });
        } finally {
            db.close();
        }
    }

    function localPut(project) { return localOperation("readwrite", function (store) { return store.put(project); }); }
    function localDelete(id) { return localOperation("readwrite", function (store) { return store.delete(id); }); }
    function localGet(id) { return localOperation("readonly", function (store) { return store.get(id); }); }
    function localSummaries() { return localOperation("readonly", store => store.openCursor(), true); }

    function validateProjectData(projectData) {
        if (!projectData || typeof projectData !== "object") throw new Error("FigureCheck produced an invalid project package.");
        if (!Number.isInteger(projectData.schema_version) || projectData.schema_version < 1) {
            throw new Error("FigureCheck produced an unsupported project package.");
        }
        if (typeof projectData.table_json !== "string" || !projectData.table_json.trim()) {
            throw new Error("The project package does not contain the data table, so the previous save was preserved.");
        }
        if (typeof projectData.project_id !== "string" || !projectData.project_id.trim()) {
            throw new Error("The project package has no stable identity, so the previous save was preserved.");
        }
        if (!projectData.integrity || projectData.integrity.algorithm !== "sha256" || typeof projectData.integrity.digest !== "string") {
            throw new Error("The project package has no integrity record, so the previous save was preserved.");
        }
        return projectData;
    }

    function autosaveId(projectData) { return AUTO_PREFIX + projectData.project_id; }

    function projectVersion(project) {
        return String(project?.project_data?.figurecheck_version || project?.figurecheck_version || "unknown");
    }

    async function preserveLocalBeforeUpgrade(projectData) {
        const currentId = autosaveId(projectData);
        const previous = await localGet(currentId) || await localGet(LEGACY_AUTO_ID);
        if (!previous?.project_data || projectVersion(previous) === String(projectData.figurecheck_version || "unknown")) return;
        const recoveryId = RECOVERY_PREFIX + projectData.project_id + ":" + Date.now();
        await localPut({
            ...previous,
            id: recoveryId,
            name: (previous.name || "FigureCheck project") + " (recovery before update)",
            recovery: true,
        });
    }

    async function fetchCurrentProject(copyName = '') {
        if (!sid) throw new Error("Open a table before saving a project.");
        const values = window.figurecheckStudio?.values() || new URLSearchParams(window.location.search);
        if (titleField) values.set("project_name", titleField.title);
        if (copyName) values.set("copy_name", copyName);
        const response = await fetch("/project/snapshot", {
            method:"POST", credentials:"same-origin", body:values
        });
        const project = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(project.error || "FigureCheck could not prepare this save.");
        return validateProjectData(project);
    }

    async function flushSheet() {
        if (window.figurecheckSaveTableOnly && !await window.figurecheckSaveTableOnly()) {
            throw new Error("Resolve the spreadsheet error first. Your current project is still open.");
        }
    }

    async function restoreProject(projectData, asCopy=false) {
        if (sid) {
            await flushSheet();
            if (!await autosaveCurrent()) throw new Error("Could not save your current work. Download a project file before switching.");
        }
        setStatus("Opening saved project...");
        const response = await fetch(asCopy ? "/project/import" : "/project/restore", {
            method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" },
            body: projectData instanceof Blob ? projectData : JSON.stringify(projectData),
        });
        const result = await response.json().catch(function () { return {}; });
        if (!response.ok || !result.location) {
            throw new Error(result.error || "FigureCheck could not open that saved project.");
        }
        const destination=new URL(result.location,window.location.origin);
        if (destination.origin!==location.origin || destination.pathname!=="/app") throw Error("Invalid project address.");
        window.figurecheckLeaving();
        window.location.assign(destination.href);
    }

    function formatTime(value) {
        const date = new Date(value || "");
        return Number.isNaN(date.getTime()) ? "Unknown time" : date.toLocaleString();
    }

    function emptyMessage(container, message) {
        container.replaceChildren();
        const paragraph = document.createElement("p");
        paragraph.className = "save-empty";
        paragraph.textContent = message;
        container.appendChild(paragraph);
    }

    async function openRecord(project, source="local") {
        try {
            let record;
            if (source === "cloud") {
                if (!cloudClient || !authSession) throw new Error("Sign in to open this cloud save.");
                const result = await cloudClient.from("figurecheck_projects").select("project_data")
                    .eq("id", project.id).maybeSingle();
                if (result.error) throw result.error;
                record = result.data;
            } else {
                record = await localGet(project.id);
            }
            if (!record?.project_data) throw new Error("This save is no longer available. Choose another project.");
            const id = record.project_data.project_id;
            const live = id && (project.id === id || project.id === AUTO_PREFIX + id);
            await restoreProject(record.project_data, !live);
        } catch (error) {
            if (modal?.hidden) openManager();
            setStatus(error instanceof Error ? error.message : String(error), true);
        }
    }

    function renderRecent(projects) {
        const section = document.getElementById("recent-projects");
        if (!section) return;
        const list = section.querySelector("[data-recent]");
        list.replaceChildren();
        for (const project of projects.slice(0, 4)) {
            const row = document.createElement("button");
            row.type = "button";
            const icon = document.createElement("span");
            icon.dataset.phoneIcon = "sheetfile";
            const label = document.createElement("strong");
            label.textContent = (project.name || "Untitled graph").replace(/ \(autosave\)$/, "");
            const time = document.createElement("span");
            time.textContent = formatTime(project.updated_at);
            row.append(icon, label, time);
            row.addEventListener("click", async () => {
                row.disabled = true;
                await openRecord(project);
                row.disabled = false;
            });
            list.append(row);
        }
        section.hidden = !list.childElementCount;
    }

    function renderSaves(container, projects, source) {
        container.replaceChildren();
        if (!projects.length) {
            emptyMessage(container, source === "cloud" ? "No cloud saves yet." : "No browser saves yet.");
            return;
        }
        projects.forEach(function (project) {
            const row = document.createElement("div");
            row.className = "save-entry";
            const description = document.createElement("div");
            description.className = "save-entry-name";
            const title = document.createElement("strong");
            title.textContent = project.name || "Untitled graph";
            const time = document.createElement("small");
            time.textContent = formatTime(project.updated_at);
            description.append(title, time);
            const open = document.createElement("button");
            open.className = "button compact";
            open.type = "button";
            open.textContent = "Open";
            open.addEventListener("click", async () => {
                open.disabled = true;
                await openRecord(project, source);
                open.disabled = false;
            });
            const remove = document.createElement("button");
            remove.className = "icon-button";
            remove.type = "button";
            remove.title = "Delete save";
            remove.setAttribute("aria-label", "Delete " + (project.name || "saved project"));
            remove.innerHTML = "&#215;";
            remove.addEventListener("click", async function () {
                const which = source === "cloud" ? "from your cloud account" : "from this browser";
                if (!window.confirm("Delete '" + (project.name || "this save") + "' " + which +
                    "? Other copies are kept. If this project is still open, it can save again.")) return;
                try {
                    if (source === "cloud") {
                        const result = await cloudClient.from("figurecheck_projects").delete().eq("id", project.id);
                        if (result.error) throw result.error;
                    } else {
                        await localDelete(project.id);
                    }
                    await refreshLists();
                    setStatus("Save deleted.");
                } catch (error) {
                    setStatus(error instanceof Error ? error.message : String(error), true);
                }
            });
            row.append(description, open, remove);
            container.appendChild(row);
        });
    }

    async function listCloud() {
        if (!cloudClient || !authSession) return [];
        const result = await cloudClient
            .from("figurecheck_projects")
            .select("id,name,updated_at")
            .order("updated_at", { ascending: false })
            .limit(200);
        if (result.error) throw result.error;
        return result.data || [];
    }

    let listRevision = 0;
    async function refreshLists() {
        const revision = ++listRevision;
        if (modal.hidden && !document.getElementById("recent-projects")) return;
        try {
            const localProjects = (await localSummaries()).sort(function (a, b) {
                return String(b.updated_at).localeCompare(String(a.updated_at));
            });
            if (revision !== listRevision) return;
            if (!modal.hidden) renderSaves(localList, localProjects, "local");
            renderRecent(localProjects);
        } catch (error) {
            emptyMessage(localList, "Browser storage is unavailable.");
            setStatus(error instanceof Error ? error.message : String(error), true);
        }
        if (!cloudList || modal.hidden) return;
        if (!authSession) {
            emptyMessage(cloudList, cloudClient ? "Sign in to see cloud saves." : "Cloud saves are not configured.");
            return;
        }
        try {
            const projects = await listCloud();
            if (revision === listRevision) renderSaves(cloudList, projects, "cloud");
        } catch (error) {
            if (revision !== listRevision) return;
            emptyMessage(cloudList, "Cloud saves could not be loaded.");
            setStatus(error instanceof Error ? error.message : String(error), true);
        }
    }

    async function preserveCloudBeforeUpgrade(id, projectData, owner) {
        const existing = await cloudClient
            .from("figurecheck_projects")
            .select("id,name,updated_at,project_data")
            .eq("id", id)
            .maybeSingle();
        if (existing.error) throw existing.error;
        if (owner !== authSession?.user?.id) throw new Error("The account changed. Reopen Saves.");
        if (!existing.data?.project_data || projectVersion(existing.data) === String(projectData.figurecheck_version || "unknown")) return;
        const backup = await cloudClient.from("figurecheck_projects").insert({
            id: crypto.randomUUID(),
            user_id: owner,
            name: (String(existing.data.name || "FigureCheck project").slice(0, 91) + " (recovery before update)"),
            project_data: existing.data.project_data,
        });
        if (backup.error) throw new Error("Could not store a recovery copy. The prior cloud save is unchanged.");
    }

    async function saveCloud(id, name, projectData, preserveUpgrade, owner=authSession?.user?.id) {
        if (!cloudClient || !owner || owner !== authSession?.user?.id) return false;
        validateProjectData(projectData);
        const serialized = JSON.stringify(projectData);
        if (new Blob([serialized]).size > CLOUD_LIMIT_BYTES) {
            throw new Error("This project is larger than the 8 MB cloud-save limit. It is still saved in this browser.");
        }
        if (preserveUpgrade) await preserveCloudBeforeUpgrade(id, projectData, owner);
        if (owner !== authSession?.user?.id) throw new Error("The account changed. Reopen Saves.");
        const result = await cloudClient.from("figurecheck_projects").upsert(
            { id: id, user_id: owner, name: name.slice(0, 120), project_data: projectData },
            { onConflict: "id" }
        );
        if (result.error) throw new Error(result.error.message || "Cloud save failed. Download a project file.");
        return true;
    }

    async function autosaveCurrent() {
        if (!sid || leaving) return false;
        // Coalesce older writes so slow cloud responses cannot overwrite newer edits.
        if (writing) { queued=true; return writing; }
        window.clearTimeout(projectAutosaveTimer);
        writing = (async () => {
            let ok = false;
            do {
                queued=false;
                ok=await writeCurrent();
            } while (queued && !leaving);
            return ok;
        })();
        try { return await writing; }
        finally { writing=null; }
    }

    async function writeCurrent() {
        try {
            const owner = authSession?.user?.id;
            const projectData = await fetchCurrentProject();
            if (leaving) return false;
            lastProject = projectData;
            const updatedAt = new Date().toISOString();
            const name = projectData.name || "Recent FigureCheck work";
            await preserveLocalBeforeUpgrade(projectData);
            await localPut({ id: autosaveId(projectData), name: name + " (autosave)", updated_at: updatedAt, project_data: projectData });
            if (autosaveState) autosaveState.textContent = "Saved locally";
            if (owner && owner === authSession?.user?.id) {
                try {
                    const saved = await saveCloud(projectData.project_id, name + " (autosave)", projectData, true, owner);
                    if (saved && autosaveState && owner === authSession?.user?.id) autosaveState.textContent = "Saved to cloud";
                } catch (error) {
                    if (autosaveState) autosaveState.textContent = "Saved locally";
                    setStatus(
                        "Saved in this browser. Cloud sync paused: "
                            + (error instanceof Error ? error.message : String(error)),
                        true
                    );
                }
            }
            return true;
        } catch (error) {
            if (autosaveState) autosaveState.textContent = "Save paused";
            setStatus(error instanceof Error ? error.message : String(error), true);
            return false;
        }
    }

    async function saveNamedProject() {
        try {
            if (typeof window.figurecheckSaveTableOnly === "function") {
                const saved = await window.figurecheckSaveTableOnly();
                if (!saved) throw new Error("Finish resolving the spreadsheet save before creating a named project.");
            }
            const name = (saveName?.value || titleField?.title || "Untitled graph").trim().slice(0, 120);
            if (!name) throw new Error("Enter a name for this project.");
            const owner = authSession?.user?.id;
            const projectData = await fetchCurrentProject(name);
            lastProject = projectData;
            const id = crypto.randomUUID();
            const updatedAt = new Date().toISOString();
            await localPut({ id: id, name: name, updated_at: updatedAt, project_data: projectData });
            let cloudSaved = false;
            let cloudError = null;
            try { cloudSaved = await saveCloud(id, name, projectData, false, owner || null); }
            catch (error) { cloudError = error; }
            await refreshLists();
            if (cloudError) {
                setStatus(
                    "Project saved in this browser. Cloud copy failed: "
                        + (cloudError instanceof Error ? cloudError.message : String(cloudError)),
                    true
                );
            } else {
                setStatus(cloudSaved ? "Project saved locally and to your account." : "Project saved in this browser.");
            }
        } catch (error) {
            setStatus(error instanceof Error ? error.message : String(error), true);
        }
    }

    const pairing = document.getElementById("ai-pairing");
    const codeField = document.getElementById("ai-code");
    const codeStatus = document.getElementById("ai-code-status");
    let codeTimer;
    function clearCode() {
        window.clearTimeout(codeTimer);
        if (codeField) { codeField.hidden=true; codeField.value=""; codeStatus.textContent=""; }
    }
    async function aiToken() {
        return (await cloudClient?.auth.getSession())?.data?.session?.access_token || "";
    }
    function openSignIn() {
        openManager();
        if (cloudClient && !authSession) (devEmail || signInButton).focus();
    }
    window.figurecheckAiIdentity = {token: aiToken, signIn: openSignIn};
    async function pairDesktop(revoke) {
        const token = await aiToken();
        if (!token) { openManager(); return; }
        clearCode();
        const response = await fetch(revoke ? "/help/disconnect" : "/help/pair", {
            method:"POST", headers:{"Authorization":"Bearer " + token,"Content-Type":"application/json"},
            body:JSON.stringify({approve:true})
        });
        if (!response.ok) throw new Error("Cannot connect right now. Check your sign-in and try again.");
        if (revoke) {codeStatus.textContent="Access revoked.";return;}
        const result=await response.json();
        codeField.hidden=false;
        codeField.value=result.code;
        codeField.focus(); codeField.select();
        codeStatus.textContent="Copy this code into the Windows app within three minutes.";
        codeTimer=window.setTimeout(clearCode, result.seconds*1000);
    }
    document.getElementById("ai-pair")?.addEventListener("click", () => pairDesktop(false)
        .catch(error=>{codeStatus.textContent=error.message;}));
    document.getElementById("ai-revoke")?.addEventListener("click", () => pairDesktop(true)
        .catch(error=>{codeStatus.textContent=error.message;}));
    function updateAccountUi() {
        if (pairing) pairing.hidden = !authSession || !document.body.hasAttribute("data-ai-help");
        if (devEmail) {
            document.getElementById("dev-email-label").hidden = !cloudClient || !!authSession;
            if (authSession) devEmail.value = "";
        }
        if (!authSession) clearCode();
        if (authSession) {
            const email = authSession.user.email || "Google account";
            accountName.textContent = email;
            accountDetail.textContent = devEmail ? "Development account. Use test data only." : "Automatic cloud saving is active.";
            signInButton.hidden = true;
            signOutButton.hidden = false;
        } else {
            accountName.textContent = "Not signed in";
            accountDetail.textContent = cloudClient
                ? (devEmail ? "Development site. Use your invited test account." : "Local autosave is active. Sign in for cross-device saves.")
                : "Local autosave is active. Cloud saves are not configured.";
            signInButton.hidden = !cloudClient;
            signOutButton.hidden = true;
        }
    }

    async function initializeCloud() {
        if (document.body.hasAttribute("data-offline")) return false;
        const config = window.FIGURECHECK_SUPABASE || {};
        if (!config.url || !config.publishableKey || !window.supabase?.createClient) {
            updateAccountUi();
            if (window.location.pathname === AUTH_CALLBACK_PATH) {
                openManager();
                setStatus("Sign-in could not finish because cloud saves are unavailable.", true);
            }
            return false;
        }
        cloudClient = window.supabase.createClient(config.url, config.publishableKey, {
            auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true },
        });
        const result = await cloudClient.auth.getSession();
        if (result.error) throw result.error;
        authSession = result.data?.session || null;
        updateAccountUi();
        cloudClient.auth.onAuthStateChange(function (_event, session) {
            if (authSession?.user?.id !== session?.user?.id) {
                document.dispatchEvent(new Event('figurecheck-ai-identity-changed'));
            }
            authSession = session;
            updateAccountUi();
            window.setTimeout(refreshLists, 0);
            if (session && sid) window.setTimeout(autosaveCurrent, 300);
        });
        if (window.location.pathname === AUTH_CALLBACK_PATH) {
            const authError = authErrorFromLocation();
            if (authError) {
                openManager();
                setStatus("Sign-in could not be completed: " + authError, true);
                restoreSignInButton();
                return true;
            }
            if (!authSession) {
                openManager();
                setStatus("Sign-in returned without an account session. Please try again.", true);
                restoreSignInButton();
                return true;
            }
            const destination = safeAuthReturnUrl();
            try { sessionStorage.removeItem(AUTH_RETURN_KEY); } catch (_) {}
            window.location.replace(destination);
            return true;
        }
        return false;
    }

    function savePreferences() {
        const mode = document.querySelector("input[name='workspace_mode']:checked")?.value
            || document.getElementById("startup-mode")?.value || "Simple";
        const theme = document.querySelector("select[name='theme']")?.value || "System";
        const language = document.querySelector("select[name='language']")?.value || "English";
        const uiScale = document.querySelector("input[name='ui_scale']")?.value || "100";
        const exportFormat = document.querySelector("select[name='export_format']")?.value || "PNG";
        try {
            localStorage.setItem("figurecheck-preferences", JSON.stringify({ mode, theme, language, uiScale, exportFormat }));
        } catch (_) {}
    }

    function loadStartupPreferences() {
        if (sid) return;
        try {
            const preferences = JSON.parse(localStorage.getItem("figurecheck-preferences") || "null");
            if (!preferences) return;
            const modeRadio = document.querySelector("input[name='mode_choice'][value='" + preferences.mode + "']");
            if (modeRadio) {
                modeRadio.checked = true;
                const startupMode = document.getElementById("startup-mode");
                if (startupMode) startupMode.value = preferences.mode;
            }
            const theme = document.getElementById("startup-theme");
            if (theme && preferences.theme) theme.value = preferences.theme;
            const language = document.querySelector("select[name='language']");
            if (language && preferences.language) language.value = preferences.language;
        } catch (_) {}
    }

    function openManager() {
        modal.hidden = false;
        document.body.classList.add("modal-open");
        document.getElementById("close-saves-button")?.focus();
        refreshLists();
        if (saveName && !saveName.value) saveName.value = titleField?.title || lastProject?.name || "";
    }

    function closeManager() {
        clearCode();
        modal.hidden = true;
        document.body.classList.remove("modal-open");
        document.querySelector("#saves-button, #startup-saves-button")?.focus({ preventScroll: true });
    }

    document.querySelectorAll("#saves-button, #startup-saves-button, [data-open-saves]").forEach(function (button) {
        button.addEventListener("click", openManager);
    });
    document.getElementById("close-saves-button")?.addEventListener("click", closeManager);
    modal?.addEventListener("click", function (event) { if (event.target === modal) closeManager(); });
    document.addEventListener("keydown", function (event) { if (event.key === "Escape" && !modal?.hidden) closeManager(); });
    saveButton?.addEventListener("click", saveNamedProject);
    document.getElementById("ai-code")?.addEventListener("click",e=>e.target.select());
    if (saveButton) saveButton.closest(".save-create-row").hidden = !sid;
    const portableInput = document.getElementById("project-file-select");
    const downloadFile = document.getElementById("project-file-download");
    const importFile = document.getElementById("project-file-open");
    if (downloadFile) downloadFile.hidden=!sid;
    importFile?.addEventListener("click",()=>portableInput.click());
    portableInput?.addEventListener("change",()=>{
        if(portableInput.files[0]) window.figurecheckImport(portableInput.files[0]);
        portableInput.value="";
    });
    window.figurecheckImport = async file => {
        if (modal?.hidden) openManager();
        if (importFile.disabled) return;
        importFile.disabled=true;
        try {
            if(!/\.figurecheck$/i.test(file.name)) throw Error("Choose a .figurecheck project file.");
            if(!file.size || file.size>200*1024*1024) throw Error("The project file is empty or too large.");
            await restoreProject(file, true);
        } catch (err) {
            setStatus(err.message || "Could not open this file. The original is unchanged.",true);
        } finally { importFile.disabled=false; }
    };
    downloadFile?.addEventListener("click",async()=>{
        downloadFile.disabled=true;
        setStatus("Preparing your project file...");
        try {
            await flushSheet();
            const data=await fetchCurrentProject(modal.hidden ? "" : saveName?.value.trim());
            const name=(data.name || "FigureCheck").replace(/[<>:"/\\|?*\x00-\x1F]/g,"_").slice(0,100);
            const blob=new Blob([JSON.stringify(data)],{type:"application/octet-stream"});
            const link=document.createElement("a");
            link.download=name.replace(/\.figurecheck$/i,"")+".figurecheck";
            link.href=URL.createObjectURL(blob);
            document.body.append(link);
            link.click();
            link.remove();
            setTimeout(()=>URL.revokeObjectURL(link.href),60000);
            setStatus("Download started. The file includes the entire project, including hidden and removed measurements.");
            window.figurecheckMetric?.("project_downloaded");
        } catch(error) {
            if (modal.hidden) openManager();
            setStatus(error.message || "The project file could not be prepared.",true);
        }
        finally {downloadFile.disabled=false;}
    });

    devEmail?.addEventListener("keydown", event => {
        if (event.key === "Enter" && !event.isComposing) {
            event.preventDefault();
            signInButton.click();
        }
    });
    signInButton?.addEventListener("click", async function () {
        if (!cloudClient) {
            setStatus("Sign-in is temporarily unavailable. Your browser saves still work.", true);
            return;
        }
        if (devEmail && !devEmail.reportValidity()) return;
        signInButton.disabled = true;
        try {
            if (sid) {
                await flushSheet();
                if (!await autosaveCurrent()) throw Error("Save this project before signing in.");
            }
            if (devEmail) {
                signInButton.textContent = "Sending...";
                const result = await cloudClient.auth.signInWithOtp({
                    email: devEmail.value.trim(),
                    options: { shouldCreateUser: false, emailRedirectTo: window.location.origin + AUTH_CALLBACK_PATH },
                });
                if (result.error) throw Error("Could not send a link. Check your test email or try again later.");
                setStatus("Check your email and open the link in this browser. Only invited test accounts can sign in.");
                restoreSignInButton();
                return;
            }
            rememberAuthReturn();
            signInButton.textContent = "Opening Google...";
            setStatus("Opening Google sign-in. You will return to this project afterwards.");
            const result = await cloudClient.auth.signInWithOAuth({
                provider: "google",
                options: {
                    redirectTo: window.location.origin + AUTH_CALLBACK_PATH,
                    skipBrowserRedirect: true,
                },
            });
            if (result.error) throw result.error;
            if (!result.data?.url) throw new Error("Google sign-in did not provide a secure redirect. Please try again.");
            window.location.assign(result.data.url);
        } catch (error) {
            setStatus(error instanceof Error ? error.message : String(error), true);
            restoreSignInButton();
        }
    });
    signOutButton?.addEventListener("click", async function () {
        if (!cloudClient) return;
        if (document.body.hasAttribute("data-ai-help")) {
            try { await pairDesktop(true); } catch { /* Do not prevent local sign-out if offline. */ }
        }
        const result = await cloudClient.auth.signOut();
        if (result.error) setStatus(result.error.message, true);
        else setStatus("Signed out. Browser saves are still available.");
    });

    document.querySelectorAll("[name='workspace_mode'], [name='mode_choice'], [name='theme'], [name='language'], [name='ui_scale'], [name='export_format']").forEach(function (control) {
        control.addEventListener("change", savePreferences);
    });
    document.addEventListener("figurecheck-project-changed", function () {
        lastProject = null;
        window.clearTimeout(projectAutosaveTimer);
        if (autosaveState) autosaveState.textContent = "Saving locally";
        projectAutosaveTimer = window.setTimeout(autosaveCurrent, 250);
    });
    const homeLink = document.querySelector(".document-bar .brand-title");
    homeLink?.addEventListener("click", async event => {
        if (!sid || event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        if (homeLink.hasAttribute("aria-busy")) return;
        homeLink.setAttribute("aria-busy","true");
        let changed = false;
        const stay = event => {if (event.isTrusted) changed = true;};
        const form = document.getElementById("figure-form");
        form.addEventListener("input", stay);
        form.addEventListener("pointerdown", stay);
        try {
            await flushSheet();
            if (!await autosaveCurrent()) throw new Error("Could not save before leaving. Download a project file first.");
            if (!changed) {
                window.figurecheckLeaving();
                window.location.assign(homeLink.href);
            }
        } catch (error) {
            openManager();
            setStatus(error.message, true);
        } finally {
            form.removeEventListener("input", stay);
            form.removeEventListener("pointerdown", stay);
            homeLink.removeAttribute("aria-busy");
        }
    });
    window.addEventListener("pagehide", savePreferences);
    document.getElementById("quit-offline")?.addEventListener("click",async()=>{
        if (!confirm("Save this project and stop the offline editor? This closes the local service for all open windows.")) return;
        try {
            if(sid){
                await flushSheet();
                if (!await autosaveCurrent()) throw Error("Could not save. Download the project before closing.");
            }
            const response = await fetch("/offline/quit",{method:"POST",headers:{"X-FigureCheck":"close"}});
            if(!response.ok) throw Error("Could not stop the local service.");
            window.figurecheckLeaving();
            document.body.replaceChildren();
            const done=document.createElement("main");
            done.style.cssText="margin:10vh auto;max-width:34rem;padding:24px;";
            done.textContent="FigureCheck is closed. To reopen your projects, launch FigureCheck Offline again.";
            document.body.append(done);
        } catch(err) {setStatus(err.message,true);}
    });

    loadStartupPreferences();
    window.addEventListener("pageshow", event => {
        if (event.persisted && !sid) refreshLists();
    });
    initializeCloud().then(async function (callbackHandled) {
        if (callbackHandled) return;
        await refreshLists();
        const params = new URLSearchParams(location.search);
        const pairingRequested = params.get("connect") === "windows";
        const signIn = params.get("signin");
        if (pairingRequested || signIn === "ai" || signIn === "account") {
            if (signIn) {
                params.delete("signin");
                history.replaceState(history.state, "", location.pathname + (params.size ? "?" + params : "") + location.hash);
            }
            openSignIn();
            if (pairingRequested && pairing && authSession) pairing.open = true;
            if (!authSession && cloudClient && (pairingRequested || signIn === "ai")) {
                setStatus(pairingRequested ? "Sign in to connect the Windows app to online AI." : "Sign in for online AI.");
            }
        }
        let reopenAfterAuth = false;
        try {
            reopenAfterAuth = sessionStorage.getItem(AUTH_REOPEN_KEY) === "1";
            if (reopenAfterAuth) sessionStorage.removeItem(AUTH_REOPEN_KEY);
        } catch (_) {}
        if (reopenAfterAuth) {
            let backToChat = false;
            try {
                const pending = JSON.parse(sessionStorage.getItem("fc-ai-signin-draft") || "null");
                backToChat = !!authSession && !pairingRequested && pending?.sid === sid && pending.until > Date.now();
            } catch {}
            if (backToChat) {
                closeManager();
                // Auth may finish while the deferred chat bundle is still loading.
                document.body.setAttribute("data-resume-question", "");
                document.dispatchEvent(new Event("figurecheck-ai-signed-in"));
                return;
            }
            openManager();
            if (authSession) {
                setStatus("Signed in successfully. Automatic cloud saving is active.");
            }
        } else if (!sid && requestedSid) {
            openManager();
            setStatus("This private workspace isn't open in this browser or has expired. Check your saved work here or reopen the original file.");
        }
    }).catch(function (error) {
        openManager();
        setStatus("Cloud sign-in could not be initialized: " + (error instanceof Error ? error.message : String(error)), true);
        restoreSignInButton();
    });
    if (sid) projectAutosaveTimer = window.setTimeout(autosaveCurrent, 1800);
})();
"""
