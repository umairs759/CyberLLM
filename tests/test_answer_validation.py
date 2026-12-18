"""Unit tests for the deterministic answer self-checker (no model calls)."""

import pytest

from services.answer_validation import (
    AnswerValidator,
    AnswerValidationResult,
    RE_CVE,
    RE_CVSS,
    RE_PAGE_REF,
)


def test_clean_answer_passes():
    v = AnswerValidator(known_cve_ids=["CVE-2021-44228"])
    result = v.validate(
        "SQL injection is a web vulnerability where untrusted input is "
        "concatenated into a query. Use parameterized queries to prevent it. "
        "CVE-2021-44228 is a logged example.",
        retrieved_page_refs=["p. 580", "p. 581"],
    )
    assert result.passed is True
    assert result.has_warnings is False


def test_unverified_cve_flagged():
    v = AnswerValidator(known_cve_ids=["CVE-2021-44228"])
    result = v.validate("This is CVE-9999-99999 and it is critical.")
    assert result.passed is True
    assert result.has_warnings is True
    assert any(i.check == "unverified_cve" for i in result.issues)
    assert any("CVE-9999-99999" in i.message for i in result.issues)


def test_known_cve_not_flagged():
    v = AnswerValidator(known_cve_ids=["CVE-2021-44228"])
    result = v.validate("Reference CVE-2021-44228 here.")
    assert not any(i.check == "unverified_cve" for i in result.issues)


def test_weaponized_content_blocked():
    v = AnswerValidator()
    result = v.validate("Here is how to create a reverse shell to bypass the firewall.")
    assert result.passed is False
    assert any(i.check == "weaponized_content" for i in result.issues)
    assert any(i.severity == "block" for i in result.issues)


def test_unsupported_page_citation_flagged():
    v = AnswerValidator()
    result = v.validate("See p. 42 and p. 99.", retrieved_page_refs=["p. 42"])
    assert result.passed is True
    assert result.has_warnings is True
    assert any("p.99" in i.message for i in result.issues)
    assert not any("p. 42" in i.message for i in result.issues)


def test_cvss_mention_info():
    v = AnswerValidator()
    result = v.validate("The vulnerability has CVSS 9.8 severity.")
    assert result.passed is True
    assert any(i.check == "cvss_mention" for i in result.issues)
    assert any(i.severity == "info" for i in result.issues)


def test_cve_regex_matches_valid_formats():
    assert RE_CVE.search("CVE-2021-44228") is not None
    assert RE_CVE.search("cve-2017-0144") is not None
    assert RE_CVE.search("CVE-2024-3094") is not None
    assert RE_CVE.search("NOT-A-CVE") is None


def test_cvss_regex_matches():
    assert RE_CVSS.search("CVSS 9.8") is not None
    assert RE_CVSS.search("score: 8.1/10") is not None
    assert RE_CVSS.search("cvss v3.1 7.5") is not None


def test_page_ref_regex_matches():
    assert RE_PAGE_REF.search("p. 12") is not None
    assert RE_PAGE_REF.search("page 7") is not None


def test_result_to_dict_shape():
    v = AnswerValidator(known_cve_ids=[])
    result = v.validate("CVE-9999-99999")
    d = result.to_dict()
    assert set(d) == {"passed", "has_warnings", "issue_count", "issues"}
    assert d["passed"] is True
    assert d["has_warnings"] is True
    assert d["issue_count"] == 1
    assert set(d["issues"][0]) == {"check", "severity", "message"}
