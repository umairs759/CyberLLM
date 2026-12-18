# CyberGPT Final Pre-Launch Security Audit

**Audit date:** 2026-12-01  
**Scope:** `/home/kali/Desktop/cybergpt-main/` only  
**Knowledge-content status:** CONDITIONALLY READY; the authorized *Security Engineering, Third Edition* source remains unavailable and unverified.  
**Production launch status:** **NOT READY**. No public deployment, Git push, or external credential use occurred.

## Executive decision

The application and its local tests show meaningful security improvements, and the previous content-readiness status remains unchanged. Production deployment is not recommended because a real staging environment, TLS certificate, Docker build, external backup target, and production browser smoke have not been verified. The unavailable Security Engineering text remains a separate content limitation. No claim is made that its contents were incorporated.

## Verified QA results

| Check | Verified result | Scope and caveat |
|---|---:|---|
| Full Python suite | **84 passed** | Fresh run on 2026-12-01: `.venv/bin/python -m pytest -q tests`. |
| Accuracy benchmark | **28/28** | Included in the passing Python suite. |
| Holdout evaluation | **25/25** | Included in the passing Python suite. |
| Chromium UI smoke | **43/43** | Re-run on the local development server (`FLASK_DEBUG=0`), not against a real staging TLS endpoint. Zero console and page errors. |
| Routing/BYOK | **11/11** | Re-run in Chromium; confirms BYOK is not stored in browser storage and is sent in the request body. |
| Study Planner | **34/34** | Chromium and Firefox, 17 checks each. |
| Knowledge index | **3,990 chunks; SQLite and FTS healthy** | Confirmed by integrity validation and a restore drill. |
| CyBOK coverage | **21 Knowledge Areas** | Confirmed from the index and knowledge reports. |
| Visual extraction review | **23/23 flagged pages reviewed** | Existing report records 20 blank pages and 3 section dividers. |
| Local restore drill | **Passed** | A temporary in-project copy was backed up, deliberately emptied, restored, and checked for 3,990 chunks, all 21 areas, retrieval, citations, SQLite integrity, and FTS integrity. Temporary drill files were removed; the live index was not modified. |
| Local production-config WSGI check | **Passed** | Gunicorn with authenticated local Redis; secure cookie flags, CSRF-protected chat, Redis session history, HSTS from trusted forwarded HTTPS, and rejected cross-origin write. Forwarded HTTPS was simulated; no TLS certificate was checked. |
| Source and syntax hygiene | **Passed** | `git diff --check`, Python compilation, JavaScript syntax checks, YAML syntax parse, and a scan for common credential/private-key patterns. Docker itself is not installed, so Compose semantics and image build were not tested. |

The prior browser counts were rerun locally during this pass. Python coverage increased from the 78-test baseline to 84 after adding query parsing/API clarification checks. The deterministic artifact benchmark and holdout were rerun separately and remain 28/28 and 25/25. The `confidence` API field remains a legacy heuristic and is now marked `confidence_is_probability=false`; the interface no longer displays it as a percentage.

## Production security findings

### Controls implemented and checked

