export function speakAdvice(text, locale, synth, Utterance, status, messages) {
    if (!synth || !Utterance || typeof synth.getVoices !== 'function' || typeof synth.speak !== 'function') { status.textContent = messages.unavailable; return false; }
    try {
    const language = locale === 'ar' ? 'ar' : 'en';
    const voice = synth.getVoices().find(v => v.localService && v.lang.toLowerCase().startsWith(language));
    if (!voice) { status.textContent = messages.unavailable; return false; }
    const utterance = new Utterance(text.slice(0, 4000));
    utterance.voice = voice; utterance.lang = voice.lang;
    utterance.onerror = () => { status.textContent = messages.error; };
    synth.cancel(); synth.speak(utterance); status.textContent = messages.ready; return true;
    } catch (_) { status.textContent = messages.error; return false; }
}
function attach() {
    document.querySelectorAll('[data-fraud-advice]').forEach(panel => {
        const button = panel.querySelector('[data-fraud-read]');
        const status = panel.querySelector('[data-fraud-speech-status]');
        button.addEventListener('click', () => speakAdvice(
            panel.querySelector('[data-advice-spoken]').textContent + '\n' + panel.querySelector('[data-money-lost]').textContent,
            button.dataset.speechLocale, window.speechSynthesis, window.SpeechSynthesisUtterance, status,
            {unavailable: button.dataset.speechUnavailable, error: button.dataset.speechError, ready: button.dataset.speechReady}));
        panel.querySelector('[data-fraud-stop]').addEventListener('click', () => { window.speechSynthesis?.cancel(); status.textContent = ''; });
    });
}
if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', attach); else attach();
}
