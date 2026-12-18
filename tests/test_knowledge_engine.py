"""
Tests for Modular Knowledge Engine & CyBOK Grounding
"""
import pytest
from services.knowledge_engine import knowledge_engine, CYBOK_KA_INDEX, ENGINE_ID

def test_cybok_stats_and_catalog():
    stats = knowledge_engine.stats()
    assert stats["engine"] == ENGINE_ID
    assert stats["nodes"] == 33
    assert stats["cybok_version"] == "1.1.0"
    assert stats["ka_covered"] == 21
    assert stats["ka_total"] == 21
    assert stats["labs_in_catalog"] == 33
    assert stats["offline"] is True

def test_concept_lookup_and_typo_resilience():
    # Test query with typos
    res = knowledge_engine.answer("what is randsomware")
    assert res is not None
    assert res["node_id"] == "ransomware"
    assert res["ka_ref"] == "B5"
    assert len(res["suggested_labs"]) > 0

def test_zero_trust_lookup():
    res = knowledge_engine.answer("explain zerotrust architecture")
    assert res is not None
    assert "Zero Trust" in res["title"]

def test_lab_cross_referencing():
    res = knowledge_engine.answer("tell me about kerberoasting")
    assert res is not None
    assert any(l["id"] == "soc-03" for l in res.get("suggested_labs", []))

def test_unknown_query_returns_none():
    res = knowledge_engine.answer("what is the weather today in paris")
    assert res is None


def test_adversarial_behaviours_lookup_plural():
    # Regression: node exists but previously did not match the plural "adversarial behaviours".
    res = knowledge_engine.answer("What is Adversarial Behaviours?")
    assert res is not None
    assert res["node_id"] == "adversarial-behaviours"
    assert res["ka_ref"] == "B6"
    assert res["confidence"] >= 0.60


def test_adversarial_behaviours_lookup_simple_terms():
    res = knowledge_engine.answer("Define Adversarial Behaviours in simple terms.")
    assert res is not None
    assert res["ka_ref"] == "B6"


def test_secure_software_lifecycle_lookup():
    # Regression: node exists but previously did not match "secure software lifecycle".
    res = knowledge_engine.answer("What is Secure Software Lifecycle?")
    assert res is not None
    assert res["node_id"] == "secure-software-lifecycle"
    assert res["ka_ref"] == "D16"
    assert res["confidence"] >= 0.60


def test_os_hardening_hinglish_lookup():
    # Regression: hinglish query for Linux/Windows hardening previously did not match.
    res = knowledge_engine.answer("Linux aur Windows hardening kya hai?")
    assert res is not None
    assert res["ka_ref"] == "C10"
    assert res["confidence"] >= 0.60


def test_ai_security_prompt_injection_lookup():
    # New domain-M node: prompt injection queries must match with high confidence.
    res = knowledge_engine.answer("what is prompt injection?")
    assert res is not None
    assert res["node_id"] == "ai-security-llm"
    assert res["ka_ref"] == "D16"
    assert res["confidence"] >= 0.60


def test_ai_security_secure_rag_lookup():
    res = knowledge_engine.answer("secure rag kya hai")
    assert res is not None
    assert res["ka_ref"] == "D16"


def test_ai_security_roman_urdu_lookup():
    res = knowledge_engine.answer("ai security kya hai")
    assert res is not None
    assert res["ka_ref"] == "D16"
