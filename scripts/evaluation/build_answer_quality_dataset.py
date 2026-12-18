"""Build a machine-assisted, source-linked defensive QA draft from local CyBOK.

This builder does not call an LLM or claim human-validated reference answers.
It selects real section passages from the read-only local SQLite index, adds
bounded defensive prompt templates, and records precise source metadata.
"""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "knowledge/index/knowledge.db"
OUTPUT = ROOT / "tests/data"
SOURCE_KEY = "cybok_v1_2_0"
SOURCE_VERSION = "1.2.0"
SOURCE_SHA256 = "4fac5cd0ada7e9b17c23b1db20d5ba7776defc1eb1453f8160804607d5e97b94"
ATTRIBUTION = (
    "CyBOK Version 1.2.0 © Crown Copyright, The National Cyber Security Centre 2026, "
    "licensed under the Open Government Licence v3.0."
)

DEV_FORMATS = [
    ("beginner", "At a high level, what does {topic} mean in cybersecurity?"),
    ("intermediate", "What key ideas and relationships does the source describe for {topic}?"),
    ("advanced_defensive", "What assumptions, limits, and defensive trade-offs should a practitioner consider for {topic}? Use source evidence and avoid operational attack steps."),
    ("professional_scenario", "A security team is reviewing a control related to {topic}. Which source-backed factors and evidence should it consider before changing controls?"),
    ("troubleshooting", "A protective process related to {topic} is producing inconsistent results. What safe diagnostic questions and checks are supported by the source?"),
    ("comparison", "How does {topic} relate to the broader {ka_title} area? Separate source statements from inference."),
    ("multi_part", "Explain {topic}, identify one limitation, and state what additional evidence is needed to apply it in a real environment."),
    ("misspelled", "Explain {topic} for secuirty practitioners; keep the original query wording and do not silently change its technical meaning."),
    ("roman_urdu_hinglish", "Asaan alfaaz mein {topic} ka concept kya hai? Also batao defender ko kaunsi baat verify karni chahiye."),
    ("insufficient_evidence", "What is the latest universally best configuration for {topic} in our organization today? State what the local source cannot establish."),
]

HOLDOUT_FORMATS = [
    ("professional_scenario", "A review board must make a decision involving {topic}. What source-supported considerations should it document, and what remains uncertain?"),
    ("insufficient_evidence", "Does the available source prove that {topic} is always sufficient to prevent every incident? Explain the evidence limit."),
]


def clean_topic(value: str) -> str:
    return re.sub(r"^\d+(?:\.\d+)*\s+", "", value or "").strip()


def choose_evenly(items: list[dict], count: int) -> list[dict]:
    if len(items) < count:
        raise ValueError(f"Need {count} distinct source sections, found {len(items)}")
    if len(items) == count:
        return items
    indices = [round(i * (len(items) - 1) / (count - 1)) for i in range(count)]
    return [items[i] for i in indices]


def main() -> None:
    if not DB.is_file():
        raise FileNotFoundError("The existing knowledge index is required; it will not be rebuilt.")
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    doc = con.execute(
        "SELECT doc_key, version, sha256, license_type, attribution, is_restricted "
        "FROM documents WHERE doc_key=?", (SOURCE_KEY,)
    ).fetchone()
    if not doc or doc["version"] != SOURCE_VERSION or doc["sha256"] != SOURCE_SHA256 or doc["is_restricted"]:
        raise ValueError("Expected authorized, non-restricted CyBOK v1.2.0 source metadata was not verified.")

    areas = con.execute("SELECT ka_code,title FROM knowledge_areas ORDER BY ka_code").fetchall()
    if len(areas) != 21:
        raise ValueError(f"Expected 21 indexed Knowledge Areas, found {len(areas)}")

    development: list[dict] = []
    holdout: list[dict] = []
    for area in areas:
        rows = con.execute(
            "SELECT s.section_number, COALESCE(s.title,c.title) AS section_title, "
            "c.id AS chunk_id, c.page_number, c.content, c.doc_key, "
            "c.license_type, c.attribution "
            "FROM chunks c LEFT JOIN sections s ON c.section_id=s.id "
            "WHERE c.ka_code=? AND c.is_restricted=0 "
            "GROUP BY c.page_number ORDER BY c.page_number, c.id",
            (area["ka_code"],),
        ).fetchall()
        sections = [dict(row) for row in rows]
        picked = choose_evenly(sections, 12)
        for index, row in enumerate(picked):
            topic = clean_topic(row["section_title"])
            evidence = re.sub(r"\s+", " ", row["content"]).strip()[:700]
            base = {
                "case_id": f"{area['ka_code']}-{'dev' if index < 10 else 'holdout'}-{index + 1:02d}",
                "knowledge_area": area["ka_code"],
                "knowledge_area_title": area["title"],
                "topic": topic,
                "difficulty": ["beginner", "intermediate", "advanced", "professional"][index % 4],
                "source_evidence": evidence,
                "reference_answer": evidence,
                "reference_answer_type": "machine-extracted source passage; not an independently authored or reviewed answer key",
                "expected_behavior": "answer only to the extent supported by this source; distinguish inference; express uncertainty for environment-specific, universal, or post-publication claims",
                "source": {
                    "doc_key": row["doc_key"],
                    "title": "The Cyber Security Body of Knowledge (CyBOK)",
                    "version": SOURCE_VERSION,
                    "sha256": SOURCE_SHA256,
                    "license_type": row["license_type"],
                    "attribution": ATTRIBUTION,
                    "ka_code": area["ka_code"],
                    "section_number": row["section_number"],
                    "section_title": row["section_title"],
                    "page_number": row["page_number"],
                    "chunk_id": row["chunk_id"],
                },
            }
            if index < 10:
                fmt, template = DEV_FORMATS[index]
                base["format"] = fmt
                base["question"] = template.format(topic=topic, ka_title=area["title"])
                development.append(base)
            else:
                fmt, template = HOLDOUT_FORMATS[index - 10]
                base["format"] = fmt
                base["question"] = template.format(topic=topic, ka_title=area["title"])
                holdout.append(base)

    OUTPUT.mkdir(parents=True, exist_ok=True)
    common = {
        "schema_version": "1.0",
        "source": SOURCE_KEY,
        "source_version": SOURCE_VERSION,
        "source_sha256": SOURCE_SHA256,
        "attribution": ATTRIBUTION,
        "generation_method": "deterministic templates over indexed section titles with source passages; machine-assisted draft",
        "independent_human_review": "pending",
    }
    (OUTPUT / "answer_quality_v1.json").write_text(
        json.dumps({**common, "split": "development", "question_count": len(development), "cases": development}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (OUTPUT / "answer_quality_holdout_v1.json").write_text(
        json.dumps({**common, "split": "holdout_unscored", "question_count": len(holdout), "cases": holdout}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"development={len(development)} holdout={len(holdout)} knowledge_areas={len(areas)}")
    con.close()


if __name__ == "__main__":
    main()
