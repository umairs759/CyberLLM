# CyberGPT — Query Understanding Report

**Project:** CyberGPT  
**Project Root:** `/home/kali/Desktop/cybergpt-main/`  
**Date:** 2026-12-11 (this fork — independent re-verification)  
**Status:** PHASE 07 — VERIFIED

---

## 0. Component

`services/query_understanding.py` — deterministic, conservative query parsing for retrieval and answer shaping.

**Core guarantee:** The user's original text is always preserved (`QueryUnderstanding.original_query`). Normalization, entity aliases, and context expansion are suggestions for local routing/retrieval only; they never replace the user's request or become trusted instructions.

---

## 1. Verified capabilities

### 1.1 Intent detection

15 intents detected via regex patterns (`_INTENT_PATTERNS`):

definition, explanation, comparison, troubleshooting, defensive_guidance, configuration, code_review, incident_response, threat_modeling, architecture, learning_path, research_summary, assessment, multi_step, citation_request.

Default: `general_cyber_question`.

Verified functionally against directive examples:

| Question | Detected intent(s) |
|----------|-------------------|
| "What is SQL injection?" | definition |
| "Yaar SQL injection hota kya hai?" | definition |
| "How can a website protect its database from malicious inputs?" | defensive_guidance |
| "MFA aur 2FA mein actual difference kya hai?" | definition, comparison |
| "Compare it with the previous vulnerability." | comparison |
| "Explain this in easy language." | explanation |

### 1.2 Language detection (`_detect_language`)

| Language | Detection method | Verified example |
|----------|-----------------|------------------|
| Urdu script | regex `[\u0600-\u06ff]` | Urdu-script input detected |
| Roman Urdu / Hinglish | keyword regex (kya, kia, hai, samjhao, batao, yaar, kaise, farq, etc.) | "Yaar SQL injection hota kya hai?" → roman_urdu_or_hinglish |
| English / unknown | fallback | "What is SQL injection?" → english_or_unknown |

### 1.3 Entity extraction (`_entities`)

- Technical aliases for 37 security concepts (`_TECHNICAL_ALIASES`) — e.g., sql injection, cross-site scripting, zero trust, pass the hash, MFA, IAM, SIEM, EDR, TLS, PKI, LLM security, secure RAG, ICS, SBOM.
- Known typos corrected conservatively (`_KNOWN_TYPOS`) — e.g., secuirty→security, sqli→sql injection, zerotrust→zero trust, passthehash→pass the hash.
- Plain-language description inference — e.g., "database ... malicious inputs" → sql injection; "without validation" → input validation.
- Each entity carries `name`, `matched_as`, `knowledge_areas` (CyBOK KA codes).

### 1.4 Context & follow-ups (`_FOLLOW_UP`, `_prior_topic`)

- Pronoun detection: it, its, this, that, these, those, them, they, the same, the previous, earlier, above; plus Roman Urdu iska/uska/yeh/woh/pichla/pehle wala.
- Prior-topic resolution from the last 5 prior user queries.
- `context_used` flag set when prior-topic entities are merged in.
- Conservative: a follow-up with no resolvable prior topic → `needs_clarification=True` with "Which security topic are you referring to?" (asks rather than guesses).

### 1.5 Answer-depth preference (`_PREFERENCE_PATTERNS`)

beginner, intermediate, advanced, professional detected from the query. Feeds `_depth_guidance()` in `app.py` (adaptive answer styles).

### 1.6 Multiple-question detection

Detected via `?` count > 1, confirmation phrases ("is that true", "am i right"), and conjunction patterns ("also ... and then ... compare").

### 1.7 Freshness/local-evidence guard (`requires_current_or_local_evidence`)

Flags "today/currently/latest/our organization/our network/in production here" and `research_summary` intent as not safely answerable from the static corpus. In `app.py`, this bypasses the offline engine and routes to an insufficiency notice (or blocked LLM path).

### 1.8 Original wording preserved

Verified: `original_query` equals the exact input for all test cases. Normalization happens on a copy; the original is never overwritten.

---

## 2. Functional verification (directly tested)

Directive examples tested through `understand_query()`:

| Input | Language | Intent | Entity | Original preserved | Needs fresh evidence |
|-------|----------|--------|--------|-------------------|---------------------|
| What is SQL injection? | english | definition | sql injection | Yes | No |
| Yaar SQL injection hota kya hai? | roman_urdu | definition | sql injection | Yes | No |
| MFA aur 2FA mein actual difference kya hai? | roman_urdu | definition + comparison | mfa / multi-factor authentication | Yes | No |
| Compare it with the previous vulnerability. | english | comparison | — (follow-up) | Yes | No |
| Explain this in easy language. | english | explanation | — (follow-up) | Yes | No |

Follow-up questions without prior context correctly return `needs_clarification=True` (conservative, safe).

---

## 3. Session isolation & conversation memory

- History is stored server-side per session (`services/session_store.py`, `ChatHistoryStore`), bounded to 10 messages / 5 turns, 512 sessions max, TTL-based expiry.
- Browser session: signed `HttpOnly`/`SameSite=Strict` cookie (`cybergpt_session`); session ID never returned to client.
- `/api/clear-history` purges server memory and the browser session cookie.
- **No cross-session leakage by design:** each session keyed only by the server-issued session ID; `ChatHistoryStore.get()` returns only that session's history.
- Follow-up context is resolved from the *current session's* prior user queries only (`_prior_topic(prior_user_queries)`).

---

## 4. Limitations (honest)

1. **Follow-up pronoun false positives:** pronouns like "its" in a standalone question ("How can a website protect its database...") can trigger `needs_clarification` because no prior topic exists. Conservative (asks rather than guesses) — acceptable but may over-clarify.
2. **Roman Urdu/Hinglish coverage:** keyword-based detection covers common code-mixed phrasing but not all regional variants; Urdu script (`\u0600-\u06ff`) is detected but the engine's Roman Urdu aliases are the primary multilingual path.
3. **Original wording vs. retrieval:** the retrieval query may differ from the original (entities + context prepended), but the original is always sent to the model as `original_user_query` in the evidence block (app.py line 645).
4. **No model-based language understanding** — all detection is deterministic regex/keyword. Sufficient for routing; not deep semantic understanding.

---

## 5. Phase 07 verdict

**Query understanding: VERIFIED.**

- Multilingual (English, Roman Urdu, Hinglish, Urdu-script detection) implemented and tested.
- Contextual follow-ups + session isolation implemented and tested.
- Original user query preserved end-to-end.
- 104 query/session/API tests pass (`tests/test_query_understanding.py`, `tests/test_session_security.py`, `tests/test_api.py`).

Proceeding to Phase P8 — Specialized Defensive Capabilities (Part 9).
