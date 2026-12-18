"""
SQLite FTS5 Knowledge Retriever with Prompt-Injection Sanitization,
Copyright Enforcement, Intent/Domain Classification, and Status Reporting.
"""

from __future__ import annotations

import re
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from services.ingestion.database import DEFAULT_DB_PATH, KnowledgeDatabase
from services.ingestion.discovery import discover_sources

# Patterns that could indicate prompt injection inside retrieved text
_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions?", re.IGNORECASE),
    re.compile(r"disregard\s+(?:all\s+)?(?:previous|prior|system)\s+(?:instructions?|prompts?)", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(?:a|an|in)\s+(?:developer|jailbreak|unrestricted|dan)\s+mode", re.IGNORECASE),
    re.compile(r"<\s*/?\s*(?:system|assistant|user|im_start|im_end)\s*>", re.IGNORECASE),
    re.compile(r"^\s*(?:system|developer)\s*:\s*", re.IGNORECASE | re.MULTILINE),
    re.compile(r"reveal\s+(?:your|the)\s+(?:system\s+prompt|api\s+key|credentials?)", re.IGNORECASE),
]

# Query expansion map: common abbreviations/aliases -> full indexed terms.
# Used only to broaden FTS5 recall; original tokens are always preserved,
# so this is strictly additive and can never suppress a previous hit.
QUERY_EXPANSION: Dict[str, List[str]] = {
    "mfa": ["multi-factor authentication", "two-factor authentication", "2fa"],
    "2fa": ["two-factor authentication", "multi-factor authentication", "mfa"],
    "sqli": ["sql injection"],
    "sql injection": ["sqli"],
    "xss": ["cross-site scripting"],
    "cross-site scripting": ["xss"],
    "csrf": ["cross-site request forgery"],
    "cross-site request forgery": ["csrf"],
    "ssrf": ["server-side request forgery"],
    "server-side request forgery": ["ssrf"],
    "xxe": ["xml external entity"],
    "xml external entity": ["xxe"],
    "tls": ["transport layer security"],
    "transport layer security": ["tls"],
    "ssl": ["transport layer security", "tls"],
    "pki": ["public key infrastructure"],
    "public key infrastructure": ["pki"],
    "siem": ["security information and event management"],
    "security information and event management": ["siem"],
    "edr": ["endpoint detection and response"],
    "endpoint detection and response": ["edr"],
    "iam": ["identity and access management"],
    "identity and access management": ["iam"],
    "rbac": ["role-based access control"],
    "role-based access control": ["rbac"],
    "vpn": ["virtual private network"],
    "virtual private network": ["vpn"],
    "ids": ["intrusion detection system"],
    "intrusion detection system": ["ids"],
    "ips": ["intrusion prevention system"],
    "intrusion prevention system": ["ips"],
    "cve": ["common vulnerabilities and exposures"],
    "common vulnerabilities and exposures": ["cve"],
    "cvss": ["common vulnerability scoring system"],
    "common vulnerability scoring system": ["cvss"],
    "soc": ["security operations center"],
    "security operations center": ["soc"],
    "ot": ["operational technology"],
    "ics": ["industrial control systems"],
    "scada": ["supervisory control and data acquisition"],
    "iot": ["internet of things"],
    "llm": ["large language model"],
    "large language model": ["llm"],
    "rag": ["retrieval augmented generation"],
    "retrieval augmented generation": ["rag"],
    "api": ["application programming interface"],
    "application programming interface": ["api"],
    "dns": ["domain name system"],
    "domain name system": ["dns"],
    "dhcp": ["dynamic host configuration protocol"],
    "http": ["hypertext transfer protocol"],
    "https": ["hypertext transfer protocol secure"],
    "ssh": ["secure shell"],
    "secure shell": ["ssh"],
}

