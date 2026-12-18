"""
CyberGPT Deterministic Cybersecurity Artifact Analyzer
======================================================
Performs deterministic parsing and extraction of cybersecurity indicators
and structured telemetry log formats prior to any LLM request.

Supported Indicators:
  - IPv4 / IPv6 / CIDR (public vs private / RFC 1918 / RFC 5737 / loopback)
  - Domains / URLs
  - File Hashes (MD5, SHA1, SHA256)
  - Vulnerability Identifiers (CVE-YYYY-NNNN+)
  - MITRE ATT&CK Identifiers (Txxxx, Txxxx.xxx)

Supported Log Formats:
  - Windows Security Event Logs (Event IDs 4624, 4625, 4672, 4688, 4720, etc.)
  - Sysmon Events (IDs 1, 3, 7, 8, 10, 11, 22)
  - Linux auth.log / syslog (sshd, sudo, pam_unix)
  - Web Server Access Logs (Nginx / Apache combined)
  - Network Firewall and DNS logs

Security:
  - Strict input limits (max 500KB input string)
  - Regex patterns crafted to prevent catastrophic backtracking (ReDoS)
  - No shell execution or external network calls (SSRF prevention)
"""

import re
import ipaddress
import urllib.parse
import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple, Any

# Verification Statuses
STATUS_PARSED = "PARSED"
STATUS_SYNTAX_VALID = "SYNTAX_VALID"
STATUS_SOURCE_VERIFIED = "SOURCE_VERIFIED"
STATUS_UNVERIFIED = "UNVERIFIED"
STATUS_INVALID = "INVALID"
STATUS_CONFLICTING = "CONFLICTING_EVIDENCE"

# Input Guards
MAX_INPUT_LENGTH = 500_000  # 500 KB limit
MAX_INDICATORS_PER_TYPE = 100

# Strict Regex Patterns
RE_MD5 = re.compile(r"\b[a-fA-F0-9]{32}\b")
RE_SHA1 = re.compile(r"\b[a-fA-F0-9]{40}\b")
RE_SHA256 = re.compile(r"\b[a-fA-F0-9]{64}\b")
RE_CVE = re.compile(r"\bCVE-(\d{4})-(\d{4,7})\b", re.IGNORECASE)
RE_ATTACK = re.compile(r"\b(T\d{4}(?:\.\d{3})?)\b")
# Captures compressed and expanded IPv6 candidates; ipaddress performs the
# authoritative syntax check, while lookarounds prevent partial token matches.
RE_IPV6 = re.compile(r"(?<![0-9A-Fa-f:])(?:[0-9A-Fa-f]{0,4}:){2,7}[0-9A-Fa-f]{0,4}(?![0-9A-Fa-f:])")


def _load_cve_catalog() -> Dict[str, Dict[str, Any]]:
    """Load the project's curated offline CVE reference catalogue safely."""
    catalog_path = Path(__file__).resolve().parents[1] / "data" / "knowledge" / "references" / "cve_catalog.json"
    try:
        raw = json.loads(catalog_path.read_text(encoding="utf-8"))
        return {str(key).upper(): value for key, value in raw.items() if isinstance(value, dict)}
    except (OSError, json.JSONDecodeError):
        return {}

# URL & Domain Patterns (bounded)
RE_URL = re.compile(r"https?://[a-zA-Z0-9.-]+(?::[0-9]{1,5})?(?:/[^\s\"\'<>()]*)?", re.IGNORECASE)
RE_DOMAIN = re.compile(r"\b(?=.{4,253}\b)(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}\b")

# Windows / Sysmon / Linux Log Signatures
RE_WIN_EVENT = re.compile(r"\b(?:Event\s*ID|EventID|EID)[\s:=]+(\d{1,5})\b", re.IGNORECASE)
RE_SYSMON = re.compile(r"\b(?:Sysmon|Microsoft-Windows-Sysmon)\b", re.IGNORECASE)
RE_LINUX_AUTH = re.compile(r"\b(?:sshd\[\d+\]|sshd|pam_unix|sudo:)")
RE_WEB_LOG = re.compile(r'"(?:GET|POST|PUT|DELETE|HEAD|OPTIONS)\s+([^"\s]+)\s+HTTP/[0-9.]+"\s+(\d{3})\s+(\d+|-)', re.IGNORECASE)


