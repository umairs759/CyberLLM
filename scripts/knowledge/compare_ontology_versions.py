"""Compare legacy embedded ontology metadata to the indexed CyBOK v1.2.0 data."""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    legacy = json.loads((ROOT / "data/knowledge/cybok/cybok_index.json").read_text())
    taxonomy = json.loads((ROOT / "knowledge/taxonomy/cybok_v1_2_0.json").read_text())
    source = json.loads((ROOT / "knowledge/metadata/cybok_v1_2_0.json").read_text())
    nodes = json.loads((ROOT / "data/knowledge/cybok/nodes.json").read_text())
    official = {item["ka_code"]: item for item in taxonomy["knowledge_areas"]}
    counts = Counter(node["ka_ref"] for node in nodes)
    mismatches = []
    for code, record in sorted(official.items()):
        old = legacy.get(code, {})
        if old.get("name") != record["official_title"] or old.get("category") != record["category"]:
            mismatches.append({
                "ka_code": code,
                "legacy_title": old.get("name"),
                "official_v1_2_title": record["official_title"],
                "legacy_category": old.get("category"),
                "official_v1_2_category": record["category"],
            })

    db_path = ROOT / "knowledge/index/knowledge.db"
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    integrity = con.execute("PRAGMA integrity_check").fetchone()[0]
    db_source = con.execute(
        "SELECT version,sha256,license_type,is_restricted FROM documents WHERE doc_key='cybok_v1_2_0'"
    ).fetchone()
    duplicate_hash_rows = con.execute(
        "SELECT COALESCE(SUM(n-1),0) FROM (SELECT COUNT(*) n FROM chunks GROUP BY content_hash HAVING COUNT(*)>1)"
    ).fetchone()[0]
    citation_page_mismatches = con.execute(
        "SELECT COUNT(*) FROM chunks c WHERE NOT EXISTS "
        "(SELECT 1 FROM source_references s WHERE s.chunk_id=c.id AND s.page_number=c.page_number)"
    ).fetchone()[0]
    indexed_areas = con.execute("SELECT ka_code,title,chunk_count FROM knowledge_areas ORDER BY ka_code").fetchall()
    con.close()

    result = {
        "comparison_date": "2026-12-01",
        "legacy_engine_identifier": "cybok-engine-v1.1.0",
        "legacy_nodes": len(nodes),
        "legacy_nodes_by_knowledge_area": dict(sorted(counts.items())),
        "legacy_nodes_missing_areas": sorted(set(official) - set(counts)),
        "invalid_legacy_knowledge_area_codes": sorted(set(counts) - set(official)),
        "duplicate_node_ids": len(nodes) - len({node["concept_id"] for node in nodes}),
        "v1_2_source_metadata": {
            "doc_key": source["doc_key"], "version": source["version"],
            "sha256": source["sha256"], "license_type": source["license_type"],
            "relative_path": source["relative_path"], "is_restricted": source["is_restricted"],
        },
        "database_source_metadata": {
            "version": db_source[0], "sha256": db_source[1],
            "license_type": db_source[2], "is_restricted": bool(db_source[3]),
        },
        "v1_2_knowledge_area_count": len(official),
        "indexed_knowledge_area_count": len(indexed_areas),
        "legacy_vs_v1_2_metadata_mismatches": mismatches,
        "database_integrity": integrity,
        "duplicate_chunk_hash_excess_rows": duplicate_hash_rows,
        "chunk_source_reference_page_mismatches": citation_page_mismatches,
        "provenance_limit": (
            "No source PDF or per-node citations for the legacy ontology were found. Its declared v1.1.0 label "
            "cannot be mapped or certified node-by-node against v1.2.0. The local v1.2.0 index is a separate source."
        ),
        "content_action": "No legacy ontology nodes or existing database records were modified.",
    }
    out = ROOT / "knowledge/reports/ontology_provenance_comparison.json"
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "legacy_nodes": result["legacy_nodes"],
        "legacy_node_areas": len(counts),
        "v1_2_areas": len(official),
        "metadata_mismatches": len(mismatches),
        "db_integrity": integrity,
        "duplicate_chunk_excess_rows": duplicate_hash_rows,
        "citation_page_mismatches": citation_page_mismatches,
        "report": str(out.relative_to(ROOT)),
    }))


if __name__ == "__main__":
    main()
