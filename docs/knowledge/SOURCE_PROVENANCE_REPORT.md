# CyberGPT — Source Provenance Report

**Project:** CyberGPT  
**Project Root:** `/home/kali/Desktop/cybergpt-main/`  
**Audit Date:** 2026-12-11 (this fork — independent re-verification)  
**Status:** PHASE 02 — VERIFIED

---

## 0. Method

This report documents the provenance of every source actually used or claimed by CyberGPT, based on direct inspection of files and metadata. No source is claimed as indexed unless its actual content and metadata are available on disk. Respect copyright and licensing: no unauthorized copyrighted books are downloaded or claimed.

---

## 1. Primary indexed source — CyBOK v1.2.0

| Field | Value |
|-------|-------|
| Document key | `cybok_v1_2_0` |
| Title | The Cyber Security Body of Knowledge (CyBOK) |
| Version | 1.2.0 |
| SHA-256 | `4fac5cd0ada7e9b17c23b1db20d5ba7776defc1eb1453f8160804607d5e97b94` |
| License | OGL-3.0 (Open Government Licence v3.0) |
| Attribution | CyBOK Version 1.2.0 © Crown Copyright, The National Cyber Security Centre 2026, licensed under the Open Government Licence |
| File present | `knowledge_sources/licensed/CyBOK_v1.2.0.pdf` (7,135,646 bytes) |
| Relative path | `knowledge_sources/licensed/CyBOK_v1.2.0.pdf` |
| Page count | 1,115 |
| Extracted pages | 1,092 |
| Empty/scanned pages | 23 flagged and visually reviewed |
| Total chunks indexed | 3,990 |
| Knowledge areas | 21 of 21 |
| Sections | 515 |
| Processed at | 2026-11-30T16:17:14.544620+00:00 |
| PDF metadata CreationDate | D:20260918082331Z (2026-09-18) |
| PDF metadata ModDate | D:20260921081011Z (2026-09-21) |
| PDF authors | Awais Rashid, Howard Chivers, Yulia Cherdantseva, George Danezis, Emil Lupu, Andrew Martin, Steve Schneider |
| Is restricted | No |
| License type in DB | OGL-3.0 |

**Verified:** The licensed PDF is present on disk; its SHA-256 matches the metadata; all 3,990 chunks derive from it; all 21 KAs have chunks. This is the authoritative knowledge source for the offline index.

**Caveat:** The CyBOK v1.2.0 PDF creation date (2026-09-18) is after the stated NCSC copyright year context in some metadata; treat version/date metadata as extracted from the PDF itself, not independently re-confirmed against cybok.org (no live research performed for this report).

---

## 2. Embedded concept ontology (knowledge engine)

| Field | Value |
|-------|-------|
| Ontology ID | `cybergpt_embedded_concept_ontology` |
| Declared ontology version | 1.1.0 |
| Engine identifier | `cybok-engine-v1.1.0` |
| Nodes file | `data/knowledge/cybok/nodes.json` |
| Node count | 32 |
| KA coverage | 21 of 21 (at least one node each) |
| Original v1.1.0 source artifact available | No |
| Node-by-node content validation against v1.1 | Not possible (original v1.1 source and node-level citations unavailable) |
| Per-node source citations | No |
| Taxonomy alignment | Aligned to CyBOK v1.2.0 where confirmed (KA index in `CYBOK_KA_INDEX` and `cybok_index.json`) |
| Verified terminology correction | E20 corrected from "Cyber-Physical Systems (CPS) / ICS-SCADA" to "Cyber-Physical Systems Security" (v1.2.0 official title) |
| Engine version label retained | Yes (`cybok_version` 1.1.0 / `taxonomy_version` 1.2.0 reported separately in `stats()`) |

**Limitation:** The 32 embedded concepts map to all 21 KAs but do **not** establish complete topic coverage in any area. Node content cannot be certified node-by-node against any CyBOK edition because the original v1.1 source artifact is unavailable. No node content or existing database record was modified or relabeled in this execution.

---

## 3. Defensive domain topic files (6 files, 8 topics)

| File | Domain | CyBOK KA | Topics | License/attribution |
|------|--------|----------|--------|---------------------|
| `data/knowledge/domains/cloud_security.json` | Cloud Security | C11 | AWS S3 Bucket Security; Cloud IAM Least Privilege | Internal defensive content (no external citation claimed) |
| `data/knowledge/domains/cryptography.json` | Cryptography | C9 | Password Hashing Standards (Argon2id/bcrypt) | Internal defensive content |
| `data/knowledge/domains/endpoint_security.json` | Endpoint Security | B5 | Living-off-the-Land Binaries (LOLBAS) | Internal defensive content |
| `data/knowledge/domains/identity_access.json` | Identity & Access Management | C13 | Kerberoasting; DCSync Attack | Internal defensive content |
| `data/knowledge/domains/network_security.json` | Network Security | E18 | DNS Tunneling; TLS Inspection & Decryption | Internal defensive content |
| `data/knowledge/domains/vulnerability_management.json` | Vulnerability Management | D14 | CVSS vs EPSS vs KEV | Internal defensive content |

