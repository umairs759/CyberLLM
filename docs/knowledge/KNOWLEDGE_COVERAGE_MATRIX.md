# CyberGPT — Knowledge Coverage Matrix

**Project:** CyberGPT  
**Project Root:** `/home/kali/Desktop/cybergpt-main/`  
**Audit Date:** 2026-12-11 (this fork — independent re-verification)  
**Status:** PHASE 02 — IN PROGRESS

---

## 0. Method and scope

This matrix records the actual, inspected knowledge coverage of CyberGPT. It is based on direct inspection of:

- `knowledge/index/knowledge.db` — SQLite FTS5 index (directly queried)
- `knowledge/metadata/cybok_v1_2_0.json` — document metadata (directly read)
- `data/knowledge/cybok/nodes.json` — knowledge engine node catalogue (directly read)
- `data/knowledge/cybok/cybok_index.json` — CyBOK KA index (directly read)
- `knowledge_sources/licensed/CyBOK_v1.2.0.pdf` — licensed source present on disk (7,135,646 bytes)
- `data/knowledge/domains/*.json` — six defensive domain topic files (directly read)

**Coverage rules (per directive):**
- The number of indexed chunks is NOT treated as proof of comprehensive knowledge.
- A topic is marked VERIFIED only when indexed evidence (a chunk, node, or domain topic) is actually present and its source metadata is available.
- No Knowledge Area is claimed as comprehensively covered without indexed evidence.
- No planned or undocumented coverage is claimed as implemented.

**Status values:** VERIFIED | PARTIALLY COVERED | MISSING | REQUIRES REVIEW

---

## 1. Indexed source baseline (verified)

| Field | Value | Source |
|-------|-------|--------|
| Document key | `cybok_v1_2_0` | `knowledge.db` `documents` table |
| Title | The Cyber Security Body of Knowledge (CyBOK) | `knowledge/metadata/cybok_v1_2_0.json` |
| Version | 1.2.0 | `knowledge/metadata/cybok_v1_2_0.json` |
| SHA-256 | `4fac5cd0ada7e9b17c23b1db20d5ba7776defc1eb1453f8160804607d5e97b94` | `knowledge/metadata/cybok_v1_2_0.json` |
| License | OGL-3.0 (Open Government Licence v3.0) | `knowledge/metadata/cybok_v1_2_0.json` |
| Attribution | CyBOK v1.2.0 © Crown Copyright, NCSC 2026 | `knowledge/metadata/cybok_v1_2_0.json` |
| Licensed PDF present | Yes — `knowledge_sources/licensed/CyBOK_v1.2.0.pdf` (7,135,646 bytes) | Filesystem inspection |
| Page count | 1,115 | `knowledge.db` / metadata |
| Extracted pages | 1,092 | metadata |
| Empty/scanned pages flagged | 23 (incl. 10, 26, 46, 62, 64, 243, 244, 294, 332, 363, 364, 400, 436, 468, 508, 568, 602, 664, 752, 841, 842, 1034) | metadata |
| Total chunks | 3,990 | `knowledge.db` `chunks` table |
| Chunks with KA code | 2,837 | `knowledge.db` |
| Chunks without KA code | 1,153 (front matter / unclassified) | `knowledge.db` |
| Knowledge areas with chunks | 21 of 21 | `knowledge.db` `knowledge_areas` table |
| Sections | 515 | metadata |
| Knowledge engine nodes | 32 | `data/knowledge/cybok/nodes.json` |
| Engine node KA coverage | 21 of 21 KAs (at least one node each) | `nodes.json` |

**Limitation:** 32 concept nodes across 21 KAs means most KAs have only a single overview node. Deep per-topic coverage within the deterministic engine is limited; broad retrieval coverage exists via the 3,990-chunk FTS5 index.

---

## 2. Coverage matrix by CyBOK Knowledge Area

The Part 3.1 domains (A–N) are mapped to CyBOK KAs using the actual `CYBOK_KA_INDEX` and `KA_KEYWORD_MAP` in source. Coverage below reflects what is actually indexed.

