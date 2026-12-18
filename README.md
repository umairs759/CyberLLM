# 🛡️ CyberGPT — Defensive SOC Intelligence & Simulation Platform

[![CyBOK Standard](https://img.shields.io/badge/CyBOK_v1.2.0-21_Knowledge_Areas-FF4B4B?style=for-the-badge&logo=shield&logoColor=white)](https://www.cybok.org)
[![Deployment Status](https://img.shields.io/badge/Production-NOT_READY-orange?style=for-the-badge)](docs/deployment/FINAL_PRELAUNCH_SECURITY_AUDIT.md)
[![Test Suite](https://img.shields.io/badge/Tests-227_Python_Passed-blue?style=for-the-badge&logo=pytest&logoColor=white)](TESTING.md)

<p align="center">
  <b>Defensive Copilot • Deterministic Artifact Analyzer • Local CyBOK v1.2.0 Index • NVIDIA BYOK • Study Planner • 33 SOC Drills</b>
</p>

---

## ⚡ Executive Overview

**CyberGPT** is a defensive cybersecurity copilot, digital forensics workbench, and SOC training simulator. It provides a local index of **CyBOK v1.2.0** across 21 Knowledge Areas, deterministic telemetry analysis, study planning, and 33 structured lab drills. The embedded concept ontology carries v1.1.0 labels and must not be treated as a complete v1.2.0-derived knowledge engine.

Unlike generic conversational chatbots that hallucinate threat data, CyberGPT incorporates a deterministic **Cybersecurity Artifact Analyzer** and strict grounding pipelines to extract, validate, and verify IOCs, CVEs, MITRE ATT&CK techniques, and event logs before any LLM inference occurs.

**Key:** The generative NVIDIA NIM path requires `nvapi-` credentials that are not configured in this environment. Live generative-AI answer quality is therefore **not evaluated** and **not claimed**. The functional answer path is the deterministic offline CyBOK engine.

---

## 🏗️ Architectural Overview

```
                       +---------------------------------------+
                       |         Obsidian SOC Terminal         |
                       |   (DOMPurify, Marked, Lucide Icons)   |
                       +-------------------+-------------------+
                                           | JSON / SSE Streams
                                           v
+---------------------------------------------------------------------------------+
|                               Flask Core Application                            |
|  - Strict Security Headers (CSP, HSTS, X-Frame-Options: DENY, X-Content-Type)  |
|  - Rate Limiter (Hybrid Token Bucket & NAT-Friendly Burst Limiting)             |
|  - Dual-Mode Intent Router (Cyber Defense vs. General Assistant)                |
+-------------------+---------------------+---------------------+-----------------+
                    |                     |                     |
                    v                     v                     v
   +--------------------+  +--------------------+  +--------------------+
   | Deterministic      |  | CyBOK v1.2.0       |  | Centralized Lab    |
   | Artifact Analyzer  |  | Knowledge Engine   |  | Repository (33)    |
   | - IPv4/v6/CIDR     |  | - 21 Knowledge     |  | - 8 Categories     |
   | - RFC 1918/Bogon   |  |   Areas            |  | - 58 Questions     |
   | - MD5/SHA1/SHA256  |  | - Externalized     |  | - Answer Keys      |
   | - CVE (1999-2026)  |  |   JSON Ontology    |  |   Protected        |
   | - MITRE ATT&CK     |  | - Sub-5ms Offline  |  | - PICERL Forensic  |
   | - Windows/Sysmon   |  |   Answers (0 token)|  |   Explanations     |
   +--------------------+  +--------------------+  +--------------------+
                    |                     |
                    +----------+----------+
                               |
                               v
            +-------------------------------+
            | Grounded Evidence Prompting   |
            +---------------+---------------+
                            |
                            v
+--------------------------------------------------------------+
|                     LLM Inference Engine                     |
|  - Primary NVIDIA NIM: nemotron-3-super-120b, gpt-oss-20b    |
|  - Failover Chain & Key Pool (Multi-Key Rotation & Cooldown) |
|  - NVIDIA NIM BYOK (optional, page memory)                   |
|  - Secret Redaction & Evidence Heuristics                    |
+--------------------------------------------------------------+
```

---

## 🎯 Core Modules

### 1. 💬 Dual-Mode Copilot (`[🛡️ Cyber]` & `[💬 Normal]`)

- **Cyber Mode:** Strictly defensive cybersecurity intelligence. Unambiguous off-topic queries trigger a 1-click action chip: `[Switch to Normal Chat & Ask Again]`.
- **Normal Mode:** Comprehensive general assistant capabilities for software engineering, financial markets/trading, and system administration.
- **Offline CyBOK features:** A local v1.2.0 full-text index supports retrieval and citation checks; a separate embedded concept ontology can answer recognized matches without LLM tokens and suggest up to 2 lab drills. Topic coverage and versions differ between these components.

### 2. 🎣 Phishing Triage Lab

- 6 dedicated real-world phishing scenarios across 6 distinct vectors:
  - Executive Impersonation (Display name spoofing, Reply-To mismatch)
  - Quishing (Malicious QR code telemetry embedded in PDFs)
  - Payroll Redirection & Direct Deposit BEC
  - OAuth 2.0 Consent Abuse & Illicit Grant Attacks
  - Lookalike / Punycode Typosquatting Domains
  - Malicious Macro Attachment Analysis
- Interactive header inspection, forensic hints, and PICERL-structured grading.

### 3. 🔐 Password Complexity & Hardening Audit

- **Information-Theoretic Shannon Entropy:** True character-pool modeling and entropy density calculation.
- **Pattern Deductions:** Explicit penalties for RockYou corpus matches, keyboard walks (`qwerty`, `asdf`), sequential numbers (`12345`), repeated characters (`aaaa`), and birth years.
- **Cryptographically Independent Password Generation:** Uses Python `secrets` to generate independent random passwords. No generator can guarantee a password is uncrackable.
- **Zero Keystroke Telemetry:** Audits execute on user click only to prevent unnecessary rate limiting.

### 4. 🚨 SOC Incident Drills (33 Interactive Scenarios)

- 33 interactive scenarios spanning 8 core defensive domains:
  - **Active Directory:** Kerberoasting (`0x17` ticket requests), Pass-the-Hash (`Event 4624 Type 3`, `7045`), DCSync, AS-REP Roasting.
  - **Cloud IAM:** AWS S3 public bucket policy exposure, Azure AD conditional access bypass.
  - **Logs / SIEM:** Splunk SPL correlation, Syslog aggregation, lateral movement hunting.
  - **Network / DNS / TLS:** DNS tunneling, TLS 1.3 certificate inspection, rogue DHCP.
  - **SOC Endpoint:** Obfuscated PowerShell C2 execution, Mimikatz memory injection, ransomware staging.
  - **Web AppSec:** Time-based blind SQL injection, stored XSS, SSRF against metadata endpoints.
- Answer keys (`correct_index`, `explanation`) are strictly withheld from client listings and evaluated server-side.

### 5. 📑 3-Tier Defensive Cheat Sheets

- **🟢 Beginner:** Critical Port Threats (21, 22, 53, 80, 443, 445, 3389), Essential Linux Hardening, and Nmap Reconnaissance flags.
- **🟡 Intermediate:** OWASP Top 10 (2021) Countermeasures, Windows Security Event IDs (`4624`, `4625`, `4688`, `7045`), and Sysmon telemetry.
- **🔴 Advanced:** Active Directory Exploit Defense, Splunk SPL Threat Hunting Queries, and Volatility 3 Memory Forensics commands.

---

## 🛡️ 6-Pillar Application Security Architecture

| Security Pillar | Production Enforcement Mechanism |
| :--- | :--- |
| **1. Rate Limiting** | Hybrid IP (35 req/min burst) + client session tracking. Returns HTTP 429 JSON with `Retry-After`. |
| **2. Input Validation** | Strict server-side caps (8,000 chars for chat, 15,000 for analyzer). Client markdown rendered safely via `DOMPurify`. User telemetry wrapped in injection-safe boundaries. |
| **3. Secrets Isolation** | Zero credentials or keys in source code. Environment variables loaded via `.env` (gitignored). `.env.example` contains sanitized placeholders. Output secret masking for `nvapi-*`, `sk-*`, and bearer tokens. |
| **4. Dependencies** | Runtime dependencies are pinned. No current vulnerability scan has been performed for this release. |
| **5. Error Handling** | Production config `DEBUG = False`. Generic JSON error responses without leaking stack traces or host paths. |
| **6. File Upload Safety** | Restricted to `.log`, `.txt`, `.json`, `.pcap`, `.png`, `.jpg` (Max 5MB). In-memory validation only. |

---

## 🔑 Bring Your Own Key (BYOK) Architecture

Users can supply a NVIDIA NIM API key through the **Settings** modal. The key remains in page memory and is sent with chat requests to this application's fixed NVIDIA NIM integration. It is not saved to browser storage by the current implementation. The browser page and application server process the key while it is in use.

**Note:** Without valid `nvapi-` credentials, the NVIDIA NIM generative path is blocked. CyberGPT functions fully offline for CyBOK queries, lab evaluations, password audits, cheat sheets, and deterministic artifact extraction.

---

## ⚙️ Quickstart & Local Setup

### 1. Prerequisites

- Python 3.10, 3.11, 3.12, or 3.13
- Node.js 18+ (for running Playwright end-to-end tests)

### 2. Setup & Install Dependencies

```bash
git clone https://github.com/umairs759/cybergpt.git
cd cybergpt

# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

### 3. Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` if using server-wide NVIDIA API keys:

```env
FLASK_ENV=development
FLASK_DEBUG=0
SECRET_KEY=<generate-a-random-value-of-at-least-32-characters>
HOST=127.0.0.1
PORT=5000
ALLOWED_ORIGINS=http://localhost:5000,http://127.0.0.1:5000

# NVIDIA NIM is optional for local-only features.
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
NVIDIA_API_KEYS=<nvidia-key-1>,<nvidia-key-2>

# Production requires Redis and explicit proxy/host/origin settings.
RATELIMIT_STORAGE_URL=rediss://<username>:<password>@<redis-host>:6379/0
TRUST_PROXY=1
TRUSTED_HOSTS=<staging-hostname>
ENABLE_HSTS=1
KNOWLEDGE_DB_PATH=knowledge/index/knowledge.db
KNOWLEDGE_BACKUP_DIR=knowledge/backups
# Optional protected diagnostics; keep this value in a secret manager.
ADMIN_TOKEN=<random-admin-token>
```

*(Note: CyberGPT works completely offline without API keys for CyBOK queries, lab evaluations, password audits, cheat sheets, and deterministic artifact extraction).*

### 4. Run Application

```bash
# Development mode
python3 app.py

# Production mode with Gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

Open your browser and navigate to **`http://127.0.0.1:5000`**.

---

## 🧪 Automated Testing & Verification

### Run Pytest Suite (Unit, Integration & Security Tests)

```bash
PYTHONPATH=. .venv/bin/python3 -m pytest tests/test_*.py -v
```

**Verification Evidence:** 227 Python tests passed in the current full-suite run; see [TESTING.md](TESTING.md).

### Run Playwright Browser E2E Tests

```bash
# Smoke test (tabs, composer, phishing, soc, password audit)
BASE_URL=http://127.0.0.1:5000 node tests/e2e_smoke.mjs

# Routing and BYOK test (dual-mode, off-topic, lab chips, settings modal)
BASE_URL=http://127.0.0.1:5000 node tests/e2e_routing.mjs
```

Browser test results are recorded in [TESTING.md](TESTING.md) and require the app server to be running.

---

## 📜 License

The project's own code license requires explicit owner confirmation. See the `THIRD_PARTY_NOTICES.md` file for accurate third-party licensing notices, including CyBOK v1.2.0 under OGL-3.0 with required attribution.

**The root project does not automatically apply its license to third-party content.** The CyBOK v1.2.0 source is licensed under the Open Government Licence v3.0 (OGL-3.0) with required attribution to The National Cyber Security Centre 2026.

---

## 📜 Compliance & Educational Disclaimer

All scenarios, raw event telemetry logs, headers, domain names, and forensic artifacts within CyberGPT are entirely simulated and engineered strictly for educational defensive cybersecurity training. Real brand lookalikes have been substituted with RFC 2606 reserved namespaces (`.example`, `.test`) and RFC 5737 documentation network ranges (`198.51.100.0/24`, `203.0.113.0/24`).