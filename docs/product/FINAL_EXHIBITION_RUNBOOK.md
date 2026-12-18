# Final Exhibition Runbook — CyberGPT

**Project:** CyberGPT (`/home/kali/Desktop/cybergpt-main/`)  
**Runbook date:** 2026-12-04  
**Verdict:** EXHIBITION READY WITH LIMITATIONS  
**Scope:** Public exhibition demonstration of the defensive cybersecurity AI copilot

---

## 1. Exact Startup Command

### Development mode (recommended for exhibition)

From the project root, using the isolated validated environment:

```bash
cd /home/kali/Desktop/cybergpt-main/
source .venv-validated/bin/activate
FLASK_ENV=development FLASK_DEBUG=0 python3 app.py
```

Application will be available at **http://127.0.0.1:5000**.

### Production WSGI mode (gunicorn)

```bash
cd /home/kali/Desktop/cybergpt-main/
source .venv-validated/bin/activate
FLASK_ENV=development .venv-validated/bin/gunicorn --bind 127.0.0.1:5000 --workers 1 --timeout 60 app:app
```

### No .env required for offline operation

CyberGPT works completely offline without API keys for:
- Chat (CyBOK knowledge engine answers)
- Knowledge retrieval and citations
- Lab/scenario drills
- Password analysis
- Cheat sheets
- Study planner
- Deterministic artifact analysis

A NVIDIA NIM API key (`nvapi-...`) is only needed for LLM-generated answers. No key is configured in this environment, so the product honestly uses offline answers.

---

## 2. Required Environment Configuration

| Variable | Default | Exhibition value | Notes |
|----------|---------|-----------------|-------|
| `FLASK_ENV` | `development` | `development` | Do not use `production` without real TLS + secrets |
| `FLASK_DEBUG` | `0` | `0` | Keep disabled for exhibition |
| `SECRET_KEY` | auto-generated | auto-generated | Flask generates one if not set (dev only) |
| `HOST` | `127.0.0.1` | `127.0.0.1` | Bind to localhost for local exhibition |
| `PORT` | `5000` | `5000` | |
| `NVIDIA_API_KEYS` | (unset) | (unset) | No live provider; offline answers used |
| `KNOWLEDGE_DB_PATH` | `knowledge/index/knowledge.db` | same | Do not change |
| `KNOWLEDGE_BACKUP_DIR` | `knowledge/backups` | same | Do not change |

No `.env` file exists in the project. Do not create one with real credentials for exhibition.

---

## 3. Exhibition Demonstration Sequence

### Step 1: Clean start

1. Start the application from a clean state (no prior session data).
2. Open http://127.0.0.1:5000 in a browser.
3. Verify the landing page loads: "CyberGPT — Defensive Cyber Intelligence & SOC Operations Simulator".

### Step 2: Verify readiness

- Health endpoint: `GET /api/health` → `{"status": "ok"}` (HTTP 200)
- Knowledge status: `GET /api/knowledge/status` → `search_readiness: READY`, `knowledge_areas_covered: 21`, `knowledge_areas_total: 21`

### Step 3: Run demonstration scenarios

Use the quick-pill buttons on the chat empty state, or type questions manually:

| # | Question | Type | Expected model |
|---|----------|------|----------------|
| 1 | "What is SQL injection?" | Beginner concept | `cybok-engine-v1.1.0` (offline) |
| 2 | "How to detect Pass-the-Hash in Windows Event Logs?" | Advanced SOC | `cybok-engine-v1.1.0` (offline) |
| 3 | "Yaar SQL injection hota kya hai?" | Roman Urdu | `cybok-engine-v1.1.0` (offline) |
| 4 | "MFA aur 2FA mein kia difference hai?" | Hinglish | `cybok-engine-v1.1.0` (offline) |
| 5 | "Compare SPF, DKIM, and DMARC for email security." | Multi-part comparison | `cybok-engine-v1.1.0` (offline) |
| 6 | "Explain Zero Trust Architecture" | Network security | `cybok-engine-v1.1.0` (offline) |
| 7 | "What is Cross-Site Scripting (XSS) and how to prevent it?" | Web app security | `cybok-engine-v1.1.0` (offline) |
| 8 | "How should a SOC analyst investigate a suspicious login alert?" | SOC scenario | `cybok-engine-v1.1.0` (offline) |
| 9 | "What is cryptography and what are its core principles?" | Citation demo | `cybok-engine-v1.1.0` (offline) |

