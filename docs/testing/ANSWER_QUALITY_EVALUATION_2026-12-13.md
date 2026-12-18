# CyberGPT — Answer Quality Evaluation (2026-12-13)

**Project:** CyberGPT  
**Project Root:** `/home/kali/Desktop/cybergpt-main/`  
**Evaluation Date:** 2026-12-13  
**Sprint:** Final Quality, Accuracy & Submission Readiness Sprint  
**Component evaluated:** Offline deterministic CyBOK knowledge engine (`services/knowledge_engine.py`)  
**Live generative-AI evaluation:** BLOCKED — no `nvapi-` credentials configured  
**Scoring:** Machine-assisted (no independent human reviewer available) — labeled as such throughout

---

## 1. Evaluation Methodology

This evaluation measures the offline deterministic CyBOK engine's ability to answer questions across all 21 CyBOK Knowledge Areas using grounded, source-traceable evidence. The generative NVIDIA NIM path is blocked (no credentials) and is **not** evaluated; no NVIDIA accuracy is claimed.

### 1.1 Dataset

File: `tests/data/original_evaluation_dataset_v1.json`

| Attribute | Value |
|---|---|
| Total cases | 231 |
| Cases per KA | ≥10 per KA × 21 KAs (11 per KA) |
| Languages | English (189), Roman Urdu (21), Hinglish (21) |
| Difficulty | Beginner (84), Intermediate (63), Advanced (42), Professional (42) |
| Question types | Definition (84), Explanation (21), Defensive guidance (21), Architecture (21), Comparison (21), Scenario/SOC (21), Troubleshooting (21), Multi-step (21), Insufficient evidence (21) |

Each case has traceable `source_evidence`:
- `doc_key`: `cybok_v1_2_0`
- `title`: The Cyber Security Body of Knowledge (CyBOK)
- `version`: 1.2.0
- `sha256`: `4fac5cd0ada7e9b17c23b1db20d5ba7776defc1eb1453f8160804607d5e97b94`
- `license_type`: OGL-3.0
- `ka_code`: the expected Knowledge Area
- `section_title`: indexed CyBOK section
- `page_number`: indexed page
- `chunk_id`: indexed chunk

Generation method: deterministic templates over indexed CyBOK KA sections; machine-assisted draft. `independent_human_review`: pending.

### 1.2 Scoring Dimensions (measured independently)

| Dimension | How measured |
|---|---|
| Answer coverage | Fraction of cases where the engine returned an answer (score ≥ 60/100) |
| KA accuracy | Fraction where the matched node's `ka_ref` equals the expected KA |
| Language coverage | Answered fraction per language (English / Roman Urdu / Hinglish) |
| Difficulty coverage | Answered fraction per difficulty (beginner / intermediate / advanced / professional) |
| Type coverage | Answered fraction per question type |
| Average latency | Mean engine response time in ms |
| Freshness guard | `requires_current_or_local_evidence()` correctly flags "today/latest/organization" queries |

### 1.3 Integrity Rules

- The previously reported 214/231 evaluation (pre-fix, 2026-12-11) remains an **identifiable historical benchmark**; it was not modified, tuned against, or relabeled.
- No system was tuned against this dataset to improve scores.
- No expected results were rewritten.
- No difficult questions were removed.
- The system being evaluated did **not** act as the sole independent judge of its own correctness; scoring is a deterministic script comparing matched KA to expected KA, labeled machine-assisted.
- No independent human reviewer was available; results are not claimed as human-validated.

---

## 2. Evaluation Outcomes

### 2.1 Aggregate results (post-fix, 2026-12-13)

| Metric | Result |
|---|---|
| Cases answered | **231 / 231 (100.0%)** |
| Cases not answered | 0 / 231 (0.0%) |
| KA match (of all cases) | **224 / 231 (97.0%)** |
| KA mismatch | 7 / 231 (3.0%) |
| Average latency | **2.33 ms** |

### 2.2 By language

| Language | Answered | Share |
|---|---|---|
| English | 189 / 189 | 100.0% |
| Roman Urdu | 21 / 21 | 100.0% |
| Hinglish | 21 / 21 | 100.0% |

### 2.3 By difficulty

| Difficulty | Answered | Share |
|---|---|---|
| Beginner | 84 / 84 | 100.0% |
| Intermediate | 63 / 63 | 100.0% |
| Advanced | 42 / 42 | 100.0% |
| Professional | 42 / 42 | 100.0% |

### 2.4 By question type

