"""Integrity checks for the machine-assisted source-linked evaluation drafts."""

import json
from collections import Counter
from pathlib import Path

from services.verification.citation_verifier import CitationVerifier

DATA = Path(__file__).parent / "data"


def _load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def test_development_dataset_has_ten_source_linked_cases_per_knowledge_area():
    dataset = _load("answer_quality_v1.json")
    cases = dataset["cases"]
    assert len(cases) == dataset["question_count"] == 210
    counts = Counter(case["knowledge_area"] for case in cases)
    assert len(counts) == 21
    assert set(counts.values()) == {10}
    assert all(case["reference_answer_type"].startswith("machine-extracted") for case in cases)
    assert all(case["source"]["version"] == "1.2.0" for case in cases)
    assert all(case["source"]["license_type"] == "OGL-3.0" for case in cases)
    assert all(case["source"]["doc_key"] == "cybok_v1_2_0" for case in cases)


def test_holdout_is_separate_unscored_and_has_no_source_chunk_overlap():
    development = _load("answer_quality_v1.json")
    holdout = _load("answer_quality_holdout_v1.json")
    assert holdout["split"] == "holdout_unscored"
    assert holdout["independent_human_review"] == "pending"
    assert holdout["question_count"] == len(holdout["cases"]) == 42
    assert set(Counter(case["knowledge_area"] for case in holdout["cases"]).values()) == {2}
    dev_chunks = {case["source"]["chunk_id"] for case in development["cases"]}
    holdout_chunks = {case["source"]["chunk_id"] for case in holdout["cases"]}
    assert dev_chunks.isdisjoint(holdout_chunks)
    assert not {case["case_id"] for case in development["cases"]} & {case["case_id"] for case in holdout["cases"]}


def test_all_dataset_citations_verify_against_the_preserved_index():
    verifier = CitationVerifier()
    for filename in ("answer_quality_v1.json", "answer_quality_holdout_v1.json"):
        for case in _load(filename)["cases"]:
            source = case["source"]
            result = verifier.verify_citation(source["doc_key"], source["page_number"], source["ka_code"])
            assert result.valid, (case["case_id"], result.reason)
