"""Playwright JPEG stream and bounded input for the authored browser fixture."""
import asyncio
import base64
import json
import math
import time


VIEWPORT = {'width': 800, 'height': 450}
SESSION_SECONDS = 75
KEYS = {'Backspace', 'Delete', 'Tab', 'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Enter', 'Home', 'End'}
FIXTURE = '''<!doctype html><html lang="en"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<style>body{font:20px system-ui;background:#eff8ec;color:#163525;margin:0;padding:28px;min-height:1050px}
button,input{font:inherit;padding:10px 16px}main{max-width:620px}footer{margin-top:420px}
body[data-clicked]{background:#d6ebff}</style>
<main><h1>Offline interaction demo</h1><p>This page is built into AmanLink. It has no external requests.</p>
<button id="sample">Try a click</button><output id="status" aria-live="polite"></output>
<p><label>Demo text <input autocomplete="off" maxlength="80"></label></p><footer>You reached the lower section.</footer></main>
<script>document.querySelector('#sample').onclick=()=>{document.body.dataset.clicked='';document.querySelector('#status').textContent=' Click received';};</script>
</html>'''


def decode_action(raw):
    if len(raw.encode('utf-8')) > 2048:
        raise ValueError('message too large')
    item = json.loads(raw)
    if not isinstance(item, dict):
        raise ValueError('invalid action')
    kind = item.get('type')
    if kind in ('click', 'mousemove', 'scroll'):
        keys = ('x', 'y', 'dx', 'dy') if kind == 'scroll' else ('x', 'y')
        if item.keys() == {'type', *keys} and all(
                type(item[key]) in (int, float) and math.isfinite(item[key])
                and (0 <= item[key] < 1 if key in ('x', 'y') else -500 <= item[key] <= 500) for key in keys):
            return item
    elif kind in ('key', 'text') and item.keys() == {'type', 'value'} and isinstance(item['value'], str):
        value = item['value']
        if (kind == 'key' and value in KEYS) or (kind == 'text' and 0 < len(value) <= 80 and value.isprintable()):
            return item
    elif kind == 'reset' and item.keys() == {'type'}:
        return item
    raise ValueError('unsupported action')


async def apply_action(page, action):
    kind = action['type']
    if kind in ('click', 'mousemove', 'scroll'):
        x, y = action['x'] * VIEWPORT['width'], action['y'] * VIEWPORT['height']
        if kind == 'click':
            await page.mouse.click(x, y)
        else:
            await page.mouse.move(x, y)
            if kind == 'scroll':
                await page.mouse.wheel(action['dx'], action['dy'])
    elif kind == 'key':
        await page.keyboard.press(action['value'])
    elif kind == 'text':
        await page.keyboard.insert_text(action['value'])
    else:
        await page.set_content(FIXTURE, wait_until='domcontentloaded')


async def launch_sandboxed_chromium(driver, *, executable_path=None, environment=None):
    return await driver.chromium.launch(executable_path=executable_path, chromium_sandbox=True, timeout=10000,
                                        env=environment, args=['--disable-background-networking'])


async def stream_fixture(socket, deadline, *, executable_path=None, environment=None):
    from playwright.async_api import async_playwright

    async with async_playwright() as driver:
        browser = await launch_sandboxed_chromium(driver, executable_path=executable_path, environment=environment)
        try:
            context = await browser.new_context(viewport=VIEWPORT, offline=True, service_workers='block',
                                                accept_downloads=False)
            await context.route('**/*', lambda route: route.abort())
            page = await context.new_page()
            context.on('page', lambda popup: popup.close())
            page.set_default_timeout(3000)
            cdp = await context.new_cdp_session(page)
            frames = asyncio.Queue(maxsize=1)

            async def on_frame(frame):
                offer_frame(frame['data'])
                await cdp.send('Page.screencastFrameAck', {'sessionId': frame['sessionId']})

            def offer_frame(data):
                if len(data) <= 680000:
                    if frames.full():
                        frames.get_nowait()
                    frames.put_nowait(data)

            cdp.on('Page.screencastFrame', on_frame)
            await cdp.send('Page.startScreencast', {'format': 'jpeg', 'quality': 60, 'everyNthFrame': 1,
                                                   'maxWidth': VIEWPORT['width'], 'maxHeight': VIEWPORT['height']})
            await page.set_content(FIXTURE, wait_until='domcontentloaded')
            initial = await cdp.send('Page.captureScreenshot', {'format': 'jpeg', 'quality': 60})
            offer_frame(initial['data'])
            seconds = int(min(SESSION_SECONDS, deadline - time.monotonic() - 5))
            if seconds <= 0:
                raise TimeoutError()
            await socket.send_json({'state': 'ready', 'seconds': seconds, **VIEWPORT})

            async def send_frames():
                while True:
                    data = await frames.get()
                    await asyncio.wait_for(socket.send_bytes(base64.b64decode(data)), 3)
                    await asyncio.sleep(.125)

            async def run_actions():
                window, events = time.monotonic(), 0
                while True:
                    raw = await socket.receive_text()
                    now = time.monotonic()
                    if now - window >= 1:
                        window, events = now, 0
                    events += 1
                    if events > 60:
                        raise ValueError('event rate exceeded')
                    action = decode_action(raw)
                    await asyncio.wait_for(apply_action(page, action), 3)

            tasks = [asyncio.create_task(send_frames()), asyncio.create_task(run_actions())]
            try:
                async with asyncio.timeout(seconds):
                    done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                    for finished in done:
                        finished.result()
            finally:
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
                cdp.remove_listener('Page.screencastFrame', on_frame)
        finally:
            await asyncio.wait_for(browser.close(), 4)