- **Production settings:** `FLASK_ENV=production` selects a fail-closed production configuration; debug is false, a missing/placeholder/short `SECRET_KEY` prevents startup, and the Flask development server refuses production mode.
- **Transport and cookies:** production requires trusted proxy mode, exact trusted hosts, HTTPS origins, and HSTS. Session cookies are `Secure`, `HttpOnly`, `SameSite=Strict`, and expire after two hours. A real certificate and proxy were unavailable; only application behavior with forwarded HTTPS headers was checked.
- **CSRF, CORS, and origins:** state-changing routes use Flask-WTF CSRF tokens. Unsafe requests also reject disallowed origins and cross-site fetch metadata. CORS is restricted to configured origins and does not allow credentialed cross-origin requests. Production configuration rejects wildcard, HTTP, and loopback origins.
- **Sessions and rate limits:** chat history is keyed by a server-created browser session, not a body or custom-header ID. Production uses Redis for history and shared IP/session rate limits, separated by route, and fails closed when Redis is unavailable. Redis must be authenticated; remote Redis must use `rediss://`. The local WSGI smoke used a synthetic, loopback-only Redis instance.
- **Public knowledge APIs:** public status is coarse and excludes source inventory and local paths. No public raw retrieval endpoint was found. Restricted-source retrieval returns reference-only material; tests cover restricted redaction. The Security Engineering source is absent.
- **Provider and local fallback:** provider response bodies and exception details are not returned or logged; a regression test checks a secret-shaped provider failure. Local CyBOK matches answer directly without requiring NVIDIA, confirmed by the routing browser test. Live NVIDIA outage and credential behavior were not exercised.
- **Prompt and document handling:** application security rules are emitted as a system message, kept ahead of length-bounded conversation history, and state that user text, uploads, logs, and retrieved passages are untrusted. Retrieved passages are sent separately as untrusted user-role evidence after citation checks. The service-level system rules remain present during streaming. API and service tests cover message bounds and role separation; this reduces prompt injection risk but cannot guarantee a model will always behave correctly.
- **BYOK and passwords:** BYOK keys are held in page memory, not local/session storage; any legacy key is removed when the settings/chat path reads it. Keys are limited to the NVIDIA NIM format and are sent only to the fixed NVIDIA HTTPS endpoint. Password audits do not return the candidate password and do not send it to NVIDIA. The browser BYOK value still exists in the page DOM while settings are open.
- **Privacy and retention:** the privacy notice describes provider processing, page-memory behavior, localStorage Planner persistence, and the two-hour server history lifetime. Production chat history is in Redis with a two-hour TTL and a ten-message cap per session. Infrastructure logs, Redis AOF, backups, and NVIDIA retention remain operator/provider responsibilities.
- **Recovery:** SQLite backups are verified for schema, integrity, and FTS. The recovery path no longer silently replaces a damaged index with an empty one when no verified backup exists. The temporary restore drill restored the full current index and validated retrieval and citations.

### Remaining production blockers and limits

1. **No real staging acceptance:** Docker/Compose is unavailable in this workspace. The prepared compose file was syntax-parsed only. There is no staging DNS name, Caddy-issued certificate, real TLS browser check, or production-config Chromium run.
2. **No off-host recovery:** the staging template stores SQLite backups and Redis data on the same host. No backup schedule, separate-host copy, retention policy, or real host-loss recovery was configured or tested.
3. **No production secret manager or credentials:** only synthetic local test secrets were used. Production Redis, Flask secret, admin token, NVIDIA credentials, and TLS certificate were not supplied.
4. **Release artifact is not finalized:** this workspace has uncommitted changes and untracked runtime/data files. No immutable, reviewed image digest or clean release bundle was produced. Nothing was committed or pushed.
5. **Dependency environment is not isolated:** `.venv/pyvenv.cfg` enables system site packages. `pip check` reports numerous conflicts among unrelated Kali tools and globally installed packages. Project tests pass, but do not establish a clean runtime dependency resolution. Recreate and validate an isolated project environment or production image before release; this was not done during this audit.
6. **Historical sample key:** current source/config scans found no actual credentials, and no local `.env` exists. The Git history scan found a hard-coded dummy `SECRET_KEY` example in an older README revision. It is removed from the current README but remains in local history. Never reuse it; if it was used in a real deployment, rotate the key. Git history was not rewritten.
7. **External browser dependencies:** the page still loads Tailwind, Lucide (`@latest`), Marked, DOMPurify, and Google Fonts from third-party CDNs. Production requires external access and inherits their availability/supply-chain risk. Pin or self-host reviewed browser assets before launch.
7. **Provider availability:** live NVIDIA inference needs valid NVIDIA API credentials, network egress, and currently available models. The local fallback is deterministic and limited to concepts recognized by the offline CyBOK engine; it does not replace general model synthesis for every query.
8. **No user accounts:** sessions separate anonymous browsers, not verified people. A stolen session cookie could expose that browser's short-lived chat history.
9. **Textbook gap:** the authorized *Security Engineering, Third Edition* PDF was not found. Its status remains unavailable/unverified; no textbook contents are claimed or incorporated.

