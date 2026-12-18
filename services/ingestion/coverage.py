"""
CyBOK v1.2.0 Taxonomy & 21 Knowledge Area Coverage Registry Generator.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from services.ingestion.database import KnowledgeDatabase
from services.ingestion.path_utils import PROJECT_ROOT


def build_cybok_taxonomy_and_coverage(
    db: KnowledgeDatabase,
    project_root: Path = PROJECT_ROOT,
) -> Dict[str, Any]:
    """Build cybok_v1_2_0.json taxonomy and cybok_coverage_report.{json,md} from live DB."""
    taxonomy_dir = project_root / "knowledge" / "taxonomy"
    reports_dir = project_root / "knowledge" / "reports"
    notes_index_path = project_root / "knowledge" / "notes" / "notes_index.json"
    visual_review_path = project_root / "knowledge" / "evaluations" / "cybok_visual_review.json"
    taxonomy_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    notes_by_ka: Dict[str, List[str]] = {}
    if notes_index_path.exists():
        with open(notes_index_path, "r", encoding="utf-8") as f:
            n_idx = json.load(f)
        for n in n_idx.get("notes", []):
            notes_by_ka.setdefault(n["ka_code"], []).append(n["note_id"])

    visual_reviews: Dict[int, Dict[str, Any]] = {}
    if visual_review_path.exists():
        with open(visual_review_path, "r", encoding="utf-8") as f:
            visual_data = json.load(f)
        visual_reviews = {
            int(item["page_number"]): item for item in visual_data.get("page_reviews", [])
            if item.get("review_status") in {"VISUALLY_REVIEWED_BLANK", "VISUALLY_REVIEWED_SECTION_DIVIDER"}
            and not item.get("technical_content_missed_by_text_extraction", True)
        }

    now = datetime.now(timezone.utc).isoformat()
    taxonomy_areas: List[Dict[str, Any]] = []
    coverage_areas: List[Dict[str, Any]] = []

    with db.connect() as conn:
        ka_rows = conn.execute(
            """
            SELECT ka.id, ka.ka_code, ka.title, ka.category, ka.start_page, ka.end_page,
                   ka.section_count, ka.chunk_count, d.doc_key, d.version, d.license_type, d.attribution
            FROM knowledge_areas ka
            JOIN documents d ON d.id = ka.document_id
            WHERE d.doc_key LIKE 'cybok%'
            ORDER BY ka.start_page ASC
            """
        ).fetchall()

        for ka in ka_rows:
            sections = conn.execute(
                """
                SELECT section_number, title, start_page, end_page
                FROM sections
                WHERE ka_id = ?
                ORDER BY start_page ASC
                """,
                (ka["id"],),
            ).fetchall()

            extracted_pages_cnt = conn.execute(
                """
                SELECT COUNT(DISTINCT page_number) AS c
                FROM chunks
                WHERE ka_id = ? AND page_number BETWEEN ? AND ?
                """,
                (ka["id"], ka["start_page"], ka["end_page"]),
            ).fetchone()["c"]

            eval_rows = conn.execute(
                """
                SELECT question, passed, relevance_score, citation_valid
                FROM evaluation_results
                WHERE ka_code = ?
                ORDER BY id DESC
                LIMIT 5
                """,
                (ka["ka_code"],),
            ).fetchall()

            sec_list = [
                {
                    "section_number": s["section_number"],
                    "title": s["title"],
                    "start_page": s["start_page"],
                    "end_page": s["end_page"],
                }
                for s in sections
            ]

            total_pages = max(1, ka["end_page"] - ka["start_page"] + 1)
            reviewed_noncontent_pages = sorted(
                page for page in visual_reviews if ka["start_page"] <= page <= ka["end_page"]
            )
            unaccounted_pages = max(0, total_pages - extracted_pages_cnt - len(reviewed_noncontent_pages))
            ka_notes = notes_by_ka.get(ka["ka_code"], [])
            eval_passed = sum(1 for e in eval_rows if e["passed"])
            eval_total = len(eval_rows)

            gaps: List[str] = []
            if ka["chunk_count"] == 0:
                gaps.append("No indexed chunks")
            if ka["section_count"] == 0:
                gaps.append("No indexed sections")
            if not ka_notes:
                gaps.append("No generated educational notes")
            if eval_total == 0:
                gaps.append("Evaluation questions not yet executed")
            elif eval_passed < eval_total:
                gaps.append(f"{eval_total - eval_passed} evaluation(s) failed")
            if unaccounted_pages:
                gaps.append(f"{unaccounted_pages} page(s) in range lack extracted text and visual review")

            if ka["chunk_count"] > 0 and ka["section_count"] > 0 and ka_notes and eval_passed > 0 and not gaps:
                coverage_status = "COVERED"
            elif ka["chunk_count"] > 0:
                coverage_status = "INDEXED_PARTIAL"
            else:
                coverage_status = "MISSING"

            taxonomy_areas.append({
                "ka_code": ka["ka_code"],
                "official_title": ka["title"],
                "category": ka["category"],
                "start_page": ka["start_page"],
                "end_page": ka["end_page"],
                "sections": sec_list,
            })

            coverage_areas.append({
                "ka_code": ka["ka_code"],
                "official_title": ka["title"],
                "category": ka["category"],
                "relevant_sections": [s["title"] for s in sec_list],
                "available_source_coverage": coverage_status,
                "indexed_sections": ka["section_count"],
                "extracted_pages": extracted_pages_cnt,
                "total_ka_pages": total_pages,
                "visually_reviewed_noncontent_pages": reviewed_noncontent_pages,
                "unaccounted_pages": unaccounted_pages,
                "indexed_chunks": ka["chunk_count"],
                "generated_original_notes": ka_notes,
                "evaluation_questions_count": eval_total,
                "retrieval_test_results": {
                    "passed": eval_passed,
                    "total": eval_total,
                    "details": [dict(e) for e in eval_rows],
                },
                "remaining_gaps": gaps,
            })

    ka_count_valid = len(taxonomy_areas) == 21

    taxonomy_payload = {
        "schema_version": "1.0",
        "source": "CyBOK Version 1.2.0",
        "validated_ka_count": len(taxonomy_areas),
        "ka_count_matches_21": ka_count_valid,
        "generated_at": now,
        "knowledge_areas": taxonomy_areas,
    }
    with open(taxonomy_dir / "cybok_v1_2_0.json", "w", encoding="utf-8") as f:
        json.dump(taxonomy_payload, f, indent=2)

    coverage_payload = {
        "source": "CyBOK Version 1.2.0",
        "total_knowledge_areas": len(coverage_areas),
        "ka_count_valid": ka_count_valid,
        "generated_at": now,
        "knowledge_areas": coverage_areas,
    }
    with open(reports_dir / "cybok_coverage_report.json", "w", encoding="utf-8") as f:
        json.dump(coverage_payload, f, indent=2)

    md_lines = [
        "# CyBOK v1.2.0 Coverage Report",
        "",
        f"- **Generated At**: {now}",
        f"- **Validated Knowledge Areas**: {len(coverage_areas)} / 21 (`ka_count_valid={ka_count_valid}`)",
        "",
        "| KA | Official Title | Category | Status | Sections | Extracted Pages | Visual non-content pages | Chunks | Notes | Eval | Gaps |",
        "|---|---|---|---|---:|---:|---|---:|---:|---:|---|",
    ]
    for area in coverage_areas:
        ev = area["retrieval_test_results"]
        gaps_str = "; ".join(area["remaining_gaps"]) if area["remaining_gaps"] else "None"
        md_lines.append(
            f"| {area['ka_code']} | {area['official_title']} | {area['category']} | "
            f"{area['available_source_coverage']} | {area['indexed_sections']} | "
            f"{area['extracted_pages']}/{area['total_ka_pages']} | {', '.join(map(str, area['visually_reviewed_noncontent_pages'])) or '—'} | {area['indexed_chunks']} | "
            f"{len(area['generated_original_notes'])} | {ev['passed']}/{ev['total']} | {gaps_str} |"
        )

    with open(reports_dir / "cybok_coverage_report.md", "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines) + "\n")

    return coverage_payload
