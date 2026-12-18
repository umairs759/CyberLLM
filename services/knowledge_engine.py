from __future__ import annotations
import os
import json
"""
CyberGPT Knowledge Engine — local CyBOK concept ontology
====================================================================
Provides instant (<10ms, 0 tokens, fully offline) pedagogical
answers for defensive-security concept questions.

Version model:
  * ENGINE_ID ("cybok-engine-v1.1.0") is the version of this local
    concept ontology. Its original v1.1.0 source artifact and
    per-node citations are unavailable, so its node content is not
    certified node-by-node against any CyBOK edition.
  * CYBOK_KA_INDEX Knowledge Area titles are aligned to the verified
    CyBOK v1.2.0 taxonomy (indexed source
    knowledge_sources/licensed/CyBOK_v1.2.0.pdf, OGL-3.0) wherever
    that can be confirmed. One verifiable terminology correction was
    applied: E20 is "Cyber-Physical Systems Security" in v1.2.0.
  * stats() reports both engine version and taxonomy_version so the
    two are never conflated.

Architecture:
  * KnowledgeNode — structured node: concept id, title, CyBOK KA
    mapping, plain definition, everyday analogy, core pillars,
    technical mechanics, detection telemetry (only for
    attack/detection topics — never forced onto pure concepts),
    real-world examples, standards, and mapped lab IDs.
  * Fuzzy query matcher — lowercase + punctuation stripping +
    typo normalization ("secuirty", "zerotrust", "passthehash",
    "sqli", "it vs ot", Roman Urdu variants).
  * Pedagogical renderer — natural Claude/ChatGPT-style markdown:
    plain definition & analogy, core pillars, practical mechanics,
    real-world examples & standards. No forced incident-triage
    headers on concept questions.
  * Dynamic lab chips — up to 2 verified lab objects resolved from
    the real data/labs/*.json catalog (never inline strings).

This module never performs network I/O and never imports the LLM
service, so it remains a hard offline fallback when external
providers return 408/429/503 or time out.
"""


import re
import time
import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple

from services.scenario_manager import LAB_REPOSITORY

logger = logging.getLogger(__name__)

ENGINE_ID = "cybok-engine-v1.1.0"

# ============================================================================
# CyBOK Knowledge Area index (21 areas across 5 categories);
# titles aligned to the verified CyBOK v1.2.0 taxonomy where confirmed.
# ============================================================================
CYBOK_KA_INDEX: Dict[str, Dict[str, str]] = {
    "A1": {"name": "Risk Management & Governance", "category": "Human, Organisational & Regulatory Aspects"},
    "A2": {"name": "Law & Regulation", "category": "Human, Organisational & Regulatory Aspects"},
    "A3": {"name": "Human Factors", "category": "Human, Organisational & Regulatory Aspects"},
    "A4": {"name": "Privacy & Online Rights", "category": "Human, Organisational & Regulatory Aspects"},
    "B5": {"name": "Malware & Attack Technologies", "category": "Attacks & Defences"},
    "B6": {"name": "Adversarial Behaviours", "category": "Attacks & Defences"},
    "B7": {"name": "Security Operations & Incident Management", "category": "Attacks & Defences"},
    "B8": {"name": "Forensics", "category": "Attacks & Defences"},
    "C9": {"name": "Cryptography", "category": "Systems Security"},
    "C10": {"name": "Operating Systems & Virtualisation Security", "category": "Systems Security"},
    "C11": {"name": "Distributed Systems Security", "category": "Systems Security"},
    "C12": {"name": "Formal Methods for Security", "category": "Systems Security"},
    "C13": {"name": "Authentication, Authorisation & Accountability", "category": "Systems Security"},
    "D14": {"name": "Software Security", "category": "Software & Platform Security"},
    "D15": {"name": "Web & Mobile Security", "category": "Software & Platform Security"},
    "D16": {"name": "Secure Software Lifecycle", "category": "Software & Platform Security"},
    "E17": {"name": "Applied Cryptography", "category": "Infrastructure Security"},
    "E18": {"name": "Network Security", "category": "Infrastructure Security"},
    "E19": {"name": "Hardware Security", "category": "Infrastructure Security"},
    "E20": {"name": "Cyber-Physical Systems Security", "category": "Infrastructure Security"},
    "E21": {"name": "Physical Layer & Telecommunications Security", "category": "Infrastructure Security"},
}