## Required environment variables

Production requires:

- `FLASK_ENV=production`
- `FLASK_DEBUG=0`
- `SECRET_KEY` — random, secret, at least 32 characters; placeholders are rejected.
- `RATELIMIT_STORAGE_URL` — authenticated Redis URL. Use `rediss://` for remote Redis. Plain `redis://` is accepted only for the private staging service name or loopback.
- `ALLOWED_ORIGINS` — exact HTTPS origin(s), comma-separated; no wildcard or loopback.
- `TRUST_PROXY=1` and `TRUSTED_HOSTS` — the exact hostnames of the TLS proxy.
- `ENABLE_HSTS=1` — emitted only when the application sees HTTPS through the trusted proxy.
- `KNOWLEDGE_DB_PATH` and `KNOWLEDGE_BACKUP_DIR` — both inside the project; backup directory must be separate from the active DB directory.

`NVIDIA_API_KEYS` (or `NVIDIA_API_KEY`) is needed for live model calls; without it, local deterministic features still work. `ADMIN_TOKEN` is optional and enables protected diagnostics. The staging template also expects `STAGING_DOMAIN`, `REDIS_PASSWORD`, and `APP_UID`/`APP_GID`. Never copy placeholder values into a running deployment.

## Prepared deployment configuration

Reviewable staging files are [compose.staging.yml](../../compose.staging.yml), [Dockerfile](../../Dockerfile), [Caddyfile.staging](../../Caddyfile.staging), [deploy/staging.env.example](../../deploy/staging.env.example), and [STAGING_AND_ROLLBACK.md](STAGING_AND_ROLLBACK.md). The app runs as a non-root host-mapped user with a read-only container root, limited capabilities, and a temporary filesystem; Redis has no published port and is on a separate internal data network. Caddy is on the edge network with the app, but not the Redis network.

This configuration was not built, started, or deployed. The `.invalid` sample domain cannot issue a certificate. Replace it with a real staging hostname, use newly generated secrets, confirm host volume permissions, and have an operator review the rendered Compose configuration before use.

## Deployment logs

No real deployment or staging logs exist. A local rotated application log was scanned without finding provider-key, bearer-token, private-key, or secret-assignment patterns. Temporary local WSGI and Redis logs were removed after the check. These checks do not establish what a future proxy, host, Redis service, or NVIDIA account may log.

## Rollback procedure

1. Keep the last known-good image digest and configuration version. Remove traffic from the candidate service and restore the prior image/configuration.
2. Before any index update, run the verified backup utility and copy the backup to operator-controlled off-host storage. Do not overwrite the prior image or backup.
3. If an index update is involved, stop writes and restore the verified pre-change backup with `scripts/knowledge/backup.py --restore <backup.db>`. The tool preserves a pre-restore copy and validates the incoming schema/FTS before replacement.
4. Run `scripts/knowledge/ingest.py --validate`, then verify knowledge retrieval and citations, session/CSRF behavior, health, and provider or offline behavior before resuming traffic.
5. If Redis is damaged or a secret may be exposed, preserve relevant evidence with secrets redacted and use the operator's recovery/secret-rotation process. Redis chat history may be lost during recovery.

The application rollback and restore script were exercised only on a temporary local index copy. The off-host and host-loss steps remain unverified.

## Final launch recommendation

**Do not deploy to production yet.** The local security and feature checks pass, but launch requirements remain unverified: real TLS/staging Chromium, a reviewed immutable release artifact, external secret management, live provider behavior, and off-host backup/recovery. Keep the knowledge/content status separate from deployment status. The missing authorized Security Engineering text must remain explicitly unavailable/unverified until supplied through an authorized source.
