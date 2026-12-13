(() => {
  const one = selector => document.querySelector(selector);
  const all = selector => Array.from(document.querySelectorAll(selector));
  const search = one("#science-search");
  const shelf = one("#science-guide-list") || one(".tool-grid");
  if (shelf) {
    const sections = all(search ? ".science-category" : ".tool-card");
    const names = sections.map(s => s.querySelector(".eyebrow").textContent);
    const bar = document.createElement("nav");
    bar.setAttribute("aria-label", "Subjects");
    bar.className = "subjects";
    const refresh = (name, runSearch = true) => {
      for (const option of bar.children) option.setAttribute("aria-pressed", option.textContent === name);
      if (search && runSearch) search.dispatchEvent(new Event("input"));
      sections.forEach((section, i) => {
        section.hidden = (name !== "All" && name !== names[i]) ||
          !!(search && !section.querySelector("[data-guide-card]:not([hidden])"));
      });
      if (search) {
        const n = all(".science-category:not([hidden]) [data-guide-card]:not([hidden])").length;
        one("#science-search-status").textContent = n ? n + (n === 1 ? " guide" : " guides") : "No matches. Try another topic or clear the search.";
      }
    };
    for (const name of new Set(["All", ...names])) {
      const option = document.createElement("button");
      option.type = "button";
      option.textContent = name;
      option.setAttribute("aria-pressed", name === "All");
      option.addEventListener("click", () => refresh(name));
      bar.append(option);
    }
    // Filter after the page's built-in text search, without storing search text.
    if (search) {
      search.addEventListener("input", () => refresh(bar.querySelector('[aria-pressed="true"]').textContent, false));
    }
    (one("#science-search-status") || shelf).before(bar);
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
