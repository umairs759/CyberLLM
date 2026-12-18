"""Regression cases for the defects found in deterministic accuracy QA."""

from services.artifact_analyzer import STATUS_SOURCE_VERIFIED, STATUS_UNVERIFIED, artifact_analyzer
from app import check_off_topic_query


def test_compressed_ipv6_is_extracted_without_partial_match():
    result = artifact_analyzer.analyze("IPv6 target 2001:db8::8a2e:370:7334 identified")
    ipv6 = [item for item in result.indicators if item.indicator_type == "ipv6"]
    assert len(ipv6) == 1
    assert ipv6[0].normalized_value == "2001:db8::8a2e:370:7334"
    assert ipv6[0].syntactic_validity


def test_catalogued_and_uncatalogued_cves_have_distinct_evidence_status():
    result = artifact_analyzer.analyze(
        "Known CVE-2021-44228; possible CVE-2025-99881; historical CVE-1999-0524"
    )
    by_id = {item.normalized_value: item for item in result.indicators if item.indicator_type == "cve"}
    assert by_id["CVE-2021-44228"].verification_status == STATUS_SOURCE_VERIFIED
    assert by_id["CVE-2025-99881"].verification_status == STATUS_UNVERIFIED
    assert by_id["CVE-1999-0524"].verification_status == STATUS_UNVERIFIED


def test_unknown_attack_technique_is_unverified_not_validated():
    result = artifact_analyzer.analyze("Fake technique T9999.999 reported")
    technique = next(item for item in result.indicators if item.indicator_type == "mitre_attack")
    assert technique.normalized_value == "T9999.999"
    assert technique.verification_status == STATUS_UNVERIFIED
    assert not technique.context["catalog_verified"]


def test_security_intent_overrides_incidental_movie_keyword():
    assert not check_off_topic_query("How do I secure a movie streaming server")