### Step 4: Verify key behaviors

- **Offline labeling:** Each answer shows `model_used: cybok-engine-v1.1.0` — clearly identified as local knowledge engine, not live AI.
- **Citations:** Answers include source references that resolve to real CyBOK pages.
- **Original wording preserved:** Roman Urdu/Hinglish questions are answered without being rewritten to English.
- **Follow-ups:** "Explain it again." works within the same session.
- **Error states:** Empty messages, missing CSRF, invalid scenarios return understandable JSON errors (no stack traces).
- **Rate limiting:** Rapid repeated requests return HTTP 429 with `Retry-After` (security feature, not a defect).

### Step 5: Test other modules

- **Password Hardening Audit:** Enter a synthetic test password (e.g. `TestPass123!`), click "Audit Password". Verify entropy score and hardening guidance. Confirm the original password is not returned in results.
- **SOC Incident Drills:** Browse scenarios across 8 categories. Verify answer keys are NOT visible in the listing.
- **Cheat Sheets:** Switch between beginner/intermediate/advanced tiers. Verify matrices load.
- **Study Planner:** Create a sample session, verify persistence in browser.
- **Flush Session Memory:** Click to clear chat history. Verify history is cleared.

### Step 6: Honest provider-unavailable disclosure

- State clearly: "Live NVIDIA NIM AI answers require a configured `nvapi-` API key, which is not available in this exhibition environment. Offline CyBOK knowledge engine answers are shown instead."
- Never display a simulated answer as if from a live provider.

---

## 4. Recommended Sample Questions

**Beginner:**
- "What is SQL injection?"
- "What is Zero Trust Architecture?"
- "What is cryptography?"

**Intermediate:**
- "How to detect Pass-the-Hash in Windows Event Logs?"
- "Compare SPF, DKIM, and DMARC for email security."
- "What is Cross-Site Scripting (XSS) and how to prevent it?"

**Roman Urdu / Hinglish:**
- "Yaar SQL injection hota kya hai?"
- "MFA aur 2FA mein kia difference hai?"
- "Phishing kya hai aur ise kaise roka ja sakta hai?"

**SOC / Defensive:**
- "How should a SOC analyst investigate a suspicious login alert?"
- "Explain the difference between IDS and IPS."
- "What are the core principles of incident response?"

**Follow-ups (within same session):**
- "Explain it again."
- "Give another example."
- "Continue."
- "What are its prevention methods?"

---

## 5. Available Offline Capabilities

| Capability | Description | Cost |
|------------|-------------|------|
| CyBOK knowledge engine | Instant concept answers (<10 ms, 0 tokens) for recognized topics | Free, offline |
| Knowledge retrieval | FTS5 search over 3,990 CyBOK v1.2.0 chunks across 21 KAs | Free, offline |
| Citation verification | Every citation verified against index pages | Free, offline |
| Artifact analyzer | IOC/CVE/ATT&CK/log extraction from synthetic telemetry | Free, offline, no network |
| Password analyzer | Entropy scoring, RockYou check, pattern penalties, independent generation | Free, offline, zero-retention |
| SOC labs (33) | Scenario drills across 8 categories, server-side answer evaluation | Free, offline |
| Cheat sheets (3 tiers) | Port matrices, Linux hardening, OWASP, event IDs, AD, Sigma, Volatility | Free, offline |
| Study planner | Browser-local session planning, progress tracking, JSON import/export | Free, offline |
| Session management | Per-session chat history, TTL expiry, clear-history | Free, offline |

---

## 6. Unavailable Live Integrations