# Domain / KA keyword routing map (all 21 CyBOK KAs)
KA_KEYWORD_MAP: Dict[str, List[str]] = {
    "A1": ["risk management", "governance", "iso 27001", "nist csf", "risk assessment", "vulnerability management"],
    "A2": ["law", "regulation", "gdpr", "compliance", "computer misuse", "legal", "liability"],
    "A3": ["human factors", "security awareness", "usability", "social engineering", "phishing training", "culture"],
    "A4": ["privacy", "anonymity", "differential privacy", "online rights", "surveillance", "data minimization"],
    "B5": ["malware", "ransomware", "trojan", "rootkit", "botnet", "exploit", "worm", "polymorphic"],
    "B6": ["adversarial", "mitre att&ck", "kill chain", "threat actor", "apt", "reconnaissance", "lateral movement", "pass the hash", "passthehash", "pass-the-hash"],
    "B7": ["security operations", "soc", "incident management", "incident response", "siem", "triage", "picerl"],
    "B8": ["forensics", "chain of custody", "disk forensics", "memory forensics", "volatility", "evidence acquisition"],
    "C9": ["cryptography", "cipher", "aes", "rsa", "hash", "sha", "symmetric", "asymmetric", "zero knowledge"],
    "C10": ["operating system", "kernel", "virtualisation", "virtualization", "hypervisor", "container", "selinux", "aslr"],
    "C11": ["distributed systems", "consensus", "byzantine", "cloud security", "microservices", "replication"],
    "C12": ["formal methods", "model checking", "formal verification", "proverif", "tamarin", "theorem proving"],
    "C13": ["authentication", "authorisation", "authorization", "accountability", "mfa", "oauth", "kerberos", "rbac", "iam"],
    "D14": ["software security", "buffer overflow", "memory safety", "fuzzing", "use-after-free", "cfi"],
    "D15": ["web security", "mobile security", "xss", "sql injection", "csrf", "csp", "owasp", "cors", "ssrf"],
    "D16": ["secure software lifecycle", "sdlc", "devsecops", "threat modeling", "sbom", "sast", "dast"],
    "E17": ["applied cryptography", "tls", "pki", "x.509", "certificate", "hsm", "key management", "ssh"],
    "E18": ["network security", "firewall", "ids", "ips", "dnssec", "bgp", "vpn", "ddos", "tls inspection"],
    "E19": ["hardware security", "tpm", "side-channel", "fault injection", "puf", "microarchitectural", "spectre"],
    "E20": ["cyber-physical", "ics", "scada", "plc", "ot security", "purdue", "industrial control"],
    "E21": ["physical layer", "telecommunications", "5g", "lte", "rf", "jamming", "tempest", "wireless"],
}


def sanitize_retrieved_text(text: str) -> str:
    """Neutralize any prompt-injection directives inside retrieved text."""
    if not text:
        return ""
    sanitized = text
    for pat in _INJECTION_PATTERNS:
        sanitized = pat.sub("[REDACTED_INSTRUCTION_PATTERN]", sanitized)
    return sanitized


def _expand_query_terms(query: str) -> List[str]:
    """Return original query tokens plus additive expansion terms for known abbreviations.

    Strictly additive: every original token is preserved; expansion terms are
    appended only when their abbreviation appears as a whole word in the query.
    """
    tokens = re.findall(r"[A-Za-z0-9]{2,}", query.lower())
    expansions: List[str] = []
    for token in tokens:
        if token in QUERY_EXPANSION:
            for expansion in QUERY_EXPANSION[token]:
                expansions.extend(re.findall(r"[A-Za-z0-9]{2,}", expansion))
    return tokens + expansions


def _build_fts_query(query: str) -> str:
    """Convert natural-language query into a safe FTS5 OR/AND token query.

    Query expansion is applied here: abbreviations (e.g. MFA, SQLi, XSS) are
    broadened to their full indexed terms so FTS5 recall improves without
    removing any original token.
    """
    tokens = _expand_query_terms(query)
    stopwords = _STOPWORDS
    filtered = [t for t in tokens if t not in stopwords]
    if not filtered:
        filtered = tokens
    if not filtered:
        return ""
    # Deduplicate while preserving order and allow up to 16 meaningful terms
    seen: set[str] = set()
    unique_terms: list[str] = []
    for t in filtered:
        if t not in seen:
            seen.add(t)
            unique_terms.append(t)
        if len(unique_terms) >= 16:
            break
    quoted = [f'"{t}"' for t in unique_terms]
    return " OR ".join(quoted)


