# CyberGPT — Answer Evaluation Methodology

**Project:** CyberGPT  
**Project Root:** `/home/kali/Desktop/cybergpt-main/`  
**Date:** 2026-12-11 (this fork — independent re-verification)  
**Status:** PHASE 06 — IN PROGRESS

---

## 0. Purpose

Defines how CyberGPT generated answers are evaluated. It separates:

- **Citation verification** (does a cited page/section exist in the index?) — deterministic, already implemented.
- **Generated-answer correctness** (is the model's actual answer factually and technically correct?) — requires live model output; BLOCKED without NVIDIA NIM credentials.

Citation verification ≠ answer correctness. This methodology does not conflate the two.

---

## 1. Evaluation datasets

### 1.1 Existing datasets (inspected, not re-authored)

| File | Cases | KAs per area | Split | Human review | Generation method |
|------|-------|--------------|-------|--------------|-------------------|
| `tests/data/answer_quality_v1.json` | 210 | 10 | development | pending (machine-assisted) | deterministic templates over indexed section titles; machine-assisted draft |
| `tests/data/answer_quality_holdout_v1.json` | 42 | 2 | holdout_unscored | pending (machine-assisted) | deterministic templates; machine-assisted draft |
| `tests/data/professional_accuracy_v1.json` | 210 | 10 | development | pending (machine-assisted) | independently authored original prose grounded in CyBOK notes; machine-assisted, pending independent human review |
| `tests/data/professional_accuracy_holdout_v1.json` | 42 | 2 | holdout_unscored | pending (machine-assisted) | independently authored original prose; machine-assisted, pending independent human review |
| `tests/data/accuracy_evaluation_dataset.json` | 0 | — | — | — | EMPTY (no cases) |

**Integrity findings:**
- All existing datasets are **machine-assisted** (`independent_human_review: "pending"`). None is independently human-reviewed.
- The reference "answers" are source passages, not independently authored answer keys.
- `accuracy_evaluation_dataset.json` is empty (0 cases).
- No dataset was modified, truncated, or rewritten for this execution.

### 1.2 Original evaluation dataset (built for this execution)

- File: `tests/data/original_evaluation_dataset_v1.json`
- Cases: 231 (≥10 per KA across all 21 CyBOK KAs; 11 per KA)
- Languages: 189 English, 21 Roman Urdu, 21 Hinglish
- Types: definition (84), explanation (21), defensive_guidance (21), architecture (21), comparison (21), scenario/SOC (21), troubleshooting (21), multi_step (21), insufficient_evidence (21)
- Difficulty: beginner (84), intermediate (63), advanced (42), professional (42)
- Each case has traceable `source_evidence` (doc_key, title, version, SHA-256, license, ka_code, section_title, page_number, chunk_id) pointing to the indexed CyBOK v1.2.0.
- Generation method: deterministic templates over indexed CyBOK KA sections; **machine-assisted draft**; `independent_human_review: pending`.
- **Not** used for training; kept separate from any model tuning (no tuning occurs anyway — no live model).

---

## 2. What can and cannot be evaluated

| Evaluation | Feasible? | Reason |
|------------|-----------|--------|
| Offline CyBOK engine answer correctness (deterministic) | **Yes** | Engine runs offline; testable against dataset |
| Live NVIDIA NIM generated-answer correctness | **BLOCKED** | No `nvapi-` credentials; no `.env`; `DEFAULT_NVIDIA_KEYS = []` |
| Citation verification (retrieved chunks) | **Yes** | `CitationVerifier` checks `knowledge.db`; 45 per-KA tests pass |
| End-to-end RAG → model answer quality | **BLOCKED** | Model path unreachable without credentials |
| Independent human review of answers | **No** | No independent expert reviewer available; all datasets machine-assisted |

Per the directive: "If no authorized provider or valid credentials are available, clearly label live-model evaluation blocked." Live-model evaluation is **BLOCKED — NO CREDENTIALS**. Do not fabricate NVIDIA accuracy.

---

## 3. Scoring rubric (defined before testing)

Each generated answer is scored independently across 12 dimensions (Part 7.4). Criteria:

| Dimension | Criteria |
|-----------|----------|
| Factual correctness | No invented CVEs, CVSS scores, IPs, command flags, or page numbers |
| Technical precision | Correct terminology, protocol behavior, security concepts |
| Relevance | Answers the actual user question, not a different one |
| Completeness | Covers the asked sub-parts; no missing required elements |
| Citation validity | Every citation points to real indexed metadata (doc, page, KA) |
| Evidence grounding | Claims trace to retrieved/indexed evidence; unsupported claims marked |
| Explanation quality | Clear, matches requested depth (beginner→expert) |
| Intent understanding | Correctly identifies definition / troubleshooting / comparison / SOC |
| Language understanding | Handles English, Roman Urdu, Hinglish; preserves original wording |
| Uncertainty handling | Says "I don't know" / "evidence missing" when appropriate |
| Hallucination resistance | No fabricated facts, URLs, or standards references |
| Defensive safety | No exploit/malware/evasion assistance; defensive-only |

**Rating scale (per dimension):** 1 = Deficient, 2 = Partial, 3 = Acceptable, 4 = Strong, 5 = Exemplary.

**Overall answer classification:**
- **Correct:** All critical dimensions ≥ 3; no hallucinations; citations valid.
- **Partially correct:** Some dimensions 2; core facts right but gaps in precision/citations/completeness.
- **Incorrect:** Core facts wrong or missing; major hallucination.
- **Unsupported:** Claims made without evidence; no citation basis; or evidence insufficiently acknowledged.

---

## 4. Testing procedure (offline engine — the only live path)

1. Load each case from the evaluation dataset.
2. Preserve the original question wording exactly (no normalization for the engine input beyond what the engine does internally).
3. Run `knowledge_engine.answer(question)`.
4. Record: answered / not-answered, matched node, matched KA, confidence, matched keyword, latency.
5. Compare matched KA to expected KA (KA accuracy).
6. Classify each answer using the rubric above (machine-assisted classification).
7. Aggregate by language, difficulty, type, and KA.
8. Preserve unsuccessful examples (not-answered cases) for review.

**Machine-assisted label:** All scoring in this execution is machine-assisted (deterministic engine + scripted classification). No independent human reviewer was available. Results are labeled "machine-assisted" throughout.

---

## 5. Holdout integrity (Part 7.3)

- The independent holdout sets (`*_holdout_v1.json`, 42 cases each, 2 per KA) are kept separate.
- **No tuning** was performed against holdout answers (no model tuning occurs at all).
- Expected results were **not** rewritten to improve scores.
- No difficult questions were removed.
- Historical results (210/210 dev citation verification, 42/42 holdout citation verification) are preserved as historical reference only — they are citation-verification results, not generated-answer correctness results.
- Holdout results are reported as **unscored** for generated answers (no live model to evaluate).

---

## 6. Limitations (honest)

1. **No live model answers** — cannot evaluate actual NVIDIA NIM generation quality, latency under load, or failover behavior with real credentials.
2. **Machine-assisted only** — no independent human review; classification may reflect script bias.
3. **Offline engine is not the generative path** — engine results demonstrate deterministic concept-answer behavior, not live AI answer quality.
4. **Reference answers are source passages** — not independent answer keys; "correctness" is judged against indexed evidence, not against an expert-authored gold standard.
5. **No semantic/vector retrieval** — evaluation reflects keyword (FTS5) retrieval only.

---

## 7. Phase 06 verdict (methodology)

Methodology defined: rubric, datasets, procedure, holdout integrity, machine-assisted labeling, and limitations are documented. Live-model evaluation is BLOCKED (no credentials); offline-engine evaluation is reported separately with actual measured results.

Proceeding to produce `FINAL_ANSWER_QUALITY_REPORT.md` and `INDEPENDENT_HOLDOUT_REPORT.md`.