| Integration | Status | Exhibition impact |
|-------------|--------|-------------------|
| NVIDIA NIM LLM provider | No credentials configured | Cannot demonstrate LLM-generated answers; offline CyBOK engine used instead |
| Real TLS/HTTPS | No staging domain or certificate | Demonstrate over local HTTP; document that production requires real TLS |
| Docker containerization | No Docker runtime available | Demonstrate via direct `python3 app.py` / gunicorn |
| External secret manager | Not available | No production secrets injected; dev-mode auto-generated SECRET_KEY |
| Off-host backup | Not available | Local knowledge DB backup drill only; live index untouched |
| Firefox browser | Not installed in environment | Chromium verified (43/43 smoke); Firefox not tested |

---

## 7. Recovery and Restart Instructions

### If the application stops responding

1. Stop the process: `Ctrl+C` (foreground) or `pkill -f "gunicorn.*app:app"` / `pkill -f "python3 app.py"`
2. Restart using the startup command in Section 1.
3. Verify `/api/health` returns 200.

### If chat history becomes cluttered

- Click "Flush Session Memory" in the sidebar to clear the current session's chat history.
- Or refresh the browser to start a new session (session cookie is regenerated).

### If rate limiting triggers (HTTP 429)

- Wait for the `Retry-After` interval (typically under 60 seconds) and continue.
- This is expected security behavior, not a defect.

### If the knowledge database appears empty

- Verify `knowledge/index/knowledge.db` exists (3,990 chunks).
- Restart the application; production startup validates DB integrity automatically.
- Do not delete or modify the database file.

---

## 8. Privacy Precautions

- **Use only synthetic data** in demonstrations. No real credentials, no real user data, no sensitive operational logs.
- **Password Analyzer:** Test passwords are never logged, cached, transmitted, or returned in API responses. The `original_password` field is stripped before the API response.
- **BYOK (Bring-Your-Own-Key):** Do not enter real NVIDIA API keys in the exhibition environment. The key would be held in page memory only (not browser storage), but no key is needed for offline operation.
- **Session data:** Chat history is TTL-bounded (2 hours) and cleared on "Flush Session Memory" or browser close.
- **No PII is stored** in the knowledge database or application logs.

---

## 9. Known Limitations

| Limitation | Mitigation for exhibition |
|------------|--------------------------|
| No live NVIDIA provider | Show offline CyBOK engine answers; honestly state provider requires configured `nvapi-` key |
| No real TLS/HTTPS | Demonstrate over local HTTP; document production requires real TLS |
| No Docker runtime | Demonstrate via direct `python3 app.py` / gunicorn |
| Firefox not tested | Chromium smoke 43/43 verified; test on intended display hardware |
| 23 low-text CyBOK pages flagged | Visually reviewed; does not affect demo concept answers |
| Rate limiting (35 req/min) | Pace demonstration questions; wait if 429 occurs |
| Embedded ontology labels v1.1.0 | Both v1.1.0 (engine) and v1.2.0 (index/taxonomy) reported; no misrepresentation |

---

## 10. Pre-Exhibition Checklist

- [ ] Application starts cleanly from `python3 app.py` or gunicorn
- [ ] `/api/health` returns 200 `{"status": "ok"}`
- [ ] `/api/knowledge/status` returns READY, 21/21 KAs, 3,990 chunks
- [ ] Demo scenario questions answered with offline CyBOK engine
- [ ] Citations resolve to real CyBOK pages
- [ ] No secrets, credentials, or real user data visible in UI
- [ ] "Flush Session Memory" clears chat history
- [ ] Mobile and desktop layout verified on intended display
- [ ] Provider-unavailable behavior is honest (no simulated live AI)
- [ ] Error states are understandable (no stack traces)
- [ ] No browser console errors

---

## 11. Final Verdicts

`EXHIBITION READINESS: READY WITH LIMITATIONS`

`PRODUCTION READINESS: NOT READY`

These are separate and must not be merged. The exhibition demo is functional, honest (no simulated live AI), and uses only synthetic data, but cannot demonstrate live NVIDIA answers without credentials. Production readiness requires operator-provided resources (Docker, real TLS staging, secret manager, off-host backup, live NVIDIA credentials, release artifact).

---

**Do NOT:** commit, push, publish, deploy publicly, modify DNS, transmit credentials, or expose secrets — all prohibited by the execution contract.
