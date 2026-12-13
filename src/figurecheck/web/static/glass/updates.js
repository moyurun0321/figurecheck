(() => {
  const script = document.currentScript;
  const key = 'figurecheck-windows-version';
  const valid = version => typeof version === 'string' && /^\d+\.\d+\.\d+$/.test(version);
  const newer = (version, installed) => {
    if (!valid(version) || !valid(installed)) return false;
    const next = version.split('.').map(Number);
    const current = installed.split('.').map(Number);
    const i = next.findIndex((n, i) => n !== current[i]);
    return i >= 0 && next[i] > current[i];
  };
  const installed = new URLSearchParams(location.search).get('windows');
  let launcher = valid(installed) ? installed : null;
  try {
    if (launcher) sessionStorage.setItem(key, launcher);
    else launcher = sessionStorage.getItem(key);
  } catch { /* Storage is optional. */ }
  const banner = document.getElementById('release-notice');
  function display(release) {
    const desktop = newer(release.windows?.version, launcher);
    const version = desktop ? release.windows.version : release.version;
    if (!desktop && !newer(version, script.dataset.web)) return;
    const dismissed = 'figurecheck-notice-' + (desktop ? 'windows-' : 'web-') + version;
    try { if (sessionStorage.getItem(dismissed)) return; } catch { /* Private tab. */ }
    banner.querySelector('span').textContent = (desktop ? 'Windows launcher' : 'FigureCheck') + ' v' + version + ' is available.';
    const link = banner.querySelector('a');
    link.href = desktop ? '/windows' : '/app';
    link.textContent = desktop ? 'Download update' : 'Open in new tab';
    link.target = desktop ? '_self' : '_blank';
    banner.querySelector('button').onclick = () => {
      banner.hidden = true;
      try { sessionStorage.setItem(dismissed, '1'); } catch { /* Private tab. */ }
    };
    banner.hidden = false;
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
