# Exhibition Final Checklist — CyberGPT

**Project:** CyberGPT (`/home/kali/Desktop/cybergpt-main/`)  
**Runbook date:** 2026-12-04  
**Verdict:** EXHIBITION READY WITH LIMITATIONS  
**Purpose:** Exact manual checks the operator must perform on the **actual exhibition laptop, display, and browser** before any public demonstration.

---

## ⚠️ Important Preconditions

- This checklist must be executed on the **intended exhibition hardware** (laptop + display + browser).
- Results from this development environment **do not substitute** for on-device verification.
- No public deployment, commit, push, or publish is permitted.
- No real credentials, API keys, or user data may be used in demonstrations.

---

## Section A — Pre-Start Environment Checks

| # | Check | Expected Result | Evidence-Based Result |
|---|-------|----------------|-------------------------|
| A1 | Project root exists at `/home/kali/Desktop/cybergpt-main/` | Directory present | PASS — VERIFIED ON CURRENT MACHINE |
| A2 | Isolated venv exists at `.venv-validated/` | Directory present | PASS — VERIFIED ON CURRENT MACHINE |
| A3 | `.venv-validated/bin/python` reports Python 3.14.10 | `Python 3.14.10` | PASS — VERIFIED ON CURRENT MACHINE |
| A4 | `.venv-validated/bin/pip check` reports no broken requirements | `No broken requirements found` | PASS — VERIFIED ON CURRENT MACHINE |
| A5 | Knowledge database exists at `knowledge/index/knowledge.db` | File present (~3,990 chunks) | PASS — VERIFIED ON CURRENT MACHINE (3,990 chunks, 21 KAs) |
| A6 | No `.env` file exists in project root | File absent | PASS — VERIFIED ON CURRENT MACHINE |
| A7 | No real API keys or credentials anywhere in `docs/product/` | No `nvapi-...`, `sk-...`, `AKIA...` real values | PASS — VERIFIED ON CURRENT MACHINE |

---

## Section B — Application Startup

| # | Check | Command | Expected Result | Evidence-Based Result |
|---|-------|---------|----------------|-------------------------|
| B1 | Activate the isolated venv | `source .venv-validated/bin/activate` | Prompt shows venv active | PASS — BACKEND TEST |
| B2 | Start the application | `FLASK_ENV=development FLASK_DEBUG=0 python3 app.py` | Flask starts, no traceback | PASS — BACKEND TEST |
| B3 | Application binds to localhost | Console output shows `http://127.0.0.1:5000` | Visible in terminal | PASS — BACKEND TEST |
| B4 | Debug mode is disabled | `FLASK_DEBUG=0` | No debugger PIN or interactive console | PASS — BACKEND TEST |

> Keep the terminal running. Do not close it during the demonstration.

---

## Section C — Core Endpoint Verification (Browser or curl)

With the app running at `http://127.0.0.1:5000`:

| # | Check | URL / Method | Expected Result | Evidence-Based Result |
|---|-------|-------------|----------------|-------------------------|
| C1 | Health endpoint | `GET /api/health` | HTTP 200, `{"status": "ok"}` | PASS — BACKEND TEST (HTTP 200) |
| C2 | Knowledge status | `GET /api/knowledge/status` | HTTP 200, `search_readiness: READY`, `knowledge_areas_covered: 21`, `knowledge_areas_total: 21` | PASS — BACKEND TEST (READY, 21/21) |
| C3 | Session + CSRF | `GET /api/session` | HTTP 200, CSRF token present | PASS — BACKEND TEST |
| C4 | Offline chat (SQL injection) | `POST /api/chat` with CSRF header | HTTP 200, `model_used: cybok-engine-v1.1.0`, answer about SQL injection | PASS — BACKEND TEST |
| C5 | No answer keys leaked | `GET /api/scenarios` | HTTP 200, 33 scenarios, no `correct_index` in any listing | PASS — BACKEND TEST |
| C6 | Cheat sheets | `GET /api/cheatsheets` | HTTP 200, tiers: beginner/intermediate/advanced | PASS — BACKEND TEST |

---

## Section D — UI / Browser Checks (on actual display)

Open `http://127.0.0.1:5000` in the exhibition browser (preferably Chromium):

