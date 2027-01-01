(() => {
  const form = document.getElementById("figure-form");
  if (!form) return;
  const $ = selector => form.querySelector(selector);
  const studio = window.figurecheckStudio;
  const sheet = $(".table-editor");
  const editor = $("#chart-editor");
  const toggle = $("[data-toggle-editor]");
  const dock = $("[data-dock-editor]");
  const hideBar = $("[data-toggle-navbar]");
  const showBar = $("[data-restore-navbar]");
  const barKey = "figurecheck-hide-top-bar";
  const settings = $(".settings-page");
  const phone = matchMedia("(max-width:860px), (max-width:980px) and (max-height:540px) and (pointer:coarse)");
  function positionRestore() {
    if (showBar.hidden) return;
    const toolbar = $(".workspace-toolbar");
    const parent = phone.matches ? $(".phone-nav") : toolbar.getClientRects().length ? toolbar :
      $(".table-toolbar") || toolbar;
    if (showBar.parentElement !== parent) parent.append(showBar);
  }
  function setBarHidden(hidden, remember = true) {
    form.toggleAttribute("data-navbar-collapsed",hidden);
    showBar.hidden = !hidden;
    hideBar.setAttribute("aria-expanded",String(!hidden));
    showBar.setAttribute("aria-expanded",String(!hidden));
    positionRestore();
    if (!remember) return;
    try { localStorage.setItem(barKey,hidden ? "1" : "0"); } catch {}
    (hidden ? showBar : hideBar).focus({preventScroll:true});
  }
  hideBar.addEventListener("click",()=>setBarHidden(true));
  showBar.addEventListener("click",()=>setBarHidden(false));
  try { setBarHidden(localStorage.getItem(barKey)==="1",false); } catch {}
  phone.addEventListener("change",positionRestore);
  document.addEventListener("figurecheck-chat-pane",positionRestore);
  const barLayout = new MutationObserver(positionRestore);
  barLayout.observe(form,{attributes:true,attributeFilter:["data-has-data"]});

  function refreshEditor() {
    const expanded = editor.getClientRects().length > 0;
    toggle.setAttribute("aria-expanded",String(expanded));
    toggle.title = expanded ? "Hide chart editor" : "Show chart editor";
    const title = $(".editor-heading strong");
    title.textContent = settings.classList.contains("active") ? "Settings" : "Chart editor";
    $("[data-editor-video]").hidden = settings.classList.contains("active");
    const docked = form.hasAttribute("data-editor-pane");
    dock.title = docked ? "Return chart editor to sidebar" : "Move chart editor to a pane";
    dock.setAttribute("aria-label",dock.title);
    dock.setAttribute("aria-pressed",String(docked));
  }
  function changeEditor(open) {
    if (settings.classList.contains("active")) $("#settings-back").click();
    if (!open && form.hasAttribute("data-editor-pane")) window.figurecheckViews.detach("editor");
    form.toggleAttribute("data-editor-open",open);
    form.toggleAttribute("data-editor-closed",!open);
    if (phone.matches) {
      $(open ? "[data-phone-view=controls]" : ".workspace-tab.active").click();
    }
    refreshEditor();
    if (open) ($(".tab-button.active:enabled") || $("#settings-button")).focus();
    else if (!phone.matches) toggle.focus();
  }
  const layout = new MutationObserver(refreshEditor);
  layout.observe(form, {attributes:true,attributeFilter:["data-editor-open","data-editor-closed","data-sheet-only","data-tools","data-editor-pane"]});
  layout.observe(settings,{attributes:true,attributeFilter:["class"]});
  phone.addEventListener("change",refreshEditor);
  refreshEditor();
  toggle.addEventListener("click",()=>changeEditor(toggle.getAttribute("aria-expanded")!=="true"));
  dock.addEventListener("click",()=>{
    const views = window.figurecheckViews;
    if (views.names().includes("editor")) views.detach("editor");
    else views.move("editor",views.names().at(-1),true);
    if (!document.body.classList.contains("modal-open")) dock.focus({preventScroll:true});
  });
  $("[data-collapse-editor]").addEventListener("click",()=>changeEditor(false));

  const rename = document.getElementById("rename-category");
  const groupNames = $("[name=group_names]");
  const label = rename.querySelector("input");
  let category, split;
  const displayNames = () => new Map(JSON.parse(groupNames.value || "[]"));
  form.addEventListener("click",event=>{
    const row = event.target.closest("[data-rename-category]")?.closest(".category-name");
    if (!row) return;
    split = $("[name=group_col]").value;
    category = row.querySelector("[name=group_values]").value;
    label.value = displayNames().get(category) || category;
    label.setCustomValidity("");
    rename.querySelector("[data-original]").disabled = label.value === category;
    rename.showModal();
    label.select();
  });
  function setCategoryName(name) {
    if (split !== $("[name=group_col]").value) return rename.close();
    const names = displayNames();
    if (name === category) names.delete(category);
    else names.set(category,name);
    groupNames.value = JSON.stringify([...names]);
    rename.close();
    groupNames.dispatchEvent(new Event("change",{bubbles:true}));
  }
  label.addEventListener("input",()=>label.setCustomValidity(""));
  rename.querySelector("form").addEventListener("submit",event=>{
    event.preventDefault();
    const name = label.value.trim();
    const names = displayNames();
    const duplicate = Array.from(form.querySelectorAll("[name=group_values]")).some(other=>
      other.value !== category && (names.get(other.value) || other.value) === name);
    if (!name || name.startsWith("_") || duplicate) {
      label.setCustomValidity(duplicate ? "This name is already used. Check the categories to merge them instead." :
        "Enter a name that does not start with an underscore.");
      label.reportValidity();
      return;
    }
    setCategoryName(name);
  });
  rename.querySelector("[data-original]").addEventListener("click",()=>setCategoryName(category));

  function show(tab,selector) {
    if (settings.classList.contains("active")) $("#settings-back").click();
    if (!phone.matches && form.hasAttribute("data-sheet-only")) $("[data-workspace-tab=figure]").click();
    if (selector) studio.go(tab,selector);
    else {
      changeEditor(true);
      $(".tab-button[data-tab="+tab+"]").click();
    }
  }
  form.querySelectorAll("[data-jump]").forEach(button=>button.addEventListener("click",()=>{
    const tab = button.dataset.jump;
    if (tab === "type") show("data", "#chart-type");
    else show(tab, {data:"#yerr",graph:"[name=title]",fit:"[name=fit_model]"}[tab]);
  }));
  const download = () => show("export");
  $("[data-doc-export]").addEventListener("click",download);
  const picker = document.querySelector("#open-sheet [type=file]");
  picker.addEventListener("change",()=>{
    const file=picker.files[0];
    if (!file) return;
    if (/\.figurecheck$/i.test(file.name)) window.figurecheckImport(file);
    else picker.form.requestSubmit();
    picker.value="";
  });
  for (const id of ["new-sheet","open-sheet"]) {
    document.getElementById(id).addEventListener("formdata",e=>{
      for (const name of ["workspace_mode","language","theme"]) {
        e.formData.set(name,form.elements.namedItem(name).value);
      }
    });
  }
  function findTool() {
    if (!showBar.hidden) setBarHidden(false);
    if (settings.classList.contains("active")) $("#settings-back").click();
    if (phone.matches) $("[data-phone-view=controls]").click();
    const finder=$("#control-search");
    finder.classList.add("searching");
    finder.querySelector("input").focus();
    finder.querySelector("input").select();
  }
  const sheetCommands = {
    chart:'[data-sheet-role="chart"]', function:".formula-list", row:"[data-icon=row]", column:"[data-icon=column]",
    sheet:"[data-sheet-menu]", undo:"[data-icon=undo]", redo:"[data-icon=redo]", find:"[data-find-cell]",
  };
  const actions = {
    code:()=>$("[data-code-editor]").click(),
    collapse:()=>setBarHidden(true),
    new:()=>document.getElementById("new-sheet").requestSubmit(), upload:()=>picker.click(),
    saved:()=>$("#saves-button").click(), download:()=>document.getElementById("project-file-download").click(),
    rename:()=>{ $("#project-title").focus(); $("#project-title").select(); }, export:download,
    figure:()=>$("[data-workspace-tab=figure]").click(), table:()=>$("[data-workspace-tab=data]").click(),
    editor:()=>changeEditor(true), split:()=>$("#workspace-add-pane").click(), preferences:()=>$("#settings-button").click(),
    report:()=>$("#report-issue").click(), help:()=>$(".doc-assist").click(), search:findTool,
    watch:()=>$("[data-help-videos]").click(), tutorials:()=>window.open("/tutorial","_blank","noopener"),
  };
  for (const [key,selector] of Object.entries(sheetCommands)) {
    actions[key]=()=>{
      actions.table();
      sheet.querySelector(selector).click();
    };
  }
  $("[data-formula-picker]")?.addEventListener("click",actions.function);
  const menus=$(".document-menus");
  const triggers=Array.from(menus.querySelectorAll("[data-menu]"));
  let active;
  function close(focus=false) {
    if (!active) return;
    const opener=active;
    active=null;
    opener.nextElementSibling.hidden=true;
    opener.setAttribute("aria-expanded","false");
    if (focus) opener.focus();
  }
  const options=()=>Array.from(active.nextElementSibling.querySelectorAll("button:enabled"));
  function open(button,at=0) {
    close();
    active=button;
    const list=button.nextElementSibling;
    button.setAttribute("aria-expanded","true");
    for (const item of list.querySelectorAll("[data-command]")) {
      const key=item.dataset.command;
      const target=sheetCommands[key] && sheet?.querySelector(sheetCommands[key]);
      item.disabled=key in sheetCommands ? !target || target.disabled :
        ["split","export","figure","editor","code"].includes(key) && form.dataset.hasData==="0";
    }
    list.hidden=false;
    const rect=button.getBoundingClientRect();
    list.style.top=rect.bottom+2+"px";
    list.style.left=Math.max(6,Math.min(rect.left,innerWidth-list.offsetWidth-6))+"px";
    (options().at(at) || button).focus({preventScroll:true});
  }
  menus.addEventListener("click",e=>{
    const button=e.target.closest("button");
    if (!button) return;
    if (button.dataset.menu) {
      if (button===active) close(true); else open(button);
    } else if (button.dataset.command && !button.disabled) {
      close(true);
      actions[button.dataset.command]();
    }
  });
  menus.addEventListener("pointerover",e=>{
    const button=e.target.closest("[data-menu]");
    if (e.pointerType==="mouse" && active && button && button!==active) open(button);
  });
  menus.addEventListener("keydown",e=>{
    if (e.key==="Tab") { close(true); return; }
    if (!["ArrowDown","ArrowUp","ArrowLeft","ArrowRight","Home","End","Escape"].includes(e.key)) return;
    e.preventDefault(); e.stopPropagation();
    if (e.key==="Escape") { close(true); return; }
    if (e.key==="ArrowLeft" || e.key==="ArrowRight") {
      const index=triggers.indexOf(active||e.target)+(e.key==="ArrowLeft"?-1:1);
      const next=triggers[(index+triggers.length)%triggers.length];
      if (active) open(next); else next.focus();
    } else if(!active) open(e.target,e.key==="ArrowUp"?-1:0);
    else {
      const items=options();
      const index=items.indexOf(e.target)+(e.key==="ArrowUp"?-1:1);
      items[e.key==="Home"?0:e.key==="End"?items.length-1:(index+items.length)%items.length]?.focus();
    }
  });
  document.addEventListener("pointerdown",e=>{ if (!menus.contains(e.target)) close(); },true);
  document.addEventListener("focusin",e=>{ if (!menus.contains(e.target)) close(); });
  window.addEventListener("resize",()=>close());
  document.addEventListener("keydown",e=>{
    if (e.defaultPrevented || e.isComposing || !form.contains(e.target) && e.target!==document.body ||
        document.body.classList.contains("modal-open") || document.querySelector("dialog[open]:not(.watch-side)")) return;
    if (e.altKey && e.code==="Slash" && !e.ctrlKey && !e.metaKey) { e.preventDefault(); close(); findTool(); }
    if ((e.metaKey||e.ctrlKey) && !e.altKey && e.key.toLowerCase()==="s") {
      e.preventDefault(); close(); actions.saved();
    }
  });
})();
