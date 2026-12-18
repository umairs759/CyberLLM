# CyberGPT Project Baseline

**Audit date:** 2026-12-04  
**Scope:** `/home/kali/Desktop/cybergpt-main/` only  
**Executed under:** OpenCode Phase 0 — Project Discovery, Baseline and Safety  
**Python version:** 3.14.10  
**Validated environment:** `.venv-validated` (isolated, no system site packages), `pip check` clean  

---

## 1. Project Structure (Authorized Boundary)

The only authorized project directory is `/home/kali/Desktop/cybergpt-main/`. All modifications, reports, tests, and artifacts remain inside this directory.

Top-level layout:

| Path | Purpose |
|------|---------|
| `app.py` | Flask application entry point; all API routes (chat, scenarios, password audit, cheat sheets, reports, health, session) |
| `config.py` | Environment-driven configuration; `BaseConfig`, `DevelopmentConfig`, `ProductionConfig` with strict production validation |
| `requirements.txt` | Pinned runtime dependencies (Flask, flask-cors, aiohttp, gunicorn, python-dotenv, pypdf, Werkzeug, Flask-WTF, redis) |
| `requirements-dev.txt` | Dev/test dependencies (+ pytest, requests, pytest-asyncio) |
| `run.sh` | Local setup and launcher script (venv creation, dependency install, gunicorn/Flask fallback) |
| `Dockerfile` | Python 3.12-slim container image (not built — no Docker runtime available) |
| `compose.staging.yml` | Docker Compose staging stack (app, Redis, Caddy proxy) — not validated (no Docker/runtime) |
| `Caddyfile.staging` | Caddy reverse-proxy config for staging HTTPS — not validated |
| `services/` | Core service modules (llm_service, knowledge_engine, artifact_analyzer, password_analyzer, scenario_manager, security, session_store, query_understanding, retrieval, verification, ingestion) |
| `static/` | Frontend assets (css/style.css, js/app.js, js/tailwind-config.js) |
| `templates/` | Jinja2 templates (index.html, privacy.html) |
| `data/` | Application data (labs JSON, knowledge JSON ontology) |
| `knowledge/` | Built knowledge index (SQLite FTS5 `knowledge.db`, 3,990 chunks), taxonomy, metadata, reports, evaluations, notes |
| `knowledge_sources/` | Licensed source PDF (`licensed/CyBOK_v1.2.0.pdf`) |
| `tests/` | Python unit/integration tests + Playwright E2E scripts (.mjs) + test data |
| `docs/` | Engineering, knowledge, security, testing, product, deployment reports |
| `.git/` | Git repository (branch: master; uncommitted changes and untracked files present) |

## 2. Existing Capabilities (Inventory)

### 2.1 Dual-mode chat copilot
- **Cyber Mode:** Defensive cybersecurity intelligence. Off-topic queries trigger an action chip to switch to Normal mode.
- **Normal Mode:** General assistant for software engineering, finance/trading, system administration.
- **Deterministic identity:** Instant replies crediting the developer (Muhammad Umair), 0 tokens, no LLM call.
- **CyBOK offline engine:** Instant (<10 ms, 0 tokens) answers for recognized concept queries; suggests up to 2 verified lab drills.
- **Retrieval-grounded LLM answers:** FTS5 retrieval over the local CyBOK index; citation verification; untrusted-evidence separation in system prompt; safety rules.
- **Streaming chat:** SSE endpoint (`/api/chat/stream`) with genuine NVIDIA NIM streaming.
- **Query understanding:** Deterministic parsing with intent detection, entity recognition, Roman Urdu/Hinglish detection, typo normalization, follow-up context, original-query preservation.
- **Artifact analyzer:** Deterministic extraction of IPv4/IPv6/CIDR, domains/URLs, MD5/SHA1/SHA256, CVE, MITRE ATT&CK; log parsing (Windows events, Sysmon, Linux auth, web access).
- **Password analyzer:** Information-theoretic entropy, RockYou blacklist, pattern penalties, independent cryptographically secure password generation (never logs/transmits input).
- **Scenario/lab manager:** 33 labs across 8 categories; answer keys withheld from client; server-side evaluation.
- **Cheat sheets:** 3 tiers (beginner/intermediate/advanced) — ports, Linux hardening, OWASP, event IDs, AD, Sigma, Volatility.
- **Study planner:** Browser-local study session planning, progress tracking, JSON import/export.
- **Session management:** Signed HttpOnly `Strict` SameSite cookie, server-side bounded history (in-memory or Redis), TTL-based expiry, clear-history endpoint.
- **Security:** CSP, HSTS (conditional), X-Frame-Options DENY, X-Content-Type-Options, referrer policy, permissions policy, COOP, CSRF protection, CORS allowlist, fetch-metadata cross-site blocking, rate limiting (hybrid in-memory or Redis), secret redaction in logs/responses, input validation/delimiter sanitization, 4 MB body cap.

