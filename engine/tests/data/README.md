# Synthetic message development benchmark

120 authored synthetic messages, 60 Arabic/Jordanian and 60 English. Each language
contains 30 phishing-like and 30 benign labels. CSV is compatible with Evaluation
Lab's id,text,label,origin schema; JSON contains the same records. All origins are
synthetic. No real correspondence, real secrets or malicious destinations.

Labels describe the author's intended scenario, not verified sender identity or
independent adjudication. Rules and examples were authored together, so results
are development regression measurements, not held-out validation. Examples include
hard benign urgency, delivery fees, job references, negated security advice, and
vague phishing-like refund lures lacking an explicit secret/payment demand.
Do not relabel these to improve scores. A separate independently labeled real
dataset is necessary to estimate deployment precision/recall.

Run the bundled benchmark through Evaluation Lab, or use its same core via the
unit tests. Generated reports contain IDs/predictions/metrics only, not texts.
The authored synthetic fixture text is intentionally versioned for repeatability;
actual ordinary scan submissions must never be persisted.

## Evaluation Lab v2

`evaluation_v2_synthetic.csv` uses UTF-8 `text,url,label,source,kind`. It maps the
120 authored development cases above: phishing -> potential_threat, benign ->
no_warning. The first URL is copied into the separate URL column; text is retained
unchanged. Six additional authored caution cases (three Arabic, three English)
make 126 records. All are synthetic; no predictions were used to assign labels.
This is a co-developed regression corpus, not independent deployment validation.
Arabic messages with Latin words fall into the mixed-script reporting group.

`evaluation_v2_report_fixture.json` contains only measured numeric/categorical
output for two synthetic test inputs. One is labeled kind=real solely to test
partition handling; it is not evidence of collecting a real-world dataset.
Actual user samples must never enter repository fixtures. Only the separately
consented, encrypted feedback flow may retain eligible samples temporarily.
