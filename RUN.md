# تشغيل AmanLink | Run AmanLink

## الإعداد المحلي على Windows | Local Windows setup

استخدم Python 3.14 وPowerShell 7. افتح PowerShell من المجلد الرئيسي للمشروع وشغّل الأوامر التالية. ينشئ الأمر الثالث مفتاحًا جديدًا لهذه الجلسة وتستخدمه الخدمتان.

Use Python 3.14 and PowerShell 7. Open PowerShell in the repository root and run these commands. The third command creates a fresh engine secret for this terminal session and shares it with both services.

```powershell
py -3.14 -m venv engine/venv
./engine/venv/Scripts/python.exe -m pip install -r engine/requirements.txt -r flask_web/requirements.txt
$env:ENGINE_API_SECRET = [Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
./start-flask.ps1 -LocalOnly
```

افتح [AmanLink](http://127.0.0.1:8080/). لفتح جلسة طرفية جديدة مع خدمات المشروع قيد التشغيل، استخدم `./start-flask.ps1 -Restart -LocalOnly` بعد توليد المفتاح في الجلسة الجديدة.

Open [AmanLink](http://127.0.0.1:8080/). If you generate a new secret in another PowerShell session while AmanLink is running, reload the services with `./start-flask.ps1 -Restart -LocalOnly`.

## تعديل الواجهة | Frontend development

الواجهة المبنية مرفقة. لإعادة بنائها بعد تعديل React، نفّذ الأوامر التالية باستخدام Node.js.

The built frontend is included. To rebuild after changing React source, run the following with Node.js installed.

```powershell
cd flask_web
npm ci
npm run build
```

الفحص المحلي يعمل دون مفاتيح المزوّدين. يمكن استخدام `engine/.env.example` مرجعًا لإعدادات الاستعلامات الخارجية الاختيارية. احفظ المفاتيح وقواعد البيانات وملفات `.run/` على جهازك.

Local scanning works without provider keys. Use `engine/.env.example` as a reference for optional provider settings. Keep credentials, databases, and `.run/` files on your machine.

## نموذج APG المحلي للرسائل | Local APG message model

لتشغيل مؤشر APG الإضافي للرسائل العربية وSMS، نفّذ الأوامر التالية من المجلد الرئيسي بعد إعداد المحرك. يجلب التدريب ملفات البيانات الاصطناعية العامة الثمانية بإصدار مثبت، ويحفظ الأوزان وإيصال القياسات في `.run/apg-message/model.json`. يظهر النموذج ضمن تغطية الفحوص بعد تدريبه.

To enable the supplemental APG advisory for Arabic messages and SMS, run the following from the repository root after setting up the engine. Training fetches the eight pinned public synthetic data files and writes the weights and evaluation receipt to `.run/apg-message/model.json`. Scan coverage shows the local model after training.

```powershell
py -3.14 -m venv .run/research-env
./.run/research-env/Scripts/python.exe -m pip install -r engine/research-requirements.txt
Push-Location engine
./venv/Scripts/python.exe -B -m tools.train_apg_messages
Pop-Location
```
