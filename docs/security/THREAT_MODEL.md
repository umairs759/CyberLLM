# Threat Model — CyberGPT

**Project:** CyberGPT (`/home/kali/Desktop/cybergpt-main/`)  
**Report date:** 2026-12-04  
**Scope:** Application, knowledge retrieval, LLM provider integration, sessions, and data  
**Status:** Source-level threat model; not a penetration test or production certification

---

## 1. System overview

CyberGPT is a Flask-based defensive cybersecurity AI copilot and SOC training simulator. Key components:

- Flask web application (`app.py`) with JSON API and server-rendered SPA (Tailwind + Jinja2)
- NVIDIA NIM LLM provider integration (optional BYOK `nvapi-` keys; no default keys configured)
- Local CyBOK v1.2.0 knowledge index (SQLite FTS5, 3,990 chunks, read-only at runtime)
- Deterministic artifact analyzer (IOC/CVE/ATT&CK/log extraction, no network)
- Password analyzer (local entropy, no storage/transmission of input)
- Session/lab scenario manager (answer keys withheld from clients)
- Optional Redis backend for rate limiting and chat history (production)
- Gunicorn for production serving; Caddy reverse proxy for staging HTTPS (templates only, not validated)

## 2. Assets to protect

| Asset | Sensitivity | Protection requirement |
|-------|-------------|------------------------|
| NVIDIA NIM API keys (`nvapi-*`) | High | Never logged, never persisted server-side, never returned to clients |
| User-supplied BYOK keys | High | Held in page memory only; sent only to fixed NVIDIA HTTPS endpoint |
| Browser session cookie (`cybergpt_session`) | Medium | HttpOnly, Secure (production), SameSite=Strict |
| Chat history | Medium | Server-side bounded history; TTL expiry; per-session isolation |
| Knowledge database | Low/Medium | Read-only at runtime; integrity-checked at startup; no user PII |
| Candidate passwords (analyzer) | High | Never logged, cached, transmitted, or returned |
| CSRF token | Medium | Per-session, validated on state-changing routes |
| Admin token (diagnostics) | High | Compare-digest validation; 404 if not configured |

## 3. Threat model (STRIDE)

### Spoofing
| Threat | Impact | Mitigation | Residual |
|--------|--------|------------|----------|
| Attacker forges another user's session cookie | Session hijacking / cross-user data access | Signed Flask session; HttpOnly; Secure flag (production); SameSite=Strict; per-session chat isolation | Low (cookie theft via XSS still possible if CSP bypassed) |
| Attacker impersonates trusted origin for CORS | Unauthorized cross-origin API calls | CORS restricted to `ALLOWED_ORIGINS` allowlist; no credentials mode | Low |
| Attacker bypasses CSRF | Unauthorized state-changing actions | Flask-WTF CSRF on POST/PUT/PATCH/DELETE; `X-CSRFToken` header; `Sec-Fetch-Site` cross-site blocking | Low |

