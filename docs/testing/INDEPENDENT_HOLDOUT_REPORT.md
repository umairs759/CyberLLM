# CyberGPT — Independent Holdout Report

**Project:** CyberGPT  
**Project Root:** `/home/kali/Desktop/cybergpt-main/`  
**Date:** 2026-12-11 (this fork — independent re-verification)  
**Status:** PHASE 06 — IN PROGRESS

---

## 0. Purpose

Documents the independent holdout datasets, their integrity, and their evaluation status. Per Part 7.3: the holdout is kept separate, never tuned against, never rewritten, and never pruned.

---

## 1. Holdout datasets (inspected, unchanged)

| File | Cases | KAs per area | Split | Human review | Generation method |
|------|-------|--------------|-------|--------------|-------------------|
| `tests/data/answer_quality_holdout_v1.json` | 42 | 2 | holdout_unscored | pending (machine-assisted) | deterministic templates; machine-assisted draft |
| `tests/data/professional_accuracy_holdout_v1.json` | 42 | 2 | holdout_unscored | pending (machine-assisted) | independently authored original prose; machine-assisted, pending independent human review |

Each holdout covers all 21 CyBOK KAs (2 cases each). Advanced/professional weighted (answer_quality_holdout); mixed difficulty (professional_accuracy_holdout).

---

## 2. Holdout integrity safeguards (enforced)

| Safeguard | Status |
|-----------|--------|
| Holdout kept separate from development data | Enforced (separate files) |
| No tuning against holdout answers | Enforced (no model tuning occurs) |
| Expected results not rewritten | Enforced (files unmodified) |
| No difficult questions removed | Enforced (42 cases intact) |
| Historical citation-verification results preserved | 42/42 recorded historically (citation verification, not answer correctness) |

No modifications were made to either holdout file in this execution.

---

## 3. Evaluation status

| Evaluation | Status | Reason |
|------------|--------|--------|
| Generated-answer correctness on holdout | **BLOCKED / UNSCORED** | No `nvapi-` credentials; live NVIDIA NIM unreachable |
| Citation verification on holdout | **Historical: 42/42** | Recorded historically; citation verification ≠ answer correctness |
| Offline engine on holdout | Not run (holdout reserved) | Holdout kept independent; not used for engine scoring |

The holdout is **unscored for generated answers**. No model-generated answers exist to score (blocked). No engine run was performed against the holdout to preserve its independence.

---

## 4. Historical results (reference only, preserved unmodified)

| Metric | Historical value | Nature |
|--------|------------------|--------|
| Dev citation verification | 210/210 | Citation verification, not answer correctness |
| Holdout citation verification | 42/42 | Citation verification, not answer correctness |

These are **historical** results from the prior execution. They are preserved as reference. They do **not** prove live generative-answer accuracy (a retrieval citation test does not prove a generated answer is correct).

---

## 5. Machine-assisted labeling

All datasets in this project (including holdouts) carry `independent_human_review: "pending"`. None is independently human-reviewed. Any evaluation derived from them is labeled **machine-assisted**, never "independent human review."

---

## 6. Phase 06 verdict

**Independent holdout: PRESERVED, UNTOUCHED, UNSCORED.**

- 84 holdout cases (42 + 42) across all 21 KAs kept separate.
- No tuning, rewriting, or pruning.
- Generated-answer evaluation blocked (no credentials).
- Results labeled machine-assisted; no independent human review available.

Proceeding to Phase P7 — Natural Language & Conversation Understanding (Part 8).
