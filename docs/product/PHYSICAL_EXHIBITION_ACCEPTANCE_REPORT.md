# Physical Exhibition Acceptance Report — CyberGPT

**Project:** CyberGPT (`/home/kali/Desktop/cybergpt-main/`)  
**Report date:** 2026-12-06  
**Execution mode:** Fully autonomous, evidence-based physical-device & exhibition acceptance  
**Application state:** Frozen — no source code modified during this verification

---

## 1. Actual Machine

| Item | Value | Verification method |
|------|-------|---------------------|
| Operating system | Kali GNU/Linux Rolling | `hostnamectl`, `/etc/os-release` |
| Kernel | Linux 7.2.15+kali-amd64 | `uname -a` |
| Hostname | kali | `hostname` |
| Architecture | x86-64 | `uname -m` |
| CPU | Intel(R) Core(TM) i5-4300M @ 2.60GHz, 4 cores (2 socket × 2 core) | `lscpu` |
| RAM | 15 GiB total, ~11 GiB available | `free -h` |
| Disk | 442 GiB, 12% used | `df -h` |
| Python | 3.14.10 | `python3 --version` |
| Virtual environment | `.venv-validated` (isolated, `pip check` clean) | Project venv |
| Virtual env path | `/home/kali/Desktop/cybergpt-main/.venv-validated` | Filesystem |
| Desktop session | XFCE (`lightdm-xsession`) | `XDG_CURRENT_DESKTOP` |
| Display server | X11 (`DISPLAY=:0.0`, `WAYLAND_DISPLAY` unset) | Environment |
| Active graphical session | seat0, vc7, lightdm, xfce4-session | `loginctl session-status` |
| Browsers installed | Chromium 156.0.8078.79 (`/usr/bin/chromium`), Google Chrome 158.0.8127.107 (`/usr/bin/google-chrome`), Firefox 153.5.1 ESR (`/usr/bin/firefox`) | `which` + `--version` |
| Playwright | CLI present; browsers cache at `.cache/playwright` (firefox-1555); chromium launched via system `/usr/bin/chromium` executablePath | Filesystem + test execution |

**Device identity:** HP ProBook 650 G1 laptop, chassis: laptop. No previously documented exhibition laptop hardware identity exists to match against.

`EXHIBITION DEVICE IDENTITY: NOT INDEPENDENTLY ESTABLISHED`

This machine cannot be positively confirmed as the dedicated exhibition laptop. All results below reflect this machine only.

---

## 2. Physical Display

| Item | Value | Verification method |
|------|-------|---------------------|
| Display server | X11 | `DISPLAY=:0.0`, `WAYLAND_DISPLAY` unset |
| Internal display | eDP-1 — CONNECTED | `xrandr --query`, `/sys/class/drm/card0-eDP-1/status` |
| Internal resolution | 1366 × 768 @ 60.00 Hz (current/preferred) | `xrandr --query` |
| Internal display size | 344 mm × 194 mm | `xrandr --query` |
| Available resolutions | 1366×768 (current), 1280×720, 1024×768, and 30+ lower | `xrandr --query` |
| External displays | All disconnected: VGA-1, DP-1/2/3, HDMI-1/2/3 | `xrandr --query`, `/sys/class/drm/*/status` |
| Display scaling | Not modified (default) | Read-only inspection |

**Physical display verification: PASS WITH LIMITATIONS**  
Internal laptop display detected and verified at 1366×768. External displays/projector not connected.

---

## 3. Projector

| Item | Value |
|------|-------|
| Physically connected | NO |
| Recognized by OS | NO external display connectors active |
| Connector status | VGA-1, DP-1/2/3, HDMI-1/2/3 all `disconnected` |
| Actual browser-rendering evidence | Not available (no external display) |

`PROJECTOR: NOT CONNECTED — BLOCKED`

No external monitor or projector is physically connected to this machine. Projector compatibility cannot be verified from the laptop display alone. This must be verified on-site with the actual exhibition projection hardware.

---

## 4. Browser

| Item | Value |
|------|-------|
| Primary browser used | Chromium 156 (headless, via Playwright, executablePath `/usr/bin/chromium`) |
| Secondary browser | Firefox 153.5.1 ESR (Study Planner tests) |
| Mode | Headless browser automation against live local server (`http://127.0.0.1:5000`) |
| Graphical display verification | Desktop screenshot captured (`desktop-before.png`); application rendered in headless Chromium against live server |
| Playwright results | Chromium smoke 43/43; Routing/BYOK 11/11; Study Planner 34/34 (Firefox) |
| Console errors | Zero across all browser tests |
| Screenshot paths | `docs/product/physical-verification/` |

**Browser verification: PASS (automated, headless)**  
All existing Playwright e2e suites pass against the live local server. Zero console/page errors. This is **automated browser verification**, not physical display verification on the intended exhibition hardware.

---

## 5. CyberGPT Application

