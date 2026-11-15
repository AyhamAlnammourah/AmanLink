import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import vm from 'node:vm';

const source = await readFile(new URL('../../public/js/upload.js', import.meta.url), 'utf8');

function picker({managed = false} = {}) {
    const messages = {empty: 'Empty file', size: 'Limit :limit MB', types: 'Invalid type', one: 'One file', unsupported: 'Browse instead'};
    const listeners = target => Object.assign(target, {
        handlers: {},
        addEventListener(name, handler) { this.handlers[name] = handler; },
        dispatchEvent(event) { this.handlers[event.type]?.(event); },
    });
    const input = listeners({
        files: [],
        accept: '.eml,message/rfc822',
        dataset: {uploadLimit: '5242880'},
        setCustomValidity(message) { this.validation = message; },
        focus() { this.focused = true; },
        set value(value) { if (value === '') this.files = []; },
    });
    const classes = new Set();
    const zone = listeners({classList: {add: name => classes.add(name), remove: name => classes.delete(name)}, hasAttribute: () => managed});
    const remove = listeners({hidden: true});
    const error = {textContent: ''};
    const filename = {textContent: ''};
    const elements = {'[data-upload-zone]': zone, 'input[type=file]': input, '[data-upload-error]': error,
        '[data-upload-filename]': filename, '[data-upload-remove]': remove};
    const field = {querySelector: selector => elements[selector], dataset: {uploadMessages: JSON.stringify(messages)}};
    const document = {querySelectorAll: () => [field]};
    vm.runInNewContext(source, {document, Event});
    function drag(type, files) {
        let prevented = false;
        zone.dispatchEvent({type, preventDefault: () => { prevented = true; }, dataTransfer: {types: ['Files'], files}});
        return prevented;
    }
    return {input, remove, error, filename, classes, drag};
}

test('drop selects the same file in the native input and removal clears it', () => {
    const form = picker();
    const file = {name: 'fixture.eml', type: '', size: 40};
    assert.equal(form.drag('dragenter', [file]), true);
    assert.equal(form.classes.has('is-dragging'), true);
    form.drag('drop', [file]);
    assert.equal(form.classes.has('is-dragging'), false);
    assert.equal(form.input.files[0], file);
    assert.equal(form.filename.textContent, 'fixture.eml');
    assert.equal(form.input.validation, '');
    assert.equal(form.remove.hidden, false);
    form.remove.dispatchEvent({type: 'click'});
    assert.equal(form.input.files.length, 0);
    assert.equal(form.filename.textContent, '');
    assert.equal(form.remove.hidden, true);
    assert.equal(form.input.focused, true);
});

test('unsupported types, empty and oversized files are visibly invalid before submission', () => {
    const form = picker();
    form.drag('drop', [{name: 'notes.txt', type: 'text/plain', size: 40}]);
    assert.equal(form.input.validation, 'Invalid type');
    form.drag('drop', [{name: 'empty.eml', type: '', size: 0}]);
    assert.equal(form.input.validation, 'Empty file');
    form.drag('drop', [{name: 'large.eml', type: 'message/rfc822', size: 5242881}]);
    assert.equal(form.input.validation, 'Limit 5 MB');
    form.drag('drop', [{name: 'a.eml', size: 1}, {name: 'b.eml', size: 1}]);
    assert.equal(form.error.textContent, 'One file');
});

test('combined scanner retains ownership of its upload flow', () => {
    const form = picker({managed: true});
    assert.equal(form.drag('drop', [{name: 'preview.png', size: 12}]), false);
    assert.equal(form.input.files.length, 0);
});