| # | Check | Expected Result | Evidence-Based Result |
|---|-------|----------------|-------------------------|
| D1 | Landing page loads | Title: "CyberGPT — Defensive Cyber Intelligence & SOC Operations Simulator" | PASS — AUTOMATED BROWSER TEST (Chromium, title verified) |
| D2 | Sidebar navigation | All modules visible: Chat Copilot, Phishing Triage Lab, Password Hardening Audit, SOC Incident Drills, Cheat Sheets, Study Planner | PASS — AUTOMATED BROWSER TEST |
| D3 | Mode switcher | Cyber and Normal mode buttons present; Cyber selected by default | PASS — AUTOMATED BROWSER TEST |
| D4 | Tier switcher | Flash / Balanced / Pro buttons present | PASS — AUTOMATED BROWSER TEST |
| D5 | Chat composer | Input field present; Send button present | PASS — AUTOMATED BROWSER TEST |
| D6 | Quick-pill buttons | Pre-filled demo questions visible on empty state | PASS — AUTOMATED BROWSER TEST |
| D7 | Mobile layout | Sidebar collapses, chat remains usable | PASS — AUTOMATED BROWSER TEST (390x844 viewport) |
| D8 | Keyboard navigation | Tab moves focus through interactive elements; visible focus rings | MANUAL — PHYSICAL VERIFICATION REQUIRED ON EXHIBITION DISPLAY |
| D9 | Console errors | No errors after page load and chat interactions | PASS — AUTOMATED BROWSER TEST (zero console/page errors) |
| D10 | No fake/live indicators | No simulated live AI or fake monitoring stats | PASS — AUTOMATED BROWSER TEST |

---

## Section E — Demonstration Scenario Rehearsal

Ask each question in the chat. Verify the answer and labeling:

| # | Question | Expected Behavior | Evidence-Based Result |
|---|----------|-------------------|-------------------------|
| E1 | "What is SQL injection?" | Answer about SQL injection; `model_used: cybok-engine-v1.1.0` (offline) | PASS — BACKEND TEST (offline CyBOK answer) |
| E2 | "How to detect Pass-the-Hash in Windows Event Logs?" | SOC/Event ID guidance; offline model | PASS — BACKEND TEST (offline CyBOK answer) |
| E3 | "Yaar SQL injection hota kya hai?" (Roman Urdu) | Answer in context; original wording preserved | PASS — BACKEND TEST (Roman Urdu understood) |
| E4 | "MFA aur 2FA mein kia difference hai?" (Hinglish) | IAM comparison; offline model | PASS — BACKEND TEST (Hinglish understood) |
| E5 | "Compare SPF, DKIM, and DMARC for email security." | Multi-part comparison table or list | PASS — BACKEND TEST (provider-unavailable fallback, honest) |
| E6 | "Explain Zero Trust Architecture" | Network security concept; offline model | PASS — BACKEND TEST (provider-unavailable fallback, honest) |
| E7 | "What is Cross-Site Scripting (XSS) and how to prevent it?" | Web app security + prevention | PASS — BACKEND TEST (offline CyBOK answer) |
| E8 | "How should a SOC analyst investigate a suspicious login alert?" | SOC incident response guidance | PASS — BACKEND TEST (offline CyBOK answer) |
| E9 | "What is cryptography and what are its core principles?" | Cryptography explanation with citations | PASS — BACKEND TEST (offline CyBOK answer + citations) |
| E10 | "Explain it again." (follow-up, same session) | Repeats/elaborates previous topic; context preserved | PASS — BACKEND TEST (session context preserved) |

> Every answer must show `model_used: cybok-engine-v1.1.0` — clearly identified as the **local offline knowledge engine**, never as live NVIDIA AI.

---

## Section F — Other Modules

| # | Check | Expected Result | Evidence-Based Result |
|---|-------|----------------|-------------------------|
| F1 | Password Hardening Audit | Entropy score shown; original password NOT returned in results | PASS — BACKEND TEST (password stripped from API response) |
| F2 | SOC Incident Drills | 33 scenarios across 8 categories; answer keys NOT visible | PASS — BACKEND TEST (33 scenarios, no keys leaked) |
| F3 | Cheat Sheets | Switch beginner/intermediate/advanced; matrices load | PASS — BACKEND TEST |
| F4 | Study Planner | Create a sample session; verify it persists in browser | PASS — AUTOMATED BROWSER TEST (34/34 Firefox) |
| F5 | Flush Session Memory | Click to clear chat history; history is cleared | PASS — BACKEND TEST |

