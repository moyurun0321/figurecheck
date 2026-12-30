(() => {
  const root = document.querySelector(".changelog");
  const form = root.querySelector("form");
  const search = form.querySelector("input");
  const [series, order] = form.querySelectorAll("select");
  const count = form.querySelector("output");
  const list = root.querySelector("#change-entries");
  const empty = root.querySelector("#change-empty");
  const entries = Array.from(list.children, row => ({
    row, text: row.textContent.toLowerCase().replace(/\s+/g, " ")
  }));

  function filter() {
    const query = search.value.trim().toLowerCase();
    const version = /^v?\d+(?:\.\d+){1,2}$/.test(query) ? query.replace(/^v/, "") : "";
    let matches = 0;
    for (const {row, text} of entries) {
      const number = row.id.slice(1);
      const found = version ? number === version || number.startsWith(version + ".") : text.includes(query);
      row.hidden = !found || Boolean(series.value && series.value !== row.dataset.series);
      if (!row.hidden) matches++;
    }
    count.textContent = matches + (matches === 1 ? " entry" : " entries");
    empty.hidden = matches > 0;
  }

  function refresh() {
    const scrolled = list.getBoundingClientRect().top < form.offsetHeight;
    filter();
    if (scrolled) form.scrollIntoView({block: "start"});
  }

  function clearFilters() {
    search.value = series.value = "";
    filter();
  }

  search.addEventListener("input", refresh);
  series.addEventListener("change", refresh);
  order.addEventListener("change", () => {
    const rows = entries.map(entry => entry.row);
    list.append(...(order.value === "newest" ? rows.reverse() : rows));
    refresh();
  });
  form.addEventListener("submit", event => event.preventDefault());
  empty.querySelector("button").addEventListener("click", () => {
    clearFilters();
    search.focus();
  });
  root.querySelector("#latest-change").addEventListener("click", clearFilters);
  function linkedEntry() {
    // Keep links from the first preview working after adding patch numbers.
    if (location.hash === "#v0.1" || location.hash === "#v0.2") {
      history.replaceState(history.state, "", location.hash + ".0");
    }
    return document.getElementById(location.hash.slice(1));
  }
  window.addEventListener("hashchange", () => {
    const target = linkedEntry();
    if (target?.parentElement === list) {
      if (target.hidden) clearFilters();
      target.scrollIntoView();
    }
  });
  form.reset();
  form.hidden = false;
  // A filtered list can be thousands of pixels shorter than the full one.
  // On reload, prefer the linked version to the previous scroll offset.
  const target = linkedEntry();
  if (target?.parentElement === list) {
    if (performance.getEntriesByType("navigation")[0]?.type === "reload") {
      history.scrollRestoration = "manual";
    }
    window.addEventListener("pageshow", async () => {
      await document.fonts.ready;
      requestAnimationFrame(() => {
        if (location.hash === "#" + target.id) target.scrollIntoView();
        history.scrollRestoration = "auto";
      });
    }, {once: true});
  }
})();
