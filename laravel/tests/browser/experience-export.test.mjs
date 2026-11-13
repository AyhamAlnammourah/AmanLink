import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';

const source = readFileSync(new URL('../../public/js/experience.js', import.meta.url), 'utf8');
function harness(payload) {
    let click, blob, downloads = 0, urls = 0, revoked = 0;
    const status = {textContent: ''};
    const button = {dataset: {exportSuccess: 'ready', exportFailure: 'unavailable'}, addEventListener: (_, callback) => {click = callback;}};
    const link = {click() { downloads++; }, remove() {}};
    vm.runInNewContext(source, {
        Blob, URL: {createObjectURL(value) { blob = value; urls++; return 'blob:test-only'; }, revokeObjectURL() {revoked++;}},
        setTimeout(callback) { callback(); },
        document: {
            addEventListener(_, callback) { callback(); }, querySelectorAll: () => [button], querySelector: () => status,
            getElementById: () => ({textContent: JSON.stringify(payload)}), createElement: () => link,
            body: {appendChild() {}},
        },
    });
    return {click: () => click(), state: () => ({blob, downloads, urls, revoked, status: status.textContent, link})};
}

test('metadata export requires a click and releases its object URL', async () => {
    const payload = {export_scope: 'metadata_only', scan_type: 'qr', details: {total_codes_found: 2}};
    const browser = harness(payload);
    assert.equal(browser.state().urls, 0);
    browser.click();
    const state = browser.state();
    assert.equal(state.downloads, 1);
    assert.equal(state.revoked, 1);
    assert.equal(state.status, 'ready');
    assert.equal(state.link.download, 'amanlink-metadata.json');
    assert.deepEqual(JSON.parse(await state.blob.text()), payload);
});

test('unexpected export scopes do not download a raw response', () => {
    const browser = harness({export_scope: 'raw_response', details: {text: 'synthetic test only'}});
    browser.click();
    assert.equal(browser.state().downloads, 0);
    assert.equal(browser.state().urls, 0);
    assert.equal(browser.state().status, 'unavailable');
});