| Check | Result | Evidence |
|-------|--------|----------|
| Startup | PASS | Flask starts, binds `http://127.0.0.1:5000`, debug off, no exceptions |
| Health endpoint | PASS | `GET /api/health` → HTTP 200 `{"status": "ok"}` |
| Knowledge status | PASS | READY, 21/21 KAs, 3,990 chunks |
| Knowledge source | CyBOK v1.2.0 (OGL-3.0), SHA-256 verified | Index inspection |
| Session + CSRF | PASS | `GET /api/session` → HTTP 200, CSRF token present |
| Chat (offline CyBOK) | PASS | `model_used: cybok-engine-v1.1.0`, offline answers |
| Scenarios | PASS | 33 scenarios, 8 categories, no answer keys leaked |
| Cheatsheets | PASS | 3 tiers: beginner/intermediate/advanced |
| Clear history | PASS | HTTP 200 |
| Error handling | PASS | Empty msg → 400, missing CSRF → 400, invalid scenario → 404, invalid API key → 400 |
| Restart recovery | PASS | Server stopped and restarted; health 200, knowledge READY 21/21, chat functional |
| Offline fallback | PASS | All CyBOK concept questions answered offline (0 tokens), no NVIDIA credentials |
| Provider-unavailable | PASS | Honest "provider unavailable" message; no live AI simulated |

**Application verification: PASS WITH LIMITATIONS**  
All backend, frontend, security, and demonstration checks pass on this machine. Limitation: live NVIDIA provider answers not available (no credentials); offline CyBOK engine used instead.

---

## 6. Keyboard and Mouse

| Check | Result | Limitation |
|-------|--------|------------|
| Automated keyboard (Tab, Enter, Space, etc.) | Verified via browser automation | Software interaction only; not physical key hardware |
| Mouse interaction (click, scroll, hover) | Verified via Playwright | Software simulation; not physical mouse hardware |
| Focus indicators | Present in source (button-based nav) | Visual confirmation on exhibition display pending |
| Accessible labels (aria-label, role=tab, aria-selected) | Present in source | Visual confirmation on exhibition display pending |
| Keyboard trap check | No traps identified | Source inspection only |

**Keyboard/mouse verification: PASS (automated, with limitation)**  
Automated input events verify software interaction. **Physical keyboard/mouse hardware operation cannot be proven via automation** and requires hands-on testing on the exhibition device.

---

## 7. Network

| Item | Value | Verification |
|------|-------|--------------|
| Active interfaces | eth0 (192.168.0.108/24 UP), wlan0 (192.168.0.105/24 UP), lo | `ip -brief addr` |
| Default route | via 192.168.0.1 (eth0 metric 100, wlan0 metric 600) | `ip route` |
| DNS | nameserver 192.168.0.1, search www.tendawifi.com | `/etc/resolv.conf` |
| DNS resolution | example.com resolves | `getent hosts` (read-only) |
| Localhost access | HTTP 200 | `curl http://127.0.0.1:5000/api/health` |
| HTTPS connectivity | example.com → HTTP 200 | `curl` (read-only) |
| Venue network | NOT independently verified | Cannot be proven to be exhibition venue |

`VENUE NETWORK: NOT INDEPENDENTLY VERIFIED`  
Current network is a local development network (192.168.0.x with `www.tendawifi.com` search domain). Cannot be confirmed as the exhibition venue network.

---

## 8. Security

| Check | Result | Evidence |
|-------|--------|----------|
| Session isolation | PASS | Independent test clients maintain separate contexts |
| CSRF protection | PASS | Missing/invalid token → 400; valid → 200 |
| Input validation | PASS | Empty → 400, whitespace → 400, invalid JSON → 415, invalid scenario → 404, invalid API key → 400 |
| Rate limiting | PASS | Route limits: /api/chat (12), /api/chat/stream (8), /api/validate-key (5) |
| Error handling | PASS | Generic JSON errors, no stack traces leaked |
| Secret redaction | PASS | `redact_secrets()` and `SensitiveLogFilter` active |
| Password Analyzer privacy | PASS | Synthetic password: `original_password` stripped from API response; hardened password independent |
| Scenario answer-key isolation | PASS | 33 scenarios listed, no `correct_index` exposed |
| No credentials in demo materials | PASS | No `.env` file; no real API keys in `docs/product/` |
| No secrets in reports | PASS | No secret values printed |

**Security verification: PASS**  
No unresolved critical security issue in application source. No cross-session information leak. No credentials exposed.

---

## 9. Regression

| Category | Count | Result |
|----------|-------|--------|
| Python test suite (full) | 206 | 206 passed, 0 failed |
| Chromium smoke (browser) | 43 | 43/43 passed |
| Routing/BYOK (browser) | 11 | 11/11 passed |
| Study Planner (browser, Firefox) | 34 | 34/34 passed |
| Query understanding | 77 | 77/77 passed |
| Retrieval/citation (21 KAs) | 45 | 45/45 passed |
| Citation validity (dev + holdout) | 252 | 252/252 valid |
| Deterministic artifact benchmark | 28 | 28/28 passed |
| Artifact holdout | 25 | 25/25 passed |
| Skipped tests | 0 | — |
| Failed tests | 0 | — |
| Performance observations | Engine ~1.5 ms; retrieval median ~16.6 ms | Measured locally |