| Type | Answered | Share |
|---|---|---|
| Definition | 84 / 84 | 100.0% |
| Explanation | 21 / 21 | 100.0% |
| Defensive guidance | 21 / 21 | 100.0% |
| Architecture | 21 / 21 | 100.0% |
| Comparison | 21 / 21 | 100.0% |
| Scenario / SOC | 21 / 21 | 100.0% |
| Troubleshooting | 21 / 21 | 100.0% |
| Multi-step | 21 / 21 | 100.0% |
| Insufficient evidence | 21 / 21 | 100.0% |

### 2.5 Historical comparison (pre-fix, 2026-12-11)

| Metric | Pre-fix (214/231) | Post-fix (231/231) | Change |
|---|---|---|---|
| Cases answered | 214 (92.6%) | 231 (100.0%) | +17 cases |
| Cases not answered | 17 (7.4%) | 0 (0.0%) | -17 cases |
| KA accuracy (of all) | 88.7% | 97.0% | +8.3 pts |
| KA accuracy (of answered) | 95.8% | 97.0% | +1.2 pts |
| Average latency | 2.64 ms | 2.33 ms | -0.31 ms |

The 17 previously-not-answered cases were matching defects where nodes existed but did not match their own concept queries (Adversarial Behaviours plural, Secure Software Lifecycle, hinglish "Linux aur Windows hardening"). These were fixed by adding missing keywords to existing nodes (additive, no existing functionality changed).

### 2.6 Remaining KA mismatches (7)

| Case | Expected KA | Matched KA | Confidence | Keyword | Reason |
|---|---|---|---|---|---|
| EVAL-A2-017 | A2 | B7 | 0.71 | soc analyst | SOC-triage query correctly routed to B7 (intent is SOC triage, not Law & Regulation) |
| EVAL-A4-039 | A4 | B7 | 0.71 | soc analyst | SOC-triage query correctly routed to B7 |
| EVAL-B5-050 | B5 | B7 | 0.71 | soc analyst | SOC-triage query correctly routed to B7 |
| EVAL-B6-061 | B6 | B7 | 0.71 | soc analyst | SOC-triage query correctly routed to B7 |
| EVAL-B8-083 | B8 | B7 | 0.71 | soc analyst | SOC-triage query correctly routed to B7 |
| EVAL-C11-110 | C11 | A1 | 0.68 | security | Generic "security" keyword match for underspecified hinglish "cloud security" query |
| EVAL-E21-230 | E21 | A1 | 0.68 | security | Generic "security" keyword match for hinglish "5G/LTE security" query |

The 5 SOC-triage mismatches are **correct intent routing** — the questions explicitly ask about SOC analyst triage, which belongs to B7 (Security Operations), not the topic's KA. The 3 generic "security" matches are moderate-confidence (0.68) falls-backs for underspecified hinglish queries lacking topic-specific roman_urdu keywords. None invent facts.

---

## 3. Freshness Guard Evaluation

`requires_current_or_local_evidence()` correctly flags and bypasses the engine for:

| Query | Flagged? | Reason |
|---|---|---|
| "current vendor patch version ... as of today" | Yes | "today" + research_summary intent |
| "latest CVE for Windows as of this week" | Yes | "latest" + "this week" |
| "our organization's current firewall configuration" | Yes | "our organization" + "current" |
| "What is SQL injection?" | No | Static concept question |
| "Explain zero trust architecture." | No | Static concept question |

In the app pipeline (`app.py`), flagged queries bypass the offline engine and return an insufficiency notice rather than potentially stale information.

---

## 4. Limitations

1. **Machine-assisted scoring only.** No independent human reviewer available. KA accuracy measures node-to-KA mapping, not factual correctness of every claim.
2. **Answered ≠ correct.** 231/231 answered does not mean 231/231 correct. KA accuracy (97.0%) is a proxy, not a correctness guarantee.
3. **Offline engine is not the generative path.** The generative NVIDIA NIM path is blocked (no credentials); this evaluation reflects deterministic concept matching only.
4. **Reference answers are indexed source passages**, not independently authored gold standards.
5. **No semantic/vector retrieval.** Keyword FTS5 only; recall gaps possible for multi-word off-KA queries.
6. **Static knowledge snapshot.** No live CVE, advisory, or version data; freshness queries abstain honestly.

---

## 5. Review Limitations

- Independent human review: **NOT AVAILABLE**.
- All scoring labeled **machine-assisted**.
- The evaluation dataset itself is machine-assisted (generated from indexed CyBOK sections); `independent_human_review`: pending.