**Total:** 6 domain files, 8 defensive topics. These are internal, synthetic defensive explanations (no external copyrighted excerpts claimed).

---

## 4. Frameworks and references

| File | Content | Source claim |
|------|---------|--------------|
| `data/knowledge/frameworks/mitre_attack.json` | MITRE ATT&CK mappings | Internal framework reference (version not independently verified) |
| `data/knowledge/frameworks/nist_incident_response.json` | NIST incident response | Internal framework reference (version not independently verified) |
| `data/knowledge/frameworks/owasp_top10.json` | OWASP Top 10 (2021) | Referenced in cheat sheets; framework file present |
| `data/knowledge/references/glossary.json` | Glossary | Internal reference |
| `data/knowledge/references/cve_catalog.json` | CVE catalog (offline) | Used by artifact analyzer + answer validator for CVE verification; source not independently verified |
| `data/knowledge/references/event_ids.json` | Windows/Sysmon event IDs | Internal reference used by cheat sheets |

**Note:** Framework/reference files are internal compilations. Where an external standard (MITRE, NIST, OWASP, CVE) is referenced, the version is not independently verified against the issuing body in this report. Treat as internal reference, not authoritative live citation.

---

## 5. Notes directory (21 KA notes)

| File count | 21 note pairs (.md + .json) |
|------------|------------------------------|
| Coverage | One note per CyBOK KA (A1–E21) |
| Status | `restricted_sev3_notes_framework.json` present but explicitly blank/unverified (Security Engineering, Third Edition PDF not available) |

**Gap:** `knowledge_sources/restricted/SEv3.pdf` (Security Engineering, Third Edition) is **not present locally**. The restricted notes framework is intentionally left blank and unverified. No content from it is claimed or incorporated.

---

## 6. Licensing summary

| Source | License | Restricted? | Verbatum text exposed? |
|--------|---------|-------------|------------------------|
| CyBOK v1.2.0 PDF | OGL-3.0 | No | Restricted-chunk handling: structural pointer only, no verbatim excerpt |
| Domain topic files | Internal (defensive) | No | N/A (short defensive explanations) |
| Framework/reference files | Internal | No | N/A |
| Security Engineering notes | — (not available) | N/A | Blank; nothing stored |

---

## 7. Phase 02 verdict

**Source provenance: VERIFIED for CyBOK v1.2.0 (primary indexed source).**

- The licensed CyBOK v1.2.0 PDF is present with matching SHA-256, OGL-3.0 license, and full metadata.
- 3,990 chunks derive from it; all 21 KAs represented.
- 32 engine nodes are an unvalidated embedded ontology (v1.1.0 label, v1.2.0 taxonomy alignment where confirmed); content not node-by-node certified.
- 8 defensive domain topics are internal synthetic content.
- Security Engineering, Third Edition is NOT available; its notes framework is blank and unverified; nothing claimed.

---

## 8. Source freshness (Part 11)

| Attribute | Value |
|-----------|-------|
| Knowledge type | Static snapshot (CyBOK v1.2.0), not live threat intelligence |
| PDF CreationDate | D:20260918082331Z (2026-09-18) |
| PDF ModDate | D:20260921081011Z (2026-09-21) |
| Indexed / processed at | 2026-11-30T16:17:14.544620+00:00 |
| Live research capability in app | None (no web search, no CVE feed, no advisory ingestion) |
| Time-sensitive data covered | None current — no live CVE, advisory, software-version, or severity data |
| Freshness handling | `requires_current_or_local_evidence()` (query_understanding.py) flags "today/latest/our organization/our network/in production here" queries; these bypass the offline engine and receive an insufficiency notice rather than stale data presented as current |
| Stale-data guard | System prompt rule 7 instructs the model to say when local evidence is missing or may be stale; never imply the corpus covers current events |

**Verdict:** All knowledge is a static snapshot dated 2026-09 (PDF) / 2026-11-30 (indexing). No time-sensitive security data (CVE, advisories, versions, severity) is current. Freshness queries are explicitly flaged and never answered with stale data presented as live. No live research is integrated into the application.

**PHASE 02 (provenance + freshness) — VERIFIED.**

Proceeding to Phase P11 — Code Generation & Troubleshooting Quality (Part 12).
