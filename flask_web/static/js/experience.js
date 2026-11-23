/* React page adapter; native fallback remains supported. */
(function (init) {
    if (typeof window !== 'undefined' && window.AmanLinkPages) window.AmanLinkPages.register('experience', init);
    else {
        const start = () => init({ listen: (target, ...args) => target.addEventListener(...args), onCleanup() {} });
        if (!document.readyState || document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, {once:true}); else start();
    }
})(function (lifecycle) {
/* Website-only explicit metadata export. No storage, network, or raw input export. */
(() => {
    document.querySelectorAll('[data-expert-export]').forEach(button => {
        button.addEventListener('click', () => {
            const status = document.querySelector('[data-export-status]');
            let objectUrl;
            try {
                const text = document.getElementById('expert-metadata-json').textContent;
                const payload = JSON.parse(text);
                if (payload.export_scope !== 'metadata_only') throw new Error();
                objectUrl = URL.createObjectURL(new Blob([text], {type: 'application/json;charset=utf-8'}));
                const link = document.createElement('a');
                link.href = objectUrl; link.download = 'amanlink-metadata.json';
                document.body.appendChild(link); link.click(); link.remove();
                status.textContent = button.dataset.exportSuccess;
            } catch (_) { status.textContent = button.dataset.exportFailure; }
            finally { if (objectUrl) setTimeout(() => URL.revokeObjectURL(objectUrl), 1000); }
        });
    });
})();

});
