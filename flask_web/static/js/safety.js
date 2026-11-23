/* React page adapter; native fallback remains supported. */
(function (init) {
    if (typeof window !== 'undefined' && window.AmanLinkPages) window.AmanLinkPages.register('safety', init);
    else {
        const start = () => init({ listen: (target, ...args) => target.addEventListener(...args), onCleanup() {} });
        if (!document.readyState || document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, {once:true}); else start();
    }
})(function (lifecycle) {
/* Progressive safety tools. No frames, transcripts, or results are cached here. */
(() => {
    'use strict';
        const defang = text => text.replace(/https?:\/\/[^\s<>]+|\b(?:[a-z0-9-]+\.)+[a-z]{2,63}/gi, value => value.replace(/^https/i, 'hxxps').replace(/^http/i, 'hxxp').replaceAll('.', '[.]'));
    const previewQR = text => {
        if (/^WIFI:/i.test(text)) return 'Wi-Fi credentials hidden / بيانات Wi-Fi مخفية';
        if (/^otpauth:/i.test(text)) return 'Authenticator secret hidden / سر المصادقة مخفي';
        if (/^(?:https?:\/\/|www\.)/i.test(text) || /^(?:[a-z0-9-]+\.)+[a-z]{2,63}(?:[/:?#]|$)/i.test(text)) {
            try {
                const url = new URL(/^https?:\/\//i.test(text) ? text : 'https://' + text);
                const keys = [...url.searchParams.keys(), ...new URLSearchParams(url.hash.slice(1)).keys()];
                if (url.username || url.password || keys.some(key => /^(?:password|passwd|secret|token|access_token|api_key|apikey|otp|authorization)$/i.test(key))) {
                    return 'Credential-bearing URL hidden; no action is available / رابط اعتماد مخفي؛ لا يتوفر إجراء';
                }
                return text; // textContent preview, never an anchor or navigation.
            } catch { return 'URL preview unavailable / معاينة الرابط غير متاحة'; }
        }
        return 'Non-web QR: analyze to review typed fields safely / QR غير ويب: حلّله لمراجعة الحقول بأمان';
    };
    (() => {
        const labels = JSON.parse(document.body.dataset.uiMessages || '{}').audit || {};
        const slider = document.querySelector('[data-font-slider]');
        if (slider) {
            const output = document.querySelector('[data-font-output]');
            const preview = document.querySelector('[data-font-preview]');
            const resizePreview = () => {
                const percent = `${slider.value}%`;
                output.textContent = percent;
                preview.style.fontSize = (Number(slider.value) / (Number(document.body.dataset.fontScale) || 100) * 100) + '%';
            };
            slider.addEventListener('input', resizePreview);
            resizePreview();
        }
        document.querySelectorAll('[data-incident]').forEach(input => input.addEventListener('change', () => {
            const advice = input.closest('[data-incident-checklist]').querySelector(`[data-advice="${input.dataset.incident}"]`);
            advice.hidden = !input.checked;
        }));
        document.querySelectorAll('[data-cooldown]').forEach(output => {
            let seconds = Number(output.dataset.cooldown);
            const timer = setInterval(() => { seconds = Math.max(0, seconds - 1); output.textContent = String(seconds); if (!seconds) clearInterval(timer); }, 1000);
            lifecycle.onCleanup(() => clearInterval(timer));
        });
        document.querySelectorAll('[data-phone-key]').forEach(button => button.addEventListener('click', () => {
            const input = document.querySelector('#phone-input');
            input.value = button.dataset.phoneKey === '⌫' ? input.value.slice(0, -1) : (input.value + button.dataset.phoneKey).slice(0, 30);
            input.focus();
        }));
        const url = document.querySelector('#url');
        if (url && document.querySelector('[data-url-feedback]')) {
            const feedback = document.querySelector('[data-url-feedback]');
            const correction = document.querySelector('[data-use-normalized]');
            let normalized = '';
            const inspect = () => {
                correction.hidden = true; url.setCustomValidity('');
                if (!url.value.trim()) { feedback.textContent = ''; return; }
                try {
                    const raw = url.value.trim();
                    if (/\s/.test(raw)) throw new Error();
                    const candidate = new URL(/^[a-z][a-z0-9+.-]*:\/\//i.test(raw) ? raw : `https://${raw}`);
                    if (!['http:', 'https:'].includes(candidate.protocol) || !candidate.hostname.includes('.')) throw new Error();
                    normalized = candidate.href;
                    feedback.textContent = raw.includes('://') ? labels.format_ready : labels.format_suggested;
                    correction.hidden = normalized === raw;
                } catch (_) { feedback.textContent = labels.format_failed; url.setCustomValidity(labels.format_failed); }
            };
            url.addEventListener('input', inspect);
            correction.addEventListener('click', () => { url.value = normalized; inspect(); });
        }
        const voice = document.querySelector('[data-voice-start]');
        if (voice) {
            const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            const status = document.querySelector('[data-voice-status]');
            let recognition;
            voice.addEventListener('click', () => {
                if (!Recognition) { status.textContent = labels.voice_unavailable; return; }
                if (!document.querySelector('[data-voice-consent]').checked) { status.textContent = labels.voice_consent; return; }
                recognition?.abort(); recognition = new Recognition(); recognition.lang = document.querySelector('#voice-language').value; recognition.interimResults = false;
                recognition.onresult = event => { const field = document.querySelector('#voice-text'); field.value = (field.value + ' ' + event.results[0][0].transcript).trim().slice(0, 10000); status.textContent = labels.voice_review; };
                recognition.onerror = () => { voice.disabled = false; status.textContent = labels.voice_error; };
                recognition.onend = () => { voice.disabled = false; };
                try { recognition.start(); voice.disabled = true; status.textContent = labels.voice_listening; } catch (_) { voice.disabled = false; status.textContent = labels.voice_start_error; }
            });
            document.querySelector('[data-voice-stop]').addEventListener('click', () => { recognition?.stop(); voice.disabled = false; });
            lifecycle.listen(window, 'pagehide', () => recognition?.abort());
        }
        const camera = document.querySelector('[data-qr-camera]');
        if (camera) {
            const cameraText = JSON.parse(camera.dataset.cameraMessages);
            const video = camera.querySelector('video');
            const canvas = camera.querySelector('canvas');
            const status = camera.querySelector('[data-camera-status]');
            const torch = camera.querySelector('[data-camera-torch]');
            let stream = null, frame = null, lit = false, session = 0, lastFrame = 0;
            const start = camera.querySelector('[data-camera-start]');
            const stop = () => { session++; if (frame) cancelAnimationFrame(frame); frame = null; stream?.getTracks().forEach(track => track.stop()); stream = null; video.srcObject = null; video.hidden = true; torch.hidden = true; lit = false; };
            const scan = () => {
                if (!stream) return;
                if (video.readyState >= 2 && video.videoWidth && performance.now() - lastFrame >= 150 && typeof jsQR === 'function') {
                    lastFrame = performance.now();
                    const scale = Math.min(1, 1000 / video.videoWidth);
                    canvas.width = Math.round(video.videoWidth * scale); canvas.height = Math.round(video.videoHeight * scale);
                    const context = canvas.getContext('2d', {willReadFrequently: true});
                    context.drawImage(video, 0, 0, canvas.width, canvas.height);
                    const pixels = context.getImageData(0, 0, canvas.width, canvas.height);
                    const code = jsQR(pixels.data, pixels.width, pixels.height, {inversionAttempts: 'attemptBoth'});
                    if (code) {
                        stop();
                        if (code.data.length > 8192) { status.textContent = cameraText.limit; return; }
                        camera.querySelector('[data-qr-preview]').textContent = previewQR(code.data);
                        const form = camera.querySelector('[data-qr-submit]'); form.elements.payload.value = code.data; form.hidden = false;
                        status.textContent = cameraText.decoded;
                        return;
                    }
                }
                frame = requestAnimationFrame(scan);
            };
            start.addEventListener('click', async () => {
                stop();
                if (!navigator.mediaDevices?.getUserMedia || !window.isSecureContext) { status.textContent = cameraText.secure; return; }
                if (typeof jsQR !== 'function') { status.textContent = cameraText.decoder; return; }
                const expectedSession = session;
                start.disabled = true;
                try {
                    const acquired = await navigator.mediaDevices.getUserMedia({video: {facingMode: {ideal: 'environment'}}, audio: false});
                    if (session !== expectedSession || document.hidden) { acquired.getTracks().forEach(track => track.stop()); return; }
                    stream = acquired;
                    video.srcObject = stream; video.hidden = false; await video.play();
                    torch.hidden = !stream.getVideoTracks()[0].getCapabilities?.().torch;
                    status.textContent = cameraText.point; scan();
                } catch (_) { stop(); status.textContent = cameraText.error; }
                finally { start.disabled = false; }
            });
            camera.querySelector('[data-camera-stop]').addEventListener('click', () => { stop(); status.textContent = cameraText.stopped; });
            torch.addEventListener('click', async () => { try { lit = !lit; await stream.getVideoTracks()[0].applyConstraints({advanced: [{torch: lit}]}); } catch (_) { status.textContent = cameraText.torch; } });
            lifecycle.listen(document, 'visibilitychange', () => { if (document.hidden) stop(); }); lifecycle.listen(window, 'pagehide', stop);
        }
        if ('serviceWorker' in navigator && window.isSecureContext) navigator.serviceWorker.register('/service-worker.js', {scope: '/'}).catch(() => {});
    })();
})();

});
