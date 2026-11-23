export function attachMessageEditor(root = document, fetcher = fetch) {
    const panel = root.querySelector('[data-message-ocr]');
    if (!panel) return () => {};
    const button = panel.querySelector('[data-extract-message]');
    const input = panel.querySelector('input[type="file"]');
    const editor = root.querySelector('#tool-value');
    const status = panel.querySelector('[role="status"]');
    let pending;

    async function extract() {
        const file = input.files[0];
        if (!file || file.size > 5 * 1024 * 1024) {
            status.textContent = button.dataset.error;
            return;
        }
        const before = editor.value;
        const body = new FormData();
        body.set('image', file);
        body.set('csrf', root.querySelector('meta[name="csrf-token"]').content);
        const controller = new AbortController();
        pending = controller;
        const timeout = setTimeout(() => controller.abort(), 35000);
        button.disabled = true;
        status.textContent = button.dataset.pending;
        try {
            const response = await fetcher('/tools/message/extract', {
                method: 'POST', body, signal: controller.signal, cache: 'no-store', credentials: 'same-origin',
            });
            const result = await response.json();
            if (!response.ok || typeof result.text !== 'string' || !result.text.trim()) {
                status.textContent = result.message || button.dataset.error;
                return;
            }
            if (editor.value !== before) {
                status.textContent = button.dataset.edited;
                return;
            }
            editor.value = result.text;
            input.value = '';
            status.textContent = button.dataset.ready;
            editor.focus();
        } catch {
            status.textContent = button.dataset.error;
        } finally {
            clearTimeout(timeout);
            pending = undefined;
            button.disabled = false;
        }
    }
    button.addEventListener('click', extract);
    return () => {
        pending?.abort();
        button.removeEventListener('click', extract);
    };
}
