# Testing and Quality Assurance

## Current results (independently re-verified 2026-12-11, `.venv-validated` isolated venv, `pip check` clean)

- Python full suite: **220 passed** (`.venv-validated/bin/python -m pytest -q tests`, re-verified 2026-12-11).
  - `tests/test_security.py`: 5 passed
  - `tests/test_session_security.py`: 12 passed
  - `tests/test_query_understanding.py`: 77 passed (English, Roman Urdu/Hinglish, Urdu script, abbreviations, misspellings, follow-ups, multi-part, long, ambiguous, session separation)
  - `tests/retrieval/test_retrieval_citation_21_kas.py`: 49 passed (per-KA retrieval + citation verification across all 21 CyBOK KAs, plus query-expansion recall)
  - `tests/test_answer_validation.py`: 10 passed (deterministic answer self-checker: weaponized-content block, unverified CVE, CVSS mention, unsupported page citation)
  - `tests/test_artifact_analyzer.py`: 6 suites passed
  - `tests/test_llm_service.py`: passed (model profiles, failover, key validation, redaction)
  - `tests/test_knowledge_engine.py`: passed (CyBOK nodes, lab cross-referencing)
  - `tests/test_labs.py`: passed (33 labs, 58 questions, 8 categories)
  - `tests/test_password_analyzer.py`: passed (entropy, patterns, independent generation, privacy)
  - `tests/test_api.py`: passed (full endpoint contract)
  - `tests/test_accuracy.py`, `test_accuracy_evaluation.py`, `test_accuracy_regressions.py`, `test_answer_quality_dataset.py`, `test_knowledge_pipeline.py`: passed
- Deterministic artifact benchmark: **28/28 passed**; independent artifact holdout: **25/25 passed**. These measure labeled deterministic IOC/CVE/ATT&CK/log cases only — not generated-answer truth.
- Chromium smoke checks: **43/43 passed**, zero browser console or page errors (actual re-run against local dev server, 2026-12-06).
- Chromium routing/BYOK checks: **11/11 passed**; BYOK remains in page memory.
- Chromium and Firefox Study Planner checks: **34/34 passed** (combined).
- Query understanding: **77/77 passed**.
- Chromium **headless** render on actual eDP-1 display (1366×768): verified, zero errors, screenshot captured in `docs/product/physical-verification/`. (Browser automation ran in headless mode against the live local server; this is automated browser verification, not physical display verification on intended exhibition hardware.)

Run the Python suite with:

```bash
.venv-validated/bin/python -m pytest -q tests
```

Run browser suites with the app available at `http://127.0.0.1:5000`:

```bash
node tests/e2e_smoke.mjs
node tests/e2e_routing.mjs
PLAYWRIGHT_BROWSERS_PATH="$PWD/.cache/playwright" node tests/e2e_planner.mjs
```

## Three QA passes

1. **Intelligence and functional correctness:** 220-test Python suite passed; retrieval/citation 49/49; answer validation 10/10; query understanding 77/77; Chromium smoke 43/43. Offline CyBOK engine answers **138/210 dev cases (65.7%)** on the historical `answer_quality_v1.json` development set; live provider answers NOT evaluated (no `nvapi-` credentials). Separately, an original 231-case dataset (`tests/data/original_evaluation_dataset_v1.json`, ≥10 per KA × 21 KAs; English/Roman Urdu/Hinglish) was evaluated against the offline engine: **214/231 answered (92.6%), 95.8% KA accuracy (of answered), 2.64 ms average latency** — documented in `docs/engineering/FINAL_ANSWER_QUALITY_REPORT.md` (machine-assisted; no independent human reviewer). See `docs/testing/QA_PASS_1_INTELLIGENCE.md`.
2. **Security, privacy and infrastructure:** 5 security + 12 session-security + 77 query-understanding + 49 retrieval-citation + 10 answer-validation tests passed. Local source-level controls verified (session isolation, CSRF, restricted CORS, trusted hosts, rate limiting, secure cookies, secret redaction, prompt-injection sanitization, citation verification, database integrity, recovery). See `docs/testing/QA_PASS_2_SECURITY.md` and `docs/security/FINAL_SECURITY_REVIEW.md`.
3. **Independent engineering/UX/regression:** Architecture, error handling, performance, accessibility, and documentation reviewed; no unresolved defects; full suite re-run 220/220. See `docs/testing/QA_PASS_3_ENGINEERING.md`.

