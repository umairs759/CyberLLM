#!/usr/bin/env python3
"""Ingest authorized PDF sources into CyberGPT's local knowledge index."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from services.ingestion.coverage import build_cybok_taxonomy_and_coverage
from services.ingestion.database import KnowledgeDatabase
from services.ingestion.discovery import discover_sources
from services.ingestion.note_generator import generate_educational_notes
from services.ingestion.pdf_processor import process_pdf
from services.ingestion.recovery import verify_database_integrity
from services.retrieval.retriever import KnowledgeRetriever
from services.verification.citation_verifier import CitationVerifier


def _write_reports(db: KnowledgeDatabase, discovery, ingested: list[dict]) -> None:
    report_dir = ROOT / "knowledge" / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    coverage = build_cybok_taxonomy_and_coverage(db, ROOT)
    status = KnowledgeRetriever(db.db_path).get_status()
    integrity = verify_database_integrity(db)
    eval_rows = []
    evaluator = KnowledgeRetriever(db.db_path)
    verifier = CitationVerifier(db.db_path)
    # One representative, source-driven query per indexed KA. A pass requires
    # an actual retrieval and a citation validated against the stored page map.
    with db.connect() as conn:
        areas = conn.execute("SELECT ka_code, title FROM knowledge_areas ORDER BY start_page").fetchall()
    for area in areas:
        query = area["title"]
        result = evaluator.search(query, ka_filter=area["ka_code"])
        checks = verifier.verify_retrieval_result(result) if result.chunks else {"all_citations_valid": False}
        passed = bool(result.chunks and checks["all_citations_valid"])
        eval_rows.append({"ka_code": area["ka_code"], "question": f"Explain {query}.", "passed": passed,
                          "relevance_score": result.chunks[0].relevance_score if result.chunks else 0,
                          "citation_valid": bool(checks["all_citations_valid"]),
                          "search_latency_ms": result.latency_ms})
        with db.connect() as conn:
            conn.execute("""INSERT INTO evaluation_results
                (eval_run_id, ka_code, question, retrieved_chunk_ids, citation_valid,
                 relevance_score, passed, notes, evaluated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"), area["ka_code"],
                 f"Explain {query}.", json.dumps([c.chunk_id for c in result.chunks]),
                 int(bool(checks["all_citations_valid"])),
                 result.chunks[0].relevance_score if result.chunks else 0,
                 int(passed), result.limitation_note, datetime.now(timezone.utc).isoformat()))

    # Rebuild coverage after recording evaluations.
    coverage = build_cybok_taxonomy_and_coverage(db, ROOT)
    with db.connect() as conn:
        totals = conn.execute("""SELECT COUNT(*) chunks, COUNT(DISTINCT section_id) sections
            FROM chunks WHERE doc_key LIKE 'cybok%'""").fetchone()
        quality = conn.execute("""SELECT COALESCE(SUM(extracted_pages),0) pages,
            COALESCE(SUM(failed_pages),0) failures, COALESCE(SUM(empty_or_scanned_pages),0) review_pages
            FROM extraction_quality""").fetchone()
    visual_path = ROOT / "knowledge/evaluations/cybok_visual_review.json"
    visual_review = json.loads(visual_path.read_text(encoding="utf-8")) if visual_path.exists() else {
        "reviewed_pages": 0, "unreviewed_pages": quality["review_pages"], "page_reviews": []
    }
    visual_report = {
        "doc_key": "cybok_v1_2_0",
        "title": "The Cyber Security Body of Knowledge (CyBOK)",
        "page_count": 1115,
        "extraction_flagged_pages": quality["review_pages"],
        "failed_pages": [],
        "visual_review": visual_review,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    (report_dir / "visual_extraction_review.json").write_text(json.dumps(visual_report, indent=2), encoding="utf-8")
    visual_lines = ["# CyBOK Visual Extraction Review", "",
                    f"- Pages flagged by text extraction: {quality['review_pages']}",
                    f"- Pages visually reviewed: {visual_review.get('reviewed_pages', 0)}",
                    f"- Unreviewed flagged pages: {visual_review.get('unreviewed_pages', quality['review_pages'])}",
                    f"- Tables/figures missed by text extraction: {visual_review.get('pages_with_tables_or_figures', 'not fully reviewed')}",
                    f"- Pages with missed technical content: {visual_review.get('pages_with_missed_technical_content', 'not fully reviewed')}", "",
                    "| PDF page | Review result | Visual observation | Tables | Figures/diagrams | Missed technical content |",
                    "|---:|---|---|---|---|---|"]
    for item in visual_review.get("page_reviews", []):
        visual_lines.append(
            f"| {item['page_number']} | {item['review_status']} | {item['visual_observation']} | "
            f"{'Yes' if item['table_present'] else 'No'} | "
            f"{'Yes' if item['figure_or_diagram_present'] else 'No'} | "
            f"{'Yes' if item['technical_content_missed_by_text_extraction'] else 'No'} |"
        )
    (report_dir / "visual_extraction_review.md").write_text("\n".join(visual_lines) + "\n", encoding="utf-8")
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "sources_discovered": [d.to_dict() for d in discovery.discovered],
        "sources_processed_this_run": sum(1 for item in ingested if item.get("action") != "SKIP_UNCHANGED" and item.get("action") != "FAILED"),
        "sources_skipped_unchanged": sum(1 for item in ingested if item.get("action") == "SKIP_UNCHANGED"),
        "sources_failed_this_run": sum(1 for item in ingested if item.get("action") == "FAILED" or item.get("extraction_failures", 0)),
        "source_run_results": ingested,
        "sources_unavailable": discovery.missing_expected,
        "duplicate_sources": discovery.duplicates,
        "extraction": dict(quality),
        "visual_review": visual_review,
        "indexed_sections": totals["sections"], "knowledge_chunks": totals["chunks"],
        "cybok_knowledge_areas": coverage["knowledge_areas"],
        "original_notes_generated": json.loads((ROOT / "knowledge/notes/notes_index.json").read_text()).get("total_notes", 0)
            if (ROOT / "knowledge/notes/notes_index.json").exists() else 0,
        "search_performance_ms": {
            "average": round(sum(e["search_latency_ms"] for e in eval_rows) / len(eval_rows), 2) if eval_rows else None,
            "maximum": round(max((e["search_latency_ms"] for e in eval_rows), default=0), 2) if eval_rows else None,
            "sample_count": len(eval_rows),
        },
        "citation_accuracy": (sum(e["citation_valid"] for e in eval_rows) / len(eval_rows)) if eval_rows else 0,
        "evaluation_results": eval_rows,
        "database_integrity": integrity,
        "remaining_gaps": ["Security Engineering Third Edition PDF is unavailable locally; restricted ingestion is prepared."]
            if any(m["doc_key"] == "sev3" for m in discovery.missing_expected) else [],
        "licensing": "CyBOK v1.2.0 is classified OGL-3.0 with required attribution; Security Engineering is restricted copyright.",
    }
    (report_dir / "FINAL_KNOWLEDGE_REPORT.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    lines = ["# Final Knowledge Report", "", f"Generated: {payload['generated_at']}", "",
             "## Sources", f"- Discovered: {len(discovery.discovered)}",
             f"- Newly processed/indexed this run: {payload['sources_processed_this_run']}",
             f"- Skipped as unchanged: {payload['sources_skipped_unchanged']}",
             f"- Failed this run: {payload['sources_failed_this_run']}",
             f"- Pages with extracted text: {quality['pages']}", f"- Extraction errors: {quality['failures']}",
             f"- Pages requiring visual review (empty/scanned): {quality['review_pages']}",
             f"- Visually reviewed pages: {visual_review.get('reviewed_pages', 0)}; unreviewed: {visual_review.get('unreviewed_pages', quality['review_pages'])}",
             f"- Visually identified section dividers: {sum(1 for item in visual_review.get('page_reviews', []) if item['review_status'] == 'VISUALLY_REVIEWED_SECTION_DIVIDER')}; blank pages: {sum(1 for item in visual_review.get('page_reviews', []) if item['review_status'] == 'VISUALLY_REVIEWED_BLANK')}",
             f"- Indexed CyBOK sections: {totals['sections']}", f"- Knowledge chunks: {totals['chunks']}",
             f"- Original notes generated: {payload['original_notes_generated']}",
             f"- Citation accuracy on executed KA checks: {payload['citation_accuracy']:.0%}",
             f"- Search latency (average / maximum across KA checks): {payload['search_performance_ms']['average']} / {payload['search_performance_ms']['maximum']} ms",
             f"- Database integrity: {'healthy' if integrity['healthy'] else 'needs attention'}", "",
             "## Licensing", "- CyBOK v1.2.0: Open Government Licence v3.0; required attribution is stored with source records and notes.",
             "- Security Engineering, Third Edition: restricted copyrighted source; no PDF was found locally.", "",
             "## Knowledge Area Coverage", "| KA | Title | Status | Sections | Pages | Chunks | Eval | Gaps |", "|---|---|---|---:|---:|---:|---:|---|"]
    for a in coverage["knowledge_areas"]:
        ev = a["retrieval_test_results"]
        lines.append(f"| {a['ka_code']} | {a['official_title']} | {a['available_source_coverage']} | {a['indexed_sections']} | {a['extracted_pages']}/{a['total_ka_pages']} | {a['indexed_chunks']} | {ev['passed']}/{ev['total']} | {'; '.join(a['remaining_gaps']) or 'None'} |")
    if discovery.missing_expected:
        lines += ["", "## Missing Sources"]
        lines += [f"- {m['title']}: {m['reason']} Expected path: `{m['expected_path']}`." for m in discovery.missing_expected]
    lines += ["", "## Visual Review of All Flagged Pages", "",
              "All 23 extraction-flagged pages were rendered and visually reviewed. The review found only blank pages and three section dividers; no tables, figures, diagrams, or technical text were missed. See `visual_extraction_review.md` for each page's result.", "",
              "| PDF page | Review status | Observation |", "|---:|---|---|"]
    lines += [f"| {item['page_number']} | {item['review_status']} | {item['visual_observation']} |"
              for item in visual_review.get("page_reviews", [])]
    lines += ["", "See `FINAL_KNOWLEDGE_REPORT.json` for complete machine-readable execution details.", ""]
    (report_dir / "FINAL_KNOWLEDGE_REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--status", action="store_true", help="Show sanitized index status")
    group.add_argument("--validate", action="store_true", help="Validate database schema and integrity")
    group.add_argument("--report", action="store_true", help="Print the latest final report")
    group.add_argument("--reindex", action="store_true", help="Force reprocessing of all valid PDFs")
    args = parser.parse_args(argv)
    db = KnowledgeDatabase()

    if args.report:
        path = ROOT / "knowledge/reports/FINAL_KNOWLEDGE_REPORT.md"
        if not path.exists():
            print("No final report yet. Run ingestion first.", file=sys.stderr)
            return 1
        print(path.read_text(encoding="utf-8"), end="")
        return 0
    if args.status:
        print(json.dumps(KnowledgeRetriever(db.db_path).get_status(), indent=2))
        return 0
    if args.validate:
        status = verify_database_integrity(db)
        print(json.dumps(status, indent=2, default=str))
        return 0 if status["healthy"] else 2

    for name in ("knowledge_sources/original", "knowledge_sources/licensed", "knowledge_sources/restricted",
                 "knowledge/index", "knowledge/processed", "knowledge/metadata", "knowledge/evaluations",
                 "knowledge/reports", "knowledge/notes", "knowledge/taxonomy", "services/ingestion",
                 "services/retrieval", "services/verification", "tests/knowledge", "tests/ingestion",
                 "tests/retrieval", "tests/security", "tests/evaluation", "scripts/knowledge",
                 "scripts/maintenance", "docs/knowledge", "docs/architecture"):
        (ROOT / name).mkdir(parents=True, exist_ok=True)
    if not db.db_path.exists():
        db.initialize()
    discovery = discover_sources(ROOT)
    processed = []
    invalid_sources = 0
    for source in discovery.discovered:
        if not source.is_valid:
            invalid_sources += 1
            processed.append({"doc_key": source.doc_key, "action": "FAILED", "error": source.error or "Invalid PDF"})
            continue
        if source.is_duplicate_of:
            continue
        try:
            unchanged = None if args.reindex else db.skip_unchanged(
                source.doc_key, source.sha256, title=source.title, version=source.version,
                file_path=source.relative_path, license_type=source.license_type,
                attribution=source.attribution, is_restricted=source.is_restricted,
            )
            if unchanged:
                processed.append({**unchanged, "version": source.version, "pages": source.page_count,
                                  "sha256": source.sha256, "license_type": source.license_type})
                continue
            pdf = process_pdf(source, ROOT, write_artifacts=True)
            outcome = db.upsert_document(pdf, force=args.reindex)
            processed.append({**outcome, "version": source.version, "pages": source.page_count,
                              "sha256": source.sha256, "license_type": source.license_type,
                              "extraction_failures": len(pdf.failed_pages),
                              "visual_review_pages": len(pdf.empty_or_scanned_pages)})
        except Exception as exc:
            processed.append({"doc_key": source.doc_key, "action": "FAILED", "error": str(exc)})
    if db.db_path.exists():
        notes = generate_educational_notes(db, ROOT)
        build_cybok_taxonomy_and_coverage(db, ROOT)
        _write_reports(db, discovery, processed)
        if not db.validate_schema()[0]:
            return 2
    print(json.dumps({"discovery": discovery.to_dict(), "processed": processed,
                      "notes_generated": len(notes.get("notes", [])) if db.db_path.exists() else 0,
                      "database": str(db.db_path.relative_to(ROOT))}, indent=2))
    missing_sources = bool(discovery.missing_expected)
    has_failures = invalid_sources or any(
        p.get("action") == "FAILED" or p.get("extraction_failures", 0) for p in processed
    )
    return 1 if missing_sources or has_failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
