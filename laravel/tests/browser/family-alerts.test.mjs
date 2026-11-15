import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import { readFile } from 'node:fs/promises';

const source = await readFile(new URL('../../public/js/family-alerts.js', import.meta.url), 'utf8');

class Node {
    dataset = {};
    children = [];
    events = {};
    nodes = {};
    hidden = true;
    textContent = '';
    querySelector(key) { return this.nodes[key]; }
    focus() { this.focused = true; }
    addEventListener(key, handler) { this.events[key] = handler; }
    replaceChildren(...children) { this.children = children; }
    cloneNode() {
        const node = new Node();
        for (const key of Object.keys(this.nodes)) node.nodes[key] = new Node();
        return node;
    }
}

function harness({fullInbox = false} = {}) {
    const bell = new Node();
    const toast = new Node();
    const live = new Node();
    const read = new Node();
    const badge = new Node();
    const inbox = new Node();
    const row = new Node();
    const list = new Node();
    const older = new Node();
    bell.dataset = {source: '/family/alerts', summary: '/family/alerts?summary=1'};
    toast.dataset.message = 'New family alert';
    bell.nodes['[data-family-badge]'] = badge;
    toast.nodes['[data-family-dismiss]'] = new Node();
    toast.nodes.a = new Node();
    for (const key of ['member', 'unread', 'check', 'time']) row.nodes[`[data-family-alert-${key}]`] = new Node();
    inbox.nodes['[data-family-list]'] = list;
    inbox.nodes['[data-family-older]'] = older;
    inbox.nodes['[data-family-empty]'] = new Node();
    inbox.nodes['[data-family-template]'] = {content: {firstElementChild: row}};
    const document = new Node();
    document.nodes = {'[data-family-bell]': bell, '[data-family-toast]': toast,
        '[data-family-live]': live, '[data-family-read-form]': read, '[data-family-inbox]': fullInbox ? inbox : null};
    document.documentElement = {lang: 'en'};
    document.hidden = false;

    const window = new Node();
    const timers = new Map();
    const requests = [];
    const responses = [];
    let nextTimer = 0;
    vm.runInNewContext(source, {
        document, window, AbortController,
        setTimeout(fn, delay) { timers.set(++nextTimer, {delay, fn}); return nextTimer; },
        clearTimeout(id) { timers.delete(id); },
        async fetch(url, options) {
            requests.push({url, options});
            const reply = responses.shift();
            assert.ok(reply, 'Unexpected fetch');
            if (reply instanceof Error) throw reply;
            return {status: reply.status ?? 200, ok: !reply.status, json: async () => reply};
        },
    });
    const flush = () => new Promise(resolve => setImmediate(resolve));
    const first = async reply => { responses.push(reply); document.events.DOMContentLoaded(); await flush(); };
    const poll = async reply => {
        const [id, entry] = [...timers.entries()][0];
        timers.delete(id);
        responses.push(reply);
        await entry.fn();
    };
    return {bell, badge, toast, live, read, inbox, list, older, window, document, timers, requests, responses, first, poll, flush};
}

test('a fresh alert opens a single live notice without reading or replaying existing alerts', async () => {
    const h = harness();
    const old = {id: 'old', unread: true};
    const fresh = {id: 'fresh', unread: true};
    await h.first({unread: 1, latest: [old]});
    assert.equal(h.badge.textContent, '1');
    assert.equal(h.toast.hidden, true);
    assert.equal(h.requests[0].url, '/family/alerts?summary=1');
    assert.equal(h.requests[0].options.headers['X-Requested-With'], 'XMLHttpRequest');
    assert.equal(h.requests[0].options.cache, 'no-store');
    assert.equal([...h.timers.values()][0].delay, 3000);

    await h.poll({unread: 2, latest: [fresh, old]});
    assert.equal(h.badge.textContent, '2');
    assert.equal(h.toast.hidden, false);
    assert.equal(h.live.textContent, 'New family alert');
    h.toast.nodes['[data-family-dismiss]'].events.click();
    assert.equal(h.bell.focused, true);
    await h.poll({unread: 2, latest: [fresh, old]});
    assert.equal(h.toast.hidden, true);
    await h.poll({unread: 0, latest: [{...fresh, unread: false}, {...old, unread: false}]});
    assert.equal(h.badge.hidden, true);
});

test('inbox updates use plain text, update older navigation and stop retrying after sign-out', async () => {
    const h = harness({fullInbox: true});
    await h.first({unread: 0, latest: [], has_older: false});
    const row = {id: 'one', member: '<em>Fixture</em>', check: 'Link',
        time: '2026-11-15 10:20', datetime: '2026-11-15T10:20:00+03:00', unread: true};
    await h.poll({unread: 1, latest: [row], has_older: true});
    assert.equal(h.requests[1].url, '/family/alerts');
    assert.equal(h.list.children[0].nodes['[data-family-alert-member]'].textContent, '<em>Fixture</em>');
    assert.equal(h.older.hidden, false);
    assert.equal(h.read.hidden, false);
    await h.poll(new Error('temporary network error'));
    assert.equal([...h.timers.values()][0].delay, 10000);
    h.document.hidden = true;
    h.document.events.visibilitychange();
    assert.equal(h.timers.size, 0);
    h.document.hidden = false;
    h.responses.push({status: 401});
    await h.window.events.focus();
    assert.equal(h.timers.size, 0);
    assert.equal(h.badge.hidden, true);
    assert.doesNotMatch(source, /innerHTML|localStorage|sessionStorage/);
});
