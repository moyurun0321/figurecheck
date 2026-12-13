from __future__ import annotations

import json
import os


SUPABASE_CDN = "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2"


def supabase_browser_config() -> dict[str, str]:
    url = os.getenv("FIGURECHECK_SUPABASE_URL", "").strip().rstrip("/")
    key = os.getenv("FIGURECHECK_SUPABASE_PUBLISHABLE_KEY", "").strip()
    if not url.startswith("https://") or not key:
        return {"url": "", "publishableKey": ""}
    return {"url": url, "publishableKey": key}


def persistence_head_html() -> str:
    config = supabase_browser_config()
    config_json = json.dumps(config, ensure_ascii=True).replace("</", "<\\/")
    sdk = f'<script src="{SUPABASE_CDN}"></script>' if config["url"] else ""
    return f"{sdk}<script>window.FIGURECHECK_SUPABASE={config_json};</script>"


def save_manager_html() -> str:
    return """
<div class="save-manager-layer" id="save-manager" hidden>
  <section class="save-manager" role="dialog" aria-modal="true" aria-labelledby="save-manager-title">
    <header class="save-manager-header">
      <div><h2 id="save-manager-title">Saved work</h2><p>Continue locally, open a recovery copy, or sync private saves with your account.</p></div>
      <button class="icon-button" id="close-saves-button" type="button" aria-label="Close saved work" title="Close">&#215;</button>
    </header>
    <div class="save-account-row">
      <div><strong id="save-account-name">Not signed in</strong><small id="save-account-detail">Local autosave is active in this browser.</small></div>
      <button class="button compact" id="google-sign-in-button" type="button">Sign in with Google</button>
      <button class="button compact" id="sign-out-button" type="button" hidden>Sign out</button>
    </div>
    <div class="save-create-row">
      <input id="project-save-name" type="text" maxlength="120" placeholder="Project name" aria-label="Saved project name">
      <button class="button primary compact" id="save-project-button" type="button">Save now</button>
    </div>
    <p class="save-status" id="save-manager-status" role="status">Changes are saved locally after the figure updates.</p>
    <div class="save-columns">
      <section><h3>On this browser</h3><div class="save-list" id="local-save-list"></div></section>
      <section><h3>Cloud saves</h3><div class="save-list" id="cloud-save-list"></div></section>
    </div>
    <p class="save-privacy">Autosaves are kept separately for each project. Before a new FigureCheck version replaces an autosave, the previous version is retained as a recovery copy. Cloud projects are private to the signed-in account. <a href="/tutorial/saving-work">Learn about saves</a>.</p>
  </section>
</div>
"""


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
.save-create-row input { min-width: 0; flex: 1; }
.save-status { margin: 0; padding: 9px 20px; background: var(--panel-soft); color: var(--muted); font-size: 12px; }
.save-status.error { color: var(--danger); }
.save-columns { display: grid; grid-template-columns: 1fr 1fr; gap: 0; }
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
    const signInButton = document.getElementById("google-sign-in-button");
    const signOutButton = document.getElementById("sign-out-button");
    const saveButton = document.getElementById("save-project-button");
    const saveName = document.getElementById("project-save-name");
    const autosaveState = document.getElementById("autosave-state");
    const sid = document.querySelector("input[name='sid']")?.value || "";
    const requestedSid = new URLSearchParams(window.location.search).get("sid") || "";
    let authSession = null;
    let cloudClient = null;
    let lastProject = null;
    let projectAutosaveTimer = null;

    function setStatus(message, isError) {
        if (!status) return;
        status.textContent = message;
        status.classList.toggle("error", Boolean(isError));
    }

    function safeAuthReturnUrl() {
        try {
            const stored = sessionStorage.getItem(AUTH_RETURN_KEY) || "/app";
            const destination = new URL(stored, window.location.origin);
            if (destination.origin !== window.location.origin || destination.pathname === AUTH_CALLBACK_PATH) return "/app";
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
        signInButton.textContent = "Sign in with Google";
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

    async function localOperation(mode, action) {
        const db = await openDatabase();
        try {
            return await new Promise(function (resolve, reject) {
                const transaction = db.transaction(STORE_NAME, mode);
                const request = action(transaction.objectStore(STORE_NAME));
                let result;
                request.onsuccess = function () { result = request.result; };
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
    function localAll() { return localOperation("readonly", function (store) { return store.getAll(); }); }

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

    function currentQueryUrl(path) {
        return path + (window.location.search || "");
    }

    async function fetchCurrentProject() {
        if (!sid) throw new Error("Open a table before saving a project.");
        const response = await fetch(currentQueryUrl("/project.json"), { credentials: "same-origin" });
        if (!response.ok) throw new Error((await response.text()).trim() || "FigureCheck could not prepare this save.");
        return validateProjectData(await response.json());
    }

    async function restoreProject(projectData) {
        setStatus("Opening saved project...");
        const response = await fetch("/project/restore", {
            method: "POST",
            credentials: "same-origin",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(projectData),
        });
        const result = await response.json().catch(function () { return {}; });
        if (!response.ok || !result.location) {
            throw new Error(result.error || "FigureCheck could not open that saved project.");
        }
        window.location.assign(result.location);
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
            open.addEventListener("click", async function () {
                try { await restoreProject(project.project_data); }
                catch (error) { setStatus(error instanceof Error ? error.message : String(error), true); }
            });
            const remove = document.createElement("button");
            remove.className = "icon-button";
            remove.type = "button";
            remove.title = "Delete save";
            remove.setAttribute("aria-label", "Delete " + (project.name || "saved project"));
            remove.innerHTML = "&#215;";
            remove.addEventListener("click", async function () {
                if (!window.confirm("Delete '" + (project.name || "this save") + "'?")) return;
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
            .select("id,name,updated_at,project_data")
            .order("updated_at", { ascending: false })
            .limit(40);
        if (result.error) throw result.error;
        return result.data || [];
    }

    async function refreshLists() {
        try {
            const localProjects = (await localAll()).sort(function (a, b) {
                return String(b.updated_at).localeCompare(String(a.updated_at));
            });
            renderSaves(localList, localProjects, "local");
        } catch (error) {
            emptyMessage(localList, "Browser storage is unavailable.");
            setStatus(error instanceof Error ? error.message : String(error), true);
        }
        if (!authSession) {
            emptyMessage(cloudList, cloudClient ? "Sign in to see cloud saves." : "Cloud saves are not configured.");
            return;
        }
        try { renderSaves(cloudList, await listCloud(), "cloud"); }
        catch (error) {
            emptyMessage(cloudList, "Cloud saves could not be loaded.");
            setStatus(error instanceof Error ? error.message : String(error), true);
        }
    }

    async function preserveCloudBeforeUpgrade(id, projectData) {
        const existing = await cloudClient
            .from("figurecheck_projects")
            .select("id,name,updated_at,project_data")
            .eq("id", id)
            .maybeSingle();
        if (existing.error) throw existing.error;
        if (!existing.data?.project_data || projectVersion(existing.data) === String(projectData.figurecheck_version || "unknown")) return;
        const backup = await cloudClient.from("figurecheck_projects").insert({
            id: crypto.randomUUID(),
            user_id: authSession.user.id,
            name: (existing.data.name || "FigureCheck project") + " (recovery before update)",
            project_data: existing.data.project_data,
        });
        if (backup.error) throw backup.error;
    }

    async function saveCloud(id, name, projectData, preserveUpgrade) {
        if (!cloudClient || !authSession) return false;
        validateProjectData(projectData);
        const serialized = JSON.stringify(projectData);
        if (serialized.length > CLOUD_LIMIT_BYTES) {
            throw new Error("This project is larger than the 8 MB cloud-save limit. It is still saved in this browser.");
        }
        if (preserveUpgrade) await preserveCloudBeforeUpgrade(id, projectData);
        const result = await cloudClient.from("figurecheck_projects").upsert(
            { id: id, user_id: authSession.user.id, name: name, project_data: projectData },
            { onConflict: "id" }
        );
        if (result.error) throw result.error;
        return true;
    }

    async function autosaveCurrent() {
        if (!sid) return;
        try {
            const projectData = await fetchCurrentProject();
            lastProject = projectData;
            const updatedAt = new Date().toISOString();
            const name = projectData.name || "Recent FigureCheck work";
            await preserveLocalBeforeUpgrade(projectData);
            await localPut({ id: autosaveId(projectData), name: name + " (autosave)", updated_at: updatedAt, project_data: projectData });
            if (autosaveState) autosaveState.textContent = "Saved locally";
            if (authSession) {
                try {
                    await saveCloud(projectData.project_id, name + " (autosave)", projectData, true);
                    if (autosaveState) autosaveState.textContent = "Saved to cloud";
                } catch (error) {
                    if (autosaveState) autosaveState.textContent = "Saved locally";
                    setStatus(
                        "Saved in this browser. Cloud sync paused: "
                            + (error instanceof Error ? error.message : String(error)),
                        true
                    );
                }
            }
        } catch (error) {
            if (autosaveState) autosaveState.textContent = "Save paused";
            setStatus(error instanceof Error ? error.message : String(error), true);
        }
    }

    async function saveNamedProject() {
        try {
            if (typeof window.figurecheckSaveTableOnly === "function") {
                const saved = await window.figurecheckSaveTableOnly();
                if (!saved) throw new Error("Finish resolving the spreadsheet save before creating a named project.");
            }
            const projectData = await fetchCurrentProject();
            lastProject = projectData;
            const name = (saveName?.value || projectData.name || "Untitled graph").trim().slice(0, 120);
            if (!name) throw new Error("Enter a name for this project.");
            const id = crypto.randomUUID();
            const updatedAt = new Date().toISOString();
            await localPut({ id: id, name: name, updated_at: updatedAt, project_data: projectData });
            let cloudSaved = false;
            let cloudError = null;
            try { cloudSaved = await saveCloud(id, name, projectData, false); }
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

    function updateAccountUi() {
        if (authSession) {
            const email = authSession.user.email || "Google account";
            accountName.textContent = email;
            accountDetail.textContent = "Automatic cloud saving is active.";
            signInButton.hidden = true;
            signOutButton.hidden = false;
        } else {
            accountName.textContent = "Not signed in";
            accountDetail.textContent = cloudClient
                ? "Local autosave is active. Sign in for cross-device saves."
                : "Local autosave is active. Cloud saves are not configured.";
            signInButton.hidden = !cloudClient;
            signOutButton.hidden = true;
        }
    }

    async function initializeCloud() {
        const config = window.FIGURECHECK_SUPABASE || {};
        if (!config.url || !config.publishableKey || !window.supabase?.createClient) {
            updateAccountUi();
            if (window.location.pathname === AUTH_CALLBACK_PATH) {
                openManager();
                setStatus("Google sign-in could not finish because cloud saves are unavailable.", true);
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
            authSession = session;
            updateAccountUi();
            refreshLists();
            if (session && sid) window.setTimeout(autosaveCurrent, 300);
        });
        if (window.location.pathname === AUTH_CALLBACK_PATH) {
            const authError = authErrorFromLocation();
            if (authError) {
                openManager();
                setStatus("Google sign-in could not be completed: " + authError, true);
                restoreSignInButton();
                return true;
            }
            if (!authSession) {
                openManager();
                setStatus("Google sign-in returned without an account session. Please try again.", true);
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
        if (saveName && lastProject && !saveName.value) saveName.value = lastProject.name || "";
    }

    function closeManager() {
        modal.hidden = true;
        document.body.classList.remove("modal-open");
        document.querySelector("#saves-button, #startup-saves-button")?.focus({ preventScroll: true });
    }

    document.querySelectorAll("#saves-button, #startup-saves-button").forEach(function (button) {
        button.addEventListener("click", openManager);
    });
    document.getElementById("close-saves-button")?.addEventListener("click", closeManager);
    modal?.addEventListener("click", function (event) { if (event.target === modal) closeManager(); });
    document.addEventListener("keydown", function (event) { if (event.key === "Escape" && !modal?.hidden) closeManager(); });
    saveButton?.addEventListener("click", saveNamedProject);
    if (saveButton) saveButton.disabled = !sid;

    signInButton?.addEventListener("click", async function () {
        if (!cloudClient) {
            setStatus("Google sign-in is temporarily unavailable. Your browser saves still work.", true);
            return;
        }
        try {
            if (sid) await autosaveCurrent();
            rememberAuthReturn();
            signInButton.disabled = true;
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
    window.addEventListener("pagehide", savePreferences);

    loadStartupPreferences();
    initializeCloud().then(async function (callbackHandled) {
        if (callbackHandled) return;
        await refreshLists();
        let reopenAfterAuth = false;
        try {
            reopenAfterAuth = sessionStorage.getItem(AUTH_REOPEN_KEY) === "1";
            if (reopenAfterAuth) sessionStorage.removeItem(AUTH_REOPEN_KEY);
        } catch (_) {}
        if (reopenAfterAuth) {
            openManager();
            if (authSession) {
                setStatus("Signed in successfully. Automatic cloud saving is active.");
            }
        } else if (!sid && requestedSid) {
            openManager();
            setStatus("FigureCheck was updated or restarted. Your old server session ended, but browser and cloud recovery copies remain available here.");
        }
    }).catch(function (error) {
        openManager();
        setStatus("Cloud sign-in could not be initialized: " + (error instanceof Error ? error.message : String(error)), true);
        restoreSignInButton();
    });
    if (sid) window.setTimeout(autosaveCurrent, 1800);
})();
"""