### 2.2 Knowledge base
- Source: `knowledge_sources/licensed/CyBOK_v1.2.0.pdf` (OGL-3.0), SHA-256 `4fac5cd0ada7e9b17c23b1db20d5ba7776defc1eb1453f8160804607d5e97b94`
- Index: SQLite FTS5, 1 document, 1,115 pages, 1,092 extractable pages, 3,990 chunks, 515 sections
- Coverage: all 21 CyBOK Knowledge Areas (A1–E21), each with indexed chunks
- Extraction: 0 extraction errors; 23 low-text/empty pages flagged for visual review
- Security Engineering, Third Edition: NOT available locally; not indexed; no contents claimed

### 2.3 Integrations
- **NVIDIA NIM:** `https://integrate.api.nvidia.com/v1`, `nvapi-` keys, key rotation pool with 401/403 quarantine, verified-200 model pool (nemotron-3-super-120b-a12b, nemotron-3.5-lightning-30b-a3b, gpt-oss-20b, poolside/laguna-xs-2.1), 50 s client timeout, failover chain
- **BYOK:** Optional user-supplied NVIDIA NIM key held in page memory only; not persisted to browser storage
- **Redis:** Optional shared rate-limit and history backend (production)
- **No live NVIDIA credentials configured** in this environment; live provider calls are blocked/authorized-only

## 3. Existing Application Dependencies

Runtime (pinned in `requirements.txt`):
- Flask==3.1.3, flask-cors==6.0.5, aiohttp==3.14.4, gunicorn==27.0.1, python-dotenv==1.2.2, pypdf==6.21.4, Werkzeug==3.1.9, Flask-WTF==1.2.2, redis==6.4.0

Dev/test (in `requirements-dev.txt`):
- pytest==9.1.1, requests==2.34.2, pytest-asyncio==1.4.1.post1 (extends runtime)

Transitive (`.venv-validated`): certifi, charset-normalizer, idna, urllib3, MarkupSafe, Jinja2, itsdangerous, click, blinker, multidict, yarl, aiosignal, frozenlist, attrs, iniconfig, pluggy, packaging, propcache, Pygments, wheel, setuptools, pip

No system-wide Python packages are imported by the application when running in the isolated `.venv-validated` environment.

## 4. Existing Database State

- `knowledge/index/knowledge.db` (SQLite, WAL mode): tables `documents`, `chunks`, `chunks_fts` (FTS5), `knowledge_areas`, `sections`, `chapters`, `source_references`, `extraction_quality`, `ingestion_history`, `evaluation_results`, `schema_migrations`, `document_versions`
- 1 indexed document: CyBOK v1.2.0 (OGL-3.0), status INDEXED
- 3,990 indexed chunks; all 21 Knowledge Areas covered (chunk counts range 82–379)
- Ingestion history: repeated idempotent re-ingestion skipped unchanged SHA-256 (`SKIP_UNCHANGED`, SUCCESS)
- No user data, no credentials, no secrets stored in the database

## 5. Existing Test Results (Re-verified 2026-12-04)

| Suite | Result |
|-------|--------|
| Full Python test suite (`pytest tests/`) | **206 passed** in ~17 s |
| Retrieval/citation tests (all 21 KAs) | Included in 206; pass |
| Query-understanding tests | Included in 206; pass |
| Accuracy/holdout dataset tests | Included in 206; pass |
| Chromium smoke (reported) | 43/43 (reported; not re-run in this pass) |
| Study Planner (reported) | 34/34 combined Chromium+Firefox (reported) |

Historical counts (206 tests, 3,990 chunks, 21 KAs, 210-case dataset, 42-case holdout, 77 query checks) match the current source tree as verified by re-running the suite and inspecting the database.

## 6. Existing Security Controls

