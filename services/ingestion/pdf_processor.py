"""
Lightweight, Auditable PDF Document Processor.

Extracts text page-by-page using pypdf, preserves original page numbers,
extracts PDF outline (Knowledge Areas / Chapters / Sections), detects
table and figure/diagram references, flags duplicate/empty/scanned pages,
and never silently skips pages.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from pypdf import PdfReader

from services.ingestion.discovery import SourceDocumentInfo, compute_sha256
from services.ingestion.path_utils import PROJECT_ROOT

TABLE_REF_RE = re.compile(r"\bTable\s+\d+(?:\.\d+)*\b", re.IGNORECASE)
FIGURE_REF_RE = re.compile(r"\b(?:Figure|Fig\.?|Diagram)\s+\d+(?:\.\d+)*\b", re.IGNORECASE)
HEADING_RE = re.compile(r"^(\d+(?:\.\d+){0,3})\s+([A-Z][A-Za-z0-9 ,&/'\-():]{2,90})$")

# Canonical mapping from CyBOK v1.2.0 chapter numbers (2..22) to KA codes
CYBOK_CHAPTER_TO_KA: Dict[int, str] = {
    2: "A1", 3: "A2", 4: "A3", 5: "A4",
    6: "B5", 7: "B6", 8: "B7", 9: "B8",
    10: "C9", 11: "C10", 12: "C11", 13: "C12", 14: "C13",
    15: "D14", 16: "D15", 17: "D16",
    18: "E17", 19: "E18", 20: "E19", 21: "E20", 22: "E21",
}


@dataclass
class OutlineNode:
    level: int
    title: str
    start_page: int
    end_page: int
    chapter_num: Optional[int] = None
    ka_code: Optional[str] = None
    section_num: Optional[str] = None
    category: Optional[str] = None


@dataclass
class PageRecord:
    page_number: int
    text: str
    char_count: int
    text_hash: str
    status: str  # "OK" | "EMPTY_OR_SCANNED" | "EXTRACTION_FAILED" | "DUPLICATE_CONTENT"
    ka_code: Optional[str] = None
    chapter_title: Optional[str] = None
    section_title: Optional[str] = None
    table_refs: List[str] = field(default_factory=list)
    figure_refs: List[str] = field(default_factory=list)
    image_count: int = 0
    error: Optional[str] = None
    duplicate_of_page: Optional[int] = None


@dataclass
class ProcessedDocument:
    doc_key: str
    title: str
    version: str
    sha256: str
    relative_path: str
    license_type: str
    attribution: str
    is_restricted: bool
    page_count: int
    metadata: Dict[str, Any]
    outline: List[OutlineNode]
    pages: List[PageRecord]
    extracted_pages: int
    empty_or_scanned_pages: List[int]
    failed_pages: List[int]
    duplicate_pages: List[Dict[str, int]]
    total_table_refs: int
    total_figure_refs: int
    processed_at: str

    def to_metadata_dict(self) -> Dict[str, Any]:
        return {
            "doc_key": self.doc_key,
            "title": self.title,
            "version": self.version,
            "sha256": self.sha256,
            "relative_path": self.relative_path,
            "license_type": self.license_type,
            "attribution": self.attribution,
            "is_restricted": self.is_restricted,
            "page_count": self.page_count,
            "metadata": self.metadata,
            "extracted_pages": self.extracted_pages,
            "empty_or_scanned_pages": self.empty_or_scanned_pages,
            "failed_pages": self.failed_pages,
            "duplicate_pages": self.duplicate_pages,
            "total_table_refs": self.total_table_refs,
            "total_figure_refs": self.total_figure_refs,
            "outline_count": len(self.outline),
            "processed_at": self.processed_at,
        }


def _flatten_outline(reader: PdfReader, items: Any, level: int = 0) -> List[Tuple[int, str, int]]:
    """Flatten pypdf outline bookmarks into (level, title, 1-indexed page_number)."""
    results: List[Tuple[int, str, int]] = []
    if not items:
        return results
    for item in items:
        if isinstance(item, list):
            results.extend(_flatten_outline(reader, item, level + 1))
        else:
            try:
                page_idx = reader.get_destination_page_number(item)
                if page_idx is not None and page_idx >= 0:
                    title = str(getattr(item, "title", "") or "").strip()
                    results.append((level, title, page_idx + 1))
            except Exception:
                continue
    return results


def _build_outline_nodes(reader: PdfReader, page_count: int) -> List[OutlineNode]:
    """Convert flat bookmarks into OutlineNodes with start/end pages and KA mapping."""
    raw = _flatten_outline(reader, getattr(reader, "outline", None))
    if not raw:
        return []

    nodes: List[OutlineNode] = []
    current_category: Optional[str] = None
    current_chapter: Optional[int] = None
    current_ka: Optional[str] = None

    for idx, (level, title, start_page) in enumerate(raw):
        # Compute end_page from next item at same or higher level
        end_page = page_count
        for next_level, _, next_page in raw[idx + 1:]:
            if next_level <= level:
                end_page = max(start_page, next_page - 1)
                break

        chapter_num: Optional[int] = None
        section_num: Optional[str] = None

        # Detect Roman category (e.g. "I Human, Organisational & Regulatory Aspects")
        if level == 0 and re.match(r"^(I|II|III|IV|V|VI)\s+", title):
            current_category = re.sub(r"^(I|II|III|IV|V|VI)\s+", "", title).strip()
            current_chapter = None
            current_ka = None
        else:
            m_sec = re.match(r"^(\d+\.\d+(?:\.\d+)*)\s+", title)
            m_chap = re.match(r"^(\d+)\s+(.+)$", title)
            if m_sec:
                section_num = m_sec.group(1)
                chap_prefix = int(section_num.split(".")[0])
                chapter_num = chap_prefix
                current_ka = CYBOK_CHAPTER_TO_KA.get(chap_prefix, current_ka)
            elif m_chap and level <= 1:
                chapter_num = int(m_chap.group(1))
                current_chapter = chapter_num
                current_ka = CYBOK_CHAPTER_TO_KA.get(chapter_num)
            elif current_chapter is not None:
                chapter_num = current_chapter

        nodes.append(
            OutlineNode(
                level=level,
                title=title,
                start_page=start_page,
                end_page=end_page,
                chapter_num=chapter_num,
                ka_code=current_ka,
                section_num=section_num,
                category=current_category,
            )
        )
    return nodes


def _resolve_page_context(page_num: int, outline: List[OutlineNode]) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """Find (ka_code, chapter_title, section_title) for a given 1-indexed page."""
    ka_code: Optional[str] = None
    chapter_title: Optional[str] = None
    section_title: Optional[str] = None

    for node in outline:
        if node.start_page <= page_num <= node.end_page:
            if node.ka_code:
                ka_code = node.ka_code
            if node.chapter_num is not None and node.section_num is None and node.level <= 1:
                chapter_title = node.title
            if node.section_num is not None:
                section_title = node.title

    return ka_code, chapter_title, section_title


def process_pdf(
    source_info: SourceDocumentInfo,
    project_root: Path = PROJECT_ROOT,
    write_artifacts: bool = True,
) -> ProcessedDocument:
    """Extract and analyze every page of a validated PDF source."""
    pdf_path = Path(source_info.file_path)
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF file not found: {source_info.relative_path}")

    sha256 = compute_sha256(pdf_path)
    reader = PdfReader(str(pdf_path))
    if reader.is_encrypted:
        raise ValueError(f"PDF is encrypted: {source_info.relative_path}")

    page_count = len(reader.pages)
    raw_meta = reader.metadata or {}
    metadata = {str(k).lstrip("/"): str(v) for k, v in raw_meta.items() if v is not None}
    outline = _build_outline_nodes(reader, page_count)

    pages: List[PageRecord] = []
    seen_text_hashes: Dict[str, int] = {}
    empty_or_scanned_pages: List[int] = []
    failed_pages: List[int] = []
    duplicate_pages: List[Dict[str, int]] = []
    total_table_refs = 0
    total_figure_refs = 0
    extracted_pages = 0

    for idx in range(page_count):
        page_num = idx + 1
        ka_code, chap_title, sec_title = _resolve_page_context(page_num, outline)
        try:
            page_obj = reader.pages[idx]
            text = page_obj.extract_text() or ""
            normalized = re.sub(r"\s+", " ", text).strip()
            char_count = len(normalized)
            text_hash = hashlib.sha256(normalized.encode("utf-8")).hexdigest()

            try:
                image_count = len(page_obj.images)
            except Exception:
                image_count = 0

            # Fallback heading detection if outline lacked section_title
            if not sec_title and text:
                for line in text.splitlines()[:12]:
                    m = HEADING_RE.match(line.strip())
                    if m:
                        sec_title = line.strip()
                        break

            table_refs = sorted(set(TABLE_REF_RE.findall(text)))
            figure_refs = sorted(set(FIGURE_REF_RE.findall(text)))
            total_table_refs += len(table_refs)
            total_figure_refs += len(figure_refs)

            dup_of = None
            if char_count < 25:
                status = "EMPTY_OR_SCANNED"
                empty_or_scanned_pages.append(page_num)
            elif text_hash in seen_text_hashes:
                status = "DUPLICATE_CONTENT"
                dup_of = seen_text_hashes[text_hash]
                duplicate_pages.append({"page": page_num, "duplicate_of": dup_of})
                extracted_pages += 1
            else:
                status = "OK"
                seen_text_hashes[text_hash] = page_num
                extracted_pages += 1

            pages.append(
                PageRecord(
                    page_number=page_num,
                    text=text,
                    char_count=char_count,
                    text_hash=text_hash,
                    status=status,
                    ka_code=ka_code,
                    chapter_title=chap_title,
                    section_title=sec_title,
                    table_refs=table_refs,
                    figure_refs=figure_refs,
                    image_count=image_count,
                    duplicate_of_page=dup_of,
                )
            )
        except Exception as exc:
            failed_pages.append(page_num)
            pages.append(
                PageRecord(
                    page_number=page_num,
                    text="",
                    char_count=0,
                    text_hash="",
                    status="EXTRACTION_FAILED",
                    ka_code=ka_code,
                    chapter_title=chap_title,
                    section_title=sec_title,
                    error=str(exc),
                )
            )

    doc = ProcessedDocument(
        doc_key=source_info.doc_key,
        title=source_info.title,
        version=source_info.version,
        sha256=sha256,
        relative_path=source_info.relative_path,
        license_type=source_info.license_type,
        attribution=source_info.attribution,
        is_restricted=source_info.is_restricted,
        page_count=page_count,
        metadata=metadata,
        outline=outline,
        pages=pages,
        extracted_pages=extracted_pages,
        empty_or_scanned_pages=empty_or_scanned_pages,
        failed_pages=failed_pages,
        duplicate_pages=duplicate_pages,
        total_table_refs=total_table_refs,
        total_figure_refs=total_figure_refs,
        processed_at=datetime.now(timezone.utc).isoformat(),
    )

    if write_artifacts:
        _write_processed_artifacts(doc, project_root)

    return doc


def _write_processed_artifacts(doc: ProcessedDocument, project_root: Path) -> None:
    """Persist metadata, processed JSON (respecting restrictions), and visual review report."""
    meta_dir = project_root / "knowledge" / "metadata"
    proc_dir = project_root / "knowledge" / "processed"
    reports_dir = project_root / "knowledge" / "reports"
    meta_dir.mkdir(parents=True, exist_ok=True)
    proc_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    with open(meta_dir / f"{doc.doc_key}.json", "w", encoding="utf-8") as f:
        json.dump(doc.to_metadata_dict(), f, indent=2)

    # For restricted copyrighted documents, do not dump full verbatim text into processed JSON
    processed_payload = {
        "metadata": doc.to_metadata_dict(),
        "outline": [asdict(o) for o in doc.outline],
        "pages": [
            {
                "page_number": p.page_number,
                "char_count": p.char_count,
                "text_hash": p.text_hash,
                "status": p.status,
                "ka_code": p.ka_code,
                "chapter_title": p.chapter_title,
                "section_title": p.section_title,
                "table_refs": p.table_refs,
                "figure_refs": p.figure_refs,
                "image_count": p.image_count,
                "text": "[RESTRICTED_COPYRIGHT_CONTENT_OMITTED]" if doc.is_restricted else p.text,
            }
            for p in doc.pages
        ],
    }
    with open(proc_dir / f"{doc.doc_key}.json", "w", encoding="utf-8") as f:
        json.dump(processed_payload, f, indent=2)

    if doc.empty_or_scanned_pages or doc.failed_pages:
        review = {
            "doc_key": doc.doc_key,
            "title": doc.title,
            "page_count": doc.page_count,
            "empty_or_scanned_pages": doc.empty_or_scanned_pages,
            "failed_pages": doc.failed_pages,
            "generated_at": doc.processed_at,
        }
        with open(reports_dir / "visual_extraction_review.json", "w", encoding="utf-8") as f:
            json.dump(review, f, indent=2)
        lines = [
            "# Visual / Extraction Review Report",
            "",
            f"- **Document**: {doc.title} (`{doc.doc_key}`)",
            f"- **Total Pages**: {doc.page_count}",
            f"- **Empty / Scanned / Low-Text Pages ({len(doc.empty_or_scanned_pages)})**: {doc.empty_or_scanned_pages[:50]}",
            f"- **Failed Pages ({len(doc.failed_pages)})**: {doc.failed_pages}",
            "",
            "> Pages listed above had <25 extracted characters or extraction errors and should be reviewed visually if they contain figures/diagrams.",
        ]
        with open(reports_dir / "visual_extraction_review.md", "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