# ============================================================================
# Knowledge node model
# ============================================================================
@dataclass
class KnowledgeNode:
    concept_id: str
    title: str
    ka_ref: str                      # CyBOK KA code, e.g. "A1"
    category: str                    # CyBOK category name
    plain_definition: str           # 2-4 sentences, plain language
    analogy: str                     # everyday intuitive analogy
    core_pillars: List[str]          # principles & pillars
    technical_domains: List[str]     # practical mechanics / domains
    real_world: List[str]            # real-world examples & standards
    keywords: List[str]              # matcher aliases (incl. typo variants)
    detection_telemetry: List[str] = field(default_factory=list)  # SOC lens only where relevant
    comparison_table: Optional[Dict[str, Any]] = None              # {"headers": [...], "rows": [[...]]}
    mapped_lab_ids: List[str] = field(default_factory=list)        # validated against LAB_REPOSITORY
    roman_urdu: List[str] = field(default_factory=list)            # Roman Urdu / Urdu aliases


# ============================================================================
# Node catalogue — Category A (Human, Organisational & Regulatory)
# ============================================================================

# ============================================================================
# Dynamic Node Loader from data/knowledge/
# ============================================================================
def _find_knowledge_directory() -> str:
    """Locate data/knowledge directory reliably."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cand = os.path.join(base_dir, "data", "knowledge")
    if os.path.isdir(cand):
        return cand
    alt = os.path.join(os.getcwd(), "data", "knowledge")
    if os.path.isdir(alt):
        return alt
    return cand


def load_cybok_nodes() -> List[KnowledgeNode]:
    """Load CyBOK nodes from structured JSON repository."""
    kdir = _find_knowledge_directory()
    npath = os.path.join(kdir, "cybok", "nodes.json")
    if not os.path.isfile(npath):
        logger.error(f"CyBOK nodes file missing at {npath}")
        return []
    try:
        with open(npath, "r", encoding="utf-8") as fp:
            raw_nodes = json.load(fp)
        nodes = [KnowledgeNode(**item) for item in raw_nodes]
        return nodes
    except Exception as e:
        logger.error(f"Failed to deserialize CyBOK nodes: {e}")
        return []


def load_knowledge_json(subpath: str) -> Optional[Dict[str, Any]]:
    """Utility to load framework and reference JSON files."""
    kdir = _find_knowledge_directory()
    fpath = os.path.join(kdir, subpath)
    if os.path.isfile(fpath):
        try:
            with open(fpath, "r", encoding="utf-8") as fp:
                return json.load(fp)
        except Exception as e:
            logger.error(f"Error reading {fpath}: {e}")
    return None


_NODES: List[KnowledgeNode] = load_cybok_nodes()

_WORD_RE = re.compile(r"[^a-z0-9\s]+")

# Phrase-level typo/compaction fixes (applied before word-level fixes).
_PHRASE_FIXES: List[Tuple[str, str]] = [
    ("zerotrust", "zero trust"),
    ("zero-trust", "zero trust"),
    ("passthehash", "pass the hash"),
    ("sqli", "sql injection"),
    ("sqlinjection", "sql injection"),
    ("itvsot", "it vs ot"),
    ("otvsit", "ot vs it"),
    ("ciatriad", "cia triad"),
]

# Word-level typo dictionary (common misspellings learners actually type).
_WORD_FIXES: Dict[str, str] = {
    "secuirty": "security",
    "securty": "security",
    "securtiy": "security",
    "cybersecuirty": "cyber security",
    "injeciton": "injection",
    "cryptograpy": "cryptography",
    "cryptogaphy": "cryptography",
    "athentication": "authentication",
    "authentcation": "authentication",
    "autherization": "authorization",
    "forrensics": "forensics",
    "forenscis": "forensics",
    "malaware": "malware",
    "malwere": "malware",
    "randsomware": "ransomware",
    "ransomwere": "ransomware",
    "kerborasting": "kerberoasting",
    "kerberoast": "kerberoasting",
    "fisihing": "phishing",
    "phsihing": "phishing",
    "firewlal": "firewall",
    "encyption": "encryption",
    "encrypton": "encryption",
    "hackng": "hacking",
    "vulnerabilty": "vulnerability",
    "vulnerbility": "vulnerability",
    "thret": "threat",
    "incidant": "incident",
    "incendent": "incident",
}

# Interrogative / conversational prefixes to strip (English + Roman Urdu).
_PREFIX_RE = re.compile(
    r"^(?:what\s+is\s+the\s+difference\s+between|what\s+is\s+difference\s+between|"
    r"what\s+is\s+the\s+|what\s+is\s+|what\s+are\s+|what\s+does\s+|whats\s+|"
    r"difference\s+between|diff\s+between|difference\s+of|"
    r"can\s+you\s+explain|could\s+you\s+explain|please\s+explain|explain\s+to\s+me\s+|explain\s+|"
    r"define\s+|describe\s+|tell\s+me\s+about\s+|tell\s+me\s+|"
    r"how\s+does\s+|how\s+do\s+|why\s+is\s+|why\s+does\s+|"
    r"i\s+want\s+to\s+know\s+about\s+|help\s+me\s+understand\s+|give\s+me\s+an\s+overview\s+of\s+|"
    r"kya\s+hai\s+ye\s+|kya\s+hota\s+hai\s+|kya\s+hai\s+|kia\s+hai\s+|"
    r"samjha\s+do\s+|samjhao\s+|samjha\s+|bata\s+do\s+|batao\s+|"
    r"overview\s+of\s+|about\s+)\s*",
    re.IGNORECASE,
)

# Trailing conversational suffixes (Roman Urdu / politeness).
_SUFFIX_RE = re.compile(
    r"\s*(?:kya\s+hai|kya\s+hota\s+hai|kia\s+hai|samjhao|samjha\s+do|batao|bata\s+do|"
    r"please|plz|means|mean|exactly)\s*[?.!]*\s*$",
    re.IGNORECASE,
)


def _normalize(text: str) -> str:
    """Lowercase, strip punctuation, fix common typos, collapse whitespace."""
    lowered = (text or "").lower().strip()
    out = _WORD_RE.sub(" ", lowered)
    for bad, good in _PHRASE_FIXES:
        if bad != good:
            out = out.replace(bad, good)
    words = [_WORD_FIXES.get(w, w) for w in out.split()]
    out = " ".join(words)
    out = re.sub(r"\s+", " ", out).strip()
    return out


def _query_variants(text: str) -> List[str]:
    """Build every normalized surface form worth matching against."""
    norm = _normalize(text)
    if not norm:
        return []
    stripped = _PREFIX_RE.sub("", norm)
    stripped = _SUFFIX_RE.sub("", stripped)
    stripped = re.sub(r"\s+", " ", stripped).strip(" ?.!")
    variants = [norm]
    if stripped and stripped != norm:
        variants.append(stripped)
    return [v for v in variants if len(v) >= 2]


# ============================================================================
# Pedagogical renderer — natural Claude/ChatGPT-style concept layout
# ============================================================================
def _bullets(items: List[str]) -> str:
    return "\n".join(f"- {item}" for item in items if item)


def _render_table(spec: Dict[str, Any]) -> str:
    headers = spec.get("headers", [])
    rows = spec.get("rows", [])
    caption = spec.get("caption", "")
    if not headers or not rows:
        return ""
    lines: List[str] = []
    if caption:
        lines.append(f"**{caption}**")
        lines.append("")
    lines.append("| " + " | ".join(headers) + " |")
    lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(lines)


# ============================================================================
# KnowledgeEngine
# ============================================================================
class KnowledgeEngine:
    """Local, offline CyBOK concept answer engine.

    Guarantees:
      * No network I/O, no tokens, no external dependency beyond the lab
        catalog (data/labs/*.json).
      * High-confidence matches return fully-rendered pedagogical markdown
        in well under 10 ms.
      * `mapped_lab_ids` are validated against the real lab catalog at
        load time so suggested chips are always real, clickable labs.
    """

    HIGH_CONFIDENCE = 60          # minimum score for an instant engine answer
    MAX_SUGGESTED_LABS = 2

    def __init__(self, nodes: List[KnowledgeNode]):
        self.nodes: List[KnowledgeNode] = list(nodes)
        self._by_id: Dict[str, KnowledgeNode] = {}
        self._validate_labs()
        for node in self.nodes:
            if node.concept_id in self._by_id:
                raise ValueError(f"Duplicate knowledge node id: {node.concept_id}")
            self._by_id[node.concept_id] = node
        # Precompile every keyword pattern once so lookups stay <10ms.
        # Index entry: (node, n_keywords, [(kw_norm, exact_set, pattern)])
        self._index: List[Tuple[KnowledgeNode, int, List[Tuple[str, re.Pattern]]]] = []
        for node in self.nodes:
            entries: List[Tuple[str, re.Pattern]] = []
            seen: set = set()
            for kw in node.keywords:
                kw_norm = _normalize(kw)
                if not kw_norm or kw_norm in seen:
                    continue
                seen.add(kw_norm)
                pattern = re.compile(r"(?:^|\s)" + re.escape(kw_norm) + r"(?:\s|$)")
                entries.append((kw_norm, pattern))
            self._index.append((node, len(entries), entries))

    # ------------------------------------------------------------------
    # Lab catalog binding
    # ------------------------------------------------------------------
    def _validate_labs(self) -> None:
        """Drop mapped lab IDs that are not real catalog entries."""
        for node in self.nodes:
            valid = [lid for lid in node.mapped_lab_ids if lid in LAB_REPOSITORY]
            dropped = set(node.mapped_lab_ids) - set(valid)
            if dropped:
                logger.warning(
                    "Node %s references unknown lab ids %s — dropping them",
                    node.concept_id, sorted(dropped),
                )
            node.mapped_lab_ids = valid

    # ------------------------------------------------------------------
    # Matching
    # ------------------------------------------------------------------
    def lookup(self, query: str) -> Tuple[Optional[KnowledgeNode], float]:
        """Fuzzy-match a query to a knowledge node.

        Returns (node, score) where score is 0..100; node is None when
        nothing clears the noise floor (the caller applies the threshold).

        Tie-breaks prefer the longer matched keyword, then the more
        focused node (fewer keywords), so 'what is ransomware' resolves
        to the dedicated ransomware node rather than the general malware
        KA that happens to share the keyword.
        """
        variants = _query_variants(query)
        if not variants:
            return None, 0.0
        best_key: Tuple[float, float, float] = (0.0, 0.0, 0.0)
        best_node: Optional[KnowledgeNode] = None
        best_score = 0.0
        for node, n_keywords, entries in self._index:
            node_score = 0.0
            matched_len = 0.0
            for kw_norm, pattern in entries:
                candidate = 0.0
                for variant in variants:
                    if variant == kw_norm:
                        candidate = 100.0
                        break
                    if pattern.search(variant):
                        # Longer keyword matches are more specific.
                        candidate = max(candidate, 60.0 + min(float(len(kw_norm)), 39.0))
                if candidate > node_score:
                    node_score = candidate
                    matched_len = float(len(kw_norm))
            if node_score <= 0.0:
                continue
            key = (node_score, matched_len, -float(n_keywords))
            if key > best_key:
                best_key = key
                best_node = node
                best_score = node_score
        return best_node, best_score

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------
    def render(self, node: KnowledgeNode) -> str:
        """Render a node as natural, pedagogical markdown.

        Layout adapts: pure concepts get no forced SOC telemetry section;
        attack/detection topics include the Detection Telemetry lens.
        """
        ka = CYBOK_KA_INDEX.get(node.ka_ref, {})
        ka_name = ka.get("name", node.ka_ref)
        parts: List[str] = []
        parts.append(f"## {node.title}")
        parts.append("")
        parts.append(node.plain_definition)
        parts.append("")
        parts.append(f"> **Everyday analogy:** {node.analogy}")
        parts.append("")
        parts.append("### Core Pillars & Principles")
        parts.append(_bullets(node.core_pillars))
        parts.append("")
        parts.append("### Practical Mechanics & Technical Domains")
        parts.append(_bullets(node.technical_domains))
        parts.append("")
        if node.comparison_table:
            table_md = _render_table(node.comparison_table)
            if table_md:
                parts.append(table_md)
                parts.append("")
        if node.detection_telemetry:
            parts.append("### Detection Telemetry — SOC Lens")
            parts.append(_bullets(node.detection_telemetry))
            parts.append("")
        parts.append("### Real-World Examples & Industry Standards")
        parts.append(_bullets(node.real_world))
        parts.append("")
        parts.append(
            f"*CyBOK {ka_name} ({node.ka_ref}) · answered locally by the "
            f"offline knowledge engine in 0 tokens.*"
        )
        return "\n".join(parts).strip()

    # ------------------------------------------------------------------
    # Lab recommendation chips (real catalog objects only)
    # ------------------------------------------------------------------
    def suggest_labs(self, node: Optional[KnowledgeNode], query: str) -> List[Dict[str, str]]:
        """Return up to 2 verified lab objects: {"id", "title", "category"}."""
        chosen: List[Dict[str, str]] = []
        if node is not None:
            for lab_id in node.mapped_lab_ids:
                lab = LAB_REPOSITORY.get(lab_id)
                if not lab:
                    continue
                chosen.append({
                    "id": lab["id"],
                    "title": lab.get("title", lab["id"]),
                    "category": lab.get("category", "General"),
                })
                if len(chosen) >= self.MAX_SUGGESTED_LABS:
                    return chosen
        # Fallback: score the catalog by keyword overlap with the query.
        if len(chosen) < self.MAX_SUGGESTED_LABS:
            norm = _normalize(query)
            tokens = set(norm.split()) if norm else set()
            scored: List[Tuple[float, str]] = []
            for lab_id, lab in LAB_REPOSITORY.items():
                if any(c["id"] == lab_id for c in chosen):
                    continue
                title = lab.get("title", "").lower()
                category = lab.get("category", "").lower()
                objectives = " ".join(lab.get("learning_objectives", [])).lower()
                haystack = f"{title} {category} {objectives}"
                overlap = sum(1 for t in tokens if t and len(t) > 3 and t in haystack)
                if overlap > 0:
                    scored.append((float(overlap), lab_id))
            scored.sort(key=lambda pair: (-pair[0], pair[1]))
            for _, lab_id in scored:
                lab = LAB_REPOSITORY[lab_id]
                chosen.append({
                    "id": lab["id"],
                    "title": lab.get("title", lab["id"]),
                    "category": lab.get("category", "General"),
                })
                if len(chosen) >= self.MAX_SUGGESTED_LABS:
                    break
        return chosen

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def answer(self, query: str) -> Optional[Dict[str, Any]]:
        """High-confidence instant answer, or None to defer to the LLM."""
        started = time.perf_counter()
        if not query or not query.strip():
            return None
        node, score = self.lookup(query)
        if node is None or score < self.HIGH_CONFIDENCE:
            return None
        variants = _query_variants(query)
        matched_keywords = []
        for keyword in [node.title, *node.keywords]:
            normalized_keyword = _normalize(keyword)
            if not normalized_keyword:
                continue
            pattern = re.compile(r"(?<![a-z0-9])" + re.escape(normalized_keyword) + r"(?![a-z0-9])")
            if any(variant == normalized_keyword or pattern.search(variant) for variant in variants):
                matched_keywords.append(normalized_keyword)
        matched_keyword = max(matched_keywords, key=len, default="")
        markdown = self.render(node)
        labs = self.suggest_labs(node, query)
        latency_ms = (time.perf_counter() - started) * 1000.0
        return {
            "node_id": node.concept_id,
            "title": node.title,
            "ka_ref": node.ka_ref,
            "matched_keyword": matched_keyword,
            "markdown": markdown,
            "suggested_labs": labs,
            "confidence": round(min(score / 100.0, 1.0), 2),
            "latency_ms": round(latency_ms, 2),
            "model_used": ENGINE_ID,
            "tokens_used": 0,
        }

    def get_node(self, concept_id: str) -> Optional[KnowledgeNode]:
        return self._by_id.get(concept_id)

    def stats(self) -> Dict[str, Any]:
        from pathlib import Path

        ka_coverage = sorted({n.ka_ref for n in self.nodes})
        provenance_path = Path(__file__).resolve().parents[1] / "data" / "knowledge" / "cybok" / "provenance.json"
        provenance = None
        if provenance_path.exists():
            try:
                provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                provenance = None
        return {
            "engine": ENGINE_ID,
            "nodes": len(self.nodes),
            "cybok_version": "1.1.0",
            "taxonomy_version": "1.2.0",
            "ka_covered": len(ka_coverage),
            "ka_total": len(CYBOK_KA_INDEX),
            "labs_in_catalog": len(LAB_REPOSITORY),
            "offline": True,
            "provenance": provenance,
        }


# Shared singleton (import-safe: no LLM dependency, no network access).
knowledge_engine = KnowledgeEngine(_NODES)


__all__ = [
    "KnowledgeEngine",
    "KnowledgeNode",
    "knowledge_engine",
    "CYBOK_KA_INDEX",
    "ENGINE_ID",
]
