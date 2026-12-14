(() => {
  const one = selector => document.querySelector(selector);
  const all = selector => Array.from(document.querySelectorAll(selector));
  const library = one(".subject-library");
  if (library) {
    const search = library.querySelector('input[type="search"]');
    const status = library.querySelector(".search-status");
    const groups = all(".science-category");
    const cards = all("[data-guide-card], .tool-card").map(card => ({
      card,
      subject:(card.closest(".science-category") || card).querySelector(".eyebrow").textContent,
      terms:(card.dataset.search || card.textContent).toLowerCase()
    }));
    const names = [...new Set(cards.map(item=>item.subject)), "All"];
    const bar = document.createElement("nav");
    bar.className = "library-filters";
    bar.setAttribute("aria-label","Subjects");
    const label = document.createElement("strong");
    label.textContent="Topics";
    bar.append(label);
    const labels = new Map();
    const slug = name=>name.toLowerCase().replace(/[^a-z]+/g,"-");
    const links = new Map();
    function render() {
      const words=search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
      const subject=words.length?"All":labels.get(location.hash.slice(1))||names[0];
      let visible=0;
      for(const item of cards){
        item.card.hidden=(subject!=="All" && subject!==item.subject) ||
          !words.every(word=>item.terms.includes(word));
        if(!item.card.hidden) visible++;
      }
      for(const section of groups){
        const n=section.querySelectorAll("[data-guide-card]:not([hidden])").length;
        section.hidden=!n;
        section.querySelector(".section-heading span:last-child").textContent=n+(n===1?" guide":" guides");
      }
      for (const [name,link] of links) {
        if (name===subject) link.setAttribute("aria-current","true"); else link.removeAttribute("aria-current");
      }
      const noun=groups.length?"guide":"tool";
      status.textContent=!visible ? "No matches. Try a different word or clear the search." :
        words.length ? visible+" "+noun+(visible===1?"":"s")+" found" : "";
    }
    for(const name of names){
      const link=document.createElement("a");
      link.textContent=name==="All"?"All "+(groups.length?"guides":"tools"):name;
      link.href="#"+slug(name);
      link.dataset.topic="";
      labels.set(slug(name),name);
      links.set(name,link);
      link.addEventListener("click",event=>{
        if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
        event.preventDefault();
        search.value="";
        if(location.hash!==link.hash) history.pushState(null,"",link.hash);
        render();
        if(bar.closest(".subject-content").getBoundingClientRect().top < 0)
          bar.closest(".subject-content").scrollIntoView({block:"start"});
        link.scrollIntoView({block:"nearest",inline:"nearest"});
      });
      bar.append(link);
    }
    status.before(bar);
    search.addEventListener("input",render);
    window.addEventListener("hashchange",()=>{search.value="";render();});
    render();
  }

  // Keep real, linkable topics on desktop and use the device's picker on small screens.
  const topics = one(".library-filters");
  if (topics) {
    const links = Array.from(topics.querySelectorAll("[data-topic]"));
    const picker = document.createElement("select");
    picker.setAttribute("aria-label",topics.getAttribute("aria-label"));
    for (const link of links) picker.add(new Option(link.textContent,link.hash));
    picker.addEventListener("change",()=>links[picker.selectedIndex]?.click());
    const sync = () => { picker.value=topics.querySelector("[aria-current]")?.hash || links[0].hash; };
    const label = document.createElement("label");
    label.className = "topic-picker";
    label.append("Topic",picker);
    topics.append(label);
    sync();
    new MutationObserver(sync).observe(topics,{subtree:true,attributeFilter:["aria-current"]});
  }

  const form = one("[data-lab]");
  if (!form) return;
  const field = one("#lab-raw");
  const open = form.querySelector('[type="submit"]');
  const compute = one("[data-compute]");
  const result = form.querySelector("output");
  const equation = one("[data-equation]");
  const score = one("[data-score]");
  const error = one("[data-error]");
  let revision = 0;
  function edit() {
    revision++;
    compute.disabled = false;
    open.disabled = true;
    result.textContent = "Not calculated";
    score.textContent = equation.textContent = error.textContent = "";
  }
  async function calculate() {
    edit();
    const ticket = revision;
    compute.disabled = true;
    result.textContent = "Calculating…";
    try {
      const response = await fetch("/lab/calculate", {method: "POST", body: new URLSearchParams(new FormData(form))});
      const body = await response.json();
      if (revision !== ticket) return;
      if (body.error) {
        result.textContent = "Check inputs";
        error.textContent = body.error;
        return;
      }
      result.textContent = body.value;
      equation.textContent = body.equation;
      score.textContent = "R² = " + body.r2 + " · " + body.n + " observations";
      open.disabled = false;
    } catch {
      if (revision === ticket) result.textContent = "Connection interrupted. Try again.";
    } finally {
      if (revision === ticket) compute.disabled = false;
    }
  }
  form.addEventListener("reset", () => setTimeout(calculate));
  field.addEventListener("input", edit);
  compute.addEventListener("click", calculate);
})();
