# Private Staging Deployment Guide

This is a prepared procedure, not evidence of a deployment. Existing templates are `compose.staging.yml`, `Dockerfile`, `Caddyfile.staging`, and `deploy/staging.env.example`. Docker is unavailable in the audited environment; files were not built or started.

## Required preparation

1. Use a private staging hostname with DNS and a valid TLS certificate. Replace the `.invalid` sample domain.
2. Generate independent random values for `SECRET_KEY`, Redis password, and optional `ADMIN_TOKEN` in an approved secret manager. Never commit an environment file.
3. Supply the exact staging origin/host, `TRUST_PROXY=1`, and `ENABLE_HSTS=1`; keep debug off. Configure authenticated Redis and restrict network access.
4. Review rendered Compose configuration and filesystem ownership. Confirm the app is non-root, root filesystem read-only, Redis unexposed, and volumes/backups have appropriate access controls.
5. Build an image from a clean reviewed tree; record source revision, image digest, dependency inventory, and operator approval.
6. Take a verified database backup and send a protected copy off-host before any schema/index change.
7. Start privately, check TLS/headers/cookies, health, CSRF/origin rejection, rate limits, session isolation, local offline behavior, and provider failure behavior. Do not route public traffic.
8. Run Chromium checks against the real staging HTTPS URL and review proxy/application/Redis logs for secrets and errors.
9. Record evidence and either fix/retest or stop. Do not promote until all gates in `PRODUCTION_READINESS_CHECKLIST.md` are closed.

Required production variables are listed in `FINAL_PRELAUNCH_SECURITY_AUDIT.md`. Staging values must be unique and must not be placeholders.