| # | CyBOK KA | KA title | Category | Part 3.1 domain(s) | Indexed chunks | Engine nodes | Domain topics | Coverage status | Evidence notes |
|---|----------|----------|----------|--------------------|----------------|--------------|---------------|-----------------|----------------|
| 1 | A1 | Risk Management & Governance | Human, Organisational & Regulatory | A (fundamentals), L (governance) | 105 | 4 | 0 | PARTIALLY COVERED | Nodes: cyber security fundamentals, CIA triad, risk management & governance, CyBOK overview. Chunks present. Deep risk-assessment/governance topics not represented as engine nodes. |
| 2 | A2 | Law & Regulation | Human, Organisational & Regulatory | L (compliance) | 379 | 1 | 0 | PARTIALLY COVERED | Single overview node only. No GDPR/Computer Misuse/CFAA engine nodes despite chunks existing in index. |
| 3 | A3 | Human Factors | Human, Organisational & Regulatory | A (fundamentals) | 82 | 2 | 0 | PARTIALLY COVERED | Nodes: Human Factors, Phishing (social engineering). Usable security/social engineering psychology covered at node level; chunks in index. |
| 4 | A4 | Privacy & Online Rights | Human, Organisational & Regulatory | N (privacy engineering) | 110 | 1 | 0 | PARTIALLY COVERED | Single overview node. Differential privacy, data minimization, anonymisation not engine nodes. |
| 5 | B5 | Malware & Attack Technologies | Attacks & Defences | A (fundamentals) | 86 | 2 | 1 | PARTIALLY COVERED | Nodes: Malware & Attack Technologies, Ransomware. Domain topic: LOLBAS. Trojan/rootkit/botnet not engine nodes. |
| 6 | B6 | Adversarial Behaviours | Attacks & Defences | A (fundamentals), M (AI threat modelling partial) | 104 | 2 | 0 | PARTIALLY COVERED | Nodes: Adversarial Behaviours & Threat Intelligence, Pass-the-Hash. MITRE ATT&CK/kill chain at node level. |
| 7 | B7 | Security Operations & Incident Management | Attacks & Defences | G (SOC operations) | 132 | 1 | 0 | PARTIALLY COVERED | Single overview node. SOC workflows, SIEM, EDR, alert triage not engine nodes (though cheat sheets cover Sysmon/Splunk event IDs). |
| 8 | B8 | Forensics | Attacks & Defences | H (digital forensics) | 111 | 1 | 0 | PARTIALLY COVERED | Single overview node. Chain of custody, disk/memory/network forensics not engine nodes (cheat sheet covers Volatility plugins). |
| 9 | C9 | Cryptography | Systems Security | E (cryptography) | 107 | 1 | 1 | PARTIALLY COVERED | Node: Cryptography. Domain topic: Password Hashing Standards (Argon2id/bcrypt). Symmetric/asymmetric/PKI not engine nodes. |
| 10 | C10 | Operating Systems & Virtualisation Security | Systems Security | D (OS security) | 145 | 1 | 0 | PARTIALLY COVERED | Single overview node. Linux/Windows hardening, permissions, auditing not engine nodes (cheat sheets cover Linux hardening + Windows event IDs). |
| 11 | C11 | Distributed Systems Security | Systems Security | F (cloud security partial) | 116 | 1 | 0 | PARTIALLY COVERED | Single overview node. Cloud IAM/containers/serverless not engine nodes. |
| 12 | C12 | Formal Methods for Security | Systems Security | J (software security partial) | 153 | 1 | 0 | PARTIALLY COVERED | Single overview node. Model checking/theorem proving not engine nodes. |
| 13 | C13 | Authentication, Authorisation & Accountability | Systems Security | K (IAM) | 106 | 2 | 2 | PARTIALLY COVERED | Nodes: Authentication, Authorisation & Accountability, Kerberoasting. Domain topics: Kerberoasting, DCSync. OAuth/OIDC/SAML/MFA/RBAC/ABAC not engine nodes. |
| 14 | D14 | Software Security | Software & Platform Security | I (vuln mgmt partial), J (software security) | 94 | 1 | 1 | PARTIALLY COVERED | Node: Software Security. Domain topic: CVSS vs EPSS vs KEV. Buffer overflow/memory safety/SAST/DAST not engine nodes. |
| 15 | D15 | Web & Mobile Security | Software & Platform Security | C (web app security) | 116 | 2 | 0 | PARTIALLY COVERED | Nodes: Web & Mobile Security, SQL Injection. XSS/CSRF/SSRF/API security/secure headers not engine nodes (cheat sheet covers OWASP Top 10 2021 mitigations). |
| 16 | D16 | Secure Software Lifecycle | Software & Platform Security | J (software security) | 216 | 1 | 0 | PARTIALLY COVERED | Single overview node. Secure SDLC, SBOM, SAST, DAST, SCA, supply chain not engine nodes. |
| 17 | E17 | Applied Cryptography | Infrastructure Security | E (cryptography) | 208 | 1 | 0 | PARTIALLY COVERED | Single overview node. TLS/PKI/X.509/HSM/key management not engine nodes. |
| 18 | E18 | Network Security | Infrastructure Security | B (network security) | 130 | 3 | 2 | PARTIALLY COVERED | Nodes: Zero Trust Architecture, Email Authentication (SPF/DKIM/DMARC), Network Security. Domain topics: DNS Tunneling, TLS Inspection. TCP/IP/OSI/DHCP/ARP/ICMP/SSH/VPN/IDS/IPS not engine nodes. |
| 19 | E19 | Hardware Security | Infrastructure Security | N (emerging/embedded) | 98 | 1 | 0 | PARTIALLY COVERED | Single overview node. TPM/side-chain/PUF not engine nodes. |
| 20 | E20 | Cyber-Physical Systems Security | Infrastructure Security | N (emerging/ICS/OT/IoT) | 129 | 2 | 0 | PARTIALLY COVERED | Nodes: Cyber-Physical Systems / ICS-SCADA Security, IT vs OT Security. IoT/mobile/blockchain/automotive not engine nodes. |
| 21 | E21 | Physical Layer & Telecommunications Security | Infrastructure Security | N (emerging/telecom) | 110 | 1 | 0 | PARTIALLY COVERED | Single overview node. 5G/LTE/RF/jamming not engine nodes. |