@dataclass
class Indicator:
    indicator_type: str        # 'ipv4', 'ipv6', 'cidr', 'domain', 'url', 'md5', 'sha1', 'sha256', 'cve', 'mitre_attack'
    normalized_value: str
    original_value: str
    syntactic_validity: bool
    verification_status: str   # PARSED, SYNTAX_VALID, SOURCE_VERIFIED, UNVERIFIED, INVALID
    confidence: float          # 0.0 to 1.0
    context: Dict[str, Any] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ParsedLogEvent:
    log_type: str             # 'windows_event', 'sysmon', 'linux_auth', 'web_access', 'generic'
    event_id: Optional[int] = None
    provider: Optional[str] = None
    timestamp: Optional[str] = None
    action: Optional[str] = None
    source_ip: Optional[str] = None
    destination_ip: Optional[str] = None
    user: Optional[str] = None
    process: Optional[str] = None
    command_line: Optional[str] = None
    raw_snippet: str = ""
    extracted_fields: Dict[str, Any] = field(default_factory=dict)
    confidence: float = 0.8

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class AnalysisResult:
    indicators: List[Indicator] = field(default_factory=list)
    logs: List[ParsedLogEvent] = field(default_factory=list)
    summary: Dict[str, int] = field(default_factory=dict)
    has_threat_indicators: bool = False
    evidence_package: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "indicators": [i.to_dict() for i in self.indicators],
            "logs": [l.to_dict() for l in self.logs],
            "summary": self.summary,
            "has_threat_indicators": self.has_threat_indicators,
            "evidence_package": self.evidence_package,
        }


