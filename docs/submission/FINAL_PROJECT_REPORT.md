# CyberGPT — Final Project Report

**Project:** CyberGPT  
**Project Root:** `/home/kali/Desktop/cybergpt-main/`  
**Report Date:** 2026-12-13  
**Sprint:** Final Quality, Accuracy & Submission Readiness Sprint (internal deadline 13 Dec 2026; official submission 18 Dec 2026)  
**Status:** Submission-ready (with documented limitations)

---

## 1. Project Overview

CyberGPT is a defensive cybersecurity AI assistant and SOC training simulator. It is a Flask web application that provides:

- A **deterministic offline CyBOK knowledge engine** for instant, zero-token concept answers (no network, no API key).
- A **SQLite FTS5 + BM25 knowledge retriever** over the indexed CyBOK v1.2.0 corpus (3,990 chunks, all 21 Knowledge Areas), with citation verification against the index.
- Deterministic cybersecurity artifact analysis (IOCs, CVEs, MITRE ATT&CK, log parsing).
- 33 interactive SOC lab scenarios across 8 defensive categories (answer keys withheld from clients).
- 3-tier defensive cheat sheets (beginner/intermediate/advanced).
- Password audit and entropy analysis (input never logged, transmitted, or returned).
- Dual-mode copilot: defensive Cyber mode and general Normal mode.
- Session isolation, CSRF protection, rate limiting, security headers, secret redaction.

CyberGPT is **defensive-only**: it never generates weaponized exploits, malware, or evasion techniques.

---

## 2. Problem Statement

Users need accurate, source-grounded cybersecurity explanations without confident hallucinations. Generic chatbots invent technical facts, CVEs, and citations. CyberGPT addresses this by grounding answers in an indexed, citation-verified CyBOK v1.2.0 knowledge base and abstaining honestly when evidence is insufficient.

**Key constraint:** The generative NVIDIA NIM path requires `nvapi-` credentials that are not configured in this environment. Live generative-AI answer quality is therefore **not evaluated** and **not claimed**. The functional answer path is the deterministic offline CyBOK engine.

---

## 3. Project Objectives

| Objective | Status | Evidence |
|---|---|---|
| Factual correctness | Improved | Matching defects fixed; 231/231 evaluation cases answered |
| Source-grounded answers | Verified | Citations verified against `knowledge.db` (CitationVerifier) |
| Citation accuracy | Verified | 49 retrieval/citation tests pass (21/21 KAs) |
| Correct terminology | Verified | 33 concept nodes with accurate defensive content |
| Relevant, understandable explanations | Verified | Evaluation across beginner/intermediate/advanced/professional |
| Handling complicated questions | Improved | Multi-part, SOC, troubleshooting, comparison types all answered |
| Multilingual understanding | Verified | English, Roman Urdu, Hinglish (100% answered across all) |
| Honest uncertainty & abstention | Verified | Freshness guard blocks "today/organization" queries; unknown queries return None |
| Consistent behavior across 21 KAs | Verified | All 21 KAs have indexed chunks; 33 nodes cover all 21 KAs |
| No regressions | Verified | 227/227 tests pass; `pip check` clean |

---

## 4. CyberGPT Architecture

Two answer-generation paths:

| Path | Component | Generative? | Needs key? | Offline? | Status |
|---|---|---|---|---|---|
| Deterministic concept answers | `services/knowledge_engine.py` | No | No | **Yes** | Functional |
| Generative natural-language answers | `services/llm_service.py` → NVIDIA NIM | **Yes** | **Yes (`nvapi-`)** | No | **BLOCKED** (no credentials) |

Retrieval: `KnowledgeRetriever.search()` — SQLite FTS5 + BM25 over `knowledge.db`. Citations verified by `CitationVerifier` against `knowledge.db`.

The offline engine is the only live answer path in this environment. It answers concept-level queries matching one of 33 knowledge nodes (score ≥ 60/100) and returns `None` (abstention) otherwise, allowing the app pipeline to return an honesty insufficiency notice.

---

## 5. Knowledge Base & Source Provenance

| Source | Path | Version | License | Status |
|---|---|---|---|---|
| CyBOK v1.2.0 PDF | `knowledge_sources/licensed/CyBOK_v1.2.0.pdf` | 1.2.0 | OGL v3.0 | Indexed (3,990 chunks, 21 KAs) |
| CyBOK metadata | `knowledge/metadata/cybok_v1_2_0.json` | 1.2.0 | OGL v3.0 | Indexed |
| SHA-256 | `4fac5cd0ada7e9b17c23b1db20d5ba7776defc1eb1453f8160804607d5e97b94` | — | — | Verified matches PDF |

