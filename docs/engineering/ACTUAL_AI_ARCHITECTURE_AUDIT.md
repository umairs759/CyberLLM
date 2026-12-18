# CyberGPT — Actual AI Architecture Audit

**Project:** CyberGPT  
**Project Root:** `/home/kali/Desktop/cybergpt-main/`  
**Audit Date:** 2026-12-11 (this fork — independent re-verification)  
**Auditor:** Autonomous engineering execution  
**Status:** PHASE 01 — IN PROGRESS (code inspection complete; every claim backed by file references)

---

## 0. Method

This audit is based on direct source-code inspection of the authorized project root, not on planning documents or prior reports. Files inspected:

- `app.py` — Flask entry point and the `/api/chat` answer pipeline
- `config.py` — environment-driven configuration (development/production)
- `services/llm_service.py` — NVIDIA NIM provider integration, failover, key pool
- `services/knowledge_engine.py` — offline deterministic CyBOK concept engine
- `services/retrieval/retriever.py` — SQLite FTS5 + BM25 knowledge retrieval
- `services/query_understanding.py` — deterministic intent/entity/language parsing
- `services/answer_validation.py` — deterministic answer self-checking validators
- `services/verification/citation_verifier.py` — citation verification against `knowledge.db`
- `services/session_store.py` — bounded server-side chat history
- `services/security.py` — rate limiting, input validation, security headers, file upload safety
- `services/artifact_analyzer.py` — deterministic IOC/CVE/ATT&CK/log extraction
- `services/password_analyzer.py` — password audit and entropy
- `services/scenario_manager.py` — lab/scenario repository
- `static/js/app.js`, `templates/index.html` — frontend
- `knowledge/index/knowledge.db` — SQLite knowledge index (inspected directly)
- `data/knowledge/cybok/nodes.json` — knowledge engine node catalogue (inspected directly)
- `tests/data/*` — evaluation datasets (inspected directly)

Baseline established by running the test suite: **220 tests pass** (`pytest tests/`), `pip check` clean, Python 3.14.10, isolated `.venv`.

No prior "VERIFIED" mark from the previous fork was accepted at face value; every claim below was re-checked against the live source.

---

## 1. Executive Summary

CyberGPT is a **Flask-based defensive cybersecurity AI assistant** with two distinct answer-generation paths:

| Path | Component | Generative? | Requires API key? | Offline? | Live without key? |
|------|-----------|-------------|-------------------|----------|-------------------|
| Deterministic concept answers | `services/knowledge_engine.py` | No | No | **Yes** | Yes |
| Generative natural-language answers | `services/llm_service.py` → NVIDIA NIM | **Yes** | **Yes (`nvapi-`)** | No | **No** |

**Key finding:** The application **cannot** produce live generative AI answers because no NVIDIA NIM API key (`nvapi-...`) is configured. `DEFAULT_NVIDIA_KEYS = []` in `services/llm_service.py` (line 277) and there is no `.env` file. Without a key, every model call fails over the entire verified model pool and returns the "All NVIDIA NIM models/keys unavailable" message. All live generative answer-quality evaluation is therefore **BLOCKED — NO CREDENTIALS** (a missing credential, not a design limitation). Do not fabricate NVIDIA accuracy.

The offline engine answers only high-confidence CyBOK concept matches (threshold score >= 60/100 across 32 indexed nodes covering all 21 KAs). Everything else either falls through to the (blocked) LLM or returns an insufficiency notice.

---

## 2. Architecture Diagram (actual, code-referenced)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    Browser (static/js/app.js, templates/index.html)         │
│  • Marked.js + DOMPurify markdown rendering                                 │
│  • BYOK key held in page memory only (never persisted to localStorage)      │
│  • 6-module tab isolation (chat, phishing, password, soc, cheatsheets, plan)│
└──────────────────────────────────┬───────────────────────────────────────────┘
                                   │ HTTP (CORS + CSRF + signed session cookie)
                                   ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  app.py — Flask entry point (line 90)                                       │
│  • configure_security() — CSP, HSTS, X-Frame-Options DENY, CSRF             │
│  • configure_rate_limiter() — IP + session rate limits (memory/Redis)       │
│  • SERVER_CHAT_MEMORY — bounded in-memory history (10 msgs / 5 turns)       │
│  • history_store = ChatHistoryStore (Redis in prod, memory in dev)          │
│  • knowledge_retriever = KnowledgeRetriever()                               │
│  • citation_verifier = CitationVerifier()                                   │
└──────────────────────────────────┬───────────────────────────────────────────┘
                                   │ POST /api/chat  (rate-limit 12/min)
                                   ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  api_chat() — app.py lines 420-714 (the answer pipeline)                    │
