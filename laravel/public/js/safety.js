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
    document.addEventListener('DOMContentLoaded', () => {
        const slider = document.querySelector('[data-font-slider]');
        slider?.addEventListener('input', () => {
            const size = Math.max(100, Math.min(200, Number(slider.value)));
            document.body.style.setProperty('--font-factor', String(size / 100));
            document.body.classList.toggle('font-scaled', size > 100);
            document.body.classList.toggle('large-text', size >= 150);
            document.querySelector('[data-font-output]').textContent = `${size}%`;
        });
        const flow = document.querySelector('[data-caregiver-flow]');
        if (flow) {
            const steps = [...flow.querySelectorAll('[data-care-step]')];
            let current = 0;
            flow.querySelector('[data-care-controls]').hidden = false;
            const render = () => {
                steps.forEach((step, index) => { step.hidden = index !== current; });
                flow.querySelector('[data-care-back]').disabled = current === 0;
                flow.querySelector('[data-care-next]').hidden = current === steps.length - 1;
                flow.querySelector('[data-care-progress]').textContent = `Step ${current + 1} of ${steps.length}`;
            };
            flow.querySelector('[data-care-next]').addEventListener('click', () => { current = Math.min(steps.length - 1, current + 1); render(); });
            flow.querySelector('[data-care-back]').addEventListener('click', () => { current = Math.max(0, current - 1); render(); });
            render();
        }
        document.querySelectorAll('[data-incident]').forEach(input => input.addEventListener('change', () => {
            const advice = input.closest('[data-incident-checklist]').querySelector(`[data-advice="${input.dataset.incident}"]`);
            advice.hidden = !input.checked;
        }));
        document.querySelectorAll('[data-cooldown]').forEach(output => {
            let seconds = Number(output.dataset.cooldown);
            const timer = setInterval(() => { seconds = Math.max(0, seconds - 1); output.textContent = String(seconds); if (!seconds) clearInterval(timer); }, 1000);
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
                    feedback.textContent = `Address syntax parsed. ${raw.includes('://') ? 'Check the actual destination before proceeding.' : 'HTTPS is suggested; missing a protocol is not a phishing signal.'}`;
                    correction.hidden = normalized === raw;
                } catch (_) { feedback.textContent = 'This address looks incomplete. Check spelling, spaces, and the domain.'; url.setCustomValidity('Enter a complete domain or HTTP(S) URL.'); }
            };
            url.addEventListener('input', inspect);
            correction.addEventListener('click', () => { url.value = normalized; inspect(); });
        }
        const speak = (text, codes = false) => {
            if (!('speechSynthesis' in window)) { alert('Read-aloud is unavailable in this browser.'); return; }
            let safe = text.slice(0, 6000).replace(/[0-9٠-٩]{3,}/g, value => codes ? value.split('').join(' ') : ' [code hidden] ');
            const utterance = new SpeechSynthesisUtterance(safe);
            utterance.lang = /[\u0600-\u06ff]/.test(safe) ? 'ar-SA' : 'en-US';
            speechSynthesis.cancel(); speechSynthesis.speak(utterance);
        };
        const summary = () => document.querySelector('[data-result-summary]')?.textContent || document.querySelector('.workspace-header p')?.textContent || '';
        document.querySelector('[data-read-result]')?.addEventListener('click', () => speak(summary()));
        document.querySelector('[data-read-message]')?.addEventListener('click', () => speak(document.querySelector('.message-transcript')?.textContent || '', document.querySelector('[data-read-codes]')?.checked));
        document.querySelectorAll('[data-speech-stop]').forEach(button => button.addEventListener('click', () => window.speechSynthesis?.cancel()));
        if (document.body.dataset.autoRead === '1' && document.querySelector('[data-read-result]')) speak(summary());
        const voice = document.querySelector('[data-voice-start]');
        if (voice) {
            const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            const status = document.querySelector('[data-voice-status]');
            let recognition;
            voice.addEventListener('click', () => {
                if (!Recognition) { status.textContent = 'Speech recognition is unavailable here. Type into the review box instead.'; return; }
                if (!document.querySelector('[data-voice-consent]').checked) { status.textContent = 'Review the speech-service consent first.'; return; }
                recognition?.abort(); recognition = new Recognition(); recognition.lang = document.querySelector('#voice-language').value; recognition.interimResults = false;
                recognition.onresult = event => { const field = document.querySelector('#voice-text'); field.value = (field.value + ' ' + event.results[0][0].transcript).trim().slice(0, 10000); status.textContent = 'Review and correct the text before analyzing.'; };
                recognition.onerror = () => { voice.disabled = false; status.textContent = 'Recognition stopped or permission was unavailable. You can type instead.'; };
                recognition.onend = () => { voice.disabled = false; };
                try { recognition.start(); voice.disabled = true; status.textContent = 'Listening…'; } catch (_) { voice.disabled = false; status.textContent = 'Could not start the microphone. Try typed input.'; }
            });
            document.querySelector('[data-voice-stop]').addEventListener('click', () => { recognition?.stop(); voice.disabled = false; });
            window.addEventListener('pagehide', () => recognition?.abort());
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
            document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); }); window.addEventListener('pagehide', stop);
        }
        if ('serviceWorker' in navigator && window.isSecureContext) navigator.serviceWorker.register('/service-worker.js', {scope: '/'}).catch(() => {});
    });
})();