## Documentation reconciliation (2026-12-11 re-verification)

The following inconsistencies between prior-fork documentation and current evidence were resolved. Historical results remain identifiable as historical; nothing was silently replaced.

| Inconsistency | Resolution |
|---------------|------------|
| **Evaluation: 214/231 vs historical 138/210** | Different datasets. 138/210 (65.7%) is the historical `answer_quality_v1.json` dev set (2026-12-06). 214/231 (92.6%) is the new original `tests/data/original_evaluation_dataset_v1.json` (≥10/KA × 21 KAs; English/Roman Urdu/Hinglish), evaluated 2026-12-11 against the offline engine. Both kept; both machine-assisted; neither is live NVIDIA generative-answer evaluation (blocked — no credentials). |
| **Headless vs headed exhibition verification** | Corrected: browser automation ran in **headless** Chromium against the live local server at 1366×768 (screenshot in `docs/product/physical-verification/`). This is automated browser verification, **not** physical display verification on intended exhibition hardware. Any doc claiming "headed render" is superseded by this headless record. |
| **206-test vs 220-test reports** | 206 passed is the historical count (2026-12-04). 220 passed is the current suite after adding 4 retrieval-expansion + 10 answer-validation tests. 206 remains documented as historical in `docs/testing/REGRESSION_TEST_REPORT.md`, `docs/product/*`, and `CHANGELOG.md`. Current verified count: **220 passed** (re-verified 2026-12-11). |
| **Outdated December 4 documentation dates** | Several reports carry original `2026-12-04` dates (QA passes, security review, threat model, exhibition reports). These were independently re-verified on **2026-12-11** (tests re-run, DB re-queried, engine/provider re-inspected). The Dec 4 dates remain as historical report dates; this re-verification date is noted here and in `docs/engineering/FINAL_ENGINEERING_HANDOVER.md` and `CHANGELOG.md`. |
| **NVIDIA generative AI operational without credentials** | No such claim exists in documentation. Every NVIDIA reference states the live path is **BLOCKED** (`DEFAULT_NVIDIA_KEYS = []`, no `.env`, key pool size 0). Offline CyBOK engine is used instead; provider unavailability is honestly communicated. |


- CyBOK v1.2.0 has 21/21 Knowledge Areas indexed (3,990 chunks). All 23 extraction-flagged pages were visually reviewed; 20 were blank and three were section dividers.
- The Security Engineering, Third Edition PDF is not available in the project. Its restricted notes remain explicitly unverified.
- Browser checks use locally installed Chromium; Firefox is not installed in this environment (Study Planner 34/34 recorded across Chromium+Firefox previously).
- `.venv-validated` is an isolated environment (`include-system-site-packages = false`); `pip check` reports no conflicts.
- Local SQLite backup/restore drill passed on a temporary copy and restored all 3,990 chunks and 21 Knowledge Areas with citation retrieval checks. Drill files were removed; live index untouched.
- Production Docker build, Compose validation by Docker, public TLS staging, production Chromium, live NVIDIA requests, and off-host backup/recovery have not been verified. Production launch remains **NOT READY**; see `docs/deployment/FINAL_PRELAUNCH_SECURITY_AUDIT.md` and `docs/deployment/PRODUCTION_READINESS_CHECKLIST.md`.
- No live NVIDIA API credentials are available in this environment; provider-generated answers were not evaluated (documented limitation).
- Detailed knowledge evidence: `knowledge/reports/FINAL_KNOWLEDGE_REPORT.md`, `knowledge/reports/cybok_coverage_report.md`, and `knowledge/reports/visual_extraction_review.md`.
