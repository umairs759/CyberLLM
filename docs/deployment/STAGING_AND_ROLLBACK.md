# Staging deployment and rollback

This is a prepared configuration only. It has not been built or started, and no public deployment was made. The host must have Docker Compose, a real staging DNS name, outbound access for certificate issuance, and approved secrets before anyone starts it.

## Prepared configuration

- `Dockerfile` builds the Flask app with Gunicorn and excludes tests, local secrets, the private source directory, and the local SQLite index from the image.
- `compose.staging.yml` runs the app, an authenticated Redis instance, and Caddy. Only Caddy publishes ports 80/443. Redis is not published; the app and Redis communicate on a private container network.
- `Caddyfile.staging` terminates HTTPS for the configured staging hostname and proxies to Gunicorn. Flask trusts one forwarded proxy hop, requires HTTPS, and emits HSTS only for secure requests.
- The SQLite index and backup directory are bind-mounted under the project. Redis uses a persistent Docker volume. These are same-host persistence only; they are not off-host backups.
- `deploy/staging.env.example` contains placeholders only. Copy it to the ignored `deploy/staging.env`, generate fresh values in a secret manager, set `APP_UID`/`APP_GID` to the owner of the mounted data folders, and confirm the hostname points at the staging host. Use a 32+ character random Flask secret and a 24+ character alphanumeric Redis password. Do not use the example values.

Before starting, review the image contents, ensure the existing index is present and healthy, ensure `knowledge/backups` is writable, and confirm the staging hostname and allowed origin match exactly. The compose file must be rendered with `docker compose --env-file deploy/staging.env -f compose.staging.yml config`; this audit could not run that command because Docker is unavailable in the current environment.

To start staging after an operator review, use `docker compose --env-file deploy/staging.env -f compose.staging.yml up -d --build`. This command was not run. Verify the real certificate chain in a browser, check `/api/health`, exercise CSRF/session isolation, provider failure and local knowledge answers, restart the app and Redis, and complete a restore drill before production approval.

## Required settings

The compose file sets `FLASK_ENV=production`, `FLASK_DEBUG=0`, `TRUST_PROXY=1`, `TRUSTED_HOSTS`, `ALLOWED_ORIGINS`, `ENABLE_HSTS=1`, HTTPS enforcement, the in-project DB/backup locations, and authenticated Redis on an internal container network. For a remote managed Redis instance, use `rediss://` so credentials and history are protected in transit. Provide `SECRET_KEY`, `REDIS_PASSWORD`, and `STAGING_DOMAIN` in the ignored environment file. `ADMIN_TOKEN` is needed only for protected diagnostic endpoints. `NVIDIA_API_KEYS` is optional for offline local-knowledge checks and required for live provider inference.

## Backup and recovery

Stop app writes before a restore. Create a verified SQLite online backup with:

```sh
.venv/bin/python scripts/knowledge/backup.py --backup
```

Verify a backup with:

```sh
.venv/bin/python scripts/knowledge/backup.py --verify knowledge/backups/<backup-file>.db
```

Copy verified backups to access-controlled storage on a separate host or storage account and define a retention schedule outside this project. The local compose volume alone does not protect against host loss. Restore from a verified in-project backup only after stopping the app:

```sh
.venv/bin/python scripts/knowledge/backup.py --restore knowledge/backups/<backup-file>.db
```

The restore tool preserves a verified pre-restore copy, verifies schema and FTS integrity before replacement, and refuses paths outside the project. After restore, re-run knowledge validation and citation/retrieval checks before reopening traffic.

## Rollback

1. Remove traffic from the staging or promoted service and keep the previous image digest and configuration version unchanged.
2. Start the previous image with its matching environment configuration. Do not reuse a new database schema with an older app unless compatibility was checked.
3. If the index changed, stop writes and restore the verified pre-change SQLite backup. Keep both the failed database copy and the pre-restore backup for diagnosis.
4. Confirm SQLite and FTS integrity, CyBOK coverage, retrieval citations, CSRF, session isolation, and health before restoring traffic.
5. If Redis data is damaged, retain the Redis volume for investigation and replace it only under the operator's recovery plan; chat history may be lost. Reissue affected secrets if exposure is suspected.

## Unverified staging requirements

No real staging hostname, TLS certificate, secret manager, remote Redis, host storage, off-host backup target, log pipeline, or restore drill was available in this workspace. This file is a reviewable deployment template, not evidence of a working deployment.
