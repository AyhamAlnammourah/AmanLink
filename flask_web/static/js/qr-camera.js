/* Original AmanLink camera adapter, scoped to the QR page. */
window.AmanLinkPages.register('qr-camera', lifecycle => {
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
        const camera = document.querySelector('[data-qr-camera]');
        if (camera) {
            const cameraText = JSON.parse(camera.dataset.cameraMessages);
            const video = camera.querySelector('video');
            const canvas = camera.querySelector('canvas');
            const status = camera.querySelector('[data-camera-status]');
            const torch = camera.querySelector('[data-camera-torch]');
            const form = camera.querySelector('[data-qr-submit]');
            const preview = camera.querySelector('[data-qr-preview]');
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
                        preview.textContent = previewQR(code.data);
                        form.elements.namedItem('value').value = code.data;
                        form.hidden = false;
                        status.textContent = cameraText.decoded;
                        return;
                    }
                }
                frame = requestAnimationFrame(scan);
            };
            lifecycle.listen(start, 'click', async () => {
                stop();
                form.hidden = true;
                form.elements.namedItem('value').value = '';
                preview.textContent = '';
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
            lifecycle.listen(camera.querySelector('[data-camera-stop]'), 'click', () => { stop(); status.textContent = cameraText.stopped; });
            lifecycle.listen(torch, 'click', async () => { try { lit = !lit; await stream.getVideoTracks()[0].applyConstraints({advanced: [{torch: lit}]}); } catch (_) { status.textContent = cameraText.torch; } });
            lifecycle.listen(document, 'visibilitychange', () => { if (document.hidden) stop(); }); lifecycle.listen(window, 'pagehide', stop);
        }
});
