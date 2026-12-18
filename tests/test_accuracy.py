"""
Tests for AI Accuracy, Evidence Grounding & Anti-Hallucination
"""
import pytest
from services.artifact_analyzer import artifact_analyzer
from services.knowledge_engine import knowledge_engine

def test_no_phantom_indicators_created():
    plain_text = "Hello, can you explain the concept of defense in depth?"
    res = artifact_analyzer.analyze(plain_text)
    
    # Must not fabricate IPs, hashes, or CVEs when none exist in text
    assert len([i for i in res.indicators if i.indicator_type in ["ipv4", "sha256", "cve"]]) == 0
    assert len(res.logs) == 0

def test_evidence_grounding_cybok():
    query = "what is sql injection"
    cybok = knowledge_engine.answer(query)
    assert cybok is not None
    assert "SQL" in cybok["title"]
    assert cybok["ka_ref"] == "D15"
    assert len(cybok["suggested_labs"]) > 0
    # Mapped lab must exist in real repository
    from services.scenario_manager import LAB_REPOSITORY
    for lab in cybok["suggested_labs"]:
        assert lab["id"] in LAB_REPOSITORY

def test_malformed_cve_rejection():
    malformed_inputs = ["CVE-99-1234", "CVE-2024-abc", "CVE-1980-0001", "cve-not-real"]
    for inp in malformed_inputs:
        res = artifact_analyzer.analyze(inp)
        valid_cves = [i for i in res.indicators if i.indicator_type == "cve" and i.syntactic_validity]
        assert len(valid_cves) == 0
