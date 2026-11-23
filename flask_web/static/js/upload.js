/* React page adapter; native fallback remains supported. */
(function (init) {
    if (typeof window !== 'undefined' && window.AmanLinkPages) window.AmanLinkPages.register('upload', init);
    else {
        const start = () => init({ listen: (target, ...args) => target.addEventListener(...args), onCleanup() {} });
        if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, {once:true}); else start();
    }
})(function (lifecycle) {
document.querySelectorAll('[data-upload-field]').forEach(field => {
    const zone = field.querySelector('[data-upload-zone]');
    const input = field.querySelector('input[type=file]');
    const error = field.querySelector('[data-upload-error]');
    const managed = zone.hasAttribute('data-smart-drop');
    const messages = JSON.parse(field.dataset.uploadMessages);
    const filename = field.querySelector('[data-upload-filename]');
    const remove = field.querySelector('[data-upload-remove]');
    const accept = input.accept.toLowerCase().split(',').map(value => value.trim()).filter(Boolean);
    const limit = Number(input.dataset.uploadLimit);
    let dragDepth = 0;

    function validate(file) {
        if (!file.size) return messages.empty;
        if (limit && file.size > limit) return messages.size.replace(':limit', limit / 1048576);
        const type = file.type.toLowerCase();
        const name = file.name.toLowerCase();
        if (accept.length && !accept.some(rule => {
            if (rule.startsWith('.')) return name.endsWith(rule);
            if (rule.endsWith('/*')) return type.startsWith(rule.slice(0, -1));
            return type === rule;
        })) return messages.types;
        return '';
    }

    zone.addEventListener('dragenter', event => {
        if (!event.dataTransfer.types.includes('Files')) return;
        event.preventDefault();
        dragDepth++;
        zone.classList.add('is-dragging');
    });
    zone.addEventListener('dragover', event => {
        if (!event.dataTransfer.types.includes('Files')) return;
        event.preventDefault();
        event.dataTransfer.dropEffect = 'copy';
    });
    zone.addEventListener('dragleave', () => {
        dragDepth = Math.max(0, dragDepth - 1);
        if (!dragDepth) zone.classList.remove('is-dragging');
    });
    zone.addEventListener('drop', event => {
        dragDepth = 0;
        zone.classList.remove('is-dragging');
        if (managed) return;
        event.preventDefault();
        const files = event.dataTransfer.files;
        if (!files.length) return;
        if (files.length > 1) {
            error.textContent = messages.one;
            return;
        }
        try {
            input.files = files;
        } catch {
            error.textContent = messages.unsupported;
            return;
        }
        input.dispatchEvent(new Event('change', {bubbles: true}));
    });

    if (managed) return;
    input.addEventListener('change', () => {
        const file = input.files[0];
        const problem = file ? validate(file) : '';
        input.setCustomValidity(problem);
        error.textContent = problem;
        filename.textContent = file ? file.name : '';
        remove.hidden = !file;
    });
    remove.addEventListener('click', () => {
        input.value = '';
        input.dispatchEvent(new Event('change', {bubbles: true}));
        input.focus();
    });
});

});
