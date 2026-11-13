import asyncio
import base64
import json
import unittest
from unittest.mock import patch

import httpx
import main
from config import provider_overrides, provider_settings


class EngineCredentialsTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        fixture=patch.object(main.settings,'engine_api_secret','synthetic-isolated-engine-fixture')
        fixture.start();self.addCleanup(fixture.stop)
    async def test_scan_requires_the_bridge_secret(self):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url='http://engine.test') as client:
            response = await client.post('/scan/link', json={'url': 'example.com'})
            self.assertEqual(response.status_code, 403)

    async def test_authenticated_status_returns_booleans_without_keys(self):
        config = base64.b64encode(json.dumps({'gemini_api_key': 'synthetic-key'}).encode()).decode()
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url='http://engine.test') as client:
            response = await client.get('/internal/status', headers={'X-Engine-Secret': main.settings.engine_api_secret, 'X-Provider-Config': config})
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.json()['providers']['gemini_api_key'])
            self.assertNotIn('synthetic-key', response.text)
        self.assertEqual(provider_overrides.get(), {})

    async def test_provider_overrides_do_not_leak_between_concurrent_tasks(self):
        async def read(key):
            token = provider_overrides.set({'gemini_api_key': key})
            try:
                await asyncio.sleep(0)
                return provider_settings.gemini_api_key
            finally:
                provider_overrides.reset(token)
        self.assertEqual(await asyncio.gather(read('first-key'), read('second-key')), ['first-key', 'second-key'])

    async def test_unknown_configuration_fields_are_rejected(self):
        config = base64.b64encode(json.dumps({'engine_api_secret': 'not-allowed'}).encode()).decode()
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url='http://engine.test') as client:
            response = await client.get('/internal/status', headers={'X-Engine-Secret': main.settings.engine_api_secret, 'X-Provider-Config': config})
            self.assertEqual(response.status_code, 400)


if __name__ == '__main__':
    unittest.main()