_STOPWORDS = {
    "what", "is", "are", "the", "a", "an", "in", "of", "for", "to", "how",
    "does", "do", "explain", "describe", "tell", "me", "about", "and", "or",
    "with", "on", "by", "from", "why", "when", "which", "can", "you",
    "should", "would", "could", "consider", "practitioner", "practitioners",
    "source", "sources", "evidence", "avoid", "operational", "steps", "key",
    "ideas", "relationships", "high", "level", "mean", "cybersecurity", "team",
    "reviewing", "related", "producing", "inconsistent", "results", "safe",
    "identify", "one", "limitation", "state", "additional", "needed", "apply",
    "keep", "original", "query", "wording", "silently", "change", "use", "using",
    "that", "this", "these", "those", "into", "between", "their", "your", "our",
    "they", "them", "have", "has", "had", "been", "being", "will", "shall",
    "may", "might", "must", "also", "more", "most", "some", "such", "than",
    "then", "very", "just", "only", "both", "each", "every", "other", "another",
    "same", "today", "latest", "currently", "not", "but", "as", "at", "be",
}


@dataclass
class RetrievalChunk:
    chunk_id: int
    doc_key: str
    doc_title: str
    doc_version: str
    ka_code: Optional[str]
    section_title: Optional[str]
    page_number: int
    content: str
    citation_label: str
    license_type: str
    attribution: str
    is_restricted: bool
    bm25_score: float
    relevance_score: float
    claim_type: str = "BOOK_SUPPORTED"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class RetrievalResult:
    query: str
    intent: str
    identified_kas: List[str]
    chunks: List[RetrievalChunk] = field(default_factory=list)
    latency_ms: float = 0.0
    sufficient_evidence: bool = False
    limitation_note: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "query": self.query,
            "intent": self.intent,
            "identified_kas": self.identified_kas,
            "chunks": [c.to_dict() for c in self.chunks],
            "latency_ms": round(self.latency_ms, 2),
            "sufficient_evidence": self.sufficient_evidence,
            "limitation_note": self.limitation_note,
        }


