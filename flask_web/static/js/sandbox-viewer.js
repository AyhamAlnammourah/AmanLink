(() => {
function mountViewer(root, page) {
  const canvas = root.querySelector('canvas');
  const ctx = canvas.getContext('2d');
  const text = root.querySelector('#sandbox-text');
  const status = root.querySelector('.sandbox-state');
  const time = root.querySelector('#sandbox-time');
  const start = root.querySelector('[data-start]');
  const end = root.querySelector('[data-end]');
  const reset = root.querySelector('[data-reset]');
  const sendText = root.querySelector('[data-send]');
  const endpoint = root.dataset.endpoint;
  const panel = root.closest('[data-browser-presentation]');
  const keys = new Set(['Backspace', 'Delete', 'Tab', 'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Enter', 'Home', 'End']);
  const copies = {
    ar: {title:'تجربة المتصفح التفاعلي', scope:'صفحة اختبار محلية. استخدم نصًا تجريبيًا فقط.', fixture:'صفحة اختبار أمان لينك',
         badge:'تجربة دون اتصال', start:'ابدأ التجربة', end:'إنهاء', reset:'إعادة الصفحة', text:'نص تجريبي', send:'إرسال النص',
         idle:'بانتظار بدء جلسة المتصفح.', connecting:'جارٍ تشغيل المتصفح وتحميل الصورة الحية…',
         retry:'أعد المحاولة', ready:'يمكنك الآن النقر والتمرير والكتابة.', busy:'توجد جلسة نشطة. حاول بعد انتهائها.',
         unavailable:'تعذّر بدء المتصفح.', memory:'الذاكرة المتاحة لا تكفي لفتح المتصفح الآن.', ended:'انتهت الجلسة.', canvas:'عرض المتصفح التجريبي'},
    en: {title:'Interactive browser demo', scope:'Local test page. Use sample text only.', fixture:'AmanLink test page',
         badge:'Offline demo', start:'Start demo', end:'End', reset:'Reset page', text:'Sample text', send:'Send text',
         idle:'Waiting for the browser session.', connecting:'Starting the browser and loading the live image…',
         retry:'Try again', ready:'You can now click, scroll and type.', busy:'A session is active. Retry when it ends.',
         unavailable:'The browser could not start.', memory:'There is too little memory to open the browser right now.', ended:'The session ended.', canvas:'Demo browser display'}
  };
  let locale = root.lang, state = 'idle', socket, deadline = 0, timer, firstFrameTimer;
  let painting = false, hasFrame = false, latestFrame, lastMove = 0, lastWheel = 0;
  function render() {
    const copy = copies[locale];
    root.lang = locale;
    root.dir = locale === 'ar' ? 'rtl' : 'ltr';
    root.querySelector('[data-language]').textContent = locale === 'ar' ? 'EN' : 'العربية';
    root.querySelectorAll('[data-copy]').forEach(node => { node.textContent = copy[node.dataset.copy]; });
    text.placeholder = copy.text;
    text.setAttribute('aria-label', copy.text);
    canvas.setAttribute('aria-label', copy.canvas);
    const running = state === 'ready' || state === 'connecting';
    status.textContent = copy[state === 'ready' && !hasFrame ? 'connecting' : state] || copy.unavailable;
    root.dataset.hasFrame = String(hasFrame);
    canvas.hidden = !hasFrame;
    start.textContent = state === 'idle' ? copy.start : copy.retry;
    start.hidden = start.disabled = running;
    end.hidden = end.disabled = !running;
    for (const control of [reset, text, sendText]) control.hidden = control.disabled = !hasFrame;
  }
  function tick() {
    time.textContent = deadline ? `${Math.max(0, Math.ceil((deadline - performance.now()) / 1000))} ${locale === 'ar' ? 'ث' : 's'}` : '—';
  }
  function finish(why) {
    deadline = 0;
    hasFrame = false;
    latestFrame = null;
    clearTimeout(firstFrameTimer);
    clearInterval(timer);
    ctx?.clearRect(0, 0, canvas.width, canvas.height);
    text.value = '';
    state = why;
    render();
    tick();
  }
  async function paint(session) {
    if (painting) return;
    painting = true;
    try {
      while (latestFrame && socket === session && state === 'ready') {
        const frame = latestFrame;
        latestFrame = null;
        const bitmap = await createImageBitmap(new Blob([frame], {type: 'image/jpeg'}));
        try {
          if (socket === session && state === 'ready') {
            ctx.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
            if (!hasFrame) {
              hasFrame = true;
              clearTimeout(firstFrameTimer);
              render();
            }
          }
        } finally {
          bitmap.close();
        }
      }
    } catch {
      session.close();
    } finally {
      painting = false;
      if (latestFrame && state === 'ready') void paint(socket);
    }
  }
  function send(action) {
    if (hasFrame && socket?.readyState === WebSocket.OPEN && socket.bufferedAmount < 8192) {
      socket.send(JSON.stringify(action));
    }
  }
  function point(event) {
    const box = canvas.getBoundingClientRect();
    const limit = value => Math.min(.999999, Math.max(0, value));
    return {x: limit((event.clientX - box.left) / box.width), y: limit((event.clientY - box.top) / box.height)};
  }
  function httpSession() {
    const transport = {readyState: WebSocket.CONNECTING, bufferedAmount: 0};
    const controller = new AbortController();
    const options = {method: 'POST', cache: 'no-store', headers: {
      'Content-Type': 'application/json', 'X-CSRF-TOKEN': root.dataset.csrf,
    }};
    let command = 'start', sequence = 0, nextPoll, draining = false;
    const actions = [];
    const post = (body, extra) => fetch(endpoint, {...options, ...extra, body: JSON.stringify(body)});
    const message = data => transport.onmessage({data});

    transport.close = (notify = true) => {
      if (controller.signal.aborted) return;
      controller.abort();
      clearTimeout(nextPoll);
      actions.length = 0;
      transport.readyState = WebSocket.CLOSED;
      if (notify) void post({command: 'end'}, {keepalive: true}).catch(() => {});
      transport.onclose();
    };

    async function poll() {
      if (controller.signal.aborted) return;
      if (!root.isConnected) return transport.close();
      try {
        const fields = command === 'poll' ? {command, after: sequence} : {command};
        const response = await post(fields, {signal: controller.signal});
        if (controller.signal.aborted) return;
        if (response.headers.get('Content-Type') === 'image/jpeg') {
          const frame = await response.arrayBuffer();
          if (controller.signal.aborted) return;
          sequence = Number(response.headers.get('X-AmanLink-Frame'));
          if (transport.readyState !== WebSocket.OPEN) {
            transport.readyState = WebSocket.OPEN;
            message(JSON.stringify({state: 'ready', width: 800, height: 450,
              seconds: Number(response.headers.get('X-AmanLink-Seconds'))}));
          }
          message(frame);
        } else {
          const status = await response.json();
          if (controller.signal.aborted) return;
          if (!response.ok || !['starting', 'ready'].includes(status.state)) {
            message(JSON.stringify({state: copies[locale][status.state] ? status.state : 'unavailable'}));
            return transport.close(false);
          }
          command = status.booting ? 'connect' : 'poll';
        }
        nextPoll = setTimeout(poll, 300);
      } catch {
        if (!controller.signal.aborted) transport.close();
      }
    }
    transport.send = async raw => {
      if (actions.length >= 8) return;
      actions.push(JSON.parse(raw));
      if (draining) return;
      draining = true;
      try {
        while (actions.length && !controller.signal.aborted) {
          await post({command: 'input', action: actions.shift()}, {signal: controller.signal});
        }
      } catch {
        if (!controller.signal.aborted) transport.close();
      } finally {
        draining = false;
      }
    };
    nextPoll = setTimeout(poll, 0);
    return transport;
  }
  function begin() {
    if (start.disabled) return;
    if (!ctx) return finish('unavailable');
    state = 'connecting';
    render();
    const session = endpoint ? httpSession()
      : new WebSocket(`${location.protocol === 'https:' ? 'wss:' : 'ws:'}//${location.host}/ws/sandbox`);
    socket = session;
    session.binaryType = 'arraybuffer';
    firstFrameTimer = setTimeout(() => {
      session.close();
      finish('unavailable');
    }, endpoint ? 35000 : 18000);
    session.onopen = () => session.send(root.dataset.token);
    session.onmessage = event => {
      if (socket !== session) return;
      if (typeof event.data !== 'string') {
        latestFrame = event.data;
        void paint(session);
        return;
      }
      const info = JSON.parse(event.data);
      if (info.state === 'ready') {
        state = 'ready';
        canvas.width = info.width;
        canvas.height = info.height;
        deadline = performance.now() + info.seconds * 1000;
        tick();
        timer = setInterval(tick, 250);
        render();
      } else finish(info.state);
    };
    session.onclose = () => {
      if (socket === session && (state === 'connecting' || state === 'ready')) {
        finish(hasFrame ? 'ended' : 'unavailable');
      }
    };
  }
  start.onclick = begin;
  end.onclick = () => { socket.close(); finish('ended'); };
  reset.onclick = () => send({type: 'reset'});
  sendText.onclick = () => { if (text.value.trim()) send({type: 'text', value: text.value}); text.value = ''; };
  canvas.onclick = event => { canvas.focus(); send({type: 'click', ...point(event)}); };
  canvas.onpointermove = event => {
    if (performance.now() - lastMove < (endpoint ? 200 : 70)) return;
    lastMove = performance.now();
    send({type: 'mousemove', ...point(event)});
  };
  canvas.addEventListener('wheel', event => {
    if (!hasFrame) return;
    event.preventDefault();
    if (performance.now() - lastWheel < 50) return;
    lastWheel = performance.now();
    const limit = value => Math.max(-500, Math.min(500, value));
    send({type: 'scroll', ...point(event), dx: limit(event.deltaX), dy: limit(event.deltaY)});
  }, {passive: false, signal: page?.signal});
  canvas.onkeydown = event => {
    if (!hasFrame || event.ctrlKey || event.altKey || event.metaKey || event.key === 'Tab') return;
    if (keys.has(event.key)) { event.preventDefault(); send({type: 'key', value: event.key}); }
    else if (Array.from(event.key).length === 1) { event.preventDefault(); send({type: 'text', value: event.key}); }
  };
  root.querySelector('[data-language]').onclick = () => { locale = locale === 'ar' ? 'en' : 'ar'; render(); };
  panel?.addEventListener('toggle', () => {
    if (panel.open) begin();
    else if (!end.disabled) end.click();
  }, {signal: page?.signal});
  function closeOnExit() {
    socket?.close();
    clearTimeout(firstFrameTimer);
    clearInterval(timer);
    latestFrame = null;
  }
  if (page) {
    page.listen(window, 'pagehide', closeOnExit);
  } else {
    window.addEventListener('pagehide', closeOnExit, {once: true});
  }
  render();
  if (panel?.open) begin();
  if (window.parent !== window) {
    const parents = JSON.parse(root.dataset.parents || '[]');
    for (const origin of parents) window.parent.postMessage('amanlink-demo-mounted', origin);
    if (parents.length) begin();
  }
}
const rootSelector = '[data-sandbox-viewer]';
if (window.AmanLinkPages) {
  const initialPanel = document.querySelector(rootSelector)?.closest('[data-browser-presentation]');
  const summary = initialPanel?.querySelector('summary');
  const initialPath = window.location.pathname;
  let requested = initialPanel?.open;
  const rememberOpening = () => { requested = !initialPanel.open; };
  summary?.addEventListener('click', rememberOpening);
  window.AmanLinkPages.register('sandbox-viewer', page => {
    summary?.removeEventListener('click', rememberOpening);
    const root = document.querySelector(rootSelector);
    const panel = root?.closest('[data-browser-presentation]');
    if (panel && requested && window.location.pathname === initialPath) panel.open = true;
    requested = false;
    if (root) mountViewer(root, page);
  });
} else {
  const root = document.querySelector(rootSelector);
  if (root) mountViewer(root);
}
})();