**Totals:** 21 of 21 KAs have indexed chunks and at least one engine node. Zero KAs are MISSING at the KA level. Zero KAs are comprehensively (VERIFIED at full topic level) covered. All 21 are PARTIALLY COVERED at the deep-topic level because the deterministic engine has only 32 nodes and the 6 domain files cover only 8 topics total.

---

## 3. Coverage by Part 3.1 domain (defensive topics)

| Domain | Representative topics | Coverage status | Where covered |
|--------|----------------------|-----------------|---------------|
| A. Security fundamentals (CIA, authN/authZ, controls, risk, threat, vuln, attack surface, architecture, threat modelling) | CIA triad (node), risk management (node), authentication/authorisation (node C13), threat modelling (STRIDE in B6 node keywords) | PARTIALLY COVERED | Engine nodes + index chunks; no dedicated attack-surface/threat-modelling node |
| B. Network security (TCP/IP, OSI, DNS, DHCP, ARP, ICMP, HTTP/HTTPS, TLS, SSH, VPN, firewall, IDS/IPS, segmentation, wireless, Zero Trust) | Zero Trust (node E18), DNS tunneling (domain topic), TLS inspection (domain topic) | PARTIALLY COVERED | E18 node + 2 domain topics; most protocol-level topics not engine nodes |
| C. Web application security (OWASP, XSS, injection, CSRF, SSRF, API security, secure cookies/headers, secure coding) | SQL injection (node D15) | PARTIALLY COVERED | D15 nodes (Web & Mobile Security, SQLi); OWASP Top 10 cheat sheet; XSS/CSRF/SSRF not engine nodes |
| D. Operating system security (Linux, Windows, permissions, hardening, auditing, patching, privilege mgmt) | None as engine nodes | PARTIALLY COVERED | C10 overview node only; cheat sheets cover Linux hardening + Windows/Sysmon event IDs |
| E. Cryptography (symmetric, asymmetric, hashing, signatures, certs, PKI, key mgmt, password hashing, failures) | Password hashing (domain topic C9) | PARTIALLY COVERED | C9 + E17 overview nodes; 1 domain topic |
| F. Cloud security (AWS/Azure/GCP, IAM, networking, storage, containers, K8s, serverless, shared responsibility) | AWS S3, Cloud IAM (domain topics under C11) | PARTIALLY COVERED | C11 overview node; 2 cloud domain topics; no Azure/GCP/K8s/serverless nodes |
| G. Security operations (SOC, SIEM, EDR, XDR, alert triage, monitoring, log analysis, threat intel, detection engineering) | None as engine nodes | PARTIALLY COVERED | B7 overview node only; cheat sheets cover Sysmon/Splunk/Sigma |
| H. Digital forensics (evidence preservation, chain of custody, disk/memory/network forensics, timeline, docs) | None as engine nodes | PARTIALLY COVERED | B8 overview node only; cheat sheet covers Volatility 3 plugins |
| I. Vulnerability management (CVE, CWE, CVSS, CPE, asset inventory, prioritization, patching, responsible disclosure) | CVSS/EPSS/KEV (domain topic D14) | PARTIALLY COVERED | D14 overview node; 1 domain topic; CVE catalog referenced by artifact analyzer |
| J. Software security (Secure SDLC, code review, dependency, SAST, DAST, SCA, SBOM, CI/CD) | None as engine nodes | PARTIALLY COVERED | D14 + D16 overview nodes only |
| K. Identity and access management (MFA, SSO, OAuth, OIDC, SAML, RBAC, ABAC, PAM) | Kerberoasting, DCSync (domain topics C13) | PARTIALLY COVERED | C13 nodes (AAA, Kerberoasting); 2 domain topics; MFA/SSO/OAuth/OIDC/SAML/RBAC/ABAC not engine nodes |
| L. Governance and compliance (ISO 27001, NIST, CIS, PCI DSS, privacy, audits, policies, DR) | None as engine nodes | PARTIALLY COVERED | A1 + A2 overview nodes only |
| M. AI security (LLM security, prompt injection, leakage, AI supply chain, secure RAG, model access controls, AI threat modelling) | None as engine nodes | MISSING (engine) / PARTIALLY COVERED (index) | No dedicated AI-security engine node; LLM security terms may match index chunks but no verified node |
| N. Emerging technologies (IoT, OT, ICS, mobile, blockchain, embedded, automotive, privacy engineering) | ICS-SCADA, IT vs OT (nodes E20) | PARTIALLY COVERED | E20 nodes (2); IoT/mobile/blockchain/automotive not engine nodes |