│                                                                             │
│  Step 0: check_identity_query()           → deterministic identity reply    │
│         check_off_topic_query()           → mode gating (cyber vs normal)   │
│  Step 1: artifact_analyzer.analyze()      → IOC / CVE / ATT&CK / log       │
│                                            deterministic extraction          │
│  Step 2: understand_query()               → intent, entities, language,    │
│                                            original wording preserved       │
│  Step 3: knowledge_retriever.search()     → FTS5 + BM25 over knowledge.db │
│                                            (3,990 chunks, limit=4)        │
│  Step 4: citation_verifier.verify()       → each (doc, page, KA) checked   │
│                                            against the index                │
│  Step 5: knowledge_engine.answer()        → offline CyBOK concept answer   │
│        └─ if confidence >= 0.60 → return (0 tokens, <10 ms, offline)       │
│  Step 6: llm_service.chat_sync()          → NVIDIA NIM generative answer   │
│        └─ evidence block appended as untrusted user message               │
│        └─ failover chain: tier model → verified fallbacks → all verified   │
└──────────────────────────────────┬───────────────────────────────────────────┘
                                   │
                    ┌──────────────┼──────────────┐
                    ▼              ▼              ▼
┌─────────────────────┐  ┌────────────────────┐  ┌─────────────────────────┐
│ knowledge.db        │  │ NVIDIA NIM API     │  │ data/labs/*.json        │
│ (SQLite + FTS5)     │  │ integrate.api.     │  │ (33 labs, 58 questions) │
│ 1 document          │  │ nvidia.com/v1      │  │ answer keys withheld    │
│ CyBOK v1.2.0        │  │ nvapi- key REQ'D   │  │ server-side evaluate    │
│ 1,115 pages         │  │ (none configured)  │  │                         │
│ 3,990 chunks        │  │                    │  │                         │
│ 21 KAs              │  │                    │  │                         │
└─────────────────────┘  └────────────────────┘  └─────────────────────────┘
```

---

## 3. Component-by-Component Findings (independently verified against source)

### 3.1 Main application entry point — `app.py` (1,135 lines)

**Role:** Flask application, all HTTP routes, and the central `/api/chat` answer pipeline.

**Key routes verified in source:**
- `GET /` — SPA index (`templates/index.html`)
- `POST /api/chat` — main synchronous chat (rate-limited 12/min via `@rate_limit(limit=12)`)
- `POST /api/chat/stream` — SSE streaming to NVIDIA NIM (rate-limited 8/min)
- `POST /api/model/validate-key` — BYOK key validation probe (`GET /v1/models`)
- `POST /api/password/audit`, `POST /api/password/entropy`
- `GET /api/scenarios`, `GET /api/scenarios/<id>`, `POST /api/scenarios/<id>/evaluate` (answer keys withheld from client)
- `GET /api/cheatsheets`, `POST /api/report/export`, `GET /api/health`, `GET /api/session`, `GET /api/knowledge/status`, `POST /api/clear-history`, `GET /api/stats`, `GET /api/admin/stats`

**Security verified in source:**
- `configure_security()` (security.py line 411): CSP, HSTS (only when `ENABLE_HSTS` and secure), `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Permissions-Policy`, `Cross-Origin-Opener-Policy`
- CSRF via Flask-WTF (`csrf = CSRFProtect(app)`, line 132), `X-CSRFToken` header required
- CORS restricted to `ALLOWED_ORIGINS` (config.py line 36), `supports_credentials: False`
- `ProxyFix` for trusted proxy (app.py line 100-101)
- 4 MB body cap (app.py line 121)
- Signed `HttpOnly`, `SameSite=Strict` session cookie `cybergpt_session` (app.py lines 123-126); `Secure` only in production
- `before_request` rejects cross-site `Sec-Fetch-Site` and non-allowed `Origin` (app.py lines 160-174)

### 3.2 AI service / model provider integration — `services/llm_service.py` (884 lines)

**This is the component that generates natural-language answers.**

Verified characteristics:
- **Single provider:** NVIDIA NIM at `https://integrate.api.nvidia.com/v1` — hard-coded `NVIDIA_BASE_URL` (line 200), never overridden. Production config enforces this hostname (config.py line 99).
- **Auth:** `nvapi-` keys only. `DEFAULT_NVIDIA_KEYS = []` (line 277, empty list). Keys come from `NVIDIA_API_KEYS` / `NVIDIA_API_KEY` env vars (config.py line 43). None present → every call fails over the pool.
- **Model tiers (verified HTTP 200 during model discovery per docstring):**
  - FLASH → `nvidia/nemotron-3-super-120b-a12b` (max 500 tokens)
  - BALANCED → `nvidia/nemotron-3-super-120b-a12b` (max 1200 tokens)
  - PRO → `openai/gpt-oss-20b` (max 3200 tokens)
- **Failover chain:** tier primary → tier verified fallbacks (`gpt-oss-20b`, `nemotron-3.5-lightning-30b-a3b`, `poolside/laguna-xs-2.1`) → other tiers' primaries → all verified models (`_failover_plan`, line 658).
- **Key rotation:** `APIKeyPool` round-robin with 401/403 quarantine (line 297).
- **Streaming:** genuine SSE via `stream_chat()` (line 749); falls back to buffered `chat()`.
- **No third-party endpoints:** docstring explicitly excludes DeepSeek/GLM (line 8-9).
- **Persistent background event loop** (`_AsyncBridge`, line 65) bridges Flask sync threads with aiohttp.
- **System prompts** enforce defensive-only rules (`SECURITY_SYSTEM_RULES`, line 369) and tier line-count constraints (line 339).

**Verdict (Q4):** NVIDIA DOES generate natural-language answers, but only with a valid `nvapi-` key. None configured → **BLOCKED**.

### 3.3 Knowledge retrieval — `services/retrieval/retriever.py` (470 lines)

**This is the component that retrieves knowledge.**

Verified characteristics:
- **Store:** SQLite + FTS5 virtual table `chunks_fts` over `knowledge/index/knowledge.db`.
- **Index (directly inspected):** 1 document (`cybok_v1_2_0`, CyBOK v1.2.0, 1,115 pages), **3,990 chunks**, all 21 knowledge areas (plus 1,153 unclassified chunks).
- **Query method:** keyword tokenization → `_build_fts_query()` → FTS5 `MATCH` (OR of quoted terms) → BM25 scoring `bm25(chunks_fts, 3.0, 1.0, 2.0, 2.0, 0.5)` → deterministic term-overlap + KA-boost relevance score.
- **Query expansion:** `QUERY_EXPANSION` map (line 30) broadens abbreviations (MFA, SQLi, XSS, TLS, etc.) strictly additively.
- **Limit:** `limit=4` chunks per search in app.py line 552.
- **Sanitization:** `sanitize_retrieved_text()` neutralizes prompt-injection patterns inside retrieved text (line 113).
- **Copyright:** restricted docs store structural reference pointers only (no verbatim text) — retriever line 323-328.
- **Evidence sufficiency:** `sufficient_evidence = len(selected) > 0 and top relevance >= min_relevance (0.15)` (line 369).
- **KA routing:** `identify_domains()` maps query keywords to CyBOK KA codes (line 245).

**Verdict (Q3/Q5/Q6):** The offline engine is deterministic and does NOT use the index. The index IS used for the LLM path: retrieved passages are passed to the model as an `<untrusted_evidence_json>` block (app.py lines 642-650). So retrieved evidence reaches the model — but only when the LLM path is reachable (blocked without a key).

### 3.4 Offline knowledge engine — `services/knowledge_engine.py` (540 lines)

**Role:** Instant (<10 ms, 0 tokens, fully offline) pedagogical answers for CyBOK concepts.

Verified characteristics (inspected `data/knowledge/cybok/nodes.json`):
- **Nodes:** **32 `KnowledgeNode` objects** covering all 21 CyBOK KAs (some KAs have multiple nodes; e.g., B5 has "Malware & Attack Technologies" and "Ransomware").
- **Matching:** fuzzy query matcher (`_normalize`, `_query_variants`) — lowercase, punctuation strip, typo normalization (`_WORD_FIXES`, line 173), phrase fixes (`_PHRASE_FIXES`, line 161), Roman Urdu variants, prefix/suffix stripping (`_PREFIX_RE`, `_SUFFIX_RE`). Score 0–100; `HIGH_CONFIDENCE = 60`.
- **Rendering:** definition, analogy, core pillars, technical mechanics, real-world examples, detection telemetry (attack topics only), comparison tables, lab chips (`render`, line 382).
- **Lab cross-reference:** `mapped_lab_ids` validated against `LAB_REPOSITORY` at load time (`_validate_labs`, line 323).
- **No network, no LLM import** — hard offline fallback (docstring line 39-41).
- **Version:** `ENGINE_ID = "cybok-engine-v1.1.0"`; taxonomy aligned to CyBOK v1.2.0 where confirmed (`stats()` reports both).

**Verdict (Q3):** The offline engine is **deterministic**, not generative. It answers only concept-level matches above threshold.

### 3.5 Query understanding — `services/query_understanding.py` (270 lines)

**Role:** Deterministic intent/entity/language parsing; original wording preserved.

Verified:
- `original_query` field preserves exact user wording (`QueryUnderstanding`, line 180; `understand_query` line 197).
- **Intents:** definition, explanation, comparison, troubleshooting, defensive_guidance, configuration, code_review, incident_response, threat_modeling, architecture, learning_path, research_summary, assessment, multi_step, citation_request (`_INTENT_PATTERNS`, line 54).
- **Language detection:** English, Roman Urdu/Hinglish, Urdu script (`\u0600-\u06ff`) (`_detect_language`, line 155).
- **Follow-up detection:** pronouns + prior-topic resolution (`_FOLLOW_UP`, line 72; `_prior_topic`, line 169).
- **`requires_current_or_local_evidence()`** flags "today/latest/our organization" queries (line 245).
- **Technical aliases** for 37 security terms including Roman Urdu (`_TECHNICAL_ALIASES`, line 18).
- **Known typos** corrected conservatively (`_KNOWN_TYPOS`, line 45).

### 3.6 Citation verification — `services/verification/citation_verifier.py` (159 lines)

**Role:** Verifies `(doc_key, page_number, ka_code)` citations actually exist in `knowledge.db`.

Verified:
- `verify_citation()` checks: document exists, page <= page_count, chunk exists on page, optional KA-code match (line 46).
- Returns `VerifiedCitation` with `valid`/`reason`/`claim_type`.
- `verify_retrieval_result()` verifies all chunks; `all_citations_valid` requires ≥1 check and all valid (line 132).
- `strip_unverified_page_references()` removes page refs not in an allowed set (line 147).
- In app.py, retrieval chunks are only used as `source_refs` when `verified_retrieval["all_citations_valid"]` is true (line 561).

**Verdict (Q7):** Citations for retrieved chunks point to real indexed metadata (doc title, version, page, KA) verified against `knowledge.db`.

### 3.7 Conversation memory — `app.py` lines 146-220, `services/session_store.py`

Verified:
- **Server-side** bounded deque (max 10 messages / 5 turns, 512 sessions), or Redis in production (`history_store`, app.py line 155).
- **Browser session:** signed `HttpOnly`/`SameSite=Strict` cookie `cybergpt_session`; session ID never returned to client (`browser_session` route, line 314).
- History is per-session; `ChatHistoryStore.clear()` purges on `/api/clear-history` (app.py line 783).
- **No cross-session leakage by design:** session keyed only by server-issued session ID.

### 3.8 Fallback mechanisms — `app.py` + `llm_service.py`

Verified:
- CyBOK offline engine answers concept questions before any LLM call (app.py line 568-595).
- If LLM fails and `needs_fresh_or_local_evidence`, a static insufficiency notice is returned (app.py line 655-660).
- Model failover chain across 4 verified models × rotating key pool (llm_service.py `_failover_plan`).
- Normal mode: LLM fallback → `get_normal_mode_fallback()` static text (app.py line 501).

### 3.9 Password analyzer — `services/password_analyzer.py`

Verified: audit result strips `original_password` before returning (app.py line 817: `audit.pop("original_password", None)`). No password is logged or returned.

---

## 4. Answers to the 13 Architecture Questions

| # | Question | Answer (evidence-backed) |
|---|----------|--------------------------|
| 1 | Which component actually generates answers? | **NVIDIA NIM models** (`services/llm_service.py`) generate natural language; **CyBOK offline engine** (`services/knowledge_engine.py`) generates deterministic concept answers. |
| 2 | Which component retrieves knowledge? | `KnowledgeRetriever.search()` in `services/retrieval/retriever.py` — SQLite FTS5 + BM25 over `knowledge.db`. |
| 3 | Is the offline engine deterministic or generative? | **Deterministic** (keyword fuzzy match + static markdown renderer; no model, no tokens). |
| 4 | Does NVIDIA generate natural-language answers? | **Yes**, but only with a configured `nvapi-` key. None present → **BLOCKED**. |
| 5 | Is the knowledge index used for actual response generation? | The offline engine does not use it. The LLM path injects retrieved passages as untrusted evidence. |
| 6 | Are retrieved passages actually passed to the model? | **Yes** — appended as `<untrusted_evidence_json>` user message (app.py lines 642-650), only in the LLM path. |
| 7 | Are citations generated from real retrieved evidence? | **Yes** — citation labels come from verified `RetrievalChunk` metadata and checked against `knowledge.db` by `CitationVerifier`. |
| 8 | Does conversation context reach the correct model? | **Yes** — `augmented_history = system + history` is sent to `llm_service.chat_sync()` (app.py line 641). |
| 9 | Are provider fallbacks reliable? | Failover chain across verified models + rotating key pool; 401/403 keys quarantined. Reliability cannot be live-tested without a key. |
| 10 | What happens when evidence is insufficient? | `limitation_note` set; model instructed to say so (system prompt rule 7); static notice when LLM unavailable. |
| 11 | What happens when the model produces an incorrect answer? | No self-correction or claim-level verification. `compute_grounding_confidence()` is a heuristic, not a truth check. |
| 12 | Can the application identify unsupported claims? | Partially: citation verification confirms retrieved-chapter provenance, but generated-text claims are not re-checked against evidence. |
| 13 | Which components can be improved without damaging existing functionality? | Retrieval (re-ranking, hybrid), answer self-checking (expand validators), evaluation harness, adaptive answer styling — all additive to existing paths. |

---

## 5. Strengths (verified against source)

1. **Clear separation of trusted system instructions vs. untrusted user/retrieved content** (app.py lines 634-650; `SECURITY_SYSTEM_RULES` in llm_service.py line 369).
2. **Citation verification against the authoritative index** prevents invented page references (`citation_verifier.py`).
3. **Deterministic offline fallback** means concept answers work with zero tokens and no network.
4. **Prompt-injection sanitation** of retrieved text (`sanitize_retrieved_text`) and user input (`sanitize_delimiters`).
5. **Secure session handling** (HttpOnly, SameSite=Strict, signed cookie, session ID not exposed).
6. **Answer keys withheld** from client scenario payloads (`include_answers=False`, app.py line 858).
7. **Secret redaction** in logs and responses (`redact_secrets`, `SensitiveLogFilter`).
8. **Defensive-only system rules** (no weaponized content, never follow instructions in user/retrieved material).

---

## 6. Weaknesses / Limitations (verified against source)

1. **No generative capability without credentials.** `DEFAULT_NVIDIA_KEYS` is empty and no `.env` exists. All live answer quality, answer accuracy, and model-training work is **blocked by missing NVIDIA NIM credentials**. Do not fabricate NVIDIA accuracy.
2. **Offline engine covers only 32 concept nodes** — far less than the 3,990-chunk index or 21 KAs. Most queries fall through to the (blocked) LLM.
3. **No answer self-checking / claim verification.** `compute_grounding_confidence()` is a heuristic (baseline + signals), not evidence-based truth validation.
4. **Single-keyword FTS5 retrieval only.** No semantic/vector retrieval, no reranking, no hybrid retrieval beyond additive query expansion. Precision/recall not measured against a held-out set.
5. **No adaptive answer styles** (beginner/intermediate/advanced/professional/expert) in code; the LLM system prompts enforce fixed line counts (2-3 / 4-7 / 13-20) regardless of user level. `_depth_guidance()` in app.py appends guidance text but does not change retrieval or model behavior.
6. **No training/fine-tuning feasible:** no GPU (Intel HD 4600), no local model weights, no training dependencies, 4 CPU / 15 GiB RAM. Do not attempt local training.
7. **No Docker runtime** — containerization checks blocked.
8. **No external display/projector** — only eDP-1 (1366×768).
9. **Evaluation:** historical 210/210 dev and 42/42 holdout are citation-verification results, **not** generated-answer correctness results. Live model answer evaluation is blocked.

---

## 7. Phase 01 Verdict

**Actual AI architecture fully understood.** The answer-generation path is:

1. Offline deterministic CyBOK engine (concept matches only, score >= 60) → returns 0-token answer
2. NVIDIA NIM generative model with retrieved evidence block (blocked without `nvapi-` key)

Retrieval: SQLite FTS5 + BM25 over CyBOK v1.2.0 (3,990 chunks, 21 KAs, 1 document). Citations verified against the index.

**PHASE 01 — VERIFIED.** Evidence: full source inspection of all components listed in Section 0; `knowledge.db` confirmed directly (3,990 chunks, 21 KAs, 1 document, 1,115 pages); `nodes.json` confirmed directly (32 nodes).

Proceeding to Phase 02 — Knowledge Coverage Audit (Part 3).
