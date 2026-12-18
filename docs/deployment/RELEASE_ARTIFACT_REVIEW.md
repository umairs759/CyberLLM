# Release Artifact Review — CyberGPT

**Project:** CyberGPT (`/home/kali/Desktop/cybergpt-main/`)  
**Report date:** 2026-12-04  
**Scope:** Local review of release-candidate contents, dependencies, configuration, documentation, and secret exclusion  
**Status:** PREPARED LOCALLY — not built, not signed, not published (no Docker runtime; no commit/push per boundaries)

---

## 1. Release status

**No release artifact has been produced.** Per execution boundaries, nothing was committed, pushed, published, or deployed. This document records a local review of what a release artifact would contain and the checks that must be performed by an operator with a Docker/runtime environment.

**Production release: NOT READY** (see production readiness checklist, gates A–K).

---

## 2. Candidate artifact contents (what should be included)

| Category | Included | Notes |
|----------|----------|-------|
| Application source (`app.py`, `config.py`, `services/`, `templates/`, `static/`) | Yes | All runtime code |
| Dependency manifests (`requirements.txt`, `requirements-dev.txt`) | Yes | All versions pinned |
| Knowledge database (`knowledge/index/knowledge.db`) | Yes | 3,990-chunk CyBOK v1.2.0 index (read-only at runtime) |
| Knowledge source PDF (`knowledge_sources/licensed/CyBOK_v1.2.0.pdf`) | Yes | Licensed OGL-3.0; redistribution per license terms |
| Externalized ontology (`data/knowledge/`) | Yes | JSON nodes, frameworks, domains, references |
| Lab scenarios (`data/labs/`) | Yes | 33 labs, 8 categories; answer keys server-side |
| Dockerfile | Yes | Python 3.12-slim; non-root user; read-only rootfs (compose) |
| Compose staging (`compose.staging.yml`) | Yes | Template; requires `deploy/staging.env` values |
| Caddy staging (`Caddyfile.staging`) | Yes | Template; requires `STAGING_DOMAIN` |
| Documentation (`docs/`, `README.md`, `CHANGELOG.md`, `TESTING.md`) | Yes | All engineering/security/testing/product/deployment reports |
| `run.sh` | Yes | Local setup/launcher |
| `vercel.json` | Present | Legacy serverless config (review for relevance) |
| `.env` | No | Must NOT be included (no secrets) |
| `.env.example` | Yes | Sanitized placeholders only |
| Test suites (`tests/`) | Yes | Unit + E2E; for post-deploy verification |
| Generated caches (`.venv*`, `__pycache__`, `.pytest_cache`, `test-results/`) | No | Exclude from artifact; regenerate in target env |
| Logs (`cyber_mentor.log.1`) | No | Exclude; may contain operational data |
| Screenshots (`tests/out/*.png`, `cyberdashboard.png`) | No | Exclude from release |

---

## 3. Dependency review

Runtime (pinned): Flask 3.1.3, flask-cors 6.0.5, aiohttp 3.14.4, gunicorn 27.0.1, python-dotenv 1.2.2, pypdf 6.21.4, Werkzeug 3.1.9, Flask-WTF 1.2.2, redis 6.4.0

Dev/test (extends runtime): pytest 9.1.1, requests 2.34.2, pytest-asyncio 1.4.1.post1

- `pip check`: **No broken requirements found** (verified on `.venv-validated`)
- All runtime versions pinned with `==`
- No unpinned runtime dependencies
- Development dependencies separated in `requirements-dev.txt`
- Python compatibility: 3.10–3.14 (per README); validated on 3.14.10

**Outstanding:** Dependency vulnerability scan (e.g. `pip-audit`, `safety`) not performed. Operator should run before release.

---

## 4. Configuration review

| Setting | Release handling |
|---------|-----------------|
| `SECRET_KEY` | Must be generated at deploy time (≥32 chars); not in artifact |
| `NVIDIA_API_KEYS` | Not in artifact; user-supplied BYOK or server env |
| `RATELIMIT_STORAGE_URL` | Not in artifact; production requires authenticated Redis |
| `TRUSTED_HOSTS`, `ALLOWED_ORIGINS` | Must be set to actual staging/production hostnames |
| `TRUST_PROXY`, `REQUIRE_HTTPS`, `ENABLE_HSTS` | Production: `1`/`1`/`1` behind TLS reverse proxy |
| `KNOWLEDGE_DB_PATH`, `KNOWLEDGE_BACKUP_DIR` | Default inside project root; validated at startup |
| `ADMIN_TOKEN` | Must be set for protected diagnostics; not in artifact |

No production secrets hardcoded. No secrets in `.env.example` (placeholders only).

---

## 5. Secret exclusion verification

- No `.env` file exists in the working tree
- `.env.example` contains only sanitized placeholders
- `redact_secrets()` applied in code (logs/responses)
- `SensitiveLogFilter` strips exception text from logs
- No API keys, credentials, or private keys in source code
- Git history contains a historical dummy `SECRET_KEY` example (removed from README; not rewritten from history)

---

## 6. Database handling in release

- `knowledge/index/knowledge.db` included (read-only at runtime)
- `knowledge/backups/` directory created at runtime by Dockerfile
- Production startup validates DB path and backup dir are inside project root
- `verify_database_integrity()` runs at production startup; fails fast if unhealthy
- Backup/restore procedure separate (see `DATABASE_BACKUP_AND_RECOVERY.md`)

---

## 7. Build output / generated artifacts

- No compiled frontend build step (static assets served directly)
- No minified bundles to generate
- Python bytecode (`__pycache__`, `.pyc`) excluded; regenerated at runtime
- Docker image not built (no runtime)

---

## 8. SBOM and checksum

- SBOM: **not generated** (no `cyclonedb`/`syft`/similar tool confirmed available; operator should generate using `pip list --format=json` + dependency tree at release time)
- SHA-256 checksum: **not generated** (no immutable artifact exists yet)

Operator should, at release:
1. Build from a clean, reviewed tree
2. Generate SBOM from installed packages
3. Compute SHA-256 of the artifact/image digest
4. Record both in the release record

---

## 9. Review conclusion

**Release artifact review: LOCALLY REVIEWED; NOT PRODUCED.**  
All locally reviewable items (source, dependencies, configuration, documentation, secret exclusion, database handling) are consistent and complete. The artifact cannot be built, signed, checksummed, or published without a Docker/runtime environment and operator-controlled release process. Do not claim a release exists.
