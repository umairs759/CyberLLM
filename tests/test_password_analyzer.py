"""
Tests for Password Security, Accurate Entropy & Independent Generation
"""
import pytest
from services.password_analyzer import (
    audit_password,
    calculate_entropy,
    generate_independent_password,
    score_entropy,
)

def test_weak_password_scoring():
    audit = audit_password("password123")
    assert audit.original_score <= 1
    assert audit.original_strength in ["Very Weak", "Weak"]
    assert audit.in_rockyou is True
    assert len(audit.pattern_findings) > 0

def test_repeated_characters_penalty():
    audit = audit_password("aaaaaaaaaaaa")
    assert audit.original_score == 0
    assert audit.original_entropy_bits < 10.0
    assert audit.original_strength == "Very Weak"

def test_sequential_digits_penalty():
    audit = audit_password("MyPass1234567")
    assert any("Sequential numeric" in f for f in audit.pattern_findings)

def test_passphrase_strength():
    audit = audit_password("correct-horse-battery-staple-2026")
    assert audit.original_score >= 3
    assert audit.original_entropy_bits >= 80.0

def test_independent_generation_not_decorating_user_password():
    base = "ZacPaul0890"
    for _ in range(5):
        gen = generate_independent_password(length=20)
        assert len(gen) == 20
        # Must not decorate user input
        assert "zac" not in gen.lower()
        assert "paul" not in gen.lower()
        assert "0890" not in gen
        # Must contain diverse character classes
        assert any(c.isupper() for c in gen)
        assert any(c.islower() for c in gen)
        assert any(c.isdigit() for c in gen)
        assert any(not c.isalnum() for c in gen)
        assert calculate_entropy(gen) > 80.0
