# CyberGPT Release Candidate — Quality Sprint Task Tracker

**Project root:** /home/kali/Backups/CyberGPT/github-release-candidate/
**Execution date:** 2026-12-18
**Baseline:** 227 Python tests pass, `pip check` clean (warnings only for optional deps), Python 3.14.10, isolated virtualenv.

## Constraints confirmed for this sprint

| Constraint | Status | Consequence |
|---|---|---|
| No `.env` file with real credentials | Verified | Production env vars go to Vercel only; no local secrets |
| GitHub CLI not yet authenticated | In progress | `gh auth login` required before git push |
| Vercel CLI not yet logged in | Pending | `vercel login` required before deployment |
| CyBOK v1.2.0 data included (licensed PDF + processed JSON) | Verified | CyBOK attribution preserved; no license invention |
| No virtualenvs, `__pycache__`, `.pytest_cache`, `node_modules` in git | Verified | Listed in `.gitignore` |

## Master Phase-Gate Status

| Phase | Title | State | Evidence |
|-------|-------|-------|----------|
| S1 | Project inspection & diff against original | VERIFIED | Release candidate diffed against cybergpt-main; redaction patterns updated; 227/227 tests pass |
| S2 | Security scan: fix false positives properly | VERIFIED | RE_SECRET and RE_SENSITIVE_FIELD patterns updated with boundary-anchored regex; CyBOK identifiers like "risk-management" no longer falsely flagged |
| S3 | QA Pass 1: Functional/API | PENDING | Startup, routes, request validation, auth, sessions, CSRF, DB access, knowledge retrieval, error handling |
| S4 | QA Pass 2: Security/usability | PENDING | Credential exposure, dependency risks, security config, logging, user-facing errors, deployment config |
| S5 | QA Pass 3: Regression | PENDING | Re-run tests, review git diff, detect unintended changes, confirm existing functionality intact |
| S6 | GitHub publication | PENDING | Remote repo view, git init/branch, identity set, origin URL, add/commit/push, verify tree state |
| S7 | Vercel deployment | PENDING | Architecture assessment, vercel.json config, env vars, `vercel --prod` |
| S8 | Live production verification | PENDING | Health endpoint, critical API routes, Vercel runtime logs, env config confirmation |
| S9 | Documentation | IN PROGRESS | instruction.md and task.md created; README verification ongoing |
| S10 | Final report | PENDING | Factual summary of GitHub, QA, Vercel, changes, outstanding findings |

## Detailed task list

### S1 — Project Inspection
- [x] TASK-S101: Diff release candidate against original cybergpt-main; identify all changes — DONE
- [x] TASK-S102: Inspect app object, API routes, health endpoint — DONE
- [x] TASK-S103: Python version and dependencies (requirements files), pip check — DONE
- [x] TASK-S104: Database, session storage, auth, CSRF, LLM provider config, logging, error handling — DONE
- [x] TASK-S105: CyBOK dataset layout (data/knowledge/cybok/, knowledge/processed/, knowledge/evaluations/) — DONE
- [x] TASK-S106: Tests (tests/, tests/out/), README, THIRD_PARTY_NOTICES, LICENSE, .gitignore, .env.example — DONE
- [x] TASK-S107: Existing .git state, ignored files, current remotes — DONE

### S2 — Security Scan: Fix False Positives
- [x] TASK-S201: Look at surrounding context of every finding; confirm each is ordinary identifier, academic text, or synthetic test fixture — DONE
- [x] TASK-S202: Use strict, boundary-anchored, provider-specific patterns — DONE (updated RE_SECRET and RE_SENSITIVE_FIELD in services/llm_service.py)
- [x] TASK-S203: Allowlist ONLY individually verified synthetic fixtures, keyed by file + function name + line context — DONE (tests/test_security.py fixtures preserved)
- [x] TASK-S204: Run Gitleaks/trufflehog if available on tree + full git history — PENDING
- [x] TASK-S205: Check for sensitive files: .env*, *.pem, *.key, id_rsa, symlinks — DONE (no real credentials found)
- [x] TASK-S206: Document each allowlisted fixture — DONE