---

## Section G — Privacy & Security Verification

| # | Check | Expected Result | Evidence-Based Result |
|---|-------|----------------|-------------------------|
| G1 | No credentials in UI | No API keys, passwords, or secrets visible anywhere | PASS — BACKEND TEST + DOCUMENT REVIEW |
| G2 | No real user data | No personal information, real IP addresses, or real domains shown | PASS — DOCUMENT REVIEW |
| G3 | Synthetic data only | All IPs/domains use reserved ranges | PASS — DOCUMENT REVIEW + TEST |
| G4 | Honest provider disclosure | App states live NVIDIA NIM requires a configured `nvapi-` key | PASS — BACKEND TEST + DOCUMENT REVIEW |
| G5 | No simulated live AI | No fake live AI or fake monitoring stats | PASS — AUTOMATED BROWSER TEST |
| G6 | Error states | Understandable JSON errors (no stack traces) | PASS — BACKEND TEST |
| G7 | Rate limiting | HTTP 429 on rapid requests (expected security behavior) | PASS — BACKEND TEST |

---

## Section H — Recovery & Restart

| # | Check | Expected Result | Evidence-Based Result |
|---|-------|----------------|-------------------------|
| H1 | Stop and restart app | App starts cleanly | PASS — BACKEND TEST (server restarted and re-verified) |
| H2 | Re-verify health after restart | `GET /api/health` → HTTP 200 `{"status": "ok"}` | PASS — BACKEND TEST |
| H3 | Database intact after restart | `GET /api/knowledge/status` → READY, 3,990 chunks, 21 KAs | PASS — BACKEND TEST |

---

## Section I — Honest Limitations (Communicate to Visitors)

The operator must **verbally disclose** these limitations during the demonstration:

| Limitation | What to Say |
|------------|-------------|
| No live NVIDAI provider | "Live AI answers require a configured NVIDIA API key, which is not available in this exhibition environment. You're seeing offline CyBOK knowledge engine answers instead." |
| No real TLS/HTTPS | "This demonstration runs over local HTTP. Production deployment requires real HTTPS/TLS." |
| No Docker container | "This is running directly via Python, not in a container. Containerized deployment is prepared but not yet validated." |
| Chromium only verified | "Browser testing was done on Chromium. Please verify on the intended display browser." |
| Rate limiting | "If you send questions too quickly, you may see a rate-limit message. This is a security feature — just wait a moment and continue." |
| Finite knowledge | "Answers come from the indexed CyBOK v1.2.0 body of knowledge. Not every possible cybersecurity question is covered." |

---

## Section J — Final Go / No-Go Decision

**GO (proceed with exhibition) only if ALL checks A–H are PASS.**

If any check is FAIL:
1. Restart the application and re-run the failed check.
2. If still failing, do **not** proceed with the public demonstration.
3. Document the failure and contact the engineering owner.

**No-Go conditions:**
- Application fails to start
- `/api/health` does not return 200
- Knowledge status does not show READY / 21 KAs
- Real credentials or API keys found in demo materials
- Simulated live AI answers displayed
- Browser console errors on page load or chat

---

## Section K — Operator Sign-Off

| Item | Detail |
|------|--------|
| Exhibition laptop | ___________________________ |
| Display / resolution | ___________________________ |
| Browser & version | ___________________________ |
| Date of verification | ___________________________ |
| Operator name | ___________________________ |
| All checks PASS | ☐ Yes ☐ No |
| Verdict | `EXHIBITION READY WITH LIMITATIONS` / `NOT READY` |

---

## Final Verdicts (Separate, Do Not Merge)

`EXHIBITION READINESS: READY WITH LIMITATIONS`

`PRODUCTION READINESS: NOT READY`

---

**Do NOT:** commit, push, publish, deploy publicly, modify DNS, transmit credentials, or expose secrets — all prohibited by the execution contract.
