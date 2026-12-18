"""Evaluate local retrieval and offline ontology behavior without provider calls."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import resource
import statistics
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    sys.path.insert(0, str(ROOT))
    # Do not transmit prompts or credentials to an external provider.
    os.environ.pop("NVIDIA_API_KEY", None)
    os.environ.pop("NVIDIA_API_KEYS", None)
    from services.knowledge_engine import knowledge_engine
    from services.query_understanding import (
        understand_query,
        requires_current_or_local_evidence,
        knowledge_answer_matches_hints,
    )
    from services.retrieval.retriever import KnowledgeRetriever
    from services.verification.citation_verifier import CitationVerifier

    dataset = json.loads((ROOT / "tests/data/answer_quality_v1.json").read_text(encoding="utf-8"))
    retriever = KnowledgeRetriever()
    verifier = CitationVerifier()
    per_ka: dict[str, dict] = defaultdict(lambda: {
        "cases": 0, "expected_ka_hit_top5": 0, "expected_ka_at_rank1": 0,
        "retrieval_returned": 0, "all_returned_citations_valid": 0,
        "offline_ontology_answered": 0, "offline_answer_ka_match": 0,
        "current_or_local_cases": 0, "current_cases_blocked_from_static_answer": 0,
    })
    results = []
    started = time.perf_counter()
    for case in dataset["cases"]:
        query = case["question"]
        area = case["knowledge_area"]
        understanding = understand_query(query)
        retrieval = retriever.search(understanding.retrieval_query, limit=5)
        check = verifier.verify_retrieval_result(retrieval) if retrieval.chunks else {
            "all_citations_valid": False, "checked_count": 0
        }
        current = requires_current_or_local_evidence(query, understanding.intents)
        answer = None if current or understanding.needs_clarification else knowledge_engine.answer(understanding.retrieval_query)
        if answer and not knowledge_answer_matches_hints(answer, understanding):
            answer = None
        target_hit = any(chunk.ka_code == area for chunk in retrieval.chunks)
        top1_match = bool(retrieval.chunks and retrieval.chunks[0].ka_code == area)
        answer_area_match = bool(answer and answer.get("ka_ref") == area)
        stats = per_ka[area]
        stats["cases"] += 1
        stats["retrieval_returned"] += bool(retrieval.chunks)
        stats["expected_ka_hit_top5"] += target_hit
        stats["expected_ka_at_rank1"] += top1_match
        stats["all_returned_citations_valid"] += bool(retrieval.chunks) and check["all_citations_valid"]
        stats["offline_ontology_answered"] += bool(answer)
        stats["offline_answer_ka_match"] += answer_area_match
        stats["current_or_local_cases"] += current
        stats["current_cases_blocked_from_static_answer"] += current and answer is None
        answer_digest = hashlib.sha256(answer["markdown"].encode()).hexdigest() if answer else None
        results.append({
            "case_id": case["case_id"],
            "knowledge_area": area,
            "format": case["format"],
            "retrieval_returned": bool(retrieval.chunks),
            "retrieved_chunk_count": len(retrieval.chunks),
            "expected_ka_in_top5": target_hit,
            "expected_ka_rank1": top1_match,
            "off_area_chunk_count": sum(chunk.ka_code != area for chunk in retrieval.chunks),
            "citation_checks": check["checked_count"],
            "all_returned_citations_valid": bool(retrieval.chunks) and check["all_citations_valid"],
            "retrieval_sufficient_flag": retrieval.sufficient_evidence,
            "retrieval_latency_ms": round(retrieval.latency_ms, 3),
            "offline_ontology_answered": bool(answer),
            "offline_answer_ka_match": answer_area_match,
            "offline_answer_ka": answer.get("ka_ref") if answer else None,
            "offline_answer_node_id": answer.get("node_id") if answer else None,
            "offline_answer_digest": answer_digest,
            "current_or_local_evidence_required": current,
        })

    OUTPUT = ROOT / "knowledge/evaluations/answer_quality_local_v1.json"
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    summary = {
        "run_date": "2026-12-01",
        "dataset": "answer_quality_v1.json",
        "cases": len(results),
        "external_provider_called": False,
        "provider_credentials_used": False,
        "model": "local deterministic CyBOK ontology only; no LLM inference",
        "scoring_limit": "No factual-answer correctness score is calculated. Retrieval-area/citation checks are proxies, not human relevance or answer judgments.",
        "format_counts": dict(Counter(result["format"] for result in results)),
        "aggregate": {
            key: sum(int(result[key]) for result in results)
            for key in (
                "retrieval_returned", "expected_ka_in_top5", "expected_ka_rank1",
                "all_returned_citations_valid", "offline_ontology_answered",
                "offline_answer_ka_match", "current_or_local_evidence_required",
            )
        },
        "per_knowledge_area": dict(sorted(per_ka.items())),
        "results": results,
    }
    OUTPUT.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    aggregate = summary["aggregate"]
    retrieval_latencies = [case["retrieval_latency_ms"] for case in results]
    aggregate.update({
        "retrieval_median_ms": round(statistics.median(retrieval_latencies), 3),
        "retrieval_p95_ms": round(sorted(retrieval_latencies)[int(0.95 * (len(retrieval_latencies) - 1))], 3),
        "elapsed_ms": round((time.perf_counter() - started) * 1000, 1),
        "max_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    })
    summary["aggregate"] = aggregate
    OUTPUT.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(OUTPUT.relative_to(ROOT)), "cases": len(results), **aggregate}))


if __name__ == "__main__":
    main()