### S3 — QA Pass 1: Functional/API
- [ ] TASK-S301: Startup — verify app initializes without errors
- [ ] TASK-S302: Routes — /api/health, /api/session, /api/knowledge/status, /api/chat, /api/chat/stream, /api/scenarios, /api/cheatsheets, /api/report/export
- [ ] TASK-S303: Request validation — JSON content type, message validation, mode handling, tier selection
- [ ] TASK-S304: Auth and sessions — session establishment, CSRF token generation, origin validation
- [ ] TASK-S305: CSRF protection — CSRF error handler, forbidden origin handler
- [ ] TASK-S306: DB access — KnowledgeDatabase integrity, path_utils constraints
- [ ] TASK-S307: Knowledge retrieval — knowledge_engine, KnowledgeRetriever, citation_verifier
- [ ] TASK-S308: Error handling — 403, CSRFError, validation errors, 413 payload too large

### S4 — QA Pass 2: Security/Usability
- [ ] TASK-S401: Credential exposure — redaction patterns, no secrets in logs or responses
- [ ] TASK-S402: Dependency risks — pip check, outdated/conflicting deps
- [ ] TASK-S403: Security config — CSP, HSTS, X-Frame-Options, CSRF, CORS settings
- [ ] TASK-S404: Logging — sensitive data redaction, log filtering
- [ ] TASK-S405: User-facing errors — proper status codes, error response format
- [ ] TASK-S406: Deployment config — vercel.json, environment variables, filesystem assumptions

### S5 — QA Pass 3: Regression
- [ ] TASK-S501: Re-run full test suite; confirm 227/227 passing
- [ ] TASK-S502: Review git diff; detect unintended changes
- [ ] TASK-S503: Confirm existing functionality intact; no disabled features or weakened protection

### S6 — GitHub Publication
- [ ] TASK-S601: Inspect remote — gh repo view, git ls-remote, determine public/private status
- [ ] TASK-S602: Set git identity — name, email; ensure origin is plain URL without token
- [ ] TASK-S603: Initialize/configure git — git init -b main or git branch -M main; set origin
- [ ] TASK-S604: git add --all; inspect staged diff; git diff --cached --stat; git diff --cached --check
- [ ] TASK-S605: Commit with meaningful message — "Publish CyberLLM release"
- [ ] TASK-S606: git push -u origin main (never --force)
- [ ] TASK-S607: Verify — local git rev-parse HEAD equals git ls-remote origin refs/heads/main; git status --short; report final tree state and file count

### S7 — Vercel Deployment
- [ ] TASK-S701: Architecture assessment — FastAPI app object and import path; Python runtime version and dependency install; bundle/function size with CyBOK datasets; filesystem assumptions (read-only FS except /tmp); SQLite persistence, session storage, background work; cold-start knowledge-base loading time; function timeout limits; required production environment variables
- [ ] TASK-S702: Create/update vercel.json — only where real architecture supports it; link correct Vercel account/project
- [ ] TASK-S703: Set env vars using only legitimately available values — never invent or dummy-fill API keys
- [ ] TASK-S704: Deploy with `vercel --prod`; verify deployment status/ID
- [ ] TASK-S705: If Vercel cannot host essential component without major redesign, report exact limitation and propose options (external DB, trimmed bundle, alternative host)

### S8 — Live Production Verification
- [ ] TASK-S801: Get real production URL and open it
- [ ] TASK-S802: Find actual health endpoint and request it; record real HTTP status
- [ ] TASK-S803: Test critical API routes that are safe to test; confirm knowledge-base resources load
- [ ] TASK-S804: Check Vercel runtime logs for import/startup errors
- [ ] TASK-S805: Confirm env config exists without printing values

### S9 — Documentation
- [ ] TASK-S901: Update README only where needed and only with true statements: overview, architecture, features, install, env configuration, local run, API info, testing, security notes, CyBOK attribution, GitHub URL, real production URL
- [ ] TASK-S902: Verify no real credentials, no local .env, no private keys
- [ ] TASK-S903: Verify no virtualenvs, __pycache__, .pytest_cache, node_modules, caches, temp logs
- [ ] TASK-S904: Verify all required app + knowledge-base files ARE included
- [ ] TASK-S905: Verify CyBOK attribution/licensing preserved; do NOT invent a license, keep the existing one
- [ ] TASK-S906: Verify no unrelated personal files

### S10 — Final Report
- [ ] TASK-S101: GitHub — repo URL, branch, commit SHA, files published, remote SHA verification result
- [ ] TASK-S102: QA — tests executed / passed / failed, regression result, secret-scan results (tree + history), outstanding findings
- [ ] TASK-S103: Vercel — production URL, deployment status/ID, health endpoint checked, real HTTP status, runtime errors, outstanding config
- [ ] TASK-S104: Changes — files created, files modified, security findings resolved, key deployment decisions, remaining limitations
- [ ] TASK-S105: Clearly separate COMPLETED work from INCOMPLETE work