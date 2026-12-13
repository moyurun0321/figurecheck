(() => {
  const form = document.getElementById("figure-form");
  const stored = form?.elements.namedItem("series_fits");
  if (!stored) return;
  const fields = name => form.elements.namedItem(name);
  const selectors = [document.getElementById("fit-series"), document.getElementById("stats-series")];
  const defaults = JSON.parse(stored.dataset.fitDefaults);
  const color = fields("fit_color");
  let active = selectors[0].value;
  let split = fields("group_col").value || null;
  const entries = () => JSON.parse(stored.value);
  const same = (item, token) => item[2] === split && JSON.stringify(item.slice(0, 2)) === token;

  function current() {
    const values = {};
    for (const [name, fallback] of Object.entries(defaults)) {
      if (name === "excluded_fit_rows") {
        const rows = [...form.querySelectorAll("[name=excluded_fit_rows]")].map(el => el.value);
        if (rows.length) values[name] = rows;
        continue;
      }
      const el = fields(name);
      if (!el || (el === color && color.dataset.autoColor === "1")) continue;
      let value = el.type === "checkbox" ? el.checked : el.value;
      if (el.type === "number") value = value === "" ? fallback : Number(value);
      if (value !== fallback) values[name] = value;
    }
    return values;
  }
  function restore(values) {
    for (const [name, fallback] of Object.entries(defaults)) {
      if (name === "excluded_fit_rows") continue;
      const el = fields(name);
      if (!el) continue;
      const value = values[name] ?? fallback;
      if (el === color) {
        color.dataset.autoColor = value ? "0" : "1";
        color.value = value || fields("data_color").value;
      } else if (el.type === "checkbox") el.checked = value;
      else el.value = value;
      // Update the visible React adapter without queuing another graph refresh.
      el.dispatchEvent(new Event("change"));
      el.dispatchEvent(new Event("input"));
    }
  }
  function exchange(next, column) {
    const target = item => item[2] === column && JSON.stringify(item.slice(0, 2)) === next;
    const saved = entries();
    const record = saved.find(target);
    const keep = saved.filter(item => !target(item) && !same(item, active));
    const old = current();
    if (active && Object.keys(old).length) keep.push([...JSON.parse(active), split, old]);
    return {fits: JSON.stringify(keep), values: record?.[3] || {}};
  }

  // Stage an axis change without altering the live controls until rendering succeeds.
  form.addEventListener("figurecheck-stage-series", event => {
    const {params, action, keys} = event.detail;
    const column = (action.group_col ?? split) || null;
    const changedY = "y_col" in action && action.y_col !== params.get("y_col");
    const requested = action.analysis_series;
    if (requested && (changedY || column !== split || !Array.from(selectors[0].options)
        .some(o => o.value === requested && o.value.startsWith("[")))) {
      event.detail.error = "This series is no longer available. Choose a visible series.";
      return;
    }
    if (!changedY && column === split && (!requested || requested === active)) return;
    for (const key of ["series_fits", "analysis_series", ...Object.keys(defaults)]) keys.add(key);
    if (column && !requested) {
      if (Object.keys(defaults).some(key => key in action)) {
        event.detail.error = "Choose a group in Fit before changing its curve.";
        return;
      }
      if (column !== split) params.set("fit_source_group", split || "");
      return;
    }
    const next = requested || JSON.stringify([action.y_col || params.get("y_col"), null]);
    if (next === active && !split) return;
    const {fits, values} = exchange(next, column);
    params.set("analysis_series", next);
    params.set("series_fits", fits);
    for (const [key, fallback] of Object.entries(defaults)) {
      const value = values[key] ?? fallback;
      params.delete(key);
      if (Array.isArray(value)) {
        for (const row of value) params.append(key, row);
      } else if (typeof value === "boolean") {
        if (value) params.set(key, "1");
      } else if (key !== "fit_color" || value) params.set(key, value);
    }
  });

  function switchTo(next) {
    if (!next || next === active) return;
    const {fits, values} = exchange(next, split);
    stored.value = fits;
    active = next;
    for (const other of selectors) {
      other.value = next;
      other.dispatchEvent(new Event("input"));
    }
    restore(values);
    const excluded = form.querySelector("[data-part=excluded]");
    excluded.replaceChildren();
    for (const value of values.excluded_fit_rows || []) {
      const row = document.createElement("input");
      Object.assign(row, {type:"hidden", name:"excluded_fit_rows", value});
      excluded.append(row);
    }
    for (const candidate of form.querySelectorAll("[data-outlier-choice]")) candidate.checked = false;
    form.querySelector("[data-copy-fit]").disabled = true;
    form.dispatchEvent(new Event("figurecheck-series-selected"));
  }
  for (const selector of selectors) selector.addEventListener("change", () => switchTo(selector.value));
  color.addEventListener("change", e => {
    if (e.bubbles) color.dataset.autoColor = "0";
  });
  form.addEventListener("formdata", event => {
    const data = event.formData;
    if (data.has("analysis_series")) data.set("analysis_series", selectors[0].value);
    if (data.has("series_fits") && (data.get("group_col") || null) !== split) {
      data.set("fit_source_group", split || "");
    }
    if (color.dataset.autoColor === "1") data.delete("fit_color");
  });
  form.addEventListener("figurecheck-fit-state", e => {
    const {fits, controls, column} = e.detail;
    const next = selectors[0].value;
    stored.value = fits;
    if (next !== active || split !== column) restore(controls);
    active = next;
    split = column;
  });
  form.addEventListener("figurecheck-renames", e => {
    const rename = value => Object.hasOwn(e.detail, value) ? e.detail[value] : value;
    stored.value = JSON.stringify(entries().map(([col, group, key, values]) =>
      [rename(col), group, key && rename(key), values]));
    for (const el of [...selectors, fields("study_series_a"), fields("study_series_b")]) {
      if (!el) continue;
      for (const option of el.options) {
        if (!option.value.startsWith("[")) continue;
        const [col, group] = JSON.parse(option.value);
        option.value = JSON.stringify([rename(col),group]);
      }
    }
    active = selectors[0].value;
    split = split && rename(split);
  });
})();
