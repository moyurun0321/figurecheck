(() => {
  const studio = window.figurecheckStudio;
  const dialog = document.querySelector("#project-figures");
  if (!studio || !dialog) return;
  const list = dialog.querySelector("[data-current-figures]");
  const archive = dialog.querySelector("[data-figure-archive]");
  const pair = dialog.querySelector("[data-figure-pair]");
  const editor = dialog.querySelector("#figure-name-form");
  const toolbar = dialog.querySelector(".book-actions");
  const input = editor.querySelector("input");
  const output = dialog.querySelector("output");
  let book, target, action, busy = false;
  const make = (parent, tag, text) => {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    parent.append(el);
    return el;
  };
  const button = (parent, label, fn) => {
    const el = make(parent,"button",label);
    el.type = "button";
    el.className = "button compact";
    el.onclick = fn;
    return el;
  };
  function edit(mode, entry) {
    if (busy || !book) return;
    target = entry.id;
    action = mode;
    const rename = mode === "rename-figure";
    input.value = rename ? entry.name : mode === "duplicate-figure" ?
      (entry.name.slice(0,91) + " copy") : "Figure " + (book.figures.length + 1);
    editor.querySelector("[type=submit]").textContent = rename ? "Rename" : "Create figure";
    editor.hidden = false;
    toolbar.hidden = true;
    output.textContent = "";
    input.focus();
    input.select();
    dialog.scrollTop = 0;
  }
  function hideEditor() {
    editor.hidden = true;
    toolbar.hidden = false;
  }
  function current() {
    return book.figures.find(entry=>entry.id === book.active);
  }
  function render(data) {
    book=data;
    hideEditor();
    list.replaceChildren();
    const older=archive.querySelector("ol");
    older.replaceChildren();
    const active=current();
    document.querySelectorAll("[data-figure-name]").forEach(el=>el.textContent=active.name);
    for(const entry of [active,...book.figures.filter(item=>item!==active)]) {
      const row = make(entry.archived ? older : list,"li");
      const text = make(row,"div");
      make(text,"strong",entry.name);
      if (entry === active) {
        row.setAttribute("aria-current","true");
        make(text,"small","Current");
      }
      make(text,"p",[entry.source,entry.y && entry.x ? entry.y+" vs "+entry.x : "",
                     entry.fit==="None"?"":entry.fit].filter(Boolean).join(" · "));
      const actions = make(row,"div");
      actions.className="row-actions";
      if (entry.archived) {
        button(actions,"Restore",()=>request("restore-figure",entry.id));
        continue;
      }
      if (entry!==active) {
        button(actions,"Open",()=>request("open-figure",entry.id));
        button(actions,"Compare",()=>request("compare-figure",entry.id));
      }
      button(actions,"Rename",()=>edit("rename-figure",entry));
      if (entry!==active) button(actions,"Archive",()=>request("archive-figure",entry.id));
    }
    archive.hidden = !older.childElementCount;
  }
  function compare(data,id) {
    const container=pair.querySelector("div");
    container.replaceChildren();
    const other=book.figures.find(item=>item.id===id);
    for (const [entry,src] of [[current(),data.current],[other,data.preview]]) {
      const figure=make(container,"figure");
      const caption=make(figure,"figcaption",entry.name);
      make(caption,"small",entry.source);
      const image=make(figure,"img");
      image.alt=entry.name;
      image.onerror=()=>{image.remove();make(figure,"p","This view needs attention. Check its columns, fit and range.");};
      image.src=src;
      if(entry===other)button(figure,"Open figure",()=>request("open-figure",entry.id));
    }
    for(const node of [toolbar,editor,archive,list])node.hidden=true;
    pair.hidden=false;
    dialog.classList.add("comparing");
    dialog.scrollTop=0;
    dialog.querySelector("[data-end-compare]").focus();
  }
  function endCompare() {
    pair.hidden=true;
    pair.querySelector("div").replaceChildren();
    dialog.classList.remove("comparing");
    list.hidden=false;
    if(book)render(book);
  }
  async function request(op,id,name) {
    if (busy) return;
    busy=true;
    dialog.setAttribute("aria-busy","true");
    output.textContent = "Loading figures…";
    try {
      if (window.figurecheckSaveTableOnly && !await window.figurecheckSaveTableOnly()) {
        throw Error("Finish the spreadsheet edit before changing figures.");
      }
      const response=await fetch("/analysis",{method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({action:op,target:id,name,query:studio.values().toString()})});
      const data=await response.json();
      if (!response.ok||data.error)throw Error(data.error||"Unable to open this figure.");
      output.textContent="";
      if(data.location) {
        const next=new URL(data.location,location.origin);
        if (next.origin!==location.origin||next.pathname!=="/app") throw Error("Unexpected figure address.");
        if(!dialog.open)return;
        // The destination autosaves the chosen figure. Do not race it with a stale save.
        window.figurecheckLeaving?.();
        location.assign(next.href);
        return;
      }
      if(data.preview) {
        compare(data,id);
        return;
      }
      render(data);
      if (op!=="figures") document.dispatchEvent(new CustomEvent("figurecheck-project-changed"));
    } catch (error) {output.textContent=error.message;}
    finally {busy=false;dialog.removeAttribute("aria-busy");}
  }
  dialog.querySelectorAll("[data-figure-create]").forEach(b=>b.onclick=()=>{
    if(book)edit(b.dataset.figureCreate,current());
  });
  dialog.querySelector("[data-end-compare]").onclick=endCompare;
  dialog.querySelector("[data-cancel-name]").onclick=hideEditor;
  editor.onsubmit=event=>{
    event.preventDefault();
    if(input.value.trim())request(action,target,input.value.trim());
    else {output.textContent="Enter a figure name.";input.focus();}
  };
  document.querySelectorAll("[data-figures]").forEach(b=>b.addEventListener("click",()=>{
    studio.closeFigureContextMenu();
    endCompare();hideEditor();
    dialog.showModal();
    request("figures");
  }));
})();
