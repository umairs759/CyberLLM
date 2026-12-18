# Rollback Procedure — CyberGPT

**Project:** CyberGPT (`/home/kali/Desktop/cybergpt-main/`)  
**Report date:** 2026-12-04  
**Scope:** Local rollback preparation for application, knowledge database, and configuration  
**Status:** PROCEDURE DOCUMENTED (not executed; no deployment has occurred)

---

## 1. Purpose

Define the steps to roll back CyberGPT to a known-good state after a failed or problematic deployment. This procedure is written for an operator performing a real deployment; it has not been executed because no deployment has occurred (per execution boundaries, nothing is committed, pushed, or deployed).

---

## 2. Rollback triggers

- Application fails startup or health check after deploy
- Knowledge database corruption or failed migration
- Configuration change breaks authentication/authorization/rate limiting
- Provider integration failure causing widespread errors
- Security defect discovered post-deploy
- Performance regression exceeding acceptable thresholds

---

## 3. Pre-rollback prerequisites

- Access to the deployment host (or container orchestrator)
- The previous known-good application image/tag or source revision
- The previous known-good knowledge database backup
- The previous environment configuration (`.env` / `deploy/staging.env` values)
- Signed, verified backup artifacts with recorded checksums

**Never roll back to an unverified backup.** Verify backup integrity (checksum + SQLite integrity check) before restoring.

---

## 4. Application rollback (non-Docker / direct host)

### 4.1 Stop the running application

```bash
# Identify the process
ps aux | grep -E "gunicorn|app:app|flask"
# Stop gracefully
pkill -TERM -f "gunicorn.*app:app"   # or systemctl restart/stop cybergpt
```

### 4.2 Restore the previous source revision

```bash
# From the previous known-good tag/revision (operator-maintained outside this boundary)
git checkout <previous-tag>  # only if operator controls the repo and has chosen to commit
# OR extract the previous artifact tarball to /app
```

> Per execution boundaries, this workspace has uncommitted changes and nothing is committed. The operator must maintain the previous revision externally.

### 4.3 Reinstall pinned dependencies

```bash
python3 -m venv /app/.venv
source /app/.venv/bin/activate
pip install --no-cache-dir -r /app/requirements.txt
pip check   # must report no broken requirements
```

### 4.4 Restore configuration

Restore the previous `.env` / environment values (SECRET_KEY, ALLOWED_ORIGINS, TRUSTED_HOSTS, NVIDIA_BASE_URL, KNOWLEDGE_DB_PATH, etc.) from the operator's secret store — **not** from this repository.

### 4.5 Start and verify

```bash
cd /app
gunicorn -w 4 -b 0.0.0.0:5000 --timeout 60 app:app
# Verify
curl -s http://127.0.0.1:5000/api/health   # expect {"status":"ok"}
curl -s http://127.0.0.1:5000/api/knowledge/status  # expect READY, 21/21 KAs
```

---

## 5. Application rollback (Docker / Compose)

```bash
# In the staging directory containing compose.staging.yml
docker compose -f compose.staging.yml pull app   # previous image, if available
docker compose -f compose.staging.yml up -d app
# Verify health
docker compose -f compose.staging.yml exec app python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:5000/api/health').read())"
```

If the previous image is unavailable, rebuild from the previous known-good source revision and tag.

---

## 6. Knowledge database rollback

The knowledge database (`knowledge/index/knowledge.db`) is read-only at runtime and versioned by SHA-256 ingestion. Rollback:

### 6.1 Identify the backup

Backups are stored under `knowledge/backups/` (configurable via `KNOWLEDGE_BACKUP_DIR`). Each backup should be accompanied by:
- The source SHA-256
- An SQLite integrity check result
- A timestamp

### 6.2 Verify the backup before restoring

```bash
sqlite3 /path/to/backup/knowledge.db "PRAGMA integrity_check;"   # expect "ok"
sqlite3 /path/to/backup/knowledge.db "SELECT COUNT(*) FROM chunks;"  # expect ~3,990
# Verify SHA-256 of the backup matches the recorded value
sha256sum /path/to/backup/knowledge.db
```

### 6.3 Restore

```bash
cp /path/to/backup/knowledge.db knowledge/index/knowledge.db
# Also restore WAL/shm if present and consistent
# Restart the application so it re-opens the restored database
```

### 6.4 Post-restore verification

```bash
curl -s http://127.0.0.1:5000/api/knowledge/status
# Expect: search_readiness READY, knowledge_areas_covered 21, total_indexed_chunks 3990
```

---

## 7. Configuration rollback

If a configuration change caused the incident:

1. Revert environment variables to the previous known-good values (from secret store).
2. Confirm `ProductionConfig.validate()` passes (if production): SECRET_KEY ≥ 32 chars, authenticated Redis, TLS remote Redis, non-local ALLOWED_ORIGINS, TRUST_PROXY=1, TRUSTED_HOSTS, ENABLE_HSTS=1, HTTPS NVIDIA endpoint.
3. Restart the application.

---

## 8. Data retention during rollback

- Chat history is TTL-bounded and ephemeral; rolling back the application does not require chat history migration.
- Rollback never deletes user chat sessions explicitly; they expire by TTL.
- No user PII is stored in the knowledge database.

---

## 9. Post-rollback validation checklist

- [ ] Application process starts without errors
- [ ] `/api/health` returns 200 `{"status":"ok"}`
- [ ] `/api/knowledge/status` returns READY, 21/21 KAs, 3,990 chunks
- [ ] `/api/chat` returns a valid response for a known concept (offline engine)
- [ ] `/api/scenarios` returns 33 labs across 8 categories
- [ ] Security headers present (CSP, X-Frame-Options DENY, etc.)
- [ ] `pip check` reports no broken requirements
- [ ] No error stack traces in responses
- [ ] Rate limiting active

---

## 10. If rollback fails

- Escalate to the operator with the exact error and logs
- Do not attempt destructive operations (no `rm -rf` on production data, no database deletion)
- Preserve the current (failed) state for diagnosis before attempting further recovery

---

## 11. Limitations

- This procedure has not been executed (no deployment occurred).
- No off-host backup target is configured in this environment; local backup/restore drill only (recorded in `knowledge/evaluations/full_quality_audit_2026_12_03.json`).
- Docker image digest rollback is not possible without a container registry.
- Operator must maintain previous revisions externally (nothing is committed in this workspace per boundaries).
