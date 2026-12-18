# CyberGPT Release Candidate — Instruction & Architecture Guide

## 1. Project Overview & Architecture
CyberGPT is an enterprise-grade defensive cybersecurity AI copilot, SOC analyst workbench, and interactive educational platform. It combines:
- A high-reliability NVIDIA NIM LLM integration pipeline with strict timeouts, structured prompts, model failover, and retry handling.
- A Deterministic Artifact Analyzer that extracts and validates network IOCs (IPv4, IPv6, CIDRs, domains, URLs), cryptographic file hashes (MD5, SHA1, SHA256), vulnerability identifiers (CVEs), MITRE ATT&CK techniques/sub-techniques, and parses log formats (Windows Event Logs, Sysmon, Linux auth.log/syslog, Nginx/Apache, firewalls).
- A Modular Knowledge Engine externalizing structured knowledge into data/knowledge/ (frameworks, domains, references) with CyBOK v1.2.0 mappings, source metadata, and lab cross-referencing.
- An SQLite FTS5 Retriever with prompt-injection sanitization, citation verification, licensing guards, and additive query-expansion recall for technical abbreviations.
- An Adaptive Answer-Depth Layer matching response depth to the user's requested level (beginner / intermediate / advanced / professional / expert) without over-simplifying expert questions or over-complicating beginner ones.
- A Centralized Lab Repository loading all 33 structured lab scenarios and 58 questions from data/labs/ across 8 categories, keeping answer keys strictly server-side.
- A Defense-in-Depth Security Architecture enforcing rate limiting, input sanitization, CSRF/CORS restrictions, security headers (CSP, HSTS, X-Frame-Options, X-Content-Type-Options), XSS sanitization, and secret isolation.
- A Deterministic Password Security Module computing real entropy and pattern penalties without leaking user passwords.
- A Deterministic Answer Self-Checker running model-free validators on generated content (weaponized-content block, unverified CVE, CVSS mention, unsupported page citation) — no second model call; advisory flags only.

## 2. Existing Functionality to Preserve
1. Dual Copilot Modes: [🛡️ Cyber] defensive mode and [💬 Normal] mode.
2. All application tabs: Chat Copilot (chat), Phishing Triage Lab (phishing), Password Hardening Audit (password), SOC Incident Drills (soc), and Quick Cheatsheets (cheatsheets).
3. Complete 33 lab scenarios and 58 questions across 8 categories (active-directory, cloud-iam, logs-siem, network-dns-tls, password-auth, phishing, soc-endpoint, web-appsec).
4. BYOK (Bring-Your-Own-Key) client-side key storage in localStorage without backend persistence or leakage.
5. In-browser responsive layout, markdown rendering, syntax highlighting, and cheatsheet tiers.
6. Existing Playwright end-to-end tests (e2e_smoke.mjs, e2e_routing.mjs), with transparent alignment for any outdated expectations.

## 3. Engineering & Coding Standards
- Python 3.10+ compatible, type-annotated (typing), PEP 8 compliant.
- No raw exception or secret leakage in responses or logs.
- Strict isolation of untrusted user input from LLM system prompts (anti-prompt-injection).
- Safe error handling with standardized JSON response schemas ({"success": bool, ...}).
- Deterministic parsing: regex with bounded execution, no catastrophic backtracking (ReDoS).
- Pure client-side or zero-retention handling for password analysis.
- Answer keys never exposed in /api/scenarios or /api/scenarios/<id> payloads.

## 4. Security & Privacy Requirements
- CORS: Explicit trusted origins, never wildcard * with credentials or authenticated routes.
- CSP: Restrict scripts, styles, connects to authorized domains (NVIDIA, Tailwind, CDNs used, self).
- XSS: Mandatory DOMPurify sanitization before any innerHTML assignment.
- Cookies: HttpOnly, SameSite=Lax or Strict, Secure when on HTTPS.
- Logging: Structured logging to stdout/stderr with optional rotating file; redact all nvapi-*, sk-, bearer tokens, passwords.
- No execution of user-submitted commands or automatic network probing.

## 5. NVIDIA NIM Integration Requirements
- Base URL: https://integrate.api.nvidia.com/v1.
- Configured Profiles (all verified HTTP 200 against NVIDIA NIM):
  - Flash: nvidia/nemotron-3-super-120b-a12b (latency-optimized MoE, ~1.8-3s)
  - Balanced: nvidia/nemotron-3-super-120b-a12b (general defensive SOC reasoning, 4-7 line answers)
  - Pro: openai/gpt-oss-20b (in-depth forensic/investigation tier, 13-20 line briefings)
- Verified fallback pool: openai/gpt-oss-20b, nvidia/nemotron-3.5-lightning-30b-a3b (with enable_thinking=false), poolside/laguna-xs-2.1.
- Dead models never contacted: meta/llama-3.1-8b-instruct / meta/llama-3.3-70b-instruct (HTTP 410 EOL); ibm/granite, microsoft/phi-3.5, mistral-*, nemotron-4-340b, llama-3.1-nemotron-* (HTTP 404 not provisioned).
- Transparent reporting of models used, tokens consumed, and latency.
- Robust failover queue with key rotation and 401/403 quarantine.
- Genuine streaming support via Server-Sent Events (SSE) when requested.

## 6. AI Accuracy & Anti-Hallucination Pipeline
- Deterministic extraction of IOCs before AI invocation.
- Validation against local knowledge bases, RFC standards, and ATT&CK catalogs.
- Evidence package constructed with explicit distinction between parsed evidence and unverified claims.
- Mandatory structured response format:
  1. Executive Triage Summary
  2. Observed Evidence
  3. Technical Analysis
  4. MITRE ATT&CK Mapping
  5. Defensive Remediation
  6. Verification Commands
  7. Sources and Limitations
- Transparent confidence scoring based on input quality and source corroboration.

## 7. Testing Requirements
- Unit and integration tests covering:
  - tests/test_security.py: rate limiting, headers, sanitization, secret redaction, CORS.
  - tests/test_artifact_analyzer.py: IP, CIDR, domain, URL, hash, CVE, ATT&CK, log parsers.
  - tests/test_accuracy.py: grounding, evidence verification, anti-hallucination checks.
  - tests/test_llm_service.py: mock NIM responses, timeouts, failover, token parsing.
  - tests/test_knowledge_engine.py: JSON loading, CyBOK index, search ranking.
  - tests/test_labs.py: 33 labs loaded, unique IDs, correct question indices, hidden keys.
  - tests/test_password_analyzer.py: accurate entropy, independent generation, privacy.
  - tests/test_answer_validation.py: deterministic answer self-checker (weaponized block, unverified CVE, CVSS mention, unsupported page citation).
  - tests/test_api.py: full endpoint contract testing.
  - tests/retrieval/test_retrieval_citation_21_kas.py: per-KA retrieval + citation verification across all 21 CyBOK KAs.
- Playwright E2E browser tests executed and verified.
- Full Python suite: tests passing in isolated virtualenv; pip check clean.

## 8. Prohibited Shortcuts
- No dummy/mock indicators masquerading as real live status without verification.
- No hardcoded secrets in source files or git history.
- No decoration of user passwords in generate_hardened_password.
- No dropping of existing labs or categories.
- No claiming 100% security or 100% LLM accuracy.