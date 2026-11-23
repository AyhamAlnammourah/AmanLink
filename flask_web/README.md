# AmanLink on Flask and React

The current website serves React through Flask and uses the FastAPI engine for scans. From the repository root on Windows, create the engine environment and install both sets of dependencies:

```powershell
py -m venv engine/venv
./engine/venv/Scripts/python.exe -m pip install -r engine/requirements.txt -r flask_web/requirements.txt
```

Use `engine/.env.example` as a template for your private `engine/.env`, or set `ENGINE_API_SECRET` in the process environment. Configure a random value shared by the engine and Flask. The default placeholder is rejected. Keep the secret, application settings, and `.run/` outside source control. Set `ENGINE_URL` only when using an engine at a different private URL.

Run `./start.ps1` and open [AmanLink locally](http://127.0.0.1:8080/). The launcher binds both services to loopback, uses Waitress for Flask, and prints the HTTPS tunnel if ngrok is configured. The tunnel disables request inspection. It serves the included React bundle, so Node is needed only when rebuilding the frontend:

```powershell
cd flask_web
npm ci
npm run build
```

Guest tools include link/domain/IP analysis, messages, files, QR, email, image metadata and Comprehensive Scan. External checks require separate permission. Signed-in users can choose to save scan metadata and manage their profile. The site does not save submitted content or automatically send it to external providers.

Google sign-in is optional. Set `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, and the exact `GOOGLE_REDIRECT_URI` registered for `/auth/google/callback`. Set `ADMIN_EMAIL` to the intended administrator's verified Google email. The Windows launcher maintains an encrypted session key under `.run/` unless `FLASK_SECRET_KEY` is supplied. `import-flask-google.ps1` can migrate Google settings from an existing local Laravel installation into an encrypted file under `.run/`. Fresh installations can use process environment variables. Old account and scan records are not imported automatically.

From the root, run the Flask suite with `./engine/venv/Scripts/python.exe -m unittest discover -s flask_web/tests -q`. With the local services running, `./engine/venv/Scripts/python.exe flask_web/tests/live_scan_smoke.py -v` tests the web-to-engine integration with synthetic data. See [the work log](../docs/WORK_LOG.md) for the supported scope and operating limits.