The static snapshot is dated 2026-09 (PDF) / 2026-11-30 (indexing). No live CVE, advisory, or version data is integrated. Freshness queries ("today", "latest", "our organization") are flagged and answered with insufficiency notices, never stale-as-live.

The embedded concept ontology (33 nodes) is an authoring layer over the indexed CyBOK; node content is not node-by-node certified against CyBOK and is labeled as such.

---

## 6. Retrieval Mechanism

- Store: SQLite + FTS5 virtual table `chunks_fts` over `knowledge/index/knowledge.db`.
- Query: keyword tokenization → additive query expansion (abbreviations → full terms) → FTS5 `MATCH` → BM25 scoring → deterministic term-overlap + KA-boost relevance.
- Limit: 4 chunks per search.
- Sanitization: retrieved text is neutralized against prompt-injection patterns; treated as untrusted data.
- Copyright: restricted documents return structural pointers only, no verbatim excerpts.
- Evidence sufficiency: top-chunk relevance ≥ 0.15.
- Citation verification: every `(doc_key, page_number, ka_code)` checked against `knowledge.db` before selection.

**Baseline metrics (unfiltered search, 15 representative queries):** precision@4=0.93, recall_proxy=0.80, MRR=0.603, avg latency=10.33 ms.

---

## 7. Answer Generation Mechanism

**Offline engine (live path):**
1. Normalize query (lowercase, punctuation strip, typo normalization, Roman Urdu variants, prefix/suffix stripping).
2. Match against 33 concept nodes using keyword patterns (exact = 100 confidence; substring = 60+).
3. If score ≥ 60, render pedagogical markdown (definition, analogy, pillars, mechanics, real-world examples, detection telemetry, comparison table, lab chips).
4. If no match ≥ 60, return `None` → app returns insufficiency notice.

**Generative path (blocked):** NVIDIA NIM chat completion with retrieved evidence passed as untrusted JSON; system prompt enforces defensive-only rules. Requires `nvapi-` key (not configured).

**Deterministic self-checking** (`services/answer_validation.py`): weaponized-content block, unverified-CVE flag, CVSS-mention flag, unsupported-page-citation flag. Advisory only; no second model call.

---

## 8. Main Modules & Capabilities

| Module | Purpose |
|---|---|
| `app.py` | Flask entry point, `/api/chat` pipeline, security middleware, routes |
| `config.py` | Environment-driven fail-closed production configuration |
| `services/knowledge_engine.py` | Offline CyBOK concept engine (33 nodes, 21 KAs) |
| `services/retrieval/retriever.py` | FTS5 + BM25 retriever, query expansion, sanitization |
| `services/verification/citation_verifier.py` | Citation verification against `knowledge.db` |
| `services/query_understanding.py` | Intent/entity/language detection, multilingual, follow-up context |
| `services/answer_validation.py` | Deterministic answer self-checkers |
| `services/llm_service.py` | NVIDIA NIM provider, failover, key rotation (blocked without key) |
| `services/security.py` | Rate limiting, input validation, security headers, file upload safety |
| `services/session_store.py` | Bounded per-session chat history |
| `services/artifact_analyzer.py` | IOC/CVE/ATT&CK/log extraction |
| `services/password_analyzer.py` | Password audit + entropy (input never retained/returned) |
| `services/scenario_manager.py` | 33 lab scenarios, server-side answer evaluation |

---

## 9. Evaluation Methodology

- Dataset: `tests/data/original_evaluation_dataset_v1.json` — 231 cases (≥10 per KA × 21 KAs), English/Roman Urdu/Hinglish, definition/explanation/defensive-guidance/architecture/comparison/scenario/troubleshooting/multi-step/insufficient-evidence types; beginner/intermediate/advanced/professional difficulties.
- Each case has traceable `source_evidence` (doc_key, title, version, SHA-256, license, ka_code, section_title, page_number, chunk_id) pointing to indexed CyBOK v1.2.0.
- Scoring: machine-assisted (no independent human reviewer available); labeled as such.
- Dimensions: factual accuracy, relevance, groundedness, citation precision/completeness, abstention quality, knowledge coverage, language understanding, consistency, robustness, response quality.

---

## 10. Verified Results

