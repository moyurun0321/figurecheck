(() => {
  const mac = /Mac/i.test(navigator.userAgentData?.platform || navigator.platform) && navigator.maxTouchPoints < 2;
  document.querySelectorAll('[data-windows-only]').forEach(el=>el.hidden=mac);
  document.querySelectorAll('[data-mac-only]').forEach(el=>el.hidden=!mac);
  if (mac && location.hash === '#mac') document.getElementById('mac')?.scrollIntoView();
  const account = document.querySelector('.mast-account');
  const config = window.FIGURECHECK_SUPABASE;
  if (account && config?.url && window.supabase?.createClient) {
    // Use the app's existing session, but only handle OAuth callbacks in the app.
    const {auth} = window.supabase.createClient(config.url, config.publishableKey, {
      auth: {detectSessionInUrl: false}
    });
    let userId;
    auth.onAuthStateChange((_event, session) => {
      account.textContent = session ? 'Account' : 'Sign in';
      if (userId !== session?.user?.id) {
        userId = session?.user?.id;
        document.dispatchEvent(new Event('figurecheck-ai-identity-changed'));
      }
    });
    window.figurecheckAiIdentity = {
      token: async () => (await auth.getSession()).data?.session?.access_token || '',
      signIn: () => location.assign('/app?signin=ai')
    };
  }
  const demo = document.getElementById('demo');
  const watch = document.getElementById('watch-demo');
  const video = demo.querySelector('video');
  function showDemo() {
    const portrait = video.videoHeight ? video.videoHeight > video.videoWidth :
      matchMedia(video.querySelector('source').media).matches;
    demo.classList.toggle('portrait',portrait);
    if (!video.poster) video.poster = video.dataset.poster;
    demo.showModal();
  }
  watch.addEventListener('click', event => {
    if (!demo.showModal || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    showDemo();
    // Native controls remain available if the browser requires a second tap.
    video.play().catch(() => {});
  });
  video.addEventListener('loadedmetadata', () => {
    demo.classList.toggle('portrait',video.videoHeight > video.videoWidth);
  });
  const failed = () => { demo.querySelector(':scope > p').hidden = false; };
  video.addEventListener('error',failed);
  video.querySelector('source:last-of-type').addEventListener('error',failed);
  for (const chapter of demo.querySelectorAll('[data-demo-seek]')) {
    chapter.addEventListener('click', () => {
      // At a shared cue boundary Chrome can keep both captions active after seeking.
      const start = Number(chapter.dataset.demoSeek);
      video.currentTime = start > 0 ? start + 0.02 : 0;
      demo.scrollTop = 0;
      video.focus({ preventScroll: true });
      video.play().catch(() => {});
    });
  }
  demo.querySelector('button').onclick = () => demo.close();
  demo.onclick = event => { if (event.target === demo) demo.close(); };
  demo.onclose = () => {
    video.pause();
    if (video.readyState) video.currentTime = 0;
    demo.querySelector('details').open = false;
    if (location.hash === '#demo') history.replaceState(history.state,'',location.pathname + location.search);
    watch.focus({preventScroll:true});
  };
  function followDemoLink() {
    if (location.hash === '#demo' && demo.showModal && !demo.open) showDemo();
    else if (location.hash !== '#demo' && demo.open) demo.close();
  }
  window.addEventListener('hashchange', followDemoLink);
  followDemoLink();

  const plots = JSON.parse(document.querySelector('#example-data').textContent);
  const canvas = document.getElementById('live-example');
  const ctx = canvas.getContext('2d');
  const tip = document.getElementById('example-value');
  const buttons = document.querySelectorAll('[data-example]');
  let plot = plots[0], index = -1;
  const editor = document.getElementById('example-editor');
  const edit = document.getElementById('edit-example');
  const point = document.getElementById('example-point');
  const input = document.getElementById('example-value-input');
  const values = document.getElementById('example-y');
  const score = document.getElementById('example-score');
  const original = structuredClone(plots);
  let revision = 0, timer, drag, limits;
  const targets = [];
  function updateValue() {
    input.value = plot.points[point.selectedIndex][1];
    select(point.selectedIndex);
  }
  function showScore() {
    score.value = plot.score == null ? 'Fit unavailable' : 'R² = ' + plot.score.toFixed(4);
  }
  function setEditor(open) {
    editor.hidden = !open;
    edit.setAttribute('aria-expanded',String(open));
    if (open) updateValue();
    else select(-1);
  }
  edit.onclick = () => setEditor(editor.hidden);
  point.onchange = updateValue;
  input.oninput = () => {
    if (input.value === '' || !input.validity.valid) {
      score.value = 'Enter a number from −1,000,000 to 1,000,000.';
      return;
    }
    plot.points[point.selectedIndex][1] = input.valueAsNumber;
    values.value = JSON.stringify(plot.points.map(p => p[1]));
    // Keep the last curve visible while the server refits the new measurements.
    plot.score = null;
    draw();
    score.value = drag ? 'Release to refit' : 'Fitting…';
    const current = ++revision;
    clearTimeout(timer);
    if (drag) return;
    timer = setTimeout(async () => {
      try {
        const response = await fetch('/example/preview',{method:'POST',
          body:new URLSearchParams({slug:plot.slug,example_y:values.value})});
        const data = await response.json();
        if (revision !== current) return;
        if (data.error) { plot.curve = []; score.value = data.error; draw(); return; }
        plot.curve = data.curve;
        plot.score = data.score;
        showScore();
        draw();
      } catch {
        if (revision === current) { plot.curve = []; score.value = 'Preview unavailable. Try again.'; draw(); }
      }
    },220);
  };
  input.onblur = () => {
    if (input.value === '' || !input.validity.valid) { updateValue(); showScore(); }
  };
  document.getElementById('reset-example').onclick = () => {
    const i = plots.indexOf(plot);
    plots[i] = structuredClone(original[i]);
    activate(i);
  };
  const media = matchMedia('(prefers-color-scheme: dark)');
  function draw() {
    const { width, height } = canvas.getBoundingClientRect();
    const ratio = Math.min(2, devicePixelRatio);
    if (!width || !height) return;
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
    ctx.scale(ratio, ratio);
    const css = getComputedStyle(canvas);
    const color = name => css.getPropertyValue('--' + name).trim();
    const {curve,points} = plot;
    const values = curve.concat(points.map(p => p[1]));
    const low = drag?.low ?? Math.min(...values);
    const high = drag?.high ?? Math.max(...values);
    limits = {low, high: high === low ? low + 1 : high};
    targets.length = 0;
    const x = fraction => width * (.035 + fraction * .93);
    const y = v => 24 + (limits.high - v) * (height - 48) / (limits.high - low);
    const grid = width < 700 ? 28 : 44;
    ctx.fillStyle = color('grid');
    for (let i=width/2%grid; i<width; i+=grid) {
      for (let j=10; j<height; j+=grid) ctx.fillRect(i,j,2,2);
    }
    ctx.beginPath();
    ctx.strokeStyle = color('curve');
    ctx.lineWidth = width < 700 ? 3 : 4;
    ctx.lineJoin = ctx.lineCap = 'round';
    curve.forEach((v,i) => ctx.lineTo(x(i/(curve.length-1)),y(v)));
    ctx.globalAlpha = curve.length && plot.score == null ? 0.4 : 1;
    ctx.stroke();
    ctx.globalAlpha = 1;
    const x0 = points[0][0], dx = points.at(-1)[0] - x0;
    points.forEach(([a,b],i) => {
      const px = x((a-x0)/dx), py = y(b);
      targets.push({px, py});
      const radius = (width < 700 ? 4.6 : 6.5) + (index===i ? 3 : 0);
      ctx.beginPath();
      ctx.arc(px,py,radius,0,2*Math.PI);
      ctx.fillStyle = color('point');
      ctx.fill();
      ctx.strokeStyle = color('paper');
      ctx.lineWidth = 2;
      ctx.stroke();
      if (i === index) {
        tip.textContent = plot.x + ': ' + a + '  ' + plot.y + ': ' + b;
        tip.style.top = (py < 54 ? py + 17 : py - 49) + 'px';
        tip.style.left = Math.max(5, Math.min(width-tip.offsetWidth-5, px-tip.offsetWidth/2)) + 'px';
      }
    });
    if (index < 0) tip.textContent = '';
  }
  function activate(i) {
    ++revision;
    clearTimeout(timer);
    drag = null;
    plot = plots[i];
    point.replaceChildren(...plot.points.map(([x],n) => new Option(String(x),String(n))));
    point.selectedIndex = Math.floor(plot.points.length/2);
    document.getElementById('axis-name').textContent = plot.x;
    document.getElementById('response-name').textContent = plot.y;
    values.value = JSON.stringify(plot.points.map(p=>p[1]));
    showScore();
    buttons.forEach((button,n) => button.setAttribute('aria-pressed', String(i===n)));
    document.getElementById('example-slug').value = plot.slug;
    canvas.setAttribute('aria-label', plot.label + ' fit of ' + plot.y + ' against ' + plot.x + '. Left and right inspect measurements. Up and down adjust the selected value.');
    index = point.selectedIndex;
    input.value = plot.points[point.selectedIndex][1];
    draw();
    if (!plot.curve.length) input.oninput();
  }
  function select(i) {
    if (index !== i) { index = i; draw(); }
  }
  buttons.forEach((b,i) => b.onclick = () => activate(i));
  function locate(event) {
    const rect = canvas.getBoundingClientRect();
    const x = event.clientX - rect.left, y = event.clientY - rect.top;
    const distance = p => Math.hypot(x - p.px, y - p.py);
    const closest = targets.reduce((n,p,i) => distance(p) < distance(targets[n]) ? i : n, 0);
    const near = distance(targets[closest]) < (event.pointerType === 'touch' ? 26 : 16);
    canvas.style.cursor = near ? 'ns-resize' : 'crosshair';
    select(near ? closest : targets.reduce((n,p,i) => Math.abs(p.px-x) < Math.abs(targets[n].px-x) ? i : n, 0));
    return near;
  }
  function openPoint() {
    if (index < 0) return;
    point.selectedIndex = index;
    setEditor(true);
  }
  canvas.onpointerdown = event => {
    if (event.button !== 0 || !event.isPrimary || !targets.length) return;
    if (!locate(event) || event.pointerType === 'touch') return;
    drag = { ...limits, id:event.pointerId, start:event.clientY, value:plot.points[index][1] };
    canvas.setPointerCapture(event.pointerId);
  };
  canvas.onpointermove = event => {
    if (!targets.length || !event.isPrimary) return;
    if (!drag) { locate(event); return; }
    const dy = event.clientY - drag.start;
    if (Math.abs(dy) < 3 && !drag.moved) return;
    if (!drag.moved) openPoint();
    drag.moved = true;
    const changed = drag.value - dy * (drag.high - drag.low) / (canvas.clientHeight - 48);
    input.value = Number(Math.min(drag.high, Math.max(drag.low, changed)).toPrecision(5));
    input.oninput();
  };
  function endDrag(event) {
    if (drag?.id !== event.pointerId) return;
    const {moved, value} = drag;
    drag = null;
    if (!moved) return;
    if (event.type === 'pointercancel') input.value = value;
    input.oninput();
  }
  canvas.onpointerup = canvas.onpointercancel = canvas.onlostpointercapture = endDrag;
  canvas.onclick = event => { if (event.pointerType === 'touch') locate(event); openPoint(); };
  canvas.onpointerleave = canvas.onblur = () => { if (!drag) select(editor.hidden ? -1 : point.selectedIndex); };
  canvas.onkeydown = event => {
    if (drag || event.ctrlKey || event.metaKey || event.altKey) return;
    if (event.key.startsWith('Arrow')) event.preventDefault();
    if (index < 0) select(point.selectedIndex);
    if (event.key === 'Enter') { openPoint(); input.focus(); }
    if (event.key === 'ArrowRight') select((index + 1) % plot.points.length);
    if (event.key === 'ArrowLeft') select(index < 1 ? plot.points.length - 1 : index - 1);
    if (event.key === 'ArrowUp' || event.key === 'ArrowDown') {
      openPoint();
      const delta = (limits.high - limits.low) * (event.shiftKey ? 0.1 : 0.01);
      input.value = Number((input.valueAsNumber + (event.key === 'ArrowUp' ? delta : -delta)).toPrecision(6));
      input.oninput();
    }
    if (event.key === 'Escape') setEditor(false);
  };
  activate(0);
  new ResizeObserver(draw).observe(canvas);
  media.addEventListener('change',draw);
})();
