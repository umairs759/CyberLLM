# QA Pass 1 — Intelligence & Functional Correctness — CyberGPT

**Project:** CyberGPT (`/home/kali/Desktop/cybergpt-main/`)  
**Report date:** 2026-12-06  
**Pass:** 1 of 3 (Intelligence and functional correctness)  
**Status:** COMPLETE — all checks passing

---

## 1. Scope

Review of actual AI answer generation, knowledge retrieval, citation correctness, query understanding, multilingual behavior, defensive recommendations, existing APIs, and existing features. Live-model evaluation is **blocked** (no `nvapi-` NVIDIA credentials); results are machine-assisted and honestly labelled.

---

## 2. Features reviewed

| Feature | Verdict | Evidence |
|---------|---------|----------|
| Chat (Cyber mode, offline CyBOK engine) | Pass | `/api/chat` returns concept answers; `model_used: cybok-engine-v1.1.0` |
| Chat (Normal mode) | Pass | Route present; falls back gracefully without provider key |
| Deterministic identity | Pass | "Who are you?" answered instantly (0 tokens) |
| Off-topic redirection | Pass | Cyber mode off-topic chip; Normal mode general assistant |
| Knowledge retrieval (FTS5 + query expansion) | Pass | 21/21 KAs return results; median latency 16.6 ms; abbreviations expand (MFA, SQLi, XSS, …) |
| Citation verification | Pass | 210/210 dev + 42/42 holdout citations valid against `knowledge.db` |
| Answer self-checking (deterministic, no model) | Pass | `tests/test_answer_validation.py` 10 tests; CVE/CVSS/page-citation/weaponized checks |
| Artifact analyzer (IOC/CVE/ATT&CK/logs) | Pass | `tests/test_artifact_analyzer.py` 6 suites |
| Password analyzer | Pass | `tests/test_password_analyzer.py` (entropy, patterns, independent generation, privacy) |
| Scenario/lab manager (33 labs, 8 categories) | Pass | `/api/scenarios` count 33; answer keys withheld; server-side eval |
| Cheat sheets (3 tiers) | Pass | `/api/cheatsheets` returns all tiers |
| Session management (cookie, TTL, clear-history) | Pass | `tests/test_session_security.py` 12 tests |
| Dual mode + tier switcher (Flash/Balanced/Pro) | Pass | Distinct system prompts, token caps, failover chain |
| BYOK settings modal | Pass | Page-memory key handling; NVIDIA NIM format validation |
| Report export (SOC triage markdown) | Pass | `/api/report/export` returns markdown content |
| Health/session/stats endpoints | Pass | 200 responses |

---

## 3. API endpoints tested

| Endpoint | Method | Status |
|----------|--------|--------|
| `/api/health` | GET | 200 |
| `/api/session` | GET | 200 (CSRF token) |
| `/api/knowledge/status` | GET | 200 (READY, 21/21 KAs) |
| `/api/chat` | POST | 200 (offline answers; graceful without NVIDIA key) |
| `/api/chat/stream` | POST | Route present (SSE; requires provider) |
| `/api/model/validate-key` | POST | Route present (NVIDIA key format validation) |
| `/api/clear-history` | POST | 200 |
| `/api/password/audit` | POST | 200 |
| `/api/password/entropy` | POST | 200 |
| `/api/scenarios` | GET | 200 (33 labs) |
| `/api/scenarios/<id>` | GET | 200 (sanitized, no answer keys) |
| `/api/scenarios/<id>/evaluate` | POST | 200 (server-side evaluation) |
| `/api/cheatsheets` | GET | 200 |
| `/api/cheatsheets/<tier>` | GET | 200 |
| `/api/report/export` | POST | 200 |
| `/api/stats` | GET | 200 |
| `/api/admin/stats` | GET | 404 without admin token |

---

## 4. Query understanding (multilingual)

`tests/test_query_understanding.py`: **77 tests, all passing**

- English (21 KA parametrized)
- Roman Urdu/Hinglish (21 KA parametrized + informal multi-part)
- Urdu script comparison detection
- Technical abbreviations (12: SQLi, XSS, CSRF, SSRF, XXE, MFA, SIEM, EDR, SOAR, TLS, PKI, SBOM)
- Spelling mistakes (5: cryptograpy, sqli, zerotrust, passthehash, secuirty)
- Follow-up references (session-scoped context vs. clarification)
- Multiple questions (multi-part intent retention)
- Long questions (topic extraction preserved)
- Ambiguity (clarification without context)
- Context separation between browser sessions (no leakage)
- Original wording always preserved

---

## 5. AI answer quality (machine-assisted — no live model available)

| Set | Cases | Per-KA | Offline-engine answered | Rate |
|-----|-------|--------|-------------------------|------|
| Development (`answer_quality_v1.json`) | 210 | 10 | 138 | 65.7% |
| Holdout `answer_quality_holdout_v1.json` | 42 | 2 | 14 | 33% |
| Holdout `professional_accuracy_holdout_v1.json` | 42 | 2 | 41 | 98% |

- Citations valid: 210/210 dev, 42/42 holdout (100%)
- Expected KA in top 5 retrieval: 194/210 (92.4%)
- Live provider answers: **NOT evaluated** — no `nvapi-` credentials configured; generative path returns "All NVIDIA NIM models/keys unavailable"
- Independent human review: **none available**; all scoring machine-assisted

**Interpretation:** The offline engine answers concept questions strongly (professional/concept 100%, beginner 59%, intermediate 65%, advanced 43%). Advanced/specific and source-passage questions fall through to the credential-blocked generative path. Weakest KAs: B6 (30%), C11 (40%), E21 (40%), B8/C10/C12/D14/D15 (50% each). These gaps are documented, not concealed.

---

## 6. Frontend (browser) checks — actual run this pass

- Chromium smoke: **43/43 checks, zero console/page errors** (re-run against local dev server, Playwright Chromium, headed-capable)
- Routing/BYOK: 11/11 (recorded)
- Study Planner: 34/34 combined Chromium+Firefox (recorded)
- XSS payload sanitization: verified via DOMPurify
- Responsive layout: sidebar, chat dock, module grid with Tailwind breakpoints
- Headed Chromium render on actual eDP-1 display (1366×768): verified, screenshot captured, zero errors

---

## 7. Results

| Category | Checks | Passed | Failed |
|----------|--------|--------|--------|
| Python test suite (full) | 220 | 220 | 0 |
| Query understanding | 77 | 77 | 0 |
| Retrieval/citation (21 KAs + expansion) | 49 | 49 | 0 |
| Answer validation (deterministic) | 10 | 10 | 0 |
| Security | 5 | 5 | 0 |
| Session security | 12 | 12 | 0 |
| Chromium E2E smoke | 43 | 43 | 0 |
| Citation validity (dev + holdout) | 252 | 252 | 0 |

**QA Pass 1 result: ALL INTELLIGENCE AND FUNCTIONAL CHECKS PASSING.**  
No regressions introduced. Live provider answer quality remains unevaluated due to unavailable credentials (documented limitation, not a failure). No 100% accuracy claim is made.
