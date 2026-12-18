# CyberGPT Knowledge System

The local knowledge layer supplements the existing CyBOK concept engine with page-aware PDF extraction, a SQLite/FTS5 index, source references, retrieval, citation checks, and licensing controls.

## Commands

Run from any directory with the project Python environment:

```sh
python scripts/knowledge/ingest.py
python scripts/knowledge/ingest.py --status
python scripts/knowledge/ingest.py --validate
python scripts/knowledge/ingest.py --report
python scripts/knowledge/ingest.py --reindex
```

The index is stored in `knowledge/index/knowledge.db`. Source PDFs remain in `knowledge_sources/`; ingestion copies any discovered project PDFs into the appropriate source folder and does not delete originals. Repeated runs skip unchanged file hashes. `--reindex` forces extraction again.

## Licensing

CyBOK v1.2.0 is verified against its embedded version and Open Government Licence v3.0 notice. Its required attribution is retained with indexed records and original notes. Security Engineering, Third Edition is treated as restricted copyrighted material. If the authorized source becomes available, place it at `knowledge_sources/restricted/SEv3.pdf`; retrieval returns a chapter/page pointer in place of verbatim text.

## Reports and limitations

`knowledge/reports/FINAL_KNOWLEDGE_REPORT.md` records the latest measured processing and evaluation results. CyBOK pages with no extractable text are listed for visual review. A missing source, extraction failure, or untested section remains a reported gap rather than being counted as successful ingestion.

Cyber questions may use the index through the chat pipeline. `/api/knowledge/status` exposes operational counts and licensing labels only; it does not expose source text or filesystem paths.
