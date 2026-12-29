// Dividers live in the grid gaps. Resizing a view must never submit the chart form.
(() => {
  const grid = document.getElementById("workspace-pane-grid");
  if (!grid) return;
  const phone = matchMedia("(max-width:860px), (max-width:980px) and (max-height:540px) and (pointer:coarse)");
  const prefix = "figurecheck-pane-size:" + grid.closest("form").elements.namedItem("sid").value + ":";
  const tracks = new Map();
  let layout = "";
  let drag;

  function ratios(key, n) {
    try {
      const saved = JSON.parse(sessionStorage.getItem(key));
      if (Array.isArray(saved) && saved.length === n && saved.every(v => Number.isFinite(v) && v > 0)) return saved;
    } catch { /* Session storage may be unavailable. */ }
    return Array(n).fill(1);
  }

  function draw(track) {
    const {axis, sizes, min, handles} = track;
    grid.style[axis === "x" ? "gridTemplateColumns" : "gridTemplateRows"] = sizes.map(v => v+"px").join(" ");
    handles.forEach((handle, i) => {
      const pair = sizes[i] + sizes[i+1];
      const percent = px => Math.round(100*px/pair);
      handle.setAttribute("aria-valuemin", percent(min[i]));
      handle.setAttribute("aria-valuemax", percent(pair-min[i+1]));
      handle.setAttribute("aria-valuenow", percent(sizes[i]));
      handle.setAttribute("aria-valuetext", percent(sizes[i])+"%");
    });
  }

  function fit(track, space) {
    const {min, weights} = track;
    const sum = weights.reduce((a,b)=>a+b,0);
    const remaining = Math.max(0, space-min.reduce((a,b)=>a+b,0));
    track.sizes = min.map((m,i) => m+remaining*weights[i]/sum);
    draw(track);
  }

  function setSize(track, i, size) {
    const {sizes, min} = track;
    const pair = sizes[i] + sizes[i+1];
    sizes[i] = Math.max(min[i], Math.min(pair-min[i+1],size));
    sizes[i+1] = pair-sizes[i];
    draw(track);
  }

  function save(track) {
    track.weights = track.sizes.map((v,i)=>Math.max(.001,v-track.min[i]));
    try { sessionStorage.setItem(track.key,JSON.stringify(track.weights)); } catch {}
  }

  function finish(cancel=false) {
    if (!drag) return;
    const {track, index, size, handle, id} = drag;
    drag = undefined;
    if (cancel) setSize(track,index,size);
    else save(track);
    if (handle.hasPointerCapture(id)) handle.releasePointerCapture(id);
    handle.classList.remove("moving");
    grid.removeAttribute("data-resizing");
  }

  function divider(track, i) {
    const vertical = track.axis==="x";
    const handle = document.createElement("div");
    handle.className = "pane-divider";
    handle.tabIndex = 0;
    handle.setAttribute("role","separator");
    handle.setAttribute("aria-orientation",vertical?"vertical":"horizontal");
    const label = "Resize "+(vertical?"columns":"rows")+" "+(i+1)+" and "+(i+2);
    handle.setAttribute("aria-label",label);
    handle.title = label+". Double-click for equal sizes.";
    handle.style[vertical?"gridColumn":"gridRow"] = (i+1)+" / "+(i+2);
    const coordinate = e => vertical ? e.clientX : e.clientY;
    handle.onpointerdown = e => {
      if (e.button!==0 || drag) return;
      e.preventDefault();
      handle.focus({preventScroll:true});
      handle.setPointerCapture(e.pointerId);
      drag = {track,index:i,handle,id:e.pointerId,origin:coordinate(e),size:track.sizes[i]};
      handle.classList.add("moving");
      grid.dataset.resizing=track.axis;
    };
    handle.onpointermove = e => {
      if (drag?.id===e.pointerId) setSize(track,i,drag.size+coordinate(e)-drag.origin);
    };
    handle.onpointerup = e => { if (drag?.id===e.pointerId) finish(); };
    handle.onpointercancel = handle.onlostpointercapture = e => { if (drag?.id===e.pointerId) finish(true); };
    const reset = () => {
      setSize(track,i,(track.sizes[i]+track.sizes[i+1])/2);
      save(track);
    };
    handle.ondblclick = reset;
    handle.onkeydown = e => {
      const step = e.shiftKey ? 48 : 12;
      if (e.key==="Escape" && drag) finish(true);
      else if (e.key==="Enter") reset();
      else if (e.key==="Home") setSize(track,i,0);
      else if (e.key==="End") setSize(track,i,Infinity);
      else if (e.key===(vertical?"ArrowLeft":"ArrowUp")) setSize(track,i,track.sizes[i]-step);
      else if (e.key===(vertical?"ArrowRight":"ArrowDown")) setSize(track,i,track.sizes[i]+step);
      else return;
      e.preventDefault();
      e.stopPropagation();
      save(track);
    };
    grid.append(handle);
    return handle;
  }

  function layoutGrid() {
    const pages = [...grid.querySelectorAll(":scope > .workspace-page.active")].sort((a,b)=>a.style.order-b.style.order);
    const n = pages.length;
    const width = grid.clientWidth, height = grid.clientHeight;
    const enabled = n>1 && !phone.matches && width>0 && height>0;
    const columns = width<650 ? 1 : n===4 ? 2 : width<860 && n===3 ? 1 : n;
    const rows = Math.ceil(n/columns);
    const key = enabled ? pages.map(p=>p.dataset.workspacePage).join(",")+":"+columns : "";
    if (key!==layout) {
      finish(true);
      tracks.clear();
      grid.querySelectorAll(".pane-divider").forEach(el=>el.remove());
      grid.style.gridTemplateColumns = grid.style.gridTemplateRows = "";
      grid.toggleAttribute("data-dividers",enabled);
      layout = key;
      if (!enabled) return;
      for (const [axis,count] of [["x",columns],["y",rows]]) {
        if (count===1) {
          grid.style[axis==="x"?"gridTemplateColumns":"gridTemplateRows"]="minmax(0,1fr)";
          continue;
        }
        const id = prefix+key+":"+axis;
        const track = {axis,key:id,weights:ratios(id,count),min:[],sizes:[],handles:[]};
        for (let i=0;i<count-1;i++) track.handles.push(divider(track,i));
        tracks.set(axis,track);
      }
    }
    if (!enabled || drag) return;
    const style = getComputedStyle(grid);
    for (const [axis,track] of tracks) {
      const count = track.weights.length;
      const horizontal = axis==="x";
      const padding = parseFloat(horizontal?style.paddingLeft:style.paddingTop)*2;
      const gap = parseFloat(horizontal?style.columnGap:style.rowGap);
      const space = (horizontal ? width : height)-padding-(count-1)*gap;
      const minimum = horizontal ? Math.min(280,space/count*.78) : Math.max(200,Math.min(250,space/count*.72));
      track.min = Array(count).fill(minimum);
      fit(track,space);
    }
  }
  new ResizeObserver(layoutGrid).observe(grid);
  window.addEventListener("blur",()=>finish(true));
  phone.addEventListener("change",layoutGrid);
  document.addEventListener("figurecheck-chat-pane",layoutGrid);
  layoutGrid();
})();
