(() => {
  const script = document.currentScript;
  const query = new URLSearchParams(location.search);
  const mac = !query.has('windows') && (query.has('mac') ||
    (/Mac/i.test(navigator.userAgentData?.platform || navigator.platform) && navigator.maxTouchPoints < 2));
  const platform = mac ? 'mac' : 'windows';
  const key = 'figurecheck-' + platform + '-version';
  const resource = document.querySelector('[data-desktop-resource]');
  if (resource && mac) {
    resource.href = '/#mac';
    resource.textContent = 'FigureCheck for Mac';
  }
  const valid = version => typeof version === 'string' && /^\d+\.\d+\.\d+$/.test(version);
  const newer = (version, installed) => {
    if (!valid(version) || !valid(installed)) return false;
    const next = version.split('.').map(Number);
    const current = installed.split('.').map(Number);
    const i = next.findIndex((n, i) => n !== current[i]);
    return i >= 0 && next[i] > current[i];
  };
  const installed = query.get(platform);
  let launcher = valid(installed) ? installed : null;
  try {
    if (launcher) sessionStorage.setItem(key, launcher);
    else launcher = sessionStorage.getItem(key);
  } catch { /* Storage is optional. */ }
  const banner = document.getElementById('release-notice');
  function display(release) {
    const desktop = newer(release[platform]?.version, launcher);
    const version = desktop ? release[platform].version : release.version;
    if (!desktop && !newer(version, script.dataset.web)) return;
    const dismissed = 'figurecheck-notice-' + (desktop ? platform+'-' : 'web-') + version;
    try { if (sessionStorage.getItem(dismissed)) return; } catch { /* Private tab. */ }
    banner.querySelector('span').textContent = (desktop ? (mac ? 'Mac' : 'Windows')+' launcher' : 'FigureCheck') + ' v' + version + ' is available.';
    const link = banner.querySelector('a');
    link.href = desktop ? '/'+platform : '/app';
    link.textContent = desktop ? 'Download update' : 'Open in new tab';
    link.target = desktop ? '_self' : '_blank';
    banner.querySelector('button').onclick = () => {
      banner.hidden = true;
      try { sessionStorage.setItem(dismissed, '1'); } catch { /* Private tab. */ }
    };
    banner.hidden = false;
  }
  if (document.body.hasAttribute('data-offline')) {
    const manual = document.getElementById('offline-update');
    const auto = document.getElementById('offline-update-auto');
    const status = document.getElementById('offline-update-status');
    if (!manual || !auto || !status) return;
    const pref = 'figurecheck-offline-check-daily';
    const last = 'figurecheck-offline-last-check';
    const download = 'https://figurecheck.app/#offline';
    function enabled() {
      try { return localStorage.getItem(pref) === 'yes'; } catch { return false; }
    }
    async function checkOffline(userClick) {
      if (manual.disabled || document.hidden) return;
      if (!userClick) {
        if (!enabled()) return;
        try { if (Date.now() - Number(localStorage.getItem(last) || 0) < 86400000) return; }
        catch { return; }
      }
      manual.disabled = true;
      status.textContent = 'Checking for offline updates...';
      try { localStorage.setItem(last, String(Date.now())); } catch { /* Manual checks still work. */ }
      try {
        const response = await fetch('/offline/update', {method:'POST', credentials:'omit',
          headers:{'X-FigureCheck':'check-version'}});
        if (!response.ok) throw Error();
        const {version} = await response.json();
        const installed = script.dataset.web;
        if (version === null) {
          status.textContent = 'Installed: v' + installed + '. No public offline version is listed yet.';
        } else if (!valid(version)) throw Error();
        else if (newer(version,installed)) {
          const note = 'FigureCheck Offline v' + version + ' is available.';
          const link = document.createElement('a');
          link.href = download;
          link.target = '_blank';
          link.rel = 'noopener noreferrer';
          link.textContent = 'View update';
          status.replaceChildren(note + ' ',link);
          if (userClick || !document.getElementById('save-manager')?.hidden) return;
          banner.querySelector('span').textContent = note;
          banner.querySelector('a').replaceWith(link.cloneNode(true));
          banner.querySelector('button').onclick = () => { banner.hidden = true; };
          banner.hidden = false;
        } else status.textContent = 'Installed: v' + installed + '. No newer offline update is available.';
      } catch { status.textContent = 'Could not check for updates. You can keep working offline.'; }
      finally { manual.disabled = false; }
    }
    auto.checked = enabled();
    manual.addEventListener('click', () => checkOffline(true));
    auto.addEventListener('change', () => {
      try { localStorage.setItem(pref,auto.checked ? 'yes' : 'no'); }
      catch { auto.checked = false; status.textContent = 'Use Check online for updates in this browser.'; return; }
      if (auto.checked) checkOffline(false);
    });
    checkOffline(false);
    document.addEventListener('visibilitychange', () => checkOffline(false));
    setInterval(() => checkOffline(false), 3600000);
    return;
  }
  let lastCheck = 0;
  async function check() {
    if (document.hidden || !banner.hidden || Date.now()-lastCheck < 900000) return;
    lastCheck = Date.now();
    try {
      const res = await fetch('/release.json', {cache:'no-store', credentials:'omit'});
      if (res.ok) display(await res.json());
    } catch { /* A transient outage should not interrupt work. */ }
  }
  if (launcher) check();
  document.addEventListener('visibilitychange',check);
  setInterval(check, 30 * 60 * 1000);
})();
