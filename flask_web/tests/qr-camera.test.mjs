import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';

test('camera review stops the track and never previews credential-bearing URLs', async () => {
    const events = new Map();
    const payloadField = {value: ''};
    const form = {hidden: true, elements: {namedItem: () => payloadField}};
    const preview = {textContent: ''};
    const status = {textContent: ''};
    const start = {addEventListener: (event, handler) => events.set(event, handler)};
    const button = {addEventListener() {}};
    let stopped = 0;
    const track = {stop() {stopped++;}};
    const stream = {getTracks: () => [track], getVideoTracks: () => [track]};
    const nodes = {
        video: {readyState: 2, videoWidth: 100, videoHeight: 100, play: async () => {}},
        canvas: {getContext: () => ({drawImage() {}, getImageData: () => ({data: [], width: 100, height: 100})})},
        '[data-camera-status]': status,
        '[data-camera-torch]': button,
        '[data-camera-stop]': button,
        '[data-camera-start]': start,
        '[data-qr-submit]': form,
        '[data-qr-preview]': preview,
    };
    const payload = 'https://example.org/?token=synthetic-secret';
    const camera = {
        dataset: {cameraMessages: '{"decoded":"Review before sending","error":"Camera failed"}'},
        querySelector: selector => nodes[selector],
    };
    const window = {isSecureContext: true, AmanLinkPages: {
        register(_name, init) {init({listen(target, event, handler) {target.addEventListener?.(event, handler);}});}
    }};
    runInNewContext(readFileSync(new URL('../static/js/qr-camera.js', import.meta.url), 'utf8'), {
        window, document: {hidden: false, querySelector: () => camera},
        navigator: {mediaDevices: {getUserMedia: async () => stream}},
        jsQR: () => ({data: payload}), performance: {now: () => 200}, URL, URLSearchParams,
    });
    assert.equal(stopped, 0);
    await events.get('click')();
    assert.equal(stopped, 1);
    assert.equal(form.hidden, false);
    assert.equal(payloadField.value, payload);
    assert.match(preview.textContent, /Credential-bearing URL hidden/);
    assert.doesNotMatch(preview.textContent, /synthetic-secret/);
    assert.equal(status.textContent, 'Review before sending');
});
