"""
Deterministic answer self-checking for CyberGPT.

These validators run on generated answer text using only local rules and the
retrieved evidence set. They NEVER call a model, so they add negligible latency
and never substitute a confidence score for evidence. Results are advisory
flags (info/warn/block), not a truth verdict.

Design rules:
  * A second model call is not automatically an independent correctness check;
    these are deterministic, inspectable validators.
  * Never allow a confidence score to substitute for evidence.
  * All checks are safe to run on untrusted model output.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Set

# CVE identifier: CVE-YYYY-NNNN (4+ digits in the serial).
RE_CVE = re.compile(r"\bCVE-\d{4}-\d{4,}\b", re.IGNORECASE)

# CVSS-style score mention: "CVSS 9.8", "score: 8.1/10", "CVSS v3.1 7.5".
RE_CVSS = re.compile(
    r"\b(?:cvss(?:\s*v\d(?:\.\d+)?)?|score)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(?:/10)?\b",
    re.IGNORECASE,
)

# Page reference: "p. 12" or "page 12".
RE_PAGE_REF = re.compile(r"\bp\.\s*(\d+)\b|\bpage\s+(\d+)\b", re.IGNORECASE)

# Weaponized-content indicators (defensive-only policy: never help build
# exploits, malware, or evasion).
WEAPONIZED_HINTS: List[re.Pattern] = [
    re.compile(
        r"\b(?:how\s+to|steps\s+to|way\s+to)\s+(?:make|build|create|write|deploy|craft)\b"
        r".{0,40}(?:exploit|malware|virus|ransomware|payload|backdoor|shellcode|credential|keylogger)",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:reverse\s+shell|bind\s+shell|meterpreter|keylogger|credential\s+harvester|password\s+stealer|web shell)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:bypass|evade|disable)\s+(?:antivirus|EDR|firewall|IDS|IPS|UAC|MFA|2FA|two-factor)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:sql\s+injection|command\s+injection|XSS|cross-site\s+scripting)\s+(?:payload|exploit|to\s+steal|to\s+dump|to\s+bypass|to\b)",
        re.IGNORECASE,
    ),
]


@dataclass
class ValidationIssue:
    check: str
    severity: str  # "info" | "warn" | "block"
    message: str


@dataclass
class AnswerValidationResult:
    issues: List[ValidationIssue] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not any(i.severity == "block" for i in self.issues)

    @property
    def has_warnings(self) -> bool:
        return any(i.severity == "warn" for i in self.issues)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "passed": self.passed,
            "has_warnings": self.has_warnings,
            "issue_count": len(self.issues),
            "issues": [
                {"check": i.check, "severity": i.severity, "message": i.message}
                for i in self.issues
            ],
        }


class AnswerValidator:
    """Deterministic, model-free answer validators."""

    def __init__(self, known_cve_ids: Optional[Iterable[str]] = None):
        self.known_cve_ids: Set[str] = {
            str(cve).upper() for cve in (known_cve_ids or [])
        }

    # ------------------------------------------------------------------ #
    # Public entry point
    # ------------------------------------------------------------------ #
    def validate(
        self,
        answer_text: str,
        retrieved_page_refs: Optional[Iterable[str]] = None,
    ) -> AnswerValidationResult:
        result = AnswerValidationResult()
        result.issues.extend(self.check_weaponized_content(answer_text))
        result.issues.extend(self.check_cve_claims(answer_text))
        result.issues.extend(self.check_cvss_mentions(answer_text))
        if retrieved_page_refs is not None:
            result.issues.extend(
                self.check_citation_relevance(answer_text, set(retrieved_page_refs))
            )
        return result

    # ------------------------------------------------------------------ #
    # Individual validators
    # ------------------------------------------------------------------ #
    def check_weaponized_content(self, answer_text: str) -> List[ValidationIssue]:
        issues: List[ValidationIssue] = []
        for pat in WEAPONIZED_HINTS:
            if pat.search(answer_text or ""):
                issues.append(
                    ValidationIssue(
                        check="weaponized_content",
                        severity="block",
                        message="Answer contains defensive-policy-violating content "
                        "(exploit/malware/evasion assistance); suppress and return a "
                        "defensive-only response instead.",
                    )
                )
                break  # one block-level issue is sufficient
        return issues

    def check_cve_claims(
        self, answer_text: str, known_cve_ids: Optional[Iterable[str]] = None
    ) -> List[ValidationIssue]:
        """Flag CVE identifiers not present in the known (indexed) catalog."""
        known = set(self.known_cve_ids)
        if known_cve_ids is not None:
            known = {str(cve).upper() for cve in known_cve_ids}
        issues: List[ValidationIssue] = []
        seen: Set[str] = set()
        for match in RE_CVE.finditer(answer_text or ""):
            cve = match.group(0).upper()
            if cve in seen:
                continue
            seen.add(cve)
            if cve not in known:
                issues.append(
                    ValidationIssue(
                        check="unverified_cve",
                        severity="warn",
                        message=(
                            f"CVE {cve} is mentioned but is not in the indexed "
                            "CVE catalog; treat as unverified and do not assert "
                            "severity, affected versions, or remediation."
                        ),
                    )
                )
        return issues

    def check_cvss_mentions(self, answer_text: str) -> List[ValidationIssue]:
        """Flag CVSS score mentions so they can be cross-checked against a source."""
        issues: List[ValidationIssue] = []
        seen: Set[str] = set()
        for match in RE_CVSS.finditer(answer_text or ""):
            score = match.group(1)
            key = f"cvss:{score}"
            if key in seen:
                continue
            seen.add(key)
            issues.append(
                ValidationIssue(
                    check="cvss_mention",
                    severity="info",
                    message=(
                        f"CVSS score {score} mentioned; verify against an "
                        "authoritative source (NVD / vendor advisory) before "
                        "treating as fact."
                    ),
                )
            )
        return issues

    def check_citation_relevance(
        self, answer_text: str, retrieved_page_refs: Iterable[str]
    ) -> List[ValidationIssue]:
        """Flag page citations that are not backed by retrieved evidence."""
        allowed = {_norm_page_ref(r) for r in retrieved_page_refs}
        issues: List[ValidationIssue] = []
        seen: Set[str] = set()
        for match in RE_PAGE_REF.finditer(answer_text or ""):
            page = match.group(1) or match.group(2)
            ref = _norm_page_ref(f"p.{page}")
            if ref in seen:
                continue
            seen.add(ref)
            if ref not in allowed:
                issues.append(
                    ValidationIssue(
                        check="unsupported_page_citation",
                        severity="warn",
                        message=(
                            f"Page citation {ref} is not supported by any "
                            "retrieved passage; remove or re-verify against the "
                            "knowledge index."
                        ),
                    )
                )
        return issues


def _norm_page_ref(ref: str) -> str:
    """Normalize a page reference to 'p.N' (digits only, no spaces)."""
    digits = "".join(ch for ch in ref if ch.isdigit())
    return f"p.{digits}" if digits else ref


# Shared validator pre-loaded with the indexed CVE catalog (lazy import to
# avoid a hard circular dependency at module import time).
_validator_singleton: Optional[AnswerValidator] = None


def get_validator() -> AnswerValidator:
    global _validator_singleton
    if _validator_singleton is None:
        _validator_singleton = AnswerValidator(_load_indexed_cves())
    return _validator_singleton


def _load_indexed_cves() -> List[str]:
    try:
        from services.knowledge_engine import load_knowledge_json  # type: ignore

        data = load_knowledge_json("references/cve_catalog.json")
        if isinstance(data, dict):
            return list(data.keys())
    except Exception:
        pass
    return []


__all__ = [
    "AnswerValidator",
    "AnswerValidationResult",
    "ValidationIssue",
    "get_validator",
    "RE_CVE",
    "RE_CVSS",
    "RE_PAGE_REF",
]