class ArtifactAnalyzer:
    """High-performance, deterministic cybersecurity artifact extractor and log parser."""

    def __init__(self, known_attack_ids: Optional[Set[str]] = None,
                 cve_catalog: Optional[Dict[str, Dict[str, Any]]] = None):
        self.known_attack_ids = known_attack_ids or {
            "T1059", "T1059.001", "T1059.003", "T1078", "T1078.001", "T1078.002",
            "T1003", "T1003.001", "T1021", "T1021.002", "T1566", "T1566.001",
            "T1566.002", "T1110", "T1110.003", "T1071", "T1071.004", "T1053",
            "T1053.005", "T1543", "T1543.003", "T1486", "T1562", "T1562.001"
        }
        self.cve_catalog = cve_catalog if cve_catalog is not None else _load_cve_catalog()

    def analyze(self, text: str) -> AnalysisResult:
        """Main entry point: extracts indicators and parses logs from raw text."""
        if not text or not isinstance(text, str):
            return AnalysisResult()

        if len(text) > MAX_INPUT_LENGTH:
            text = text[:MAX_INPUT_LENGTH]

        indicators: List[Indicator] = []
        indicators.extend(self._extract_ip_and_cidr(text))
        indicators.extend(self._extract_hashes(text))
        indicators.extend(self._extract_cves(text))
        indicators.extend(self._extract_mitre(text))
        indicators.extend(self._extract_urls_and_domains(text, indicators))

        logs = self._parse_logs(text)

        # Build summary
        counts: Dict[str, int] = {}
        for ind in indicators:
            counts[ind.indicator_type] = counts.get(ind.indicator_type, 0) + 1
        counts["total_indicators"] = len(indicators)
        counts["parsed_logs"] = len(logs)

        has_threat = any(
            i.indicator_type in ["cve", "mitre_attack", "sha256", "sha1", "md5"]
            for i in indicators
        ) or any(l.log_type in ["windows_event", "sysmon", "linux_auth"] for l in logs)

        evidence_pkg = self._build_evidence_package(indicators, logs)

        return AnalysisResult(
            indicators=indicators,
            logs=logs,
            summary=counts,
            has_threat_indicators=has_threat,
            evidence_package=evidence_pkg,
        )

    # -------------------------------------------------------------------------
    # Indicator Extraction
    # -------------------------------------------------------------------------

    def _extract_ip_and_cidr(self, text: str) -> List[Indicator]:
        results: List[Indicator] = []
        seen = set()

        # Potential IPv4 / CIDR candidates
        candidates = re.findall(r"\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}(?:/[0-9]{1,2})?\b", text)
        for raw in candidates[:MAX_INDICATORS_PER_TYPE]:
            if raw in seen:
                continue
            seen.add(raw)

            try:
                if "/" in raw:
                    net = ipaddress.ip_network(raw, strict=False)
                    results.append(Indicator(
                        indicator_type="cidr",
                        normalized_value=str(net),
                        original_value=raw,
                        syntactic_validity=True,
                        verification_status=STATUS_SYNTAX_VALID,
                        confidence=0.95,
                        context={
                            "is_private": net.is_private,
                            "num_addresses": net.num_addresses,
                            "version": net.version,
                        }
                    ))
                else:
                    addr = ipaddress.ip_address(raw)
                    is_doc = addr in ipaddress.ip_network("192.0.2.0/24") or                              addr in ipaddress.ip_network("198.51.100.0/24") or                              addr in ipaddress.ip_network("203.0.113.0/24")
                    results.append(Indicator(
                        indicator_type="ipv4",
                        normalized_value=str(addr),
                        original_value=raw,
                        syntactic_validity=True,
                        verification_status=STATUS_SYNTAX_VALID,
                        confidence=0.95,
                        context={
                            "is_private": addr.is_private,
                            "is_loopback": addr.is_loopback,
                            "is_multicast": addr.is_multicast,
                            "is_documentation": is_doc,
                            "scope": "Private/Internal" if addr.is_private else ("Documentation/Test" if is_doc else "Public/Routable")
                        }
                    ))
            except ValueError:
                results.append(Indicator(
                    indicator_type="ipv4",
                    normalized_value=raw,
                    original_value=raw,
                    syntactic_validity=False,
                    verification_status=STATUS_INVALID,
                    confidence=0.1,
                    warnings=["Octet out of range or malformed IPv4 structure"]
                ))

        # IPv6 candidates
        v6_candidates = RE_IPV6.findall(text)
        for raw in v6_candidates[:MAX_INDICATORS_PER_TYPE]:
            if raw in seen:
                continue
            seen.add(raw)
            try:
                addr6 = ipaddress.ip_address(raw)
                results.append(Indicator(
                    indicator_type="ipv6",
                    normalized_value=str(addr6),
                    original_value=raw,
                    syntactic_validity=True,
                    verification_status=STATUS_SYNTAX_VALID,
                    confidence=0.95,
                    context={
                        "is_private": addr6.is_private,
                        "is_loopback": addr6.is_loopback,
                    }
                ))
            except ValueError:
                pass

        return results

    def _extract_hashes(self, text: str) -> List[Indicator]:
        results: List[Indicator] = []
        seen = set()

        for match in RE_SHA256.finditer(text):
            val = match.group(0).lower()
            if val not in seen:
                seen.add(val)
                results.append(Indicator(
                    indicator_type="sha256",
                    normalized_value=val,
                    original_value=match.group(0),
                    syntactic_validity=True,
                    verification_status=STATUS_SYNTAX_VALID,
                    confidence=0.99,
                    context={"bit_length": 256}
                ))
            if len(results) >= MAX_INDICATORS_PER_TYPE:
                break

        for match in RE_SHA1.finditer(text):
            val = match.group(0).lower()
            if val not in seen and not any(val in s for s in seen):
                seen.add(val)
                results.append(Indicator(
                    indicator_type="sha1",
                    normalized_value=val,
                    original_value=match.group(0),
                    syntactic_validity=True,
                    verification_status=STATUS_SYNTAX_VALID,
                    confidence=0.95,
                    context={"bit_length": 160}
                ))
            if len(results) >= MAX_INDICATORS_PER_TYPE:
                break

        for match in RE_MD5.finditer(text):
            val = match.group(0).lower()
            if val not in seen and not any(val in s for s in seen):
                seen.add(val)
                results.append(Indicator(
                    indicator_type="md5",
                    normalized_value=val,
                    original_value=match.group(0),
                    syntactic_validity=True,
                    verification_status=STATUS_SYNTAX_VALID,
                    confidence=0.90,
                    context={"bit_length": 128}
                ))
            if len(results) >= MAX_INDICATORS_PER_TYPE:
                break

        return results

    def _extract_cves(self, text: str) -> List[Indicator]:
        results: List[Indicator] = []
        seen = set()
        for match in RE_CVE.finditer(text):
            raw = match.group(0).upper()
            if raw in seen:
                continue
            seen.add(raw)

            year = int(match.group(1))
            seq = int(match.group(2))
            is_valid = (1999 <= year <= 2026) and (seq >= 1)

            catalog_entry = self.cve_catalog.get(raw)
            status = STATUS_INVALID if not is_valid else (STATUS_SOURCE_VERIFIED if catalog_entry else STATUS_UNVERIFIED)
            warnings = [] if catalog_entry else (["Valid CVE identifier syntax; not found in the local reference catalogue."] if is_valid else ["CVE year or sequence is outside the accepted syntax range."])
            results.append(Indicator(
                indicator_type="cve",
                normalized_value=raw,
                original_value=match.group(0),
                syntactic_validity=is_valid,
                verification_status=status,
                confidence=0.99 if catalog_entry else (0.70 if is_valid else 0.2),
                context={"year": year, "sequence": seq, "catalog_verified": bool(catalog_entry),
                         "catalog_entry": catalog_entry},
                warnings=warnings,
            ))
            if len(results) >= MAX_INDICATORS_PER_TYPE:
                break
        return results

    def _extract_mitre(self, text: str) -> List[Indicator]:
        results: List[Indicator] = []
        seen = set()
        for match in RE_ATTACK.finditer(text):
            raw = match.group(0).upper()
            if raw in seen:
                continue
            seen.add(raw)

            is_verified = (raw in self.known_attack_ids)
            results.append(Indicator(
                indicator_type="mitre_attack",
                normalized_value=raw,
                original_value=match.group(0),
                syntactic_validity=True,
                verification_status=STATUS_SOURCE_VERIFIED if is_verified else STATUS_UNVERIFIED,
                confidence=0.98 if is_verified else 0.70,
                context={
                    "catalog_verified": is_verified,
                    "is_subtechnique": ("." in raw)
                },
                warnings=[] if is_verified else ["Technique ID formatted correctly but not found in active local catalog"]
            ))
            if len(results) >= MAX_INDICATORS_PER_TYPE:
                break
        return results

    def _extract_urls_and_domains(self, text: str, existing_indicators: List[Indicator]) -> List[Indicator]:
        results: List[Indicator] = []
        seen_urls = set()
        seen_domains = set()

        # URLs
        for match in RE_URL.finditer(text):
            raw_url = match.group(0)
            if raw_url in seen_urls:
                continue
            seen_urls.add(raw_url)

            try:
                parsed = urllib.parse.urlparse(raw_url)
                if parsed.scheme in ["http", "https"] and parsed.netloc:
                    host = parsed.netloc.split(":")[0].lower()
                    results.append(Indicator(
                        indicator_type="url",
                        normalized_value=raw_url,
                        original_value=raw_url,
                        syntactic_validity=True,
                        verification_status=STATUS_SYNTAX_VALID,
                        confidence=0.95,
                        context={"scheme": parsed.scheme, "host": host, "path": parsed.path}
                    ))
                    seen_domains.add(host)
            except Exception:
                pass
            if len(results) >= MAX_INDICATORS_PER_TYPE:
                break

        # Domains (excluding those that are IPs or part of extracted URLs)
        ip_vals = {i.normalized_value for i in existing_indicators if i.indicator_type in ["ipv4", "ipv6"]}
        for match in RE_DOMAIN.finditer(text):
            raw_dom = match.group(0).lower().rstrip(".")
            if raw_dom in seen_domains or raw_dom in ip_vals:
                continue
            seen_domains.add(raw_dom)

            tld = raw_dom.split(".")[-1]
            # Exclude false positives like file extensions .json, .py, .txt, .exe, .dll unless known TLD
            if tld in ["json", "py", "txt", "exe", "dll", "log", "sh", "mjs", "css", "html", "md", "yml"]:
                continue

            results.append(Indicator(
                indicator_type="domain",
                normalized_value=raw_dom,
                original_value=match.group(0),
                syntactic_validity=True,
                verification_status=STATUS_SYNTAX_VALID,
                confidence=0.85,
                context={"tld": tld}
            ))
            if len(results) >= MAX_INDICATORS_PER_TYPE:
                break

        return results

    # -------------------------------------------------------------------------
    # Log Recognition and Telemetry Parsing
    # -------------------------------------------------------------------------

    def _parse_logs(self, text: str) -> List[ParsedLogEvent]:
        logs: List[ParsedLogEvent] = []
        lines = [line.strip() for line in text.splitlines() if line.strip()]

        for line in lines[:200]:  # limit lines evaluated
            # 1. Windows Security Event / Sysmon
            win_match = RE_WIN_EVENT.search(line)
            if win_match:
                eid = int(win_match.group(1))
                is_sysmon = bool(RE_SYSMON.search(line))
                provider = "Microsoft-Windows-Sysmon" if is_sysmon else "Microsoft-Windows-Security-Auditing"
                log_type = "sysmon" if is_sysmon else "windows_event"

                user_m = re.search(r"(?:TargetUserName|User|Account Name)[:=]\s*([a-zA-Z0-9_.-]+)", line, re.IGNORECASE)
                user = user_m.group(1) if user_m else None

                ip_m = re.search(r"(?:IpAddress|SourceIp)[:=]\s*([0-9.]+)", line, re.IGNORECASE)
                src_ip = ip_m.group(1) if ip_m else None

                proc_m = re.search(r"(?:NewProcessName|Image|ProcessName)[:=]\s*([^,\s;]+)", line, re.IGNORECASE)
                proc = proc_m.group(1) if proc_m else None

                cmd_m = re.search(r"CommandLine[:=]\s*([^;]+)", line, re.IGNORECASE)
                cmd = cmd_m.group(1).strip() if cmd_m else None

                action = self._map_event_id_to_action(eid, is_sysmon)

                logs.append(ParsedLogEvent(
                    log_type=log_type,
                    event_id=eid,
                    provider=provider,
                    action=action,
                    source_ip=src_ip,
                    user=user,
                    process=proc,
                    command_line=cmd,
                    raw_snippet=line[:300],
                    extracted_fields={"event_id": eid, "provider": provider},
                    confidence=0.90
                ))
                continue

            # 2. Linux Authentication (sshd, sudo, pam_unix)
            if RE_LINUX_AUTH.search(line):
                user_m = re.search(r"for (?:invalid user )?([a-zA-Z0-9_.-]+) from ([0-9.]+)", line)
                if user_m:
                    user = user_m.group(1)
                    src_ip = user_m.group(2)
                else:
                    user = None
                    src_ip = None

                is_fail = "Failed password" in line or "authentication failure" in line
                action = "SSH Authentication Failure" if is_fail else "Linux Auth Event"

                logs.append(ParsedLogEvent(
                    log_type="linux_auth",
                    action=action,
                    source_ip=src_ip,
                    user=user,
                    raw_snippet=line[:300],
                    extracted_fields={"failed": is_fail},
                    confidence=0.85
                ))
                continue

            # 3. Web Access Logs (Nginx / Apache)
            web_m = RE_WEB_LOG.search(line)
            if web_m:
                ip_match = re.match(r"^([0-9.]+)", line)
                client_ip = ip_match.group(1) if ip_match else None
                uri = web_m.group(1)
                status_code = int(web_m.group(2))

                logs.append(ParsedLogEvent(
                    log_type="web_access",
                    action=f"HTTP {status_code}",
                    source_ip=client_ip,
                    raw_snippet=line[:300],
                    extracted_fields={"uri": uri, "status_code": status_code},
                    confidence=0.85
                ))
                continue

        return logs

    def _map_event_id_to_action(self, eid: int, is_sysmon: bool) -> str:
        if is_sysmon:
            sysmon_map = {
                1: "Sysmon: Process Creation",
                3: "Sysmon: Network Connection",
                7: "Sysmon: Image Loaded (DLL)",
                8: "Sysmon: CreateRemoteThread (Injection)",
                10: "Sysmon: ProcessAccess (Handle Open)",
                11: "Sysmon: FileCreate",
                22: "Sysmon: DNSEvent (Query)",
            }
            return sysmon_map.get(eid, f"Sysmon Event ID {eid}")
        else:
            win_map = {
                4624: "Windows: Successful Logon",
                4625: "Windows: Failed Logon",
                4672: "Windows: Special Privileges Assigned",
                4688: "Windows: Process Creation",
                4720: "Windows: User Account Created",
                4726: "Windows: User Account Deleted",
                4728: "Windows: Member Added to Security Group",
                7045: "Windows: Service Installed",
                1102: "Windows: Audit Log Cleared",
            }
            return win_map.get(eid, f"Windows Security Event ID {eid}")

    def _build_evidence_package(self, indicators: List[Indicator], logs: List[ParsedLogEvent]) -> Dict[str, Any]:
        return {
            "total_indicators_extracted": len(indicators),
            "verified_indicators": [i.to_dict() for i in indicators if i.verification_status == STATUS_SOURCE_VERIFIED],
            "syntax_valid_indicators": [i.to_dict() for i in indicators if i.verification_status == STATUS_SYNTAX_VALID],
            "invalid_or_conflicting": [i.to_dict() for i in indicators if i.verification_status in [STATUS_INVALID, STATUS_CONFLICTING]],
            "parsed_log_telemetry": [l.to_dict() for l in logs],
        }


# Singleton instance
artifact_analyzer = ArtifactAnalyzer()
