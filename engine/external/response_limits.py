"""Bound identity-encoded provider JSON before buffering or parsing it."""

import asyncio
import json
from typing import Any

import httpx


class ProviderResponseTooLarge(ValueError):
    pass


async def read_provider_json(response: httpx.Response, limit: int) -> Any:
    encoding = response.headers.get('content-encoding', 'identity').strip().lower()
    if encoding != 'identity':
        raise ValueError('Unsupported provider response encoding')
    length = response.headers.get('content-length')
    if length is not None:
        if not length.isascii() or not length.isdecimal():
            raise ValueError('Invalid provider response length')
        significant_length = length.lstrip('0') or '0'
        if len(significant_length) > len(str(limit)) or int(significant_length) > limit:
            raise ProviderResponseTooLarge('Provider response exceeds size limit')
    body = bytearray()
    async for chunk in response.aiter_bytes(chunk_size=8192):
        if len(body) + len(chunk) > limit:
            raise ProviderResponseTooLarge('Provider response exceeds size limit')
        body.extend(chunk)
    return json.loads(body)


async def request_provider_json(
    client: httpx.AsyncClient, method: str, url: str, *, limit: int, deadline: float, **options: Any
) -> Any:
    async with asyncio.timeout(deadline):
        async with client.stream(method, url, follow_redirects=False, **options) as response:
            response.raise_for_status()
            return await read_provider_json(response, limit)
