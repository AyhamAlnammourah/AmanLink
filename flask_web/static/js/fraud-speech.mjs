let active = null;

export function speakAdvice(text, locale, synth, Utterance, status, messages, onFinish = message => { status.textContent = message; }) {
    if (!synth || !Utterance || typeof synth.getVoices !== 'function' || typeof synth.speak !== 'function') {
        status.textContent = messages.unavailable;
        return false;
    }
    try {
        const language = locale === 'ar' ? 'ar' : 'en';
        const voice = synth.getVoices().find(v => v.localService && v.lang.toLowerCase().split('-')[0] === language);
        if (!voice || !text.trim()) {
            status.textContent = messages.unavailable;
            return false;
        }
        const utterance = new Utterance(text.slice(0, 4000));
        utterance.voice = voice;
        utterance.lang = voice.lang;
        utterance.onend = () => onFinish('');
        utterance.onerror = () => onFinish(messages.error);
        synth.cancel();
        status.textContent = messages.ready;
        synth.speak(utterance);
        return true;
    } catch (_) {
        status.textContent = messages.error;
        return false;
    }
}

export function bindSpeech(button, status, getText, locale, synth, Utterance) {
    const listen = button.textContent.trim();
    const messages = {
        unavailable: button.dataset.speechUnavailable,
        error: button.dataset.speechError,
        ready: button.dataset.speechPlaying,
    };
    let playback = 0;
    const finish = (message = '') => {
        if (active !== controller) return;
        active = null;
        button.textContent = listen;
        delete button.dataset.playing;
        status.textContent = message;
    };
    const controller = {
        stop() {
            playback++;
            finish();
            synth?.cancel();
            status.textContent = '';
        },
        start() {
            active?.stop();
            active = controller;
            const current = ++playback;
            const finishCurrent = message => { if (current === playback) finish(message); };
            if (!speakAdvice(getText(), locale, synth, Utterance, status, messages, finishCurrent)) {
                finish(status.textContent);
            } else if (active === controller) {
                button.dataset.playing = '';
                button.textContent = button.dataset.speechStopLabel;
            }
        },
    };
    button.addEventListener('click', () => active === controller ? controller.stop() : controller.start());
    return controller;
}

function attach() {
    document.querySelectorAll('[data-speech-control]').forEach(control => {
        const button = control.querySelector('[data-speech-toggle]');
        const target = control.closest('[data-fraud-advice]') || document;
        const controller = bindSpeech(button, control.querySelector('[data-speech-status]'), () => {
            const source = target.querySelector(control.dataset.speechTarget);
            let text = [...(source?.querySelectorAll('h1, h2, p, li') || [])]
                .map(node => node.textContent.trim()).join('. ');
            if (!text) text = source?.textContent.trim() || '';
            if (control.hasAttribute('data-speech-mask')) text = text.replace(/[0-9٠-٩۰-۹]{3,}/g, ' ');
            return text;
        }, document.documentElement.lang, window.speechSynthesis, window.SpeechSynthesisUtterance);
        const disclosure = control.closest('details');
        disclosure?.addEventListener('toggle', () => {
            if (!disclosure.open && active === controller) controller.stop();
        });
        if (control.hasAttribute('data-speech-auto')) controller.start();
    });
}

if (typeof document !== 'undefined') {
    if (window.AmanLinkPages) window.AmanLinkPages.register('fraud-speech', lifecycle => {
        attach(); lifecycle.onCleanup(() => active?.stop());
    });
    else {
        if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', attach); else attach();
        window.addEventListener('pagehide', () => active?.stop());
    }
}