- Security headers on all responses (CSP, HSTS conditional, X-Frame-Options DENY, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, COOP)
- CSRF protection (Flask-WTF) on state-changing endpoints
- CORS restricted to `ALLOWED_ORIGINS` allowlist (no credentials)
- Fetch-metadata cross-site request blocking (`Sec-Fetch-Site`)
- Rate limiting: hybrid in-memory (dev) or Redis (production)
- Secret redaction (`nvapi-*`, `sk-*`, bearer tokens, passwords) in logs and API responses
- Input validation: 8,000-char chat cap, 15,000-char analyzer cap, delimiter stripping
- File upload validator (magic bytes, extension allowlist, 5 MB cap, in-memory only)
- `MAX_CONTENT_LENGTH` = 4 MB
- Secure session cookie: HttpOnly, SameSite=Strict, Secure (production only)
- Server-side bounded chat history (10 messages / 5 turns, 512 session cap, TTL expiry)
- Answer keys withheld from client scenario payloads
- Production config validation (SECRET_KEY ≥ 32 chars, authenticated Redis, TLS remote Redis, non-local ALLOWED_ORIGINS, TRUST_PROXY, TRUSTED_HOSTS, ENABLE_HSTS, NVIDIA_BASE_URL HTTPS)

## 7. Existing Known Defects / Limitations

- **Embedded ontology version mismatch:** `services/knowledge_engine.py` labels its embedded concept ontology as CyBOK v1.1.0 while the indexed PDF/database is CyBOK v1.2.0. The engine reports both `cybok_version: 1.1.0` and `taxonomy_version: 1.2.0`; the ontology is not certified node-by-node against v1.2.0.
- **No live NVIDIA credentials:** LLM-backed answers cannot be end-to-end tested in this environment; provider failure handling is untested against a live provider.
- **No Docker runtime:** Docker image and Compose validation blocked.
- **No staging domain/certificate:** Real HTTPS/TLS staging validation blocked.
- **No external secret manager:** Production secrets integration untested.
- **No off-host storage:** Off-host backup/recovery validation blocked (local backup drill only).
- **Security Engineering, Third Edition PDF unavailable:** not indexed, not represented as indexed.
- **Firefox not installed:** full cross-browser E2E not available in this environment (Chromium smoke 43/43 reported).

## 8. Initial Production Blockers

| Blocker | Status | Needed |
|---------|--------|--------|
| Real HTTPS/TLS staging domain + certificate | NOT AVAILABLE | Authorized staging hostname and cert |
| Docker runtime | NOT AVAILABLE | Docker to build/validate image + Compose |
| External secret manager | NOT AVAILABLE | Authorized secrets integration |
| Live NVIDIA NIM credentials | NOT CONFIGURED | Authorized `nvapi-` keys for live provider testing |
| Off-host backup storage | NOT AVAILABLE | Authorized separate storage destination + recovery test |
| Production `SECRET_KEY`, `ADMIN_TOKEN`, Redis password | NOT CONFIGURED | Secure generation and injection at deploy time |

**Production decision: NOT READY.** Critical infrastructure blockers remain open. Do not deploy publicly.

## 9. Git and Working-Tree State

- Branch: `master`
- Last commit: `ba4882a feat(core): enterprise defensive AI hardening, CyBOK engine, and SOC UI upgrade`
- 22 tracked files modified (uncommitted): `.env.example`, `.gitignore`, `README.md`, `app.py`, `config.py`, `requirements.txt`, `requirements-dev.txt`, `services/*`, `static/*`, `templates/index.html`, `tests/*`, `task.md`, `data/knowledge/cybok/cybok_index.json`
- Untracked directories/files (new work, not yet committed): `docs/`, `knowledge/`, `knowledge_sources/`, `scripts/`, `deploy/`, `Dockerfile`, `compose.staging.yml`, `Caddyfile.staging`, `TESTING.md`, `CHANGELOG.md`, `.dockerignore`, `PHASE_PROGRESS.md`, `templates/privacy.html`, `static/js/tailwind-config.js`, `tests/data/`, `tests/retrieval/`, `tests/e2e_*.mjs`, `tests/test_*.py` (new), `data/knowledge/cybok/provenance.json`, `data/knowledge/references/cve_catalog.json`
- No `.env` file exists (no secrets present in working tree)
- No API keys, `.env`, user databases, or secrets included in any backup or report artifact

## 10. Safety Snapshot

- The existing application is preserved; no functionality removed.
- The knowledge database (`knowledge/index/knowledge.db`, 3,990 chunks) is preserved untouched.
- No credentials, `.env` files, user databases, or secrets were read, copied, or included in this baseline.
- The `.venv`, `.venv-clean`, `.venv-clean-tmp`, and `.venv-validated` environments are preserved; no environment was deleted or replaced.

---

**Phase 0 acceptance gate:** Project structure understood, critical paths identified, existing features inventoried, user modifications protected, baseline report written, task tracker initialized.  
**Status:** COMPLETE — proceed to Phase 1.
