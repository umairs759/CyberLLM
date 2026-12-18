# CyberGPT — Known Limitations

**Project:** CyberGPT  
**Project Root:** `/home/kali/Desktop/cybergpt-main/`  
**Date:** 2026-12-13  
**Purpose:** Clearly distinguish implemented functionality from experimentally verified, partially supported, unavailable, and untested capabilities.  
**Rule:** Nothing here is claimed as implemented unless verified; nothing is claimed as verified without evidence.

---

## 1. Implemented Functionality (verified by tests)

These features are implemented AND covered by passing tests:

| Feature | Verification |
|---|---|
| Offline CyBOK knowledge engine (33 concept nodes) | `tests/test_knowledge_engine.py` — node lookup, typo resilience, KA correctness |
| Knowledge retrieval (FTS5 + BM25) | `tests/retrieval/test_retrieval_citation_21_kas.py` — 49 tests, 21/21 KAs |
| Citation verification against `knowledge.db` | `CitationVerifier.verify_retrieval_result()` — all returned citations valid |
| Query understanding (intent, entities, language, multilingual) | `tests/test_query_understanding.py` — 77 tests |
| Session isolation & security | `tests/test_session_security.py` — 12 tests |
| CSRF protection | `tests/test_security.py`, HTTP-level enforcement (400 without token) |
| Rate limiting | `services/security.py` — hybrid IP + session limiter |
| Secret redaction | `redact_secrets()` + `SensitiveLogFilter` |
| Prompt-injection sanitation | `sanitize_retrieved_text()`, `sanitize_delimiters()` |
| Password analyzer privacy | `tests/test_password_analyzer.py` — input never logged/returned |
| Artifact analysis (IOCs, CVEs, MITRE ATT&CK, logs) | `tests/test_artifact_analyzer.py` — 6 suites |
| 33 lab scenarios (answer keys server-side) | `tests/test_labs.py` — 33 labs, 58 questions, 8 categories |
| 3-tier cheat sheets | `tests/test_api.py` — full endpoint contract |
| Deterministic answer self-checkers | `tests/test_answer_validation.py` — 10 tests |
| Full regression suite | 227 tests pass; `pip check` clean |

---

## 2. Experimentally Verified Functionality

These were tested against live system behavior:

| Item | Result | Evidence |
|---|---|---|
| App startup & `/api/health` | HTTP 200 | Live server check (QA Pass A) |
| `/api/knowledge/status` | 21/21 KAs, READY | Live server check |
| Chat offline-grounded answers | `model_used: cybok-engine-v1.1.0`, `offline_grounded: true` | Live server check |
| CSRF enforcement | HTTP 400 without `X-CSRFToken` | Live server check |
| UI render at 1366×768 | Valid PNG screenshot, zero console errors | Chromium headless render (QA Pass B) |
| All navigation modules present | chat, scenarios, cheatsheets, password audit | Raw HTML inspection |
| Offline engine evaluation | 231/231 answered, 97.0% KA accuracy | `tests/out/offline_engine_eval_results.json` |
| All languages 100% answered | English, Roman Urdu, Hinglish | Evaluation results |
| Freshness guard | "today/latest/organization" queries flagged | `requires_current_or_local_evidence()` direct test |

---

## 3. Partially Supported Functionality

| Feature | Coverage | Gap |
|---|---|---|
| Offline engine concept coverage | 33 nodes across 21 KAs | Some KAs have only 1 node (A2, A4, B7, B8, C9, C10, C11, C12, D14, D16, E17, E19, E21); deep topic coverage partial |
| Retrieval recall | precision@4=0.93, recall_proxy=0.80, MRR=0.603 | Multi-word off-KA queries may have recall gaps; no semantic/vector retrieval |
| Answer correctness | KA accuracy 97.0% | Answered ≠ correct; KA accuracy measures node-to-KA mapping, not factual correctness of every claim |
| AI security (domain M) | 1 node added (prompt injection, LLM security, secure RAG) | Deeper AI-security coverage possible (more nodes, finer topics) |
| Multilingual | English, Roman Urdu, Hinglish, Urdu-script detection | Regional Urdu variants beyond common Roman Urdu/Hinglish not comprehensively covered |

---

## 4. Unavailable Integrations (not claimed as working)

| Integration | Reason | Disclosure |
|---|---|---|
| Live NVIDIA NIM generative answers | No `nvapi-` credentials configured; `DEFAULT_NVIDIA_KEYS = []`; no `.env` | **Blocked.** Live generative-answer quality is NOT evaluated. Do not fabricate NVIDIA accuracy. |
| Docker build / Compose validation | No Docker/podman runtime installed | **Blocked.** Documented as blocker, not claimed. |
| Real TLS/HTTPS staging | No staging domain or TLS certificate | **Blocked.** `Secure` cookie and HSTS behavior not verified over real TLS. |
| External secret manager | No secret manager available | Production `SECRET_KEY`, Redis password, `ADMIN_TOKEN`, NVIDIA keys not supplied. |
| Off-host backup / recovery | No separate-host storage target | Local backup/restore drill only; not tested against production-like storage. |
| Dependency CVE vulnerability audit | No scanner (pip-audit/safety) run | `pip check` covers dependency conflicts only, not CVEs. |
| Projector / venue network | No external display connected; not in venue | Projector compatibility and venue-network verification not claimed. |

---

## 5. Untested Capabilities

| Capability | Reason |
|---|---|
| Live NVIDIA model failover under load | No credentials; cannot exercise success/timeout/quota/unavailable paths |
| Real-TLS cookie behavior (`Secure` flag) | No staging certificate/domain |
| Production Redis rate limiting | No Redis instance available |
| Off-host backup restoration | No separate-host target |
| Independent human review of answers | No independent human reviewer available |
| Browser E2E tests (Playwright) | Not re-run in this sprint; previously recorded 43/43 smoke, 11/11 routing, 34/34 planner |
| Firefox browser | Not installed in this environment (Chromium available) |

---

## 6. Accuracy & Honesty Boundaries

- **Answered ≠ correct.** The offline engine answered 231/231 evaluation cases; KA accuracy was 97.0%. This measures whether the matched node belongs to the expected Knowledge Area, not whether every claim in the answer is factually correct.
- **All scoring is machine-assisted.** No independent human reviewer has evaluated answer quality. Results are labeled machine-assisted, never "independent human review."
- **No 100% accuracy claim.** The static CyBOK v1.2.0 snapshot (dated 2026-09 PDF / 2026-11-30 indexing) does not cover current CVEs, advisories, or software versions. Freshness queries abstain honestly.
- **Citation verification confirms provenance, not correctness.** A verified citation means the page exists in the index; it does not mean the model's interpretation of that page is correct (the generative path is blocked anyway).

---

## 7. Future Work

- Expand offline engine node coverage for under-served KAs (currently 1 node each for A2, A4, B7, B8, C9, C10, C11, C12, D14, D16, E17, E19, E21).
- Add semantic/vector retrieval if an embedding model becomes available.
- Enable live NVIDIA evaluation when `nvapi-` credentials are authorized.
- Perform dependency CVE vulnerability audit (pip-audit/safety).
- Validate Docker build and Compose in an environment with container runtime.
- Obtain independent human review of answer quality.
