// Synthetic values and mocked HTTP. Never contacts HIBP.
import test from 'node:test';
import assert from 'node:assert/strict';
import { webcrypto, createHash } from 'node:crypto';
import { passwordExposure, parseRange } from '../../public/js/password-exposure.mjs';

const fixture = 'synthetic-only-never-an-active-secret';
const digest = createHash('sha1').update(fixture, 'utf8').digest('hex').toUpperCase();
const other = 'A'.repeat(35) === digest.slice(5) ? 'B'.repeat(35) : 'A'.repeat(35);

test('website consent receipt precedes provider request without receiving input or hash', async()=>{
    const events=[];
    const result=await passwordExposure(fixture,{consent:true,cryptoAPI:webcrypto,
        consentRecorder:async(...args)=>{assert.equal(args.length,0);events.push('receipt');},
        fetcher:async()=>{events.push('provider');return new Response(other+':0',{status:200});}});
    assert.equal(result.status,'not_found');assert.deepEqual(events,['receipt','provider']);
    const blocked=await passwordExposure(fixture,{consent:true,cryptoAPI:webcrypto,
        consentRecorder:async()=>{throw new Error('offline');},fetcher:()=>{throw new Error('must not contact provider');}});
    assert.equal(blocked.reason,'consent_log_unavailable');
});

test('sends only five-character prefix with padding, no cookies, redirect or cache', async () => {
    let calls = 0;
    const result = await passwordExposure(fixture, { consent: true, cryptoAPI: webcrypto, fetcher: async (url, options) => {
        calls++;
        assert.equal(url, 'https://api.pwnedpasswords.com/range/' + digest.slice(0, 5));
        assert.equal(options.headers['Add-Padding'], 'true');
        assert.equal(options.credentials, 'omit');
        assert.equal(options.redirect, 'error');
        assert.equal(options.cache, 'no-store');
        assert.equal(options.referrerPolicy, 'no-referrer');
        assert.equal(options.body, undefined);
        assert.ok(!url.includes(digest.slice(5)) && !url.includes(fixture));
        return new Response(digest.slice(5) + ':31\r\n' + other + ':0', { status: 200 });
    }});
    assert.deepEqual(result, { status: 'found', count: 31 });
    assert.equal(calls, 1);
});

test('consent and browser hashing required before any request', async () => {
    const fetcher = () => { throw Error('must not request'); };
    assert.equal((await passwordExposure(fixture, { fetcher })).reason, 'consent_required');
    assert.equal((await passwordExposure(fixture, { consent: true, cryptoAPI: {}, fetcher })).reason, 'unsupported');
    assert.equal((await passwordExposure('', { consent: true, cryptoAPI: webcrypto, fetcher })).reason, 'empty');
});

test('padding count zero is not exposure; absent match not a safety guarantee', () => {
    assert.deepEqual(parseRange(digest.slice(5) + ':0\r\n' + other + ':4', digest.slice(5)), { status: 'not_found', count: 0 });
    assert.equal(parseRange(other + ':4', digest.slice(5)).status, 'not_found');
    for (const body of ['', 'html error page', 'ABCD:4', other + ':NaN', other + ':1\n' + other + ':2']) {
        assert.equal(parseRange(body, digest.slice(5)).status, 'inconclusive');
    }
});

test('range 404, errors and rate limits are inconclusive', async () => {
    for (const code of [404, 401, 403, 500, 503, 429]) {
        const result = await passwordExposure(fixture, { consent: true, cryptoAPI: webcrypto,
            fetcher: async () => new Response('', { status: code, headers: { 'Retry-After': '20' } }) });
        assert.equal(result.status, 'inconclusive');
        if (code === 429) assert.equal(result.retry_after_seconds, 20);
    }
});

test('timeout, network error and malformed HTTP 200 never become not_found', async () => {
    const options = { consent: true, cryptoAPI: webcrypto };
    assert.equal((await passwordExposure(fixture, { ...options, fetcher: async () => { throw Error('offline'); } })).reason, 'network_error');
    assert.equal((await passwordExposure(fixture, { ...options, fetcher: async () => new Response('<html>error</html>') })).reason, 'invalid_response');
    const result = await passwordExposure(fixture, { ...options, timeoutMs: 10,
        fetcher: (_, { signal }) => new Promise((resolve, reject) => signal.addEventListener('abort', () => reject(Error('aborted')))) });
    assert.equal(result.reason, 'timeout');
});

test('UTF-8 and whitespace hashed exactly without normalization', async () => {
    const value = ' fixture مثال ';
    const expected = createHash('sha1').update(value, 'utf8').digest('hex').toUpperCase();
    const result = await passwordExposure(value, { consent: true, cryptoAPI: webcrypto, fetcher: async url => {
        assert.equal(url.endsWith(expected.slice(0, 5)), true);
        return new Response(expected.slice(5) + ':5');
    }});
    assert.equal(result.count, 5);
});