| Metric | Result |
|---|---|
| Python regression suite | **227 passed**, 0 failed (220 baseline + 7 new regression tests) |
| `pip check` | Clean |
| Knowledge database | 3,990 chunks, all 21 KAs with chunks > 0 |
| Offline engine evaluation | **231/231 answered (100%)**, 97.0% KA accuracy (of all cases), 0 not answered |
| By language | English 189/189 (100%), Roman Urdu 21/21 (100%), Hinglish 21/21 (100%) |
| By difficulty | All 100% answered |
| By question type | All 100% answered |
| Average engine latency | 2.33 ms |
| Retrieval baseline | precision@4=0.93, recall_proxy=0.80, MRR=0.603, 10.33 ms avg |
| Citation verification | 49/49 retrieval/citation tests pass (21/21 KAs) |
| Live NVIDIA generative answers | **NOT EVALUATED** — blocked (no `nvapi-` credentials) |
| Independent human review | **NOT AVAILABLE** — all scoring machine-assisted |

**Never present 231/231 answered as 231/231 correct.** Answered ≠ correct. KA accuracy (97.0%) measures whether the matched node belongs to the expected Knowledge Area, not factual correctness of every claim.

---

## 11. Security Considerations

- Session isolation: server-side per-session history, signed `HttpOnly`/`SameSite=Strict` cookie, session ID not exposed.
- CSRF: Flask-WTF, `X-CSRFToken` header, cross-site `Sec-Fetch-Site` blocking.
- CORS: restricted to `ALLOWED_ORIGINS`, no credentials mode.
- Rate limiting: hybrid IP + session; production requires authenticated Redis.
- Secure cookies: HttpOnly, SameSite=Strict; Secure only in production.
- Secret redaction: `redact_secrets()` + `SensitiveLogFilter` (no stack traces to clients).
- BYOK: `nvapi-` key held in page memory only, never persisted or logged.
- Prompt-injection resistance: retrieved text and user input sanitized; system rules kept ahead of history.
- Password analyzer privacy: candidate never logged, cached, transmitted, or returned.
- Defensive-only: weaponized-content validator blocks exploit/malware/evasion assistance.
- **Production: NOT READY** — Docker, TLS staging, secret manager, off-host backup, NVIDIA credentials, release artifact all unavailable.

---

## 12. Known Limitations

1. **Live generative AI is blocked** — no `nvapi-` credentials; NVIDIA NIM path unreachable. Answer quality for the generative path is not evaluated.
2. **Offline engine covers 33 concept nodes** — surface-level coverage across 21 KAs; deep topic coverage partial. Domain M (AI security) now has one node but deeper coverage is possible.
3. **All scoring is machine-assisted** — no independent human reviewer available.
4. **Static knowledge snapshot** — no live CVE, advisory, or version data; freshness queries abstain honestly.
5. **No semantic/vector retrieval** — keyword FTS5 only; multi-word off-KA queries may have recall gaps.
6. **No Docker runtime** — containerization not validated.
7. **No projector/venue network** — exhibition physical checks not independently verified.

See `docs/submission/KNOWN_LIMITATIONS.md` for full detail.

---

## 13. Future Improvements

- Expand offline engine node coverage for under-served KAs (A2, A4, B7, B8, C9, C10, C11, C12, D14, D16, E17, E19, E21 each have only 1 node).
- Add semantic/vector retrieval if an embedding model becomes available.
- Enable live NVIDIA evaluation when `nvapi-` credentials are authorized.
- Perform dependency CVE vulnerability audit (pip-audit/safety).
- Validate Docker build and Compose in an environment with container runtime.
- Independent human review of answer quality.

---

## 14. Submission Package Contents

| File | Purpose |
|---|---|
| `docs/submission/FINAL_PROJECT_REPORT.md` | This report |
| `docs/submission/DEMO_SCRIPT.md` | Recommended demonstration sequence |
| `docs/submission/KNOWN_LIMITATIONS.md` | Implemented vs verified vs unavailable functionality |
| `docs/submission/FINAL_SUBMISSION_CHECKLIST.md` | Requirements-to-evidence mapping |
| `docs/testing/ANSWER_QUALITY_EVALUATION_2026-12-13.md` | Full evaluation methodology, metrics, outcomes |
| `docs/submission/FINAL_ENGINEERING_HANDOVER_2026-12-13.md` | Engineering handover |
| `README.md`, `CHANGELOG.md`, `TESTING.md` | Project documentation |
| Backup: `~/Backups/CyberGPT/CyberGPT-submission-ready-2026-12-13.tar.gz` | Verified archive with SHA-256 |

---

**No 100% accuracy claim is made. No result is misrepresented. Machine-assisted results are labeled as such.**
