"""Read-only screenshot qualification with authored offline HTTP responses."""
import asyncio

from playwright.async_api import async_playwright

from browser_stream import VIEWPORT, launch_sandboxed_chromium


FIXTURE_URL = 'https://snapshot.example.test/'
JPEG_LIMIT = 300 * 1024
FIXTURES = {
    'javascript': (200, '<body><main></main><script src="/page.js"></script>'),
    'access_denied': (403, '<body data-preview-ready style="background:#a52b35"><h1>Access denied</h1>'),
    'sign_in': (401, '<body data-preview-ready style="background:#18784d"><h1>Sign in</h1>'),
}
SCRIPT = '''
    document.querySelector('main').textContent = 'Rendered by JavaScript';
    document.body.style.backgroundColor = '#2856ac';
    document.body.dataset.previewReady = '';
'''


async def capture_fixture(fixture):
    status, body = FIXTURES[fixture]
    async with async_playwright() as driver:
        browser = await launch_sandboxed_chromium(driver)
        try:
            context = await browser.new_context(viewport=VIEWPORT, offline=True, service_workers='block',
                                                accept_downloads=False)

            async def serve(route):
                request = route.request
                if request.method == 'GET' and request.url == FIXTURE_URL and request.resource_type == 'document':
                    await route.fulfill(status=status, content_type='text/html; charset=utf-8', body='<!doctype html>' + body,
                                        headers={'Content-Security-Policy': "default-src 'none'; script-src 'self'; "
                                                 "style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"})
                elif (fixture == 'javascript' and request.method == 'GET' and request.url == FIXTURE_URL + 'page.js'
                      and request.resource_type == 'script'):
                    await route.fulfill(content_type='text/javascript; charset=utf-8', body=SCRIPT)
                else:
                    await route.abort()

            await context.route('**/*', serve)
            page = await context.new_page()
            response = await page.goto(FIXTURE_URL, wait_until='domcontentloaded', timeout=5000)
            if response is None:
                raise ValueError('missing response')
            await page.locator('[data-preview-ready]').wait_for(state='attached', timeout=4000)
            image = await page.screenshot(type='jpeg', quality=70, timeout=3000)
            if not 0 < len(image) <= JPEG_LIMIT:
                raise ValueError('snapshot size limit')
            return response.status, image
        finally:
            await asyncio.wait_for(browser.close(), 4)
