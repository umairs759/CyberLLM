# Answer and Deterministic Accuracy Evaluation

## Deterministic artifact checks

Executed on 2026-12-01 with `tests/test_accuracy_evaluation.py`:

| Dataset | Cases | Result | What it measures |
|---|---:|---:|---|
| Original benchmark | 28 | 28/28 | Labeled IP/hash/CVE/ATT&CK/log and off-topic routing behavior |
| Separate holdout v1.0.0 | 25 | 25/25 | Same narrow deterministic categories on a separate dataset |

Original benchmark confusion totals: TP 20, TN 8, FP 0, FN 0. These small, curated sets do not establish broad accuracy, live threat intelligence, or the correctness of NVIDIA-generated answers.

## Generated answer quality

No blind human-reviewed factuality benchmark for synthesized answers was run. The application's legacy numeric grounding score uses input/evidence heuristics and is not a calibrated probability of correctness. The UI percentage was removed; consumers must not treat the API field as answer accuracy (`confidence_is_probability=false`). Local citations are checked against the local database but citation validity alone does not prove every answer claim.

## Query/retrieval sample

Earlier local retrieval sampling reported nonempty/sufficient evidence for 18/20 prompts and valid citations for 18/18 returned-citation sets, median latency about 8.4 ms. This was a small retrieval check, not a truth evaluation; it exposed weak handling for some abbreviations and underspecified follow-ups. Query parsing now expands selected aliases and asks for missing follow-up context. The prior 20-prompt run has not been repeated after integration, so no improved retrieval score is claimed.

## Required before answer-quality claims

Use an independently authored, representative, human-labeled set with topic, intent, source support, citation validity, refusal/uncertainty, and answer-factuality criteria. Keep prompts unavailable to implementation tuning until evaluation. Include multilingual and adversarial examples, report category-level errors, and separately evaluate each live provider/model version.