**Regression: PASS**  
206/206 passed. All browser suites pass. No tests modified, removed, or had expected outputs changed.

---

## 10. Evidence

All evidence stored inside the project directory (`/home/kali/Desktop/cybergpt-main/`):

| Path | Description |
|------|-------------|
| `docs/product/physical-verification/desktop-before.png` | Desktop screenshot (XFCE, before app start) |
| `docs/product/physical-verification/actual_display_1366x768.png` | Application at actual display resolution |
| `docs/product/physical-verification/desktop_1920x1080.png` | Application at 1920×1080 |
| `docs/product/physical-verification/desktop_1280x720.png` | Application at 1280×720 |
| `docs/product/physical-verification/tablet_768x1024.png` | Application at 768×1024 |
| `docs/product/physical-verification/mobile_390x844.png` | Application at 390×844 |
| `docs/product/PHYSICAL_EXHIBITION_ACCEPTANCE_REPORT.md` | This report |
| `docs/product/EXHIBITION_FINAL_CHECKLIST.md` | Operator checklist (evidence-updated) |
| `docs/product/FINAL_EXHIBITION_RUNBOOK.md` | Startup command, env config, demo sequence |
| `docs/product/AUTONOMOUS_EXHIBITION_VERIFICATION_REPORT.md` | Prior autonomous verification report |
| `docs/engineering/FINAL_ENGINEERING_HANDOVER.md` | Complete engineering handover |

No secrets, credentials, or personal information saved in evidence.

---

## 16. Final Acceptance Decision (Separate Verdicts — Do Not Merge)

| Classification | Verdict |
|----------------|---------|
| **Application verification** | PASS WITH LIMITATIONS |
| **Current machine verification** | PASS WITH LIMITATIONS |
| **Physical display verification** | PASS WITH LIMITATIONS |
| **Projector verification** | NOT CONNECTED |
| **Venue network verification** | NOT IN VENUE |
| **Exhibition readiness** | READY WITH LIMITATIONS |
| **Production readiness** | NOT READY |

### Rationale

- **Application verification: PASS WITH LIMITATIONS** — All backend API, frontend, security, demonstration, and regression checks pass on this machine. Limitation: live NVIDIA provider answers not evaluated (no credentials); offline CyBOK engine used instead. An offline CyBOK answer is not a live NVIDIA response.
- **Current machine verification: PASS WITH LIMITATIONS** — Host, display, browsers, network, and full test suite verified on this Kali HP ProBook 650 G1. Limitation: this machine cannot be positively confirmed as the dedicated exhibition laptop (`EXHIBITION DEVICE IDENTITY: NOT INDEPENDENTLY ESTABLISHED`).
- **Physical display verification: PASS WITH LIMITATIONS** — Internal eDP-1 display detected at 1366×768; application renders correctly at this and 4 other viewports. Limitation: physical display qualities (brightness, color, viewing angle) and on-site lighting conditions cannot be verified via automation.
- **Projector verification: NOT CONNECTED** — No external monitor or projector physically connected. All external connectors (VGA, DP, HDMI) disconnected. A laptop display is not proof of projector compatibility. On-site projector verification required.
- **Venue network verification: NOT IN VENUE** — Current network is a local development network (192.168.0.x). Cannot be proven to be the exhibition venue network. Venue-network verification required on-site.
- **Exhibition readiness: READY WITH LIMITATIONS** — Application is functional, polished, honest (no simulated live AI), uses only synthetic data, all checks pass. Limitations: no live NVIDIA demo possible, physical-display/projector/venue-network verification pending on actual exhibition hardware.
- **Production readiness: NOT READY** — Docker, real TLS/HTTPS staging, external secret management, off-host backup, live NVIDIA credentials, and release artifact all remain unfulfilled external dependencies (per `docs/deployment/PRODUCTION_READINESS_CHECKLIST.md`).

---

### Mandatory On-Site Verification Before Exhibition

The operator must execute `docs/product/EXHIBITION_FINAL_CHECKLIST.md` on the **actual exhibition laptop, display, and browser**, including:

1. Physical display and projector connection/compatibility verification
2. Venue network connectivity confirmation
3. Physical keyboard/mouse operation confirmation
4. Application startup and health check on the exhibition device
5. Browser rendering on the actual exhibition display
6. Operator sign-off (Section K of the checklist)

**GO (proceed with exhibition) only if ALL checklist checks are PASS on the exhibition hardware.**

---

**Clean exit:** Source tree preserved exactly; no source files modified; 206 tests preserved and passing; knowledge database untouched; no background processes left running; no credentials created or exposed; all artifacts inside the project directory.
