// Keep one workspace, one spreadsheet undo stack and one autosaver, even across windows.
(() => {
  const views = window.figurecheckViews;
  const grid = document.getElementById("workspace-pane-grid");
  const strip = document.querySelector(".workspace-toolbar .workspace-tabs");
  if (!views || !grid || !strip) return;
  const phone = matchMedia("(max-width:860px), (max-width:980px) and (max-height:540px) and (pointer:coarse)");
  const tabs = () => [...strip.querySelectorAll("[data-workspace-tab]")];
  const pages = new Map([...grid.querySelectorAll("[data-workspace-page]")].map(p => [p.dataset.workspacePage,p]));
  const orderKey = "figurecheck-view-order:" + grid.closest("form").elements.namedItem("sid").value;
  const windows = new Map();
  const popButton = document.querySelector(".workspace-toolbar [data-popout-view]");
  const notice = document.createElement("div");
  notice.className = "pane-notice";
  notice.setAttribute("role","status");
  notice.hidden = true;
  document.body.append(notice);
  let dismiss;
  function announce(message) {
    notice.textContent = message;
    notice.hidden = false;
    clearTimeout(dismiss);
    dismiss = setTimeout(()=>notice.hidden=true,4000);
  }
  function tabName(button) {
    const name = button.dataset.workspaceTab;
    const match = candidate => name===candidate || (name==="figure" && candidate.startsWith("figure-"));
    return match(views.focused()) ? views.focused() : views.names().find(match) || name;
  }
  function reorder(button, anchor, after) {
    if (!button || !anchor || anchor === button) return;
    if (after) anchor.after(button); else anchor.before(button);
    button.focus({preventScroll:true});
    try { sessionStorage.setItem(orderKey, JSON.stringify(tabs().map(b=>b.dataset.workspaceTab))); } catch {}
    const names = views.names();
    const name = tabName(button), target = tabName(anchor);
    if (names.includes(name) && names.includes(target)) views.move(name,target,after);
  }
  try {
    const order = JSON.parse(sessionStorage.getItem(orderKey));
    if (Array.isArray(order)) for (const name of order.slice(0,4)) {
      const button = tabs().find(tab=>tab.dataset.workspaceTab===name);
      if (button) strip.append(button);
    }
  } catch {}
  const defaultTitle = popButton.title;
  function popTitle() {
    const title = views.focused() === "chat" ? "Undock chat" :
      views.focused() === "editor" ? "Return chart editor to sidebar" : defaultTitle;
    popButton.title = title;
    popButton.setAttribute("aria-label",title);
  }
  document.addEventListener("figurecheck-chat-pane",popTitle);
  popTitle();
  for (const header of grid.querySelectorAll(".workspace-pane-header")) {
    const button = popButton.cloneNode(false);
    button.setAttribute("aria-label","Pop out " + header.querySelector("strong").textContent);
    button.title = "Pop out in a new window";
    header.querySelector("[data-close-workspace-pane]").before(button);
  }

  // Copy only displayed readings, not controls, scripts, form inputs or project URLs.
  function copyResults(source, dest) {
    for (const node of source.childNodes) {
      if (node.nodeType === 3) dest.append(node.textContent);
      else if (node.nodeType === 1 && !node.matches("script,style,button,select,input,textarea,svg,[hidden]") &&
               getComputedStyle(node).display !== "none") {
        const tag = /^(div|span|h[1-6]|p|ul|ol|li|strong|small|table|thead|tbody|tr|th|td|sub|sup|br|b|code)$/i.test(node.tagName)
          ? node.tagName : "div";
        const child = dest.ownerDocument.createElement(tag);
        copyResults(node,child);
        dest.append(child);
      }
    }
  }

  function tableView(page, main, status, tools) {
    const doc = main.ownerDocument, table = doc.createElement("table");
    const editor = page.querySelector(".table-editor");
    if (!editor || !window.figurecheckSheet) {
      return () => { main.replaceChildren(); copyResults(page, main); };
    }
    const actions = new Map();
    for (const button of editor.querySelectorAll('[data-icon="undo"],[data-icon="redo"],[data-sheet-page]')) {
      const proxy = doc.createElement("button");
      proxy.textContent = button.getAttribute("aria-label");
      proxy.onclick = () => button.click();
      actions.set(button,proxy);
      tools.append(proxy);
    }
    main.append(table);
    let editing = null, previous = "", conflict = "";
    const raw = cell => cell.dataset.cellFormula || cell.value;
    function commit(value = editing?.input.value) {
      if (!editing) return;
      const {cell, row, offset} = editing;
      editing = null;
      if (previous !== value) {
        const applied = offset === editor.dataset.rowOffset && row === cell.closest("tr")?.dataset.rowId &&
          window.figurecheckSheet.editFromPane(cell,previous,value);
        // Enter also focuses the next cell. Keep conflicts visible until a successful edit.
        conflict = applied ? "" : "That cell changed in the main table. Your last edit was not applied.";
      }
      refresh();
    }
    function refresh() {
      const error = editor.querySelector("#table-inline-error");
      status.textContent = conflict || (error && !error.hidden ? error.textContent :
        editor.querySelector("#table-save-state")?.textContent || "");
      for (const [source,proxy] of actions) {
        proxy.disabled = source.disabled;
        proxy.hidden = !!source.closest("[hidden]");
      }
      const rows = [...editor.querySelectorAll(".data-table tbody tr")];
      const headers = [...editor.querySelectorAll("[data-sheet-column-header]")];
      if (table.rows.length !== rows.length+1 || table.rows[0]?.cells.length !== headers.length+1) {
        if (editing) return;
        table.replaceChildren();
        const head = table.createTHead().insertRow();
        for (let i=0;i<=headers.length;i++) head.append(doc.createElement("th"));
        const body = table.createTBody();
        for (let i=0;i<rows.length;i++) {
          const tr = body.insertRow();
          tr.append(doc.createElement("th"));
          for (let j=0;j<headers.length;j++) tr.insertCell().append(doc.createElement("input"));
        }
      }
      headers.forEach((head,i)=>table.rows[0].cells[i+1].textContent =
        head.querySelector(".table-header-input")?.value || head.querySelector(".sheet-column-letter")?.textContent);
      rows.forEach((row,i)=>{
        const tr = table.rows[i+1];
        tr.cells[0].textContent = row.querySelector("[data-sheet-row-select]")?.textContent;
        row.querySelectorAll("[data-sheet-cell]").forEach((cell,j)=>{
          const input = tr.cells[j+1]?.firstElementChild;
          if (!input || editing?.input === input) return;
          input.source = cell;
          if (input.value !== cell.value) input.value = cell.value;
          input.setAttribute("aria-label",cell.getAttribute("aria-label"));
          input.disabled = cell.disabled || cell.readOnly;
        });
      });
    }
    table.addEventListener("focusin", e => {
      const cell = e.target.source;
      if (!cell) return;
      previous = raw(cell);
      editing = {cell, input:e.target, row:cell.closest("tr").dataset.rowId, offset:editor.dataset.rowOffset};
      e.target.value = previous;
      e.target.select();
    });
    table.addEventListener("focusout",()=>commit());
    table.addEventListener("paste",event=>{
      const text = event.clipboardData?.getData("text/plain");
      if (!editing || !text || !/[\r\n\t]/.test(text)) return;
      event.preventDefault();
      commit(text);
      event.target.blur();
    });
    table.onkeydown = e => {
      if (!editing || e.isComposing) return;
      if ((e.ctrlKey || e.metaKey) && ["z","y"].includes(e.key.toLowerCase()) && previous === editing.input.value) {
        e.preventDefault();
        e.target.blur();
        const icon = e.shiftKey || e.key.toLowerCase() === "y" ? "redo" : "undo";
        editor.querySelector('[data-icon="'+icon+'"]')?.click();
        refresh();
        return;
      }
      if (e.key === "Escape") {
        editing.input.value = previous;
        e.target.blur();
      } else if (e.key === "Enter" || e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        const td = e.target.parentElement;
        const backwards = e.key === "ArrowUp" || (e.key === "Enter" && e.shiftKey);
        const row = td.parentElement.rowIndex+(backwards?-1:1);
        e.target.blur();
        if (!conflict) table.rows[row]?.cells[td.cellIndex]?.firstElementChild?.focus();
      }
    };
    doc.defaultView.addEventListener("pagehide",()=>commit(),{once:true});
    return refresh;
  }

  function popOut(name) {
    const page = pages.get(name);
    if (!page || phone.matches) return;
    if (name === "editor") {
      if (views.names().includes(name)) views.detach(name);
      return;
    }
    if (name === "chat") {
      page.querySelector(".help-dock-toggle")?.click();
      return;
    }
    const prior = windows.get(name);
    if (prior && !prior.closed) { prior.focus(); return; }
    const child = window.open("about:blank","_blank","popup,width=950,height=690");
    if (!child) {
      announce("Your browser blocked the new window. Allow pop-ups for FigureCheck or use Split view.");
      return;
    }
    child.opener = null;
    const doc = child.document;
    const label = page.querySelector(".workspace-pane-header strong").textContent;
    doc.title = label + " | FigureCheck";
    const style = doc.createElement("style");
    style.textContent = [
      "body{font:14px system-ui;margin:0;height:100dvh;display:flex;flex-direction:column;color:var(--text);background:var(--bg)}",
      "header{display:flex;align-items:center;gap:8px;flex-wrap:wrap;padding:9px 14px;background:var(--panel);border-bottom:1px solid var(--line)}",
      "strong{font-size:16px}small{margin-right:auto;color:var(--muted)}",
      "button{font:inherit;color:var(--blue);background:none;border:1px solid var(--line);border-radius:5px;padding:7px 10px;cursor:pointer}",
      "button:disabled{opacity:.45}button:not(:disabled):hover{background:var(--bg)}",
      "main{flex:1;min-height:0;overflow:auto;padding:12px}img{width:100%;height:100%;object-fit:contain}",
      "table{border-spacing:0;background:var(--panel)}th,td{border:solid var(--line);border-width:0 1px 1px 0;padding:6px 10px}",
      "th{position:sticky;top:0;background:var(--bg);font-weight:600}tbody th{left:0;top:auto}",
      "td:has(input){padding:0}input{width:100%;min-width:108px;box-sizing:border-box;border:0;padding:7px 9px;background:transparent;font:inherit;color:inherit}",
      "input:focus{outline:2px solid var(--blue);outline-offset:-2px}"
    ].join("\n");
    doc.head.append(style);
    const header = doc.createElement("header"), title = doc.createElement("strong");
    const status = doc.createElement("small"), back = doc.createElement("button"), main = doc.createElement("main");
    title.textContent = label;
    status.setAttribute("role","status");
    back.textContent = "Return to workspace";
    header.append(title,status);
    doc.body.append(header,main);
    function theme() {
      const palette = getComputedStyle(grid.closest("form"));
      for (const key of ["text","bg","panel","line","muted","desk-blue"]) {
        doc.body.style.setProperty(key==="desk-blue"?"--blue":"--"+key,palette.getPropertyValue("--"+key));
      }
      doc.documentElement.style.colorScheme = getComputedStyle(document.documentElement).colorScheme;
    }
    let update;
    const image = page.querySelector(".plot-preview,.reference-image");
    if (image) {
      const preview = doc.createElement("img");
      preview.alt = image.alt;
      main.append(preview);
      update = () => {
        const visible = !image.matches(".plot-preview") || page.classList.contains("figure-frozen") ||
          grid.closest("form").dataset.hasPoints === "1";
        preview.hidden = !visible;
        if (visible && image.src && preview.src !== image.src) preview.src = image.src;
        status.textContent = !visible ? "No plotted data" : page.classList.contains("figure-frozen") ? "Frozen" : "Live";
      };
    } else if (name === "data") update = tableView(page,main,status,header);
    else update = () => {
      main.replaceChildren();
      copyResults(page.querySelector(".all-results,.workspace-empty") || page, main);
    };
    header.append(back);
    const original = views.names();
    const pos = original.indexOf(name);
    windows.set(name,child);
    views.detach(name);
    const remaining = views.names();
    theme();
    update();
    let pending;
    const refresh = () => {
      clearTimeout(pending);
      pending = setTimeout(()=>{ if (!child.closed) { theme(); update(); } },70);
    };
    const observer = new MutationObserver(refresh);
    observer.observe(document.documentElement,{attributes:true,attributeFilter:["data-theme","class"]});
    observer.observe(image || page,image ? {attributes:true,attributeFilter:["src"]} :
      {subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:["data-row-offset","disabled","hidden"]});
    document.addEventListener("figurecheck-rendered",refresh);
    document.addEventListener("figurecheck-project-changed",refresh);
    // Closing the window via the browser may skip pagehide. Restore at most once.
    const watch = setInterval(()=>{ if (child.closed) rejoin(); },500);
    function rejoin() {
      clearInterval(watch);
      if (windows.get(name) !== child) return;
      windows.delete(name);
      clearTimeout(pending);
      observer.disconnect();
      document.removeEventListener("figurecheck-rendered",refresh);
      document.removeEventListener("figurecheck-project-changed",refresh);
      if (closing || !page.isConnected) return;
      const current = views.names();
      if (pos >= 0 && current.length === remaining.length && current.every((pane,i)=>pane===remaining[i])) {
        views.restore(original,name);
      } else if (!current.includes(name) && current.length < 4 && original.length > 1 && pos >= 0) {
        views.move(name,current[Math.min(pos,current.length-1)],pos >= current.length);
      } else if (current.length < 4 || current.includes(name)) views.focus(name);
    }
    child.addEventListener("pagehide",rejoin,{once:true});
    back.onclick = ()=>{ rejoin(); window.focus(); child.close(); };
  }
  let closing = false;
  window.addEventListener("pagehide",()=>{
    closing = true;
    for (const child of windows.values()) child.close();
  });
  window.addEventListener("pageshow",()=>{ closing=false; });
  document.addEventListener("click",event=>{
    const trigger = event.target.closest("[data-popout-view]");
    if (trigger) popOut(trigger.closest("[data-workspace-page]")?.dataset.workspacePage || views.focused());
  });

  // Pointer capture keeps dragging reliable over the graph image and the spreadsheet.
  let drag, ignoreClick;
  function targetAt(x,y) {
    const over = document.elementFromPoint(x,y);
    const anchor = over?.closest("[data-workspace-tab]");
    if (anchor && drag.tab) {
      const rect = anchor.getBoundingClientRect();
      return {anchor,after:x>rect.left+rect.width/2};
    }
    const pane = over?.closest(".workspace-page.active");
    if (pane && pane.dataset.workspacePage !== drag.name) {
      const rect = pane.getBoundingClientRect();
      const vertical = grid.clientWidth < 650 || (grid.clientWidth < 860 && views.names().length===3);
      const ratio = vertical ? (y-rect.top)/rect.height : (x-rect.left)/rect.width;
      if (ratio <= .3 || ratio >= .7 || !drag.tab || views.names().includes(drag.name)) {
        const after = ratio >= .5;
        return {pane, after, zone:{
          left:rect.left+(!vertical && after ? rect.width/2 : 0),
          top:rect.top+(vertical && after ? rect.height/2 : 0),
          width:rect.width/(vertical?1:2), height:rect.height/(vertical?2:1)
        }};
      }
    }
    if (over?.closest(".workspace-tabs") || (!drag.tab && pane)) return {};
    return {pop:true};
  }
  function finish(cancel) {
    if (!drag) return;
    const {button,tab,id,target,name,label,zone} = drag;
    drag = null;
    if (button.hasPointerCapture(id)) button.releasePointerCapture(id);
    if (!label) return;
    label.remove();zone.remove();
    document.body.removeAttribute("data-moving-pane");
    target?.anchor?.removeAttribute("data-insert");
    ignoreClick = button;
    if (!cancel) setTimeout(()=>ignoreClick=null,0);
    if (cancel) return;
    if (target.anchor) reorder(tab,target.anchor,target.after);
    else if (target.pane) views.move(name,target.pane.dataset.workspacePage,target.after);
    else if (target.pop) popOut(name);
  }
  document.addEventListener("click",event=>{
    if (ignoreClick?.contains(event.target)) { event.preventDefault(); event.stopImmediatePropagation(); }
    ignoreClick = null;
  },true);
  document.addEventListener("pointerdown",event=>{
    ignoreClick = null;
    if (drag || phone.matches || event.button !== 0 || !event.isPrimary) return;
    const tab = event.target.closest(".workspace-tab");
    const button = tab || event.target.closest(".workspace-pane-header,.chat-workspace .help-chat>header,.editor-heading");
    if (!button || (!tab && event.target.closest("button,a,input"))) return;
    const name = tab ? tabName(tab) : button.matches(".editor-heading") ? "editor" :
      button.closest("[data-workspace-page]").dataset.workspacePage;
    drag = {button,tab,name,id:event.pointerId,x:event.clientX,y:event.clientY};
  });
  document.addEventListener("dragstart",event=>{ if (drag) event.preventDefault(); });
  window.addEventListener("blur",()=>finish(true));
  document.addEventListener("pointermove",event=>{
    if (!drag || drag.id!==event.pointerId) return;
    if (!drag.label) {
      if (Math.hypot(event.clientX-drag.x,event.clientY-drag.y)<7) return;
      drag.button.setPointerCapture(drag.id);
      drag.label = document.createElement("div");
      drag.label.className = "pane-drag-label";
      drag.zone = document.createElement("div");
      drag.zone.className = "pane-drop-zone";
      document.body.append(drag.zone,drag.label);
      document.body.setAttribute("data-moving-pane","");
    }
    drag.target?.anchor?.removeAttribute("data-insert");
    const target = drag.target = targetAt(event.clientX,event.clientY);
    const {label,zone} = drag;
    label.textContent = target.pop ? "Pop out in a new window" : target.pane ?
      (views.names().includes(drag.name) ? "Move here" : "Split view") :
      drag.tab?.textContent || "Move pane";
    if (drag.name==="chat" && target.pop) label.textContent = "Undock chat";
    if (drag.name==="editor" && target.pop) label.textContent = "Chart editor sidebar";
    label.style.left = (event.clientX+220 > innerWidth ? event.clientX-220 : event.clientX+16)+"px";
    label.style.top = (event.clientY+60 > innerHeight ? event.clientY-54 : event.clientY+16)+"px";
    if (target.anchor) target.anchor.dataset.insert = target.after ? "after" : "before";
    zone.hidden = !target.zone;
    if (target.zone) for (const [key,value] of Object.entries(target.zone)) zone.style[key] = value+"px";
  });
  document.addEventListener("pointerup",event=>{ if (drag?.id===event.pointerId) finish(false); });
  for (const type of ["pointercancel","lostpointercapture"]) {
    document.addEventListener(type,event=>{ if (drag?.id===event.pointerId) finish(true); });
  }
  window.addEventListener("blur",()=>finish(true));
  document.addEventListener("keydown",event=>{
    if (event.key==="Escape" && drag) { finish(true); event.preventDefault(); event.stopPropagation(); return; }
    if (event.key==="Enter" || event.key===" ") ignoreClick = null;
    const tab = event.target.closest(".workspace-tab");
    if (!tab || !event.shiftKey || !event.altKey || phone.matches) return;
    const visible = tabs().filter(t=>t.getClientRects().length);
    if (event.key==="ArrowUp") popOut(tabName(tab));
    else if (["ArrowLeft","ArrowRight"].includes(event.key)) {
      const after = event.key==="ArrowRight";
      reorder(tab,visible[visible.indexOf(tab)+(after?1:-1)],after);
    } else return;
    event.preventDefault();
    event.stopPropagation();
  },true);
})();