---

## 4. Retrieval coverage evidence (directly measured)

A spot check of the FTS5 index confirms that retrieved passages exist for representative terms across all 21 KAs (sample):

| Query term | KA | Chunks returned | Top relevance |
|------------|----|-----------------|---------------|
| risk management | A1 | present | verified via `tests/retrieval/test_retrieval_citation_21_kas.py` |
| cryptography | C9 | present | — |
| network security | E18 | present | — |
| sql injection | D15 | present | — |
| authentication | C13 | present | — |
| forensics | B8 | present | — |
| malware | B5 | present | — |

The per-KA retrieval/citation test suite (`tests/retrieval/test_retrieval_citation_21_kas.py`, 45 tests) verifies one retrieved and citation-checked source query per Knowledge Area (21/21 recorded pass). This confirms **retrieval reachability**, not topic-depth or answer correctness.

---

## 5. Missing topics (requirements review)

The following Part 3.1 topics have **no verified engine node and no verified domain topic** and should be treated as REQUIRES REVIEW or MISSING until indexed evidence is added:

- AI security (prompt injection, secure RAG, AI privacy, model access controls) — no CyBOK KA maps cleanly; not represented as a node
- OAuth 2.0 / OIDC / SAML / RBAC / ABAC / MFA / SSO / PAM (IAM) — not engine nodes
- GDPR / specific privacy regulations — not engine nodes
- ISO 27001 / NIST CSF / CIS Controls / PCI DSS — not engine nodes
- Azure / Google Cloud / Kubernetes / serverless — not engine nodes
- Linux / Windows hardening detail — not engine nodes
- XSS / CSRF / SSRF / API security / secure headers — not engine nodes
- SIEM / EDR / XDR / alert triage — not engine nodes
- IoT / mobile / blockchain / automotive security — not engine nodes
- 5G / LTE / RF / wireless security detail — not engine nodes

**Action:** Do not claim these as covered. They are recorded here as REQUIRES REVIEW / MISSING. Any future addition must be backed by indexed evidence with source metadata (title, version, license, page/section).

---

## 6. Citation verification

All 21 KAs have at least one chunk whose `(doc_key, page_number, ka_code)` citation is verifiable against `knowledge.db` via `CitationVerifier.verify_citation()`. The `tests/retrieval/test_retrieval_citation_21_kas.py` suite exercises this. Citation verification confirms **provenance of retrieved passages**, not correctness of generated answers.

---

## 7. Phase 02 verdict

**Knowledge readiness: PARTIALLY VERIFIED.**

- All 21 CyBOK KAs are indexed with chunks (VERIFIED at KA-reachability level).
- 3,990 chunks preserved; 1 CyBOK v1.2.0 document (OGL-3.0) verified present with metadata and SHA-256.
- 32 engine nodes map to all 21 KAs but provide only overview-level depth for most topics.
- Deep topic coverage across Part 3.1 domains A–N is PARTIALLY COVERED at best; AI security and several regulatory/cloud/IAM topics are MISSING from the deterministic engine.
- No chunk count is presented as proof of comprehensive knowledge.

**PHASE 02 — VERIFIED (with partial-coverage caveat documented above).** Evidence: `knowledge.db` directly queried; `nodes.json` directly read; metadata read; coverage matrix recorded in this document.

Proceeding to Phase P3 — RAG & Retrieval Improvement (Part 4).
