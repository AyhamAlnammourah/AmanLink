/* React page adapter; native fallback remains supported. */
(function (init) {
    if (typeof window !== 'undefined' && window.AmanLinkPages) window.AmanLinkPages.register('call', init);
    else {
        const start = () => init({ listen: (target, ...args) => target.addEventListener(...args), onCleanup() {} });
        if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, {once:true}); else start();
    }
})(function (lifecycle) {
document.querySelectorAll('[data-call-wizard]').forEach(form => {
    const steps = [...form.querySelectorAll('[data-call-step]')];
    const stages = [...form.querySelectorAll('[data-call-stage]')];
    const next = form.querySelector('[data-call-next]');
    const back = form.querySelector('[data-call-back]');
    const submit = form.querySelector('[data-call-submit]');
    const status = form.querySelector('[data-call-status]');
    const counter = form.querySelector('[data-step-counter]');
    const progress = form.querySelector('progress');
    const review = form.querySelector('[data-call-review]');
    const asks = [...form.querySelectorAll('input[name="asks[]"]')];
    const exclusive = new Set(['none', 'unknown']);
    let index = 0;

    function showStep(moveFocus = false) {
        const reviewing = index === steps.length - 1;
        steps.forEach((step, position) => {
            const active = position === index;
            step.hidden = !active;
            step.querySelectorAll('[required]').forEach(input => { input.disabled = !active; });
            stages[position].classList.toggle('is-complete', position < index);
            if (active) stages[position].setAttribute('aria-current', 'step');
            else stages[position].removeAttribute('aria-current');
        });

        status.textContent = '';
        back.hidden = index === 0;
        next.hidden = reviewing;
        submit.hidden = !reviewing;
        counter.textContent = form.dataset.progressLabel.replace(':current', index + 1).replace(':total', steps.length);
        progress.max = steps.length;
        progress.value = index + 1;

        if (reviewing) {
            const checked = {
                sector: [...form.querySelectorAll('[name="sector"]:checked')],
                asks: asks.filter(input => input.checked),
                pressure: [...form.querySelectorAll('[name="pressure"]:checked')],
            };
            for (const [name, inputs] of Object.entries(checked)) {
                const labels = inputs.map(input => input.closest('label').querySelector('[data-call-answer]').textContent.trim());
                review.querySelector('[data-call-summary="' + name + '"]').textContent = new Intl.ListFormat(document.documentElement.lang).format(labels);
            }
            review.hidden = false;
        }
        if (moveFocus) steps[index].querySelector('h2').focus();
    }

    function advance() {
        if (!form.reportValidity()) return;
        if (index === 1 && !asks.some(input => input.checked)) {
            status.textContent = form.dataset.asksError;
            asks[0].focus();
            return;
        }
        index++;
        showStep(true);
    }

    for (const option of asks) {
        option.addEventListener('change', () => {
            status.textContent = '';
            if (!option.checked) return;
            for (const other of asks) {
                if (other !== option && (exclusive.has(option.value) || exclusive.has(other.value))) other.checked = false;
            }
        });
    }
    next.addEventListener('click', advance);
    back.addEventListener('click', () => {
        index--;
        showStep(true);
    });
    form.addEventListener('submit', event => {
        if (index < steps.length - 1) {
            event.preventDefault();
            advance();
            return;
        }
        for (const step of steps) {
            step.querySelectorAll('[required]').forEach(input => { input.disabled = false; });
        }
    });
    form.querySelector('[data-call-progress]').hidden = false;
    showStep();
});

});