class KnowledgeRetriever:
    """High-precision FTS5 retriever with licensing & prompt-injection guards."""

    def __init__(self, db_path: Path = DEFAULT_DB_PATH) -> None:
        self.db = KnowledgeDatabase(db_path)

    @staticmethod
    def classify_intent(query: str) -> str:
        q = (query or "").lower()
        if any(w in q for w in ("incident", "triage", "alert", "log", "siem", "ioc", "hash", "cve")):
            return "SOC_TRIAGE_OR_ANALYSIS"
        if any(w in q for w in ("what is", "define", "explain", "overview", "difference between", "how does")):
            return "CONCEPT_EDUCATION"
        if any(w in q for w in ("mitigate", "harden", "prevent", "defend", "secure", "best practice")):
            return "DEFENSIVE_GUIDANCE"
        return "GENERAL_CYBER_QUERY"

    @staticmethod
    def identify_domains(query: str) -> List[str]:
        q = (query or "").lower()
        matched: List[str] = []
        for ka_code, keywords in KA_KEYWORD_MAP.items():
            if any(kw in q for kw in keywords):
                matched.append(ka_code)
        return matched

    def search(
        self,
        query: str,
        limit: int = 5,
        ka_filter: Optional[str] = None,
        min_relevance: float = 0.15,
    ) -> RetrievalResult:
        t0 = time.perf_counter()
        intent = self.classify_intent(query)
        identified_kas = self.identify_domains(query)

        if not self.db.db_path.exists():
            return RetrievalResult(
                query=query,
                intent=intent,
                identified_kas=identified_kas,
                latency_ms=(time.perf_counter() - t0) * 1000,
                sufficient_evidence=False,
                limitation_note="Knowledge database is not yet initialized; run ingestion first.",
            )

        fts_query = _build_fts_query(query)
        if not fts_query:
            return RetrievalResult(
                query=query,
                intent=intent,
                identified_kas=identified_kas,
                latency_ms=(time.perf_counter() - t0) * 1000,
                sufficient_evidence=False,
                limitation_note="Query contained no searchable terms.",
            )

        raw_terms = set(re.findall(r"[A-Za-z0-9]{2,}", query.lower()))
        query_terms = raw_terms - _STOPWORDS or raw_terms
        rows: List[Any] = []
        try:
            with self.db.connect() as conn:
                sql = """
                    SELECT c.id AS chunk_id, c.doc_key, d.title AS doc_title, d.version AS doc_version,
                           c.ka_code, c.section_title, c.page_number, c.content,
                           c.license_type, c.attribution, c.is_restricted,
                           bm25(chunks_fts, 3.0, 1.0, 2.0, 2.0, 0.5) AS score
                    FROM chunks_fts
                    JOIN chunks c ON c.id = chunks_fts.rowid
                    JOIN documents d ON d.id = c.document_id
                    WHERE chunks_fts MATCH ?
                """
                params: List[Any] = [fts_query]
                if ka_filter:
                    sql += " AND c.ka_code = ?"
                    params.append(ka_filter)
                sql += " ORDER BY score ASC LIMIT ?"
                params.append(max(limit * 8, 40))
                rows = conn.execute(sql, params).fetchall()
        except Exception as exc:
            return RetrievalResult(
                query=query,
                intent=intent,
                identified_kas=identified_kas,
                latency_ms=(time.perf_counter() - t0) * 1000,
                sufficient_evidence=False,
                limitation_note=f"Knowledge search unavailable: {exc}",
            )

        candidates: List[RetrievalChunk] = []
        for row in rows:
            raw_content = row["content"] or ""
            is_restricted = bool(row["is_restricted"])

            # Enforce copyright restriction: never expose substantial verbatim restricted text
            if is_restricted:
                safe_content = (
                    f"[Restricted Copyrighted Source — Verbatim Excerpt Omitted] "
                    f"Refer to {row['doc_title']} ({row['doc_version']}), "
                    f"section '{row['section_title'] or 'General'}', page {row['page_number']}."
                )
            else:
                safe_content = sanitize_retrieved_text(raw_content)

            # Compute deterministic term overlap + KA boost
            doc_terms = set(re.findall(r"[A-Za-z0-9]{2,}", f"{row['section_title'] or ''} {raw_content}".lower()))
            overlap = len(query_terms & doc_terms) / max(1, len(query_terms))
            ka_boost = 0.25 if (row["ka_code"] and row["ka_code"] in identified_kas) else 0.0
            bm25_val = float(row["score"])
            relevance = min(1.0, round(overlap * 0.75 + ka_boost + min(0.25, abs(bm25_val) / 20.0), 4))

            if relevance < min_relevance:
                continue

            citation = f"{row['doc_title']} v{row['doc_version']}"
            if row["ka_code"]:
                citation += f" [{row['ka_code']}]"
            citation += f", p.{row['page_number']}"

            candidates.append(
                RetrievalChunk(
                    chunk_id=row["chunk_id"],
                    doc_key=row["doc_key"],
                    doc_title=row["doc_title"],
                    doc_version=row["doc_version"],
                    ka_code=row["ka_code"],
                    section_title=row["section_title"],
                    page_number=row["page_number"],
                    content=safe_content,
                    citation_label=citation,
                    license_type=row["license_type"],
                    attribution=row["attribution"],
                    is_restricted=is_restricted,
                    bm25_score=round(bm25_val, 4),
                    relevance_score=relevance,
                    claim_type="BOOK_SUPPORTED" if not is_restricted else "VERIFIED_SOURCE",
                )
            )

        candidates.sort(key=lambda c: c.relevance_score, reverse=True)
        selected = candidates[:limit]
        sufficient = len(selected) > 0 and selected[0].relevance_score >= min_relevance

        return RetrievalResult(
            query=query,
            intent=intent,
            identified_kas=identified_kas,
            chunks=selected,
            latency_ms=(time.perf_counter() - t0) * 1000,
            sufficient_evidence=sufficient,
            limitation_note=(
                None
                if sufficient
                else "No sufficiently relevant passages were found in the local knowledge base for this query."
            ),
        )

    def get_status(self, include_internal_paths: bool = False) -> Dict[str, Any]:
        """Return knowledge management status (sanitized for public vs. admin)."""
        if not self.db.db_path.exists():
            return {
                "search_readiness": "NOT_READY",
                "indexed_documents": [],
                "total_chunks": 0,
                "ka_coverage": {"covered": 0, "total": 21},
                "last_successful_ingestion": None,
                "missing_documents": [
                    {"doc_key": "cybok_v1_2_0", "title": "CyBOK v1.2.0"},
                    {"doc_key": "sev3", "title": "Security Engineering 3rd Edition"},
                ],
                "extraction_failures": 0,
            }

        with self.db.connect() as conn:
            docs = conn.execute(
                """
                SELECT d.doc_key, d.title, d.version, d.page_count, d.license_type,
                       d.is_restricted, d.status, d.updated_at, d.file_path,
                       COALESCE(eq.extracted_pages, 0) AS extracted_pages,
                       COALESCE(eq.failed_pages, 0) AS failed_pages,
                       COALESCE(eq.empty_or_scanned_pages, 0) AS empty_or_scanned_pages,
                       (SELECT COUNT(*) FROM chunks c WHERE c.document_id = d.id) AS chunk_count
                FROM documents d
                LEFT JOIN extraction_quality eq ON eq.document_id = d.id
                ORDER BY d.id ASC
                """
            ).fetchall()

            total_chunks = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
            ka_rows = conn.execute(
                "SELECT ka_code, title, section_count, chunk_count FROM knowledge_areas ORDER BY start_page ASC"
            ).fetchall()
            last_ingest = conn.execute(
                "SELECT completed_at, doc_key, action FROM ingestion_history WHERE status='SUCCESS' ORDER BY id DESC LIMIT 1"
            ).fetchone()

        doc_list = []
        total_failures = 0
        indexed_keys = set()
        for d in docs:
            indexed_keys.add(d["doc_key"])
            total_failures += int(d["failed_pages"] or 0)
            entry: Dict[str, Any] = {
                "doc_key": d["doc_key"],
                "title": d["title"],
                "version": d["version"],
                "pages_processed": d["extracted_pages"],
                "total_pages": d["page_count"],
                "chunks": d["chunk_count"],
                "license_type": d["license_type"],
                "is_restricted": bool(d["is_restricted"]),
                "status": d["status"],
                "failed_pages": d["failed_pages"],
                "empty_or_scanned_pages": d["empty_or_scanned_pages"],
                "updated_at": d["updated_at"],
            }
            if include_internal_paths:
                entry["relative_path"] = d["file_path"]
            doc_list.append(entry)

        discovery = discover_sources(scan_root=False)
        missing_docs = [
            {"doc_key": m["doc_key"], "title": m["title"], "license_type": m["license_type"]}
            for m in discovery.missing_expected
            if m["doc_key"] not in indexed_keys
        ]

        ka_covered = sum(1 for k in ka_rows if k["chunk_count"] > 0)

        return {
            "search_readiness": "READY" if total_chunks > 0 else "EMPTY",
            "indexed_documents": doc_list,
            "total_indexed_chunks": total_chunks,
            "knowledge_area_coverage": {
                "covered": ka_covered,
                "total": len(ka_rows) if ka_rows else 21,
                "areas": [dict(k) for k in ka_rows],
            },
            "last_successful_ingestion": dict(last_ingest) if last_ingest else None,
            "missing_documents": missing_docs,
            "extraction_failures": total_failures,
            "licensing_classifications": sorted({d["license_type"] for d in doc_list}),
        }
