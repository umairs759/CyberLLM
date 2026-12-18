"""Conservative, deterministic query parsing for retrieval and answer shaping.

The user's original text is always preserved. Normalization, entity aliases and
context expansion are suggestions for local routing/retrieval only; they never
replace the user's request or become trusted instructions.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import asdict, dataclass
from typing import Iterable

from services.retrieval.retriever import KA_KEYWORD_MAP


_TECHNICAL_ALIASES: dict[str, tuple[str, tuple[str, ...]]] = {
    "sql injection": ("sql injection", ("sqli", "sqlinjection", "sql-injection")),
    "cross-site scripting": ("cross-site scripting", ("xss", "cross site scripting")),
    "cross-site request forgery": ("cross-site request forgery", ("csrf", "cross site request forgery")),
    "server-side request forgery": ("server-side request forgery", ("ssrf", "server side request forgery")),
    "xml external entity": ("xml external entity", ("xxe", "xml external entities")),
    "zero trust": ("zero trust", ("zerotrust", "zero-trust")),
    "pass the hash": ("pass the hash", ("passthehash", "pass-the-hash")),
    "multi-factor authentication": ("multi-factor authentication", ("mfa", "two-factor authentication", "2fa")),
    "identity and access management": ("identity and access management", ("iam", "identity access management")),
    "security information and event management": ("security information and event management", ("siem",)),
    "endpoint detection and response": ("endpoint detection and response", ("edr",)),
    "security orchestration automation and response": ("security orchestration automation and response", ("soar",)),
    "transport layer security": ("transport layer security", ("tls",)),
    "public key infrastructure": ("public key infrastructure", ("pki",)),
    "large language model security": ("large language model security", ("llm security", "ai security")),
    "retrieval augmented generation security": ("retrieval augmented generation security", ("secure rag", "rag security")),
    "industrial control systems": ("industrial control systems", ("ics", "scada", "ot security")),
    "software bill of materials": ("software bill of materials", ("sbom",)),
}

_ALIAS_TO_ENTITY: dict[str, tuple[str, tuple[str, ...]]] = {}
for _canonical, (_label, _aliases) in _TECHNICAL_ALIASES.items():
    _ALIAS_TO_ENTITY[_canonical] = (_label, ())
    for _alias in _aliases:
        _ALIAS_TO_ENTITY[_alias] = (_label, ())

_KNOWN_TYPOS = {
    "secuirty": "security", "securty": "security", "securtiy": "security",
    "vunerability": "vulnerability", "vulnerabilty": "vulnerability",
    "cryptograpy": "cryptography", "authentcation": "authentication",
    "phising": "phishing", "randsomware": "ransomware",
    "incidant": "incident", "sqli": "sql injection", "zerotrust": "zero trust",
    "passthehash": "pass the hash",
}

_INTENT_PATTERNS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("definition", (r"\bwhat\s+(?:is|are)\b", r"\bdefine\b", r"\bmeaning\b", r"\bmatlab\b", r"\bkya\s+(?:hai|he|hota)\b", r"\bkia\s+(?:hai|hota)\b")),
    ("explanation", (r"\bexplain\b", r"\bdescribe\b", r"\bhow\s+does\b", r"\bhow\s+do\b", r"\bsamjhao\b", r"\bsamjha\s+do\b", r"\bbatao\b", r"\bwhat\s+happens\b")),
    ("comparison", (r"\bcompare\b", r"\bdifference\b", r"\bversus\b", r"\bvs\.?\b", r"\bfarq\b", r"\bmuqabla\b", "فرق")),
    ("troubleshooting", (r"\btroubleshoot\b", r"\bdebug\b", r"\bnot\s+working\b", r"\bfails?\b", r"\berror\b", r"\bissue\b", r"\bfix\b")),
    ("defensive_guidance", (r"\bprevent\w*\b", r"\bmitigat\w*\b", r"\bprotect\w*\b", r"\bdefen[cs]\w*\b", r"\bharden\w*\b", r"\bremediat\w*\b", r"\bsecure\w*\b", r"\breduc\w*\s+(?:the\s+|this\s+|that\s+|their\s+|our\s+|your\s+)?(?:risk|impact|exposure)\b", r"\bminimi[sz]\w*\b", r"\bbachao\b", r"\brok\w*\s+tham\b")),
    ("configuration", (r"\bconfigur\w*\b", r"\bset\s+up\b", r"\bsetup\b", r"\bconfigure\b", r"\bpolicy\b", r"\bheader\w*\b")),
    ("code_review", (r"\breview\s+(?:this\s+)?code\b", r"\bcode\s+review\b", r"\baudit\s+(?:this\s+)?(?:code|config)\b", r"\bsecure\s+coding\b")),
    ("incident_response", (r"\bincident\b", r"\btriage\b", r"\bsuspicious\b", r"\balert\b", r"\blog\s+analysis\b", r"\bcontainment\b")),
    ("threat_modeling", (r"\bthreat\s+model\w*\b", r"\battack\s+surface\b", r"\bthreat\s+scenario\b")),
    ("architecture", (r"\barchitect\w*\b", r"\bdesign\s+(?:a|an|the)\b", r"\bhow\s+should\s+we\s+build\b")),
    ("learning_path", (r"\blearn\w*\b", r"\bstudy\s+plan\b", r"\bfrom\s+beginner\s+to\s+advanced\b", r"\bcertification\b", r"\broadmap\b")),
    ("research_summary", (r"\bresearch\b", r"\bsummar(?:y|ize|ise)\b", r"\bpaper\b", r"\bwhat\s+changed\b", r"\blatest\b", r"\brecent\b", r"\byesterday\b", r"\btoday\b")),
    ("assessment", (r"\bsecurity\s+assessment\b", r"\bvulnerability\s+assessment\b", r"\bassess\w*\b", r"\bevaluat\w*\b")),
    ("multi_step", (r"\bstep\s+by\s+step\b", r"\bfrom\s+beginner\s+to\s+advanced\b", r"\bwalk\s+me\s+through\b", r"\bend\s+to\s+end\b")),
    ("citation_request", (r"\bcitations?\b", r"\bsources?\b", r"\breferences?\b", r"\bwhere\s+is\s+this\s+documented\b")),
)

_FOLLOW_UP = re.compile(
    r"\b(?:it|its|this|that|these|those|them|they|the\s+same|the\s+previous|earlier|above)\b"
    r"|\b(?:what\s+about|another\s+example|explain\s+more|continue|go\s+deeper|repeat\s+that)\b"
    r"|\b(?:iska|is\s+ka|uska|us\s+ka|yeh|ye|woh|wo|pichla|pehle\s+wala)\b",
    re.IGNORECASE,
)

_PREFERENCE_PATTERNS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("progressive", (r"\bbeginner\s+to\s+advanced\b", r"\bbasics\s+to\s+advanced\b")),
    ("beginner", (r"\bbeginner\b", r"\bsimple\s+words?\b", r"\bin\s+simple\s+terms\b", r"\beasy\s+to\s+understand\b", r"\basaan\s+alfaz\b")),
    ("intermediate", (r"\bintermediate\b",)),
    ("advanced", (r"\badvanced\b", r"\bdeep\s+dive\b", r"\bunder\s+the\s+hood\b", r"\bprotocol\s+level\b")),
    ("professional", (r"\bprofessional\b", r"\bexpert\b", r"\bproduction\s+grade\b")),
)

_CURRENT_OR_LOCAL_CONTEXT = re.compile(
    r"\b(?:today|currently|latest|newest|recent|as\s+of|this\s+week|this\s+month|"
    r"our\s+organization|our\s+environment|our\s+network|in\s+production\s+here)\b",
    re.IGNORECASE,
)


def normalize_query(query: str) -> str:
    """Normalize Unicode and whitespace while preserving words and punctuation."""
    if not isinstance(query, str):
        return ""
    text = unicodedata.normalize("NFKC", query).replace("\u200b", "").replace("\ufeff", "")
    return re.sub(r"\s+", " ", text).strip()


def _matches(text: str, phrase: str) -> bool:
    pattern = r"(?<!\w)" + re.escape(phrase) + r"(?!\w)"
    return re.search(pattern, text, flags=re.IGNORECASE) is not None


def _entities(query: str) -> list[dict[str, object]]:
    text = normalize_query(query).casefold()
    found: dict[str, dict[str, object]] = {}

    for ka_code, terms in KA_KEYWORD_MAP.items():
        for term in sorted(terms, key=len, reverse=True):
            if _matches(text, term):
                entry = found.setdefault(term, {"name": term, "matched_as": term, "knowledge_areas": []})
                areas = entry["knowledge_areas"]
                if isinstance(areas, list) and ka_code not in areas:
                    areas.append(ka_code)

    for alias, (label, _) in _ALIAS_TO_ENTITY.items():
        if _matches(text, alias):
            matched = found.setdefault(label, {"name": label, "matched_as": alias, "knowledge_areas": []})
            areas = matched["knowledge_areas"]
            inferred_areas = [ka for ka, terms in KA_KEYWORD_MAP.items() if any(_matches(label, term) or _matches(alias, term) for term in terms)]
            if label in {"sql injection", "cross-site scripting", "cross-site request forgery", "server-side request forgery", "xml external entity"} and "D15" not in inferred_areas:
                inferred_areas.append("D15")
            if label == "industrial control systems" and "E20" not in inferred_areas:
                inferred_areas.append("E20")
            if isinstance(areas, list):
                areas.extend(ka for ka in inferred_areas if ka not in areas)

    # Conservative interpretation of plain-language descriptions.
    if re.search(r"\b(?:database|db|website|web\s+site)\b", text) and re.search(r"\b(?:input\s+field|user\s+input|input\s+validation|manipulat\w*|query)\b", text):
        found.setdefault("sql injection", {"name": "sql injection", "matched_as": "database/input description", "knowledge_areas": ["D15"]})
    if re.search(r"\b(?:does\s+not|doesn't|without|fails?\s+to)\b", text) and re.search(r"\b(?:validat\w*|sanitize\w*|encode\w*)\b", text) and re.search(r"\b(?:web|website|browser|input|application)\b", text):
        found.setdefault("input validation", {"name": "input validation", "matched_as": "plain-language description", "knowledge_areas": ["D15", "D16"]})

    # Known misspellings are surfaced as suggestions; the original is unchanged.
    tokens = re.findall(r"[\w-]+", text, flags=re.UNICODE)
    for token in tokens:
        corrected = _KNOWN_TYPOS.get(token)
        if not corrected:
            continue
        if corrected in _ALIAS_TO_ENTITY:
            label, _ = _ALIAS_TO_ENTITY[corrected]
            found.setdefault(label, {"name": label, "matched_as": token, "knowledge_areas": []})
        else:
            for ka_code, terms in KA_KEYWORD_MAP.items():
                for term in terms:
                    if _matches(term, corrected):
                        found.setdefault(corrected, {"name": corrected, "matched_as": token, "knowledge_areas": [ka_code]})

    return list(found.values())


def _detect_language(query: str) -> str:
    if re.search(r"[\u0600-\u06ff]", query):
        return "urdu_script_or_related"
    if re.search(r"\b(?:kya|kia|hai|hay|hota|hoti|samjhao|samjha|batao|yaar|kaise|kaisa|ke|mein|mujhe|iska|uska|farq)\b", query, re.IGNORECASE):
        return "roman_urdu_or_hinglish"
    return "english_or_unknown"


def _detect_intents(query: str) -> list[str]:
    text = normalize_query(query).casefold()
    intents = [label for label, patterns in _INTENT_PATTERNS if any(re.search(pattern, text, re.IGNORECASE) for pattern in patterns)]
    return intents or ["general_cyber_question"]


def _prior_topic(prior_user_queries: Iterable[str]) -> list[dict[str, object]]:
    for previous in reversed(list(prior_user_queries)[-5:]):
        if not isinstance(previous, str) or not previous.strip():
            continue
        entities = _entities(previous[:2000])
        if entities:
            return entities[:5]
    return []


@dataclass(frozen=True)
class QueryUnderstanding:
    original_query: str
    normalized_query: str
    intents: list[str]
    entities: list[dict[str, object]]
    language: str
    requested_level: str | None
    multiple_questions: bool
    context_used: bool
    needs_clarification: bool
    clarification_prompt: str | None
    retrieval_query: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def understand_query(query: str, prior_user_queries: Iterable[str] = ()) -> QueryUnderstanding:
    """Extract query hints while retaining the exact user wording separately."""
    original = query if isinstance(query, str) else str(query or "")
    normalized = normalize_query(original)
    lowered = normalized.casefold()
    entities = _entities(normalized)
    dependent = _FOLLOW_UP.search(lowered) is not None
    context_entities = _prior_topic(prior_user_queries) if dependent else []
    context_used = bool(context_entities)

    known_names = {str(entity["name"]) for entity in entities}
    for entity in context_entities:
        if entity["name"] not in known_names:
            entities.append({**entity, "from_context": True})
            known_names.add(str(entity["name"]))

    level = next((label for label, patterns in _PREFERENCE_PATTERNS if any(re.search(p, lowered) for p in patterns)), None)
    question_count = original.count("?")
    multiple = (
        question_count > 1
        or bool(re.search(r"\b(?:is that true|is this true|correct me if|am i right|is that right)\b", lowered))
        or bool(re.search(r"\b(?:also|and then|plus)\b.+\b(?:compare|explain|how|what|why)\b", lowered))
    )
    needs_clarification = dependent and not context_used
    clarification = "Which security topic are you referring to?" if needs_clarification else None

    retrieval_parts: list[str] = []
    if context_used:
        retrieval_parts.extend(str(item["name"]) for item in context_entities)
    retrieval_parts.extend(str(item["name"]) for item in entities if item.get("matched_as") != item.get("name"))
    retrieval_parts.append(normalized)
    retrieval_query = " ".join(dict.fromkeys(part for part in retrieval_parts if part))

    return QueryUnderstanding(
        original_query=original,
        normalized_query=normalized,
        intents=_detect_intents(normalized),
        entities=entities,
        language=_detect_language(normalized),
        requested_level=level,
        multiple_questions=multiple,
        context_used=context_used,
        needs_clarification=needs_clarification,
        clarification_prompt=clarification,
        retrieval_query=retrieval_query,
    )


def requires_current_or_local_evidence(query: str, intents: Iterable[str] = ()) -> bool:
    """Detect requests that cannot be answered safely from static generic knowledge."""
    return "research_summary" in set(intents) or _CURRENT_OR_LOCAL_CONTEXT.search(normalize_query(query)) is not None


def knowledge_answer_matches_hints(answer: dict[str, object] | None, understanding: QueryUnderstanding) -> bool:
    """Reject an offline ontology result that conflicts with recognized user-topic hints."""
    if not answer:
        return False
    hinted_areas = {
        area
        for entity in understanding.entities
        for area in entity.get("knowledge_areas", [])
        if isinstance(area, str)
    }
    if hinted_areas and answer.get("ka_ref") not in hinted_areas:
        return False
    matched_keyword = str(answer.get("matched_keyword", "")).casefold().strip()
    generic_keywords = {"security", "cyber security", "cybersecurity", "information security", "infosec"}
    if not hinted_areas and matched_keyword in generic_keywords:
        significant_words = re.findall(r"[a-z0-9]+", understanding.normalized_query.casefold())
        # Generic umbrella matches may answer a short definition query, but
        # should not displace a detailed, differently scoped request.
        if len(significant_words) > 6:
            return False
    return True
