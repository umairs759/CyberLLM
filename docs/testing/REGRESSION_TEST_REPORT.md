# Regression Test Report — CyberGPT

**Project:** CyberGPT (`/home/kali/Desktop/cybergpt-main/`)  
**Run date:** 2026-12-06  
**Command:** `.venv-validated/bin/python -m pytest -q tests`  
**Environment:** isolated `.venv-validated` (include-system-site-packages=false), `pip check` clean  
**Python:** 3.14.10

---

## 1. Result

| Suite | Tests | Passed | Failed |
|-------|-------|--------|--------|
| Full Python suite (`tests/`) | **220** | **220** | **0** |
| `tests/test_security.py` | 5 | 5 | 0 |
| `tests/test_session_security.py` | 12 | 12 | 0 |
| `tests/test_query_understanding.py` | 77 | 77 | 0 |
| `tests/test_knowledge_engine.py` | — | — | 0 (in full suite) |
| `tests/test_artifact_analyzer.py` | — | — | 0 (in full suite) |
| `tests/test_password_analyzer.py` | — | — | 0 (in full suite) |
| `tests/test_api.py` | — | — | 0 (in full suite) |
| `tests/test_llm_service.py` | — | — | 0 (in full suite) |
| `tests/test_labs.py` | — | — | 0 (in full suite) |
| `tests/test_accuracy.py` | — | — | 0 (in full suite) |
| `tests/test_accuracy_regressions.py` | — | — | 0 (in full suite) |
| `tests/test_accuracy_evaluation.py` | — | — | 0 (in full suite) |
| `tests/test_answer_quality_dataset.py` | — | — | 0 (in full suite) |
| `tests/test_answer_validation.py` (new: deterministic answer self-checker) | 10 | 10 | 0 |
| `tests/retrieval/test_retrieval_citation_21_kas.py` (21 KAs + query expansion) | 49 | 49 | 0 |
| Chromium E2E smoke (`tests/e2e_smoke.mjs`) | 43 | 43 | 0 |

## 2. Tests added in this execution

| Test | Purpose |
|------|---------|
| `tests/retrieval/test_retrieval_citation_21_kas.py` (+4) | Query-expansion recall: abbreviation→full-term preservation, MFA/SQLi mapping to indexed content |
| `tests/test_answer_validation.py` (10) | Deterministic answer self-checking: weaponized-content block, unverified CVE, CVSS mention, unsupported page citation, clean-answer pass |

## 3. Historical note

Prior reports recorded 84 passed (2026-12-01 baseline) and 206 passed (2026-12-04). The current suite is **220 passed** after adding the query-expansion retrieval tests and the answer-validation tests. No test was removed, skipped, or altered to improve a score. No expected result was rewritten.

## 4. Browser checks rerun this pass

- Chromium smoke: **43/43, zero console/page errors** (actual re-run against local dev server)
- Chat round trip via `/api/chat` served by offline CyBOK engine (NVIDIA path blocked — no `nvapi-` key)

## 5. Conclusion

**Result: REGRESSION SUITE GREEN — 220/220 passed, 0 failed.** No regressions introduced. Live provider testing remains blocked by missing NVIDIA credentials (documented, not a failure).
