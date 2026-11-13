# Private evidence reports and offline evaluation

The active app is **local** at `http://localhost:8080`. These features do not require a public tunnel or changes to Google OAuth settings.

## Save and compare evidence cases

1. Sign in and run any scan or Message Lab check.
2. Expand **Keep an evidence report**, name the case, and explicitly agree to retain the detailed evidence.
3. The case page offers JSON download, browser printing (**Print / Save PDF**), comparison with another owned case of the same scan type, and confirmed deletion.
4. **Cases** in navigation opens the private archive at `/cases`.

Ordinary history does not change. A case saves a redacted engine response, which can contain sensitive excerpts, URLs, and email headers; it never saves original uploads or screenshots. The snapshot is encrypted in SQLite using the existing Laravel APP_KEY. Keep that key backed up and stable. Stored case titles, type, and verdict are ordinary database columns. Maximum: 100 cases per account, 200 KB of structured response per capture. Capture tokens are authenticated/encrypted, tied to the account, expire in 30 minutes, are excluded from flashed input, and are idempotent when submitted twice. Saving does not spend a scan credit or generate another family alert.

The JSON includes a canonical SHA-256 of the redacted snapshot. Engine responses include UTC analysis time, schema version, release, and a SHA-256 of the local analysis source files (normalized line endings). This fingerprint identifies code, not vendor model versions or changes to live reputation feeds. It is not a digital signature or a proof of maliciousness. The original input is not retained for automatic replay; comparing two cases does not establish input equality. Comparisons show verdict changes, added/removed indicator labels, changed severity/details under matching labels, provider coverage changes, and changes to other evidence fields.

The JSON and printed report can contain private excerpts. Review before sharing. Deleting a case removes its saved snapshot, not separately downloaded copies or the brief original history row. Printing uses the browser's own print dialog; server-side PDF generation is not installed.

## Evaluation Lab

Open **Admin → Evaluation Lab**, or `/admin/evaluation`, with the configured verified Google administrator account. Upload a UTF-8 comma-separated file with the exact columns below. Quoted multi-line CSV fields are supported.

```csv
id,text,label,origin
example01,Send OTP now,phishing,synthetic
example02,See you at the library tomorrow.,benign,synthetic
```

- Labels: `phishing` / `benign`. A generic spam dataset must not be relabeled as phishing without review.
- Origins: `synthetic` / `real`. These are uploader-supplied claims, not independently validated classifications.
- Use anonymized IDs containing only letters, digits, hyphens, or underscores (1–64 characters).
- Limits: 2–500 samples; 1 MB CSV; 5,000 characters per text; 1 MB of UTF-8 message text inside the engine. Duplicate IDs and normalized duplicate messages are rejected.
- Describe the dataset source and labeling method, confirm permission to process the anonymized samples, and keep the original CSV privately for reproducibility.

The local engine evaluates three fixed-rule variants: text-only (visible URLs removed), URL-only (up to five unique visible URLs), and combined text + URL evidence. No external provider, OCR, training, or screenshot processing is invoked. The experiment reports separate totals for all samples, synthetic samples, and uploader-labeled real samples. It also reports samples without URLs so the URL-only result can be interpreted correctly.

Two thresholds are shown: **red-only** and **red-or-yellow**. The positive class is phishing. Metrics include TP/FP/FN/TN, Precision, Recall, F1, and false positive rate. Undefined denominators yield `null` / N/A. Latency is measured independently per variant and varies by hardware/load; it is not part of reproducibility checks. The saved report includes dataset and rule fingerprints, IDs, labels, predictions, and aggregate metrics—**not message bodies**. Reports are encrypted, admin-only, downloadable as JSON, and deletable. The archive is capped at 100 runs.

The built-in ten-row CSV is a **synthetic workflow demonstration**, not an independent benchmark or proof of real-world detection performance. No percentage from it should be presented as product accuracy. After tuning rules against any dataset, use a fresh independent test set; keep related message templates and domains from leaking across development and final evaluation sets. OCR quality, QR comparison, a trained Arabic classifier, and user interpretation experiments remain separate research work.

## Verification

From `engine`:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -q
```

From `laravel`:

```powershell
php artisan migrate --force
php vendor/phpunit/phpunit/phpunit --exclude-group live-engine
$env:AMANLINK_LIVE_ENGINE='1'
php vendor/phpunit/phpunit/phpunit --group live-engine
```

Laravel tests enforce an in-memory database. The real-engine integration test uploads the synthetic CSV through the controller, verifies metrics and report rendering/download, and checks that message text is absent from the archive. Engine tests verify known confusion matrices, null denominators, both thresholds, reproducible metrics/fingerprints across input order, duplicate rejection, and endpoint authorization. Case tests cover consent, encryption, canonical digest, account-bound tokens, expiry/tampering, user isolation, no extra credit usage, idempotence, comparisons, and deletion.
