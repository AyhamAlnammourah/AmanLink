# Independent scanner evaluation design

## Research basis

- The [UCI SMS Spam Collection](https://archive.ics.uci.edu/dataset/228/sms%2Bspam%2Bcollection) has 5,574 labeled real SMS records from several historical sources. Its labels describe spam/ham, not specifically phishing; any mapping to AmanLink verdicts must be declared and reported as spam-signal performance.
- [PhishTank's official feed documentation](https://phishtank.net/developer_info.php) provides community-verified URLs and verification timestamps. It is a positive-only, changing feed, not a complete census of phishing.
- [Tranco](https://tranco-list.eu/) is a research-oriented ranked list of popular domains assembled from several rankings. Rank is not a verified benign label; using it for negatives estimates false-positive behavior only on popular domains.
- The [2025 Zenodo phishing-email record](https://zenodo.org/records/17314806) merges nine public email corpora. Its labels include spam/scam categories, and the record does not by itself establish a trusted delivery-time authentication boundary for raw `.eml` messages.
- Metric definitions follow [scikit-learn's classification metrics reference](https://scikit-learn.org/stable/modules/model_evaluation.html). The project computes counts directly to avoid adding a runtime dependency.

These references motivate dataset intake and interpretation; they do not imply that those datasets have been downloaded, reviewed for licensing, or evaluated by this project.

## Assumptions and method

The evaluator accepts a locally staged, independently labeled CSV manifest. The manifest contains only a sample ID, scanner name, expected verdict, dataset kind, source identifier, and the relevant text, URL, domain, email/file/QR path. File paths must resolve below an explicitly selected data root. Raw samples are read transiently and never emitted to the report. The report contains the dataset SHA-256, rules fingerprint, per-scanner confusion matrices, accuracy, macro precision/recall/F1, per-class precision/recall/F1 and support, unavailable/not-applicable counts, and median/p95 execution latency.

The exact manifest header is `id,scanner,expected,kind,source,text,url,path`. Supported offline scanner values are `sms`, `link`, `message`, `file`, `qr`, and `email`; domain and breach rows are explicitly reported unscored because they require external lookup. Run a supplied set with `python -m tools.evaluate_independent --manifest <manifest.csv> --data-root <sample-directory> --dataset-name <short_id> --output <aggregate-report.json>`. The current co-authored regression corpus can be measured with `python -m tools.evaluate_independent --bundled-synthetic --output <aggregate-report.json>`; its output is explicitly labeled synthetic.

Only actual local scanner implementations are called. External domain registration and HIBP lookups are not run by this offline evaluator. Those scanners remain unscored unless a separately consented, ethically approved, reproducible external evaluation is designed. Provider responses must not be substituted with fixtures.

Metrics are separated by scanner, dataset kind, and label. Unsupported or incomplete checks are excluded from scoring and counted explicitly. The evaluator never promotes `unavailable` to `no_warning`, and undefined precision/recall/F1 values are `null`. No training, threshold fitting, or label changes are performed.

## Scope, limits, and assumptions

- The repository currently contains authored synthetic development corpora, not an independently adjudicated held-out dataset. Their metrics are regression measurements only and must be labeled synthetic; they do not establish field accuracy.
- UCI SMS spam/ham is not a phishing-only ground truth. PhishTank positives paired with Tranco negatives are not balanced or equivalent labels. Any report using either must identify this limitation and its snapshot date.
- The email scanner evaluates uploaded header claims and local alignment rules; it does not perform cryptographic DKIM verification or authenticate the receiving server. A text-only email corpus cannot validate those behaviors.
- No independent file, QR, domain-registration, or breach-outcome corpus is currently included. Transforming a URL corpus into QR images preserves the URL labels but does not create independent QR ground truth.
- Raw messages, URLs, email contents, images, and files must not be committed to this repository or included in generated reports. Stage approved source data outside the repository, review its license/privacy terms, and delete staging copies according to the source agreement.
- Latency is local wall-clock time for one scanner call in the recorded environment; it is not a throughput or production-service benchmark. Report machine/runtime versions and avoid comparing unlike host configurations.

## Completion criteria

A thesis-ready field-performance claim requires a source-cited held-out dataset, documented inclusion/exclusion and label mapping, duplicate/leakage controls, the complete per-scanner metrics and coverage counts, and a clear distinction between independent real data and synthetic regression fixtures. If a modality lacks suitable labeled data, its metric is reported as unavailable rather than fabricated.
