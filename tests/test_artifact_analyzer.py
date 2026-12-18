"""
Tests for Deterministic Cybersecurity Artifact Analyzer
"""
import pytest
from services.artifact_analyzer import (
    artifact_analyzer,
    STATUS_SYNTAX_VALID,
    STATUS_SOURCE_VERIFIED,
    STATUS_UNVERIFIED,
    STATUS_INVALID,
)

def test_ipv4_and_cidr_extraction():
    text = "Attacker IP 198.51.100.25 contacted subnet 10.0.0.0/24 and invalid 999.999.999.999."
    res = artifact_analyzer.analyze(text)
    
    ips = [i for i in res.indicators if i.indicator_type == "ipv4"]
    cidrs = [i for i in res.indicators if i.indicator_type == "cidr"]
    
    assert any(i.normalized_value == "198.51.100.25" and i.verification_status == STATUS_SYNTAX_VALID for i in ips)
    assert any(i.normalized_value == "10.0.0.0/24" and i.verification_status == STATUS_SYNTAX_VALID for i in cidrs)
    assert any(i.normalized_value == "999.999.999.999" and i.verification_status == STATUS_INVALID for i in ips)

def test_hash_extraction():
    md5 = "098f6bcd4621d373cade4e832627b4f6"
    sha1 = "a9993e364706816aba3e25717850c26c9cd0d89d"
    sha256 = "2c26b46b68ffc68ff99b453c1d30413413422d706483bfa0f98a5e886266e7ae"
    text = f"MD5: {md5} SHA1: {sha1} SHA256: {sha256}"
    
    res = artifact_analyzer.analyze(text)
    assert any(i.indicator_type == "md5" and i.normalized_value == md5 for i in res.indicators)
    assert any(i.indicator_type == "sha1" and i.normalized_value == sha1 for i in res.indicators)
    assert any(i.indicator_type == "sha256" and i.normalized_value == sha256 for i in res.indicators)

def test_cve_strict_validation():
    text = "Valid CVE-2024-3094 and CVE-2021-44228 versus malformed CVE-9999-12345"
    res = artifact_analyzer.analyze(text)
    cves = [i for i in res.indicators if i.indicator_type == "cve"]
    
    valid_cves = [c.normalized_value for c in cves if c.syntactic_validity and c.verification_status in [STATUS_SYNTAX_VALID, STATUS_SOURCE_VERIFIED, STATUS_UNVERIFIED]]
    assert "CVE-2024-3094" in valid_cves
    assert "CVE-2021-44228" in valid_cves
    # Verify local catalog enrichment
    cve_xz = [c for c in cves if c.normalized_value == "CVE-2024-3094"][0]
    assert cve_xz.verification_status == STATUS_SOURCE_VERIFIED
    
    invalid_cves = [c.normalized_value for c in cves if c.verification_status == STATUS_INVALID]
    assert "CVE-9999-12345" in invalid_cves

def test_mitre_attack_validation():
    text = "Adversary used T1059.001 and T1003.001 along with unknown T9999"
    res = artifact_analyzer.analyze(text)
    mitre = [i for i in res.indicators if i.indicator_type == "mitre_attack"]
    
    assert any(m.normalized_value == "T1059.001" and m.verification_status == STATUS_SOURCE_VERIFIED for m in mitre)
    assert any(m.normalized_value == "T1003.001" and m.verification_status == STATUS_SOURCE_VERIFIED for m in mitre)
    assert any(m.normalized_value == "T9999" and m.verification_status in [STATUS_SYNTAX_VALID, STATUS_UNVERIFIED] for m in mitre)

def test_windows_and_sysmon_log_parsing():
    text = (
        "EventID: 4688 NewProcessName: C:\\Windows\\System32\\cmd.exe CommandLine: cmd.exe /c whoami\n"
        "Sysmon Event ID 1 Image: C:\\mimikatz.exe CommandLine: mimikatz.exe privilege::debug"
    )
    res = artifact_analyzer.analyze(text)
    assert len(res.logs) == 2
    win_log = [l for l in res.logs if l.log_type == "windows_event"][0]
    sys_log = [l for l in res.logs if l.log_type == "sysmon"][0]
    
    assert win_log.event_id == 4688
    assert sys_log.event_id == 1
    assert "cmd.exe" in win_log.command_line
    assert "mimikatz.exe" in sys_log.command_line

def test_linux_auth_log_parsing():
    text = "Feb 20 12:00:00 server sshd[1234]: Failed password for invalid user root from 192.0.2.100 port 22 ssh2"
    res = artifact_analyzer.analyze(text)
    assert len(res.logs) >= 1
    linux_log = res.logs[0]
    assert linux_log.log_type == "linux_auth"
    assert linux_log.user == "root"
    assert linux_log.source_ip == "192.0.2.100"