### Tampering
| Threat | Impact | Mitigation | Residual |
|--------|--------|------------|----------|
| Attacker modifies retrieved knowledge to inject instructions | Prompt injection / behavior override | Retrieved text treated as untrusted evidence; `sanitize_retrieved_text` neutralizes injection patterns; system rules kept ahead of history; citation verification before selection | Medium (reduces risk; cannot guarantee model compliance) |
| Attacker injects delimiter tags into user input | Evidence boundary breakout | Delimiter sanitization strips `evidence_delimiter` and role fences (` ```system/assistant`) | Low |
| Attacker tampers with knowledge DB | Misleading citations | Read-only at runtime; SQLite integrity verification at production startup; recovery never silently replaces with empty index | Low |
| Attacker alters scenario answer keys | Answer key leakage | Answer keys withheld from client GET payloads; server-side evaluation only | Low |

### Repudiation
| Threat | Impact | Mitigation | Residual |
|--------|--------|------------|----------|
| User denies sending a malicious chat message | Abuse attribution weak | Session-bound chat history (TTL-bounded); no immutable audit log to external store | Medium (history is bounded and session-scoped, not a forensic log) |

### Information disclosure
| Threat | Impact | Mitigation | Residual |
|--------|--------|------------|----------|
| NVIDIA API key leaked in logs/responses | Provider account compromise | `redact_secrets()` scrubs `nvapi-*`, `sk-*`, bearer tokens, passwords; `SensitiveLogFilter` strips exception text; no stack traces returned | Low |
| BYOK key persisted to browser storage | Key theft across sessions | Keys held in page memory only; not saved to `localStorage`/`sessionStorage`; cleared on page close/reload | Low |
| Cross-session chat history leakage | One user reads another's history | History keyed by server-created browser session; in-memory store isolated per session; Redis keys namespaced per session | Low |
| Candidate password exposed | Credential compromise | Password analyzer never logs/caches/transmits input; independent `secrets`-based generation; audit result omits `original_password` | Low |
| Internal paths/stack traces leaked | Reconnaissance | Generic JSON error responses; `SecureErrorHandler`; logging filter removes `exc_info` | Low |

### Denial of service
| Threat | Impact | Mitigation | Residual |
|--------|--------|------------|----------|
| Flood of chat/LLM requests | Service degradation | Route-specific rate limiting (hybrid in-memory dev / Redis production); 4 MB body cap; 8,000-char chat cap | Medium (in-memory limiter is per-instance; Redis required in production) |
| Long/malformed input causing ReDoS | CPU exhaustion | Bounded regex patterns; max input lengths; 200-line log parsing cap | Low |

### Elevation of privilege
| Threat | Impact | Mitigation | Residual |
|--------|--------|------------|----------|
| Non-admin accesses admin stats | Diagnostics exposure | `/api/admin/stats` returns 404 unless `X-Admin-Token` matches configured `ADMIN_TOKEN` (compare-digest) | Low |
| Production runs without secrets | Insecure config | `ProductionConfig.validate()` fails fast on missing/weak `SECRET_KEY`, unauthenticated Redis, non-TLS remote Redis, loopback origins, missing `TRUSTED_HOSTS`/`HSTS` | Low |

### AI / LLM-specific
| Threat | Impact | Mitigation | Residual |
|--------|--------|------------|----------|
| Retrieved documents become executable instructions | Unintended behavior | System-instruction separation; untrusted-evidence JSON wrapper; `SECURITY_SYSTEM_RULES` higher priority than conversation content | Medium |
| Model fabricates CVEs/CSS/pages | Misleading technical guidance | System prompt forbids fabrication; citations restricted to verified local index; uncertainty statements required when evidence missing | Medium |
| Provider outage or invalid key | Service unavailability | Failover chain across verified models + key pool; graceful degradation to offline CyBOK engine; error message to user | Medium (offline-only when provider unavailable) |

## 4. Assumptions

- No live NVIDIA API credentials are configured in this environment; provider-dependent threats are theoretical until keys are supplied.
- No Docker runtime, staging domain, TLS certificate, external secret manager, or off-host storage is available; infrastructure threats (container escape, TLS termination, secret rotation) are unmitigated until deployment.
- Firefox browser is not installed in this environment; cross-browser client-side threats are partially untested.
- The knowledge index is treated as read-only at runtime; no runtime ingestion path is exposed.

## 5. Residual risk summary

| Risk | Severity | Status |
|------|----------|--------|
| Provider-generated hallucination (no live eval possible) | Medium | Mitigated by system prompt + citation limits; unverified against live model |
| Cross-site prompt injection via retrieved text | Medium | Mitigated by sanitization + evidence separation; not a model-compliance guarantee |
| In-memory rate limiting (non-production) | Medium | Production requires Redis; config validation rejects memory limiter in production |
| No real TLS/HTTPS staging | High | Blocker; cookie `Secure` flag and HSTS unverified without certificate |
| No external secret management | High | Blocker; production secrets not integrated |
| No off-host backup | Medium | Blocker for production recovery; local drill only |

## 6. Conclusion

CyberGPT implements defense-in-depth appropriate for a defensive cybersecurity educational copilot: session isolation, CSRF, restricted CORS, trusted hosts, rate limiting, secure cookies, secret redaction, prompt-injection sanitization, citation verification, database integrity, and recovery. High-severity infrastructure gaps (real TLS staging, external secrets, off-host backup, Docker validation) remain blockers pending operator-provided resources. No public deployment should occur until these are closed.
