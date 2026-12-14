/* Shared navigation and on-demand video viewer. Keep the working sheet mounted. */
(() => {
  const $ = (selector,node=document) => node.querySelector(selector);
  const version = document.currentScript.dataset.version;
  const menu = $('[aria-controls="site-links"]');
  if (menu) {
    const close = () => menu.setAttribute("aria-expanded","false");
    menu.addEventListener("click",()=>menu.setAttribute("aria-expanded",String(menu.getAttribute("aria-expanded")!=="true")));
    document.addEventListener("click",e=>{if (!menu.contains(e.target)) close();});
    document.addEventListener("keydown",e=>{
      if(e.key==="Escape" && menu.getAttribute("aria-expanded")==="true") {close();menu.focus();}
    });
    $(".site-mast").addEventListener("focusout",e=>{if (!$(".site-mast").contains(e.relatedTarget)) close();});
    for (const link of document.querySelectorAll("#site-links a")) {
      if (location.pathname===link.pathname || location.pathname.startsWith(link.pathname+"/"))
        link.setAttribute("aria-current","page");
    }
  }
  const preferences = $("[data-start-preferences]");
  if (preferences) {
    const options=$("#workspace-options");
    const selected = () => {
      const checked = $('#upload-form [name=mode_choice]:checked');
      if (checked) $("#mode-summary").textContent=checked.parentElement.querySelector("strong").textContent;
    };
    selected();
    preferences.addEventListener("click",()=>{
      options.hidden=!options.hidden;
      preferences.setAttribute("aria-expanded",String(!options.hidden));
      if (!options.hidden) options.scrollIntoView({block:"nearest"});
    });
    const box = $(".upload-sheet");
    for (const name of ["dragenter","dragover"]) box.addEventListener(name,e=>{
      if (!e.dataTransfer.types.includes("Files")) return;
      box.classList.add("drop-active");
    });
    for (const name of ["dragleave","drop","dragend"]) box.addEventListener(name,()=>box.classList.remove("drop-active"));
  }
  // A single, same-origin catalogue. Neither the table nor the question is part of a lesson request.
  const working = !!$("#figure-form");
  let panel, video, source, opener, catalog, pending, currentStep, progress;
  const timeKey = id => "fc-video:"+version+":"+id;
  const watchTime = id => {
    try {return Math.max(0,Math.min(26,Number(localStorage.getItem(timeKey(id)))||0));}
    catch {return 0;}
  };
  const clipURL = (id,extension) => "/static/lessons/"+id+"."+extension+"?v="+version;
  function saveTime(video,source) {
    if (!source || !video?.readyState || !video.currentSrc.endsWith(clipURL(source,"mp4"))) return;
    try {
      if (video.ended || video.currentTime>=video.duration-.3) localStorage.removeItem(timeKey(source));
      else if(video.currentTime>.5) localStorage.setItem(timeKey(source),String(Math.floor(video.currentTime)));
    } catch {}
  }
  const remember = () => saveTime(video,source);
  const inline = $("#lesson-video[data-recording]");
  if (inline) {
    const id = inline.dataset.recording;
    const store = () => saveTime(inline,id);
    inline.addEventListener("pause",store);
    inline.addEventListener("ended",store);
    window.addEventListener("pagehide",store);
    const resume = watchTime(id);
    if (resume && !new URLSearchParams(location.search).has("step")) {
      inline.addEventListener("play",()=>{
        if (inline.currentTime < .3) inline.currentTime = resume;
      },{once:true});
    }
  }
  function follow() {
    if (!catalog || !source || !catalog[source]) return;
    const buttons=$(".watch-steps",panel).querySelectorAll("button");
    const index=Math.min(buttons.length-1,Math.floor(video.currentTime/7));
    if(index<0 || currentStep===index) return;
    currentStep=index;
    buttons.forEach((button,i)=>{
      if(index===i) button.setAttribute("aria-current","step"); else button.removeAttribute("aria-current");
    });
    $(".watch-text",panel).textContent=catalog[source].steps[index].text;
  }
  function pause() {
    remember();
    if (video && !video.paused) video.pause();
  }
  function leave() {
    pause();
    pending=null;
    if(panel.open) panel.close();
    panel.hidden=true;
    if (opener?.isConnected && opener.getClientRects().length) opener.focus({preventScroll:true});
    else if (working) $("#tutorial-guide-button")?.focus({preventScroll:true});
  }
  function seek(time) {
    progress=0;
    video.currentTime=time;
    video.play().catch(()=>{});
    follow();
  }
  function iconButton(action,title,icon) {
    return '<button type="button" data-player="'+action+'" title="'+title+'" aria-label="'+title+
      '" data-phone-icon="'+icon+'"></button>';
  }
  function build() {
    panel=document.createElement("dialog");
    panel.className="watch-desk"+(working?" watch-side":"");
    panel.setAttribute("aria-labelledby","watch-title");
    panel.innerHTML='<header><h2 id="watch-title">Video tutorials</h2>'+
      iconButton("browse","Browse video tutorials","listvideo")+
      (working?iconButton("side","Move video to the other side","split")+
        iconButton("shrink","Minimize lesson","minimize")+
        iconButton("expand","Restore lesson","expand"):"")+
      iconButton("close","Close lesson","close")+'</header>'+
      '<div class="watch-body"><section class="watch-library" hidden>'+
      '<input type="search" placeholder="Search lessons" aria-label="Search lessons" autocomplete="off"><div class="watch-items"></div></section>'+
      '<section class="watch-current"><video controls playsinline preload="none" aria-labelledby="watch-title"></video>'+
      '<div class="watch-steps" role="group" aria-label="Go to step"></div><p class="watch-text"></p></section>'+
      '<p class="watch-notice" role="status" hidden></p>'+
      '<footer><a href="/tutorial" target="_blank" rel="noopener">All tutorials</a>'+
      '<form action="/tutorial/start" method="post" target="_blank" rel="noopener">'+
      '<button type="submit" name="slug">Try in new project <span data-phone-icon="open"></span></button></form></footer></div>';
    document.body.append(panel);
    video=$("video",panel);
    video.addEventListener("timeupdate",follow);
    video.addEventListener("pause",remember);
    video.addEventListener("loadedmetadata",()=>{
      if (progress && progress<video.duration-1) video.currentTime=progress;
      progress=0;
    });
    video.addEventListener("ended",()=>{
      remember();
      $(".watch-notice",panel).hidden=true;
    });
    video.addEventListener("error",()=>{
      if (!source) return;
      const note=$(".watch-notice",panel);
      note.hidden=false;
      note.textContent="Video unavailable. Open the guide for the written steps.";
    });
    panel.addEventListener("click",e=>{
      const op=e.target.closest("[data-player]")?.dataset.player;
      if (op==="close" || (e.target===panel && !working)) leave();
      if (op==="browse") open(null);
      if (op==="side") panel.classList.toggle("watch-left");
      if (op==="shrink"||op==="expand") {
        if(op==="shrink") pause();
        panel.classList.toggle("watch-small",op==="shrink");
        $('[data-player="'+(op==="shrink"?"expand":"shrink")+'"]',panel).focus();
      }
    });
    panel.addEventListener("cancel",e=>{e.preventDefault();leave();});
    panel.addEventListener("keydown",e=>{
      if (e.key==="Escape" && !document.fullscreenElement) {
        e.preventDefault(); e.stopPropagation(); leave();
      }
    });
    $("input",panel).addEventListener("input",showList);
    window.addEventListener("pagehide",pause);
  }

  function showList() {
    const list=$(".watch-items",panel);
    list.replaceChildren();
    const words=$("input",panel).value.toLowerCase().trim().split(/\s+/);
    let shown=0;
    for (const [slug,item] of Object.entries(catalog)) {
      const text=[slug,item.title,...item.steps.map(step=>step.text)].join(" ").toLowerCase();
      if (!words.every(word=>text.includes(word))) continue;
      const button=document.createElement("button");
      button.type="button";
      const img=document.createElement("img");
      img.width=104;img.height=58;img.loading="lazy";img.alt="";
      img.src=clipURL(slug,"jpg");
      const span=document.createElement("span");
      span.textContent=item.title;
      const time=document.createElement("small");
      time.textContent=watchTime(slug)>0?"Resume":"0:28";
      button.append(img,span,time);
      button.onclick=()=>open(slug);
      list.append(button);shown++;
    }
    if(!shown) list.textContent="No matches. Try a tool name or clear the search.";
  }
  function loadDetails(id) {
    if (id!==source || !panel.open) return;
    if (!id) {
      showList();
      if (!matchMedia("(pointer:coarse)").matches) $("input",panel).focus({preventScroll:true});
      return;
    }
    const item=catalog[id];
    if (!item) return;
    $("#watch-title",panel).textContent=item.title;
    const steps=$(".watch-steps",panel);
    steps.replaceChildren();
    item.steps.forEach(({name},i)=>{
      const button=document.createElement("button");
      button.type="button";
      button.textContent=(i+1)+". "+name;
      button.onclick=()=>seek(i*7);
      steps.append(button);
    });
    currentStep=-1; follow();
  }
  function open(id) {
    if (!panel) build();
    pause(); source=id; currentStep=-1;
    panel.hidden=false;
    panel.scrollTop=0;
    panel.classList.remove("watch-small");
    if (!panel.open) {if(working) panel.show(); else panel.showModal();}
    $(".watch-library",panel).hidden=!!id;
    $(".watch-current",panel).hidden=!id;
    $(".watch-notice",panel).hidden=true;
    $(".watch-steps",panel).replaceChildren();
    $(".watch-text",panel).textContent="";
    $("[data-player=browse]",panel).hidden=!id;
    const form=$("form",panel);
    form.hidden=!id;
    $("footer a",panel).href=id?"/tutorial/"+id:"/tutorial";
    $("footer a",panel).textContent=id?"Read guide":"All tutorials";
    $("#watch-title",panel).textContent=id?"Video lesson":"Video tutorials";
    if(id) {
      $("button",form).value=id;
      progress=watchTime(id);
      const url=clipURL(id,"mp4");
      if(video.getAttribute("src")!==url || video.error) {
        const track=document.createElement("track");
        track.kind="captions";track.srclang="en";track.label="English";track.src=clipURL(id,"vtt");
        video.replaceChildren(track);
        video.poster=clipURL(id,"jpg");
        video.src=url;
      } else {
        video.currentTime=progress;progress=0;
      }
      video.play().catch(()=>{});
    } else $("input",panel).value="";
    if (catalog) {loadDetails(id);return;}
    const ticket=pending={};
    fetch("/static/glass/videos.json?v="+version).then(r=>r.json()).then(data=>{
      if (ticket!==pending) return;
      catalog=data;
      loadDetails(id);
    }).catch(()=>{
      if (ticket!==pending) return;
      const message=$(".watch-notice",panel);
      message.hidden=false;message.textContent="Could not load the steps. Open the written guide below.";
    });
  }
  document.addEventListener("click",e=>{
    if(e.defaultPrevented||e.shiftKey||e.metaKey||e.ctrlKey||e.altKey) return;
    const target=e.target.closest("[data-lesson], [data-help-videos], #fit-guide");
    if (!target || target.closest(".watch-desk") || typeof HTMLDialogElement==="undefined") return;
    const id=target.dataset.lesson || target.getAttribute("href")?.match(/^\/tutorial\/([a-z0-9-]+)#watch$/)?.[1];
    if(!target.hasAttribute("data-help-videos") && (!id || !/^[a-z0-9-]+$/.test(id))) return;
    e.preventDefault();
    opener=target;open(id||null);
  });
})();
