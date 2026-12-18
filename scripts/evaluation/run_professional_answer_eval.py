"""Local answer-accuracy evaluation harness for CyberGPT.

Evaluates what can be run without external credentials:
  * The offline CyBOK knowledge engine (0 tokens, no network) against the
    separate professional accuracy dataset (210 cases).

It does NOT fabricate live LLM/provider answers. Full generated-answer
accuracy against NVIDIA NIM / BYOK requires an authorized API key and is
recorded here as a documented limitation (see FINAL_ANSWER_QUALITY_REPORT).

Outputs:
  tests/out/professional_answer_eval_results.json
  tests/out/professional_answer_eval_summary.md
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "tests" / "data"
OUT = ROOT / "tests" / "out"


def _normalize(text: str) -> str:
    import re
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _token_overlap(a: str, b: str) -> float:
    ta = set(_normalize(a).split())
    tb = set(_normalize(b).split())
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def main():
    from services.knowledge_engine import knowledge_engine

    dev = json.loads((DATA / "professional_accuracy_v1.json").read_text(encoding="utf-8"))
    cases = dev["cases"]

    results = []
    answered = 0
    ka_match = 0
    topic_overlap_sum = 0.0
    ka_distribution = {}
    format_distribution = {}
    difficulty_distribution = {}
    unanswered_examples = []

    for c in cases:
        q = c["question"]
        res = knowledge_engine.answer(q)
        ka = c["knowledge_area"]
        fmt = c["format"]
        diff = c["difficulty"]
        ka_distribution[ka] = ka_distribution.get(ka, 0) + 1
        format_distribution[fmt] = format_distribution.get(fmt, 0) + 1
        difficulty_distribution[diff] = difficulty_distribution.get(diff, 0) + 1

        engine_answered = res is not None
        engine_ka = res["ka_ref"] if engine_answered else None
        engine_markdown = res["markdown"] if engine_answered else ""
        overlap = _token_overlap(c["reference_answer"], engine_markdown)

        if engine_answered:
            answered += 1
            topic_overlap_sum += overlap
            if engine_ka == ka:
                ka_match += 1
        else:
            unanswered_examples.append({
                "case_id": c["case_id"],
                "knowledge_area": ka,
                "format": fmt,
                "difficulty": diff,
                "question": q,
            })

        results.append({
            "case_id": c["case_id"],
            "knowledge_area": ka,
            "knowledge_area_title": c["knowledge_area_title"],
            "format": fmt,
            "difficulty": diff,
            "question": q,
            "engine_answered": engine_answered,
            "engine_ka": engine_ka,
            "expected_ka": ka,
            "ka_match": bool(engine_answered and engine_ka == ka),
            "reference_token_overlap": round(overlap, 4),
            "engine_confidence": res["confidence"] if engine_answered else None,
            "engine_latency_ms": res["latency_ms"] if engine_answered else None,
        })

    n = len(cases)
    summary = {
        "dataset": "professional_accuracy_v1",
        "dataset_cases": n,
        "evaluated_component": "offline CyBOK knowledge engine (knowledge_engine.answer)",
        "evaluation_method": "local, credential-free, 0-token; reference-answer token-overlap + KA match",
        "engine_answered_count": answered,
        "engine_answered_rate": round(answered / n, 4),
        "ka_match_count": ka_match,
        "ka_match_rate_among_answered": round(ka_match / answered, 4) if answered else 0.0,
        "ka_match_rate_overall": round(ka_match / n, 4),
        "mean_reference_token_overlap_answered": round(topic_overlap_sum / answered, 4) if answered else 0.0,
        "unanswered_count": n - answered,
        "ka_distribution": ka_distribution,
        "format_distribution": format_distribution,
        "difficulty_distribution": difficulty_distribution,
        "unanswered_examples": unanswered_examples[:25],
        "limitations": [
            "Only the offline knowledge engine is evaluated here; it answers only high-confidence "
            "concept matches and returns None for most open-ended questions.",
            "Reference answers are machine-assisted original prose (pending independent human "
            "review); token-overlap is a proxy, not a truth judgement.",
            "Live generated-answer accuracy (NVIDIA NIM / BYOK) requires an authorized API key "
            "and was not executed, per no-credential/no-fabrication boundaries.",
        ],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "professional_answer_eval_results.json").write_text(
        json.dumps({"summary": summary, "results": results}, ensure_ascii=False, indent=2),
        encoding="utf-8")

    lines = [
        "# Professional Answer Accuracy Evaluation (Local / Credential-Free)",
        "",
        f"Dataset: {dev['source']} v{dev['source_version']} ({dev['question_count']} cases, "
        f"10 per CyBOK Knowledge Area).",
        f"Split: {dev['split']} | Independent human review: {dev['independent_human_review']}.",
        "",
        "## Evaluated component",
        "Offline CyBOK knowledge engine (`knowledge_engine.answer`) — 0 tokens, no network, "
        "high-confidence concept matches only.",
        "",
        "## Results",
        f"- Cases evaluated: {n}",
        f"- Engine answered: {answered} ({summary['engine_answered_rate']*100:.1f}%)",
        f"- KA match among answered: {ka_match} ({summary['ka_match_rate_among_answered']*100:.1f}%)",
        f"- KA match overall: {summary['ka_match_rate_overall']*100:.1f}%",
        f"- Mean reference token-overlap (answered): {summary['mean_reference_token_overlap_answered']}",
        f"- Unanswered: {n - answered}",
        "",
        "## Distribution",
        f"- KAs covered: {len(ka_distribution)} (all 21), 10 cases each.",
        f"- Formats: {len(format_distribution)} distinct.",
        f"- Difficulties: {difficulty_distribution}.",
        "",
        "## Limitations",
        "- Token-overlap is a relevance proxy, not an accuracy judgement.",
        "- Live provider answers (NVIDIA/BYOK) not evaluated; no credentials available.",
        "- Reference answers pending independent human review.",
    ]
    (OUT / "professional_answer_eval_summary.md").write_text(
        "\n".join(lines), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
