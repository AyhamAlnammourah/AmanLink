'use strict';
document.addEventListener('DOMContentLoaded', () => {
    const input = document.querySelector('#offline-image');
    const output = document.querySelector('#offline-result');
    const bilingual = (arabic, english) => `${arabic}\n${english}`;
    input.addEventListener('change', async () => {
        const file = input.files[0];
        if (!file || file.size > 5 * 1024 * 1024) { output.textContent = bilingual('اختر صورة لا يتجاوز حجمها 5 ميغابايت.', 'Choose an image up to 5 MB.'); return; }
        const objectURL = URL.createObjectURL(file);
        try {
            const image = new Image(); image.src = objectURL; await image.decode();
            if (image.width * image.height > 20000000) throw new Error('Image dimensions exceed 20 megapixels.');
            const canvas = document.querySelector('#offline-canvas');
            const factor = Math.min(1, 1600 / Math.max(image.width, image.height));
            canvas.width = Math.round(image.width * factor); canvas.height = Math.round(image.height * factor);
            const context = canvas.getContext('2d', {willReadFrequently: true}); context.drawImage(image, 0, 0, canvas.width, canvas.height);
            const pixels = context.getImageData(0, 0, canvas.width, canvas.height);
            const code = jsQR(pixels.data, pixels.width, pixels.height, {inversionAttempts: 'attemptBoth'});
            if (!code) { output.textContent = bilingual('لم نعثر على رمز QR مقروء. جرّب صورة أوضح.', 'No readable QR found. Try a clearer image.'); return; }
            if (/^WIFI:/i.test(code.data)) {
                const fields = Object.fromEntries([...code.data.slice(5).matchAll(/(?:^|;)([A-Za-z]+):((?:\\.|[^;])*)/g)].map(match => [match[1].toUpperCase(), match[2]]));
                const encryption = (fields.T || 'nopass').toUpperCase();
                output.textContent = bilingual(`رمز Wi‑Fi · التشفير المعلن: ${encryption}. ${['NOPASS','NONE','WEP'].includes(encryption) ? 'الشبكة مفتوحة أو ضعيفة؛ بحاجة للتحقّق.' : 'لم نتحقق بشكل مستقل من تصريح التشفير.'} كلمة المرور مخفية. لم يتم الاتصال بالشبكة.`, `Wi-Fi QR · advertised encryption: ${encryption}. ${['NOPASS','NONE','WEP'].includes(encryption) ? 'Weak or open network: needs verification.' : 'Encryption declaration is not independently verified.'} Password hidden. No network was joined.`);
            } else if (/^otpauth:/i.test(code.data)) {
                output.textContent = bilingual('رمز إعداد تطبيق مصادقة. تم إخفاء سر تسجيل الدخول. لا تشارك هذا الرمز. لم يتم إعداد أي حساب.', 'Authenticator setup QR. Shared sign-in secret hidden. Never share this QR. No account was configured.');
            } else {
                output.textContent = code.data.slice(0, 8192).replace(/https?:\/\/[^\s<>]+|\b(?:[a-z0-9-]+\.)+[a-z]{2,63}/gi, value => value.replace(/^https/i, 'hxxps').replace(/^http/i, 'hxxp').replaceAll('.', '[.]')) + '\nتمت القراءة محلياً. لم تُجرَ فحوصات سمعة؛ هذه ليست نتيجة أمان.\nDecoded locally. No reputation checks performed; this is not a safety verdict.';
            }
        } catch (_) { output.textContent = bilingual('تعذرت قراءة الصورة. استخدم صورة ثابتة وواضحة بصيغة PNG أو JPEG أو WebP.', 'The image could not be decoded. Use a clear still PNG, JPEG, or WebP image.'); }
        finally { URL.revokeObjectURL(objectURL); }
    });
});
