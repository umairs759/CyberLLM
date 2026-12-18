"""
Cybersecurity Knowledge SQLite + FTS5 Database Layer.

Provides schema migrations, schema validation, atomic backups,
idempotent transactional document/chunk ingestion, and FTS5 indexing.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from services.ingestion.path_utils import PROJECT_ROOT
from services.ingestion.pdf_processor import CYBOK_CHAPTER_TO_KA, ProcessedDocument

SCHEMA_VERSION = 1
_configured_db_path = Path(os.getenv("KNOWLEDGE_DB_PATH", "knowledge/index/knowledge.db"))
DEFAULT_DB_PATH = (_configured_db_path if _configured_db_path.is_absolute() else PROJECT_ROOT / _configured_db_path).resolve()
DEFAULT_BACKUP_DIR = Path(os.getenv("KNOWLEDGE_BACKUP_DIR", "knowledge/backups"))
if not DEFAULT_BACKUP_DIR.is_absolute():
    DEFAULT_BACKUP_DIR = (PROJECT_ROOT / DEFAULT_BACKUP_DIR).resolve()

REQUIRED_TABLES = {
    "schema_migrations",
    "documents",
    "document_versions",
    "knowledge_areas",
    "chapters",
    "sections",
    "chunks",
    "chunks_fts",
    "source_references",
    "extraction_quality",
    "ingestion_history",
    "evaluation_results",
}

MIGRATION_V1_SQL = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_key TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    file_path TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    version TEXT NOT NULL,
    page_count INTEGER NOT NULL DEFAULT 0,
    license_type TEXT NOT NULL,
    attribution TEXT NOT NULL,
    is_restricted INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'INDEXED',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS document_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    version TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    ingested_at TEXT NOT NULL,
    status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS knowledge_areas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ka_code TEXT NOT NULL,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    start_page INTEGER NOT NULL,
    end_page INTEGER NOT NULL,
    section_count INTEGER NOT NULL DEFAULT 0,
    chunk_count INTEGER NOT NULL DEFAULT 0,
    UNIQUE(ka_code, document_id)
);

CREATE TABLE IF NOT EXISTS chapters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    ka_id INTEGER REFERENCES knowledge_areas(id) ON DELETE SET NULL,
    chapter_number INTEGER,
    title TEXT NOT NULL,
    start_page INTEGER NOT NULL,
    end_page INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS sections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chapter_id INTEGER REFERENCES chapters(id) ON DELETE SET NULL,
    ka_id INTEGER REFERENCES knowledge_areas(id) ON DELETE SET NULL,
    section_number TEXT,
    title TEXT NOT NULL,
    start_page INTEGER NOT NULL,
    end_page INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    ka_id INTEGER REFERENCES knowledge_areas(id) ON DELETE SET NULL,
    chapter_id INTEGER REFERENCES chapters(id) ON DELETE SET NULL,
    section_id INTEGER REFERENCES sections(id) ON DELETE SET NULL,
    ka_code TEXT,
    doc_key TEXT NOT NULL,
    page_number INTEGER NOT NULL,
    chunk_index INTEGER NOT NULL,
    title TEXT NOT NULL,
    section_title TEXT,
    content TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    is_restricted INTEGER NOT NULL DEFAULT 0,
    license_type TEXT NOT NULL,
    attribution TEXT NOT NULL,
    token_estimate INTEGER NOT NULL DEFAULT 0,
    has_table_ref INTEGER NOT NULL DEFAULT 0,
    has_figure_ref INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_chunks_doc_page ON chunks(document_id, page_number);
CREATE INDEX IF NOT EXISTS idx_chunks_ka ON chunks(ka_code);
CREATE UNIQUE INDEX IF NOT EXISTS idx_chunks_unique ON chunks(document_id, page_number, chunk_index);

CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    title,
    content,
    ka_code,
    section_title,
    doc_key,
    content='chunks',
    content_rowid='id',
    tokenize='porter unicode61'
);

CREATE TRIGGER IF NOT EXISTS chunks_ai AFTER INSERT ON chunks BEGIN
    INSERT INTO chunks_fts(rowid, title, content, ka_code, section_title, doc_key)
    VALUES (new.id, new.title, new.content, COALESCE(new.ka_code, ''), COALESCE(new.section_title, ''), new.doc_key);
END;

CREATE TRIGGER IF NOT EXISTS chunks_ad AFTER DELETE ON chunks BEGIN
    INSERT INTO chunks_fts(chunks_fts, rowid, title, content, ka_code, section_title, doc_key)
    VALUES ('delete', old.id, old.title, old.content, COALESCE(old.ka_code, ''), COALESCE(old.section_title, ''), old.doc_key);
END;

CREATE TRIGGER IF NOT EXISTS chunks_au AFTER UPDATE ON chunks BEGIN
    INSERT INTO chunks_fts(chunks_fts, rowid, title, content, ka_code, section_title, doc_key)
    VALUES ('delete', old.id, old.title, old.content, COALESCE(old.ka_code, ''), COALESCE(old.section_title, ''), old.doc_key);
    INSERT INTO chunks_fts(rowid, title, content, ka_code, section_title, doc_key)
    VALUES (new.id, new.title, new.content, COALESCE(new.ka_code, ''), COALESCE(new.section_title, ''), new.doc_key);
END;

CREATE TABLE IF NOT EXISTS source_references (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chunk_id INTEGER NOT NULL REFERENCES chunks(id) ON DELETE CASCADE,
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    page_number INTEGER NOT NULL,
    section_title TEXT,
    citation_label TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS extraction_quality (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    total_pages INTEGER NOT NULL,
    extracted_pages INTEGER NOT NULL,
    empty_or_scanned_pages INTEGER NOT NULL,
    failed_pages INTEGER NOT NULL,
    duplicate_pages INTEGER NOT NULL,
    table_refs INTEGER NOT NULL,
    figure_refs INTEGER NOT NULL,
    quality_score REAL NOT NULL,
    review_notes TEXT
);

CREATE TABLE IF NOT EXISTS ingestion_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER REFERENCES documents(id) ON DELETE SET NULL,
    doc_key TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    action TEXT NOT NULL,
    status TEXT NOT NULL,
    pages_processed INTEGER NOT NULL DEFAULT 0,
    chunks_created INTEGER NOT NULL DEFAULT 0,
    error_message TEXT,
    started_at TEXT NOT NULL,
    completed_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS evaluation_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    eval_run_id TEXT NOT NULL,
    ka_code TEXT NOT NULL,
    question TEXT NOT NULL,
    retrieved_chunk_ids TEXT NOT NULL,
    citation_valid INTEGER NOT NULL DEFAULT 0,
    relevance_score REAL NOT NULL DEFAULT 0.0,
    passed INTEGER NOT NULL DEFAULT 0,
    notes TEXT,
    evaluated_at TEXT NOT NULL
);
"""


def _chunk_text(text: str, max_chars: int = 1100, overlap: int = 120) -> List[str]:
    """Split page text into clean paragraph-aware chunks."""
    cleaned = re.sub(r"[ \t]+", " ", text).strip()
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    paragraphs = [p.strip() for p in re.split(r"\n{2,}", cleaned) if p.strip()]
    chunks: List[str] = []
    current = ""

    for para in paragraphs:
        if len(current) + len(para) + 2 <= max_chars:
            current = f"{current}\n\n{para}".strip()
        else:
            if current:
                chunks.append(current)
            if len(para) <= max_chars:
                current = para
            else:
                # Hard split oversized paragraph at sentence/space boundary
                start = 0
                while start < len(para):
                    end = min(len(para), start + max_chars)
                    if end < len(para):
                        sp = para.rfind(" ", start + max_chars // 2, end)
                        if sp > start:
                            end = sp
                    chunks.append(para[start:end].strip())
                    start = max(end - overlap, start + 1) if end < len(para) else end
                current = ""
    if current:
        chunks.append(current)
    return chunks


class KnowledgeDatabase:
    """Manages SQLite + FTS5 knowledge storage, migrations, and backups."""

    def __init__(self, db_path: Path = DEFAULT_DB_PATH, backup_dir: Path = DEFAULT_BACKUP_DIR) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.backup_dir = Path(backup_dir)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        return conn

    def initialize(self) -> None:
        """Apply schema migrations idempotently."""
        with self.connect() as conn:
            conn.executescript(MIGRATION_V1_SQL)
            cur = conn.execute("SELECT MAX(version) AS v FROM schema_migrations")
            row = cur.fetchone()
            if row is None or row["v"] is None:
                conn.execute(
                    "INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)",
                    (SCHEMA_VERSION, datetime.now(timezone.utc).isoformat()),
                )
            conn.commit()

    def validate_schema(self) -> Tuple[bool, List[str]]:
        """Verify all required tables and FTS5 virtual table exist."""
        if not self.db_path.exists():
            return False, ["Database file does not exist."]
        try:
            with self.connect() as conn:
                rows = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type IN ('table', 'view')"
                ).fetchall()
                present = {r["name"] for r in rows}
        except sqlite3.DatabaseError as exc:
            return False, [f"Database cannot be read: {exc}"]
        missing = sorted(REQUIRED_TABLES - present)
        return len(missing) == 0, missing

    def create_backup(self, backup_dir: Optional[Path] = None) -> Optional[Path]:
        """Create and verify a SQLite online backup in a separate directory."""
        if not self.db_path.exists():
            return None
        target_dir = Path(backup_dir) if backup_dir else self.backup_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        backup_path = target_dir / f"{self.db_path.stem}_{ts}.db"
        with sqlite3.connect(str(self.db_path)) as src, sqlite3.connect(str(backup_path)) as dst:
            src.backup(dst)
        with sqlite3.connect(str(backup_path)) as check:
            result = check.execute("PRAGMA integrity_check;").fetchone()
            if not result or result[0] != "ok":
                backup_path.unlink(missing_ok=True)
                raise sqlite3.DatabaseError("SQLite backup integrity verification failed.")
        from services.ingestion.recovery import verify_database_integrity
        if not verify_database_integrity(KnowledgeDatabase(backup_path, target_dir)).get("healthy"):
            backup_path.unlink(missing_ok=True)
            raise sqlite3.DatabaseError("SQLite backup schema or FTS verification failed.")
        return backup_path

    def skip_unchanged(self, doc_key: str, sha256: str, *, title: str, version: str,
                       file_path: str, license_type: str, attribution: str,
                       is_restricted: bool) -> Optional[Dict[str, Any]]:
        """Record an unchanged source without re-extracting its pages."""
        if not self.db_path.exists():
            return None
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as conn:
            existing = conn.execute(
                "SELECT id, status FROM documents WHERE doc_key = ? AND sha256 = ?",
                (doc_key, sha256),
            ).fetchone()
            if not existing or existing["status"] != "INDEXED":
                return None
            conn.execute(
                """UPDATE documents SET title=?, version=?, file_path=?, license_type=?,
                   attribution=?, is_restricted=?, updated_at=? WHERE id=?""",
                (title, version, file_path, license_type, attribution, int(is_restricted), now, existing["id"]),
            )
            conn.execute(
                """INSERT INTO ingestion_history
                (document_id, doc_key, sha256, action, status, pages_processed, chunks_created, started_at, completed_at)
                VALUES (?, ?, ?, 'SKIP_UNCHANGED', 'SUCCESS', 0, 0, ?, ?)""",
                (existing["id"], doc_key, sha256, now, now),
            )
            conn.commit()
            return {"action": "SKIP_UNCHANGED", "document_id": existing["id"],
                    "doc_key": doc_key, "chunks_created": 0}

    def upsert_document(self, doc: ProcessedDocument, force: bool = False) -> Dict[str, Any]:
        """Idempotently ingest a ProcessedDocument inside a single transaction.

        If the document already exists with the same SHA-256 and force=False,
        skips reprocessing without creating duplicates.
        """
        self.initialize()
        now = datetime.now(timezone.utc).isoformat()

        with self.connect() as conn:
            existing = conn.execute(
                "SELECT id, sha256, status FROM documents WHERE doc_key = ?",
                (doc.doc_key,),
            ).fetchone()

            if existing and existing["sha256"] == doc.sha256 and existing["status"] == "INDEXED" and not force:
                conn.execute(
                    """
                    INSERT INTO ingestion_history
                    (document_id, doc_key, sha256, action, status, pages_processed, chunks_created, started_at, completed_at)
                    VALUES (?, ?, ?, 'SKIP_UNCHANGED', 'SUCCESS', 0, 0, ?, ?)
                    """,
                    (existing["id"], doc.doc_key, doc.sha256, now, now),
                )
                conn.commit()
                return {
                    "action": "SKIP_UNCHANGED",
                    "document_id": existing["id"],
                    "doc_key": doc.doc_key,
                    "chunks_created": 0,
                }

            try:
                conn.execute("BEGIN IMMEDIATE;")
                if existing:
                    doc_id = existing["id"]
                    conn.execute("DELETE FROM chunks WHERE document_id = ?", (doc_id,))
                    conn.execute("DELETE FROM sections WHERE document_id = ?", (doc_id,))
                    conn.execute("DELETE FROM chapters WHERE document_id = ?", (doc_id,))
                    conn.execute("DELETE FROM knowledge_areas WHERE document_id = ?", (doc_id,))
                    conn.execute("DELETE FROM extraction_quality WHERE document_id = ?", (doc_id,))
                    conn.execute(
                        """
                        UPDATE documents
                        SET title=?, file_path=?, sha256=?, version=?, page_count=?,
                            license_type=?, attribution=?, is_restricted=?, status='INDEXED', updated_at=?
                        WHERE id=?
                        """,
                        (
                            doc.title,
                            doc.relative_path,
                            doc.sha256,
                            doc.version,
                            doc.page_count,
                            doc.license_type,
                            doc.attribution,
                            1 if doc.is_restricted else 0,
                            now,
                            doc_id,
                        ),
                    )
                    action = "REINDEX_UPDATED" if existing["sha256"] != doc.sha256 else "REINDEX_FORCED"
                else:
                    cur = conn.execute(
                        """
                        INSERT INTO documents
                        (doc_key, title, file_path, sha256, version, page_count, license_type,
                         attribution, is_restricted, status, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'INDEXED', ?, ?)
                        """,
                        (
                            doc.doc_key,
                            doc.title,
                            doc.relative_path,
                            doc.sha256,
                            doc.version,
                            doc.page_count,
                            doc.license_type,
                            doc.attribution,
                            1 if doc.is_restricted else 0,
                            now,
                            now,
                        ),
                    )
                    doc_id = cur.lastrowid
                    action = "INSERT_NEW"

                conn.execute(
                    """
                    INSERT INTO document_versions (document_id, version, sha256, ingested_at, status)
                    VALUES (?, ?, ?, ?, 'INDEXED')
                    """,
                    (doc_id, doc.version, doc.sha256, now),
                )

                # Insert Knowledge Areas, Chapters, and Sections from outline
                ka_id_map: Dict[str, int] = {}
                chapter_id_map: Dict[int, int] = {}
                section_nodes: List[Tuple[int, int, int, Optional[str], str]] = []

                for node in doc.outline:
                    if node.chapter_num in CYBOK_CHAPTER_TO_KA and node.section_num is None and node.level <= 1:
                        ka_code = CYBOK_CHAPTER_TO_KA[node.chapter_num]
                        clean_title = re.sub(r"^\d+\s+", "", node.title).strip()
                        cur = conn.execute(
                            """
                            INSERT INTO knowledge_areas (ka_code, title, category, document_id, start_page, end_page)
                            VALUES (?, ?, ?, ?, ?, ?)
                            """,
                            (
                                ka_code,
                                clean_title,
                                node.category or "CyBOK",
                                doc_id,
                                node.start_page,
                                node.end_page,
                            ),
                        )
                        ka_id = cur.lastrowid
                        ka_id_map[ka_code] = ka_id
                        ch_cur = conn.execute(
                            """
                            INSERT INTO chapters (document_id, ka_id, chapter_number, title, start_page, end_page)
                            VALUES (?, ?, ?, ?, ?, ?)
                            """,
                            (doc_id, ka_id, node.chapter_num, node.title, node.start_page, node.end_page),
                        )
                        chapter_id_map[node.chapter_num] = ch_cur.lastrowid
                    elif node.chapter_num is not None and node.section_num is None and node.level <= 1:
                        ch_cur = conn.execute(
                            """
                            INSERT INTO chapters (document_id, ka_id, chapter_number, title, start_page, end_page)
                            VALUES (?, NULL, ?, ?, ?, ?)
                            """,
                            (doc_id, node.chapter_num, node.title, node.start_page, node.end_page),
                        )
                        chapter_id_map[node.chapter_num] = ch_cur.lastrowid

                for node in doc.outline:
                    if node.section_num is not None:
                        ka_id = ka_id_map.get(node.ka_code) if node.ka_code else None
                        ch_id = chapter_id_map.get(node.chapter_num) if node.chapter_num else None
                        sec_cur = conn.execute(
                            """
                            INSERT INTO sections (document_id, chapter_id, ka_id, section_number, title, start_page, end_page)
                            VALUES (?, ?, ?, ?, ?, ?, ?)
                            """,
                            (doc_id, ch_id, ka_id, node.section_num, node.title, node.start_page, node.end_page),
                        )
                        section_nodes.append((sec_cur.lastrowid, node.start_page, node.end_page, node.ka_code, node.title))

                # Insert chunks page by page
                chunks_created = 0
                ka_chunk_counts: Dict[str, int] = {}

                for page in doc.pages:
                    if page.status in ("EMPTY_OR_SCANNED", "EXTRACTION_FAILED"):
                        continue

                    ka_code = page.ka_code
                    ka_id = ka_id_map.get(ka_code) if ka_code else None
                    ch_id = None
                    if ka_code:
                        for ch_num, mapped_ka in CYBOK_CHAPTER_TO_KA.items():
                            if mapped_ka == ka_code:
                                ch_id = chapter_id_map.get(ch_num)
                                break

                    sec_id = None
                    for s_id, s_start, s_end, _, _ in section_nodes:
                        if s_start <= page.page_number <= s_end:
                            sec_id = s_id

                    if doc.is_restricted:
                        # Never store substantial verbatim copyrighted text in public-searchable chunks;
                        # store structural reference metadata only.
                        page_chunks = [
                            f"Reference pointer for {doc.title} ({doc.version}), "
                            f"section '{page.section_title or page.chapter_title or 'General'}', page {page.page_number}. "
                            f"Restricted source: consult original textbook or independently authored notes."
                        ]
                    else:
                        page_chunks = _chunk_text(page.text)

                    for c_idx, c_text in enumerate(page_chunks):
                        c_hash = hashlib.sha256(c_text.encode("utf-8")).hexdigest()
                        chunk_title = page.section_title or page.chapter_title or doc.title
                        c_cur = conn.execute(
                            """
                            INSERT INTO chunks
                            (document_id, ka_id, chapter_id, section_id, ka_code, doc_key, page_number,
                             chunk_index, title, section_title, content, content_hash, is_restricted,
                             license_type, attribution, token_estimate, has_table_ref, has_figure_ref)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                doc_id,
                                ka_id,
                                ch_id,
                                sec_id,
                                ka_code,
                                doc.doc_key,
                                page.page_number,
                                c_idx,
                                chunk_title,
                                page.section_title,
                                c_text,
                                c_hash,
                                1 if doc.is_restricted else 0,
                                doc.license_type,
                                doc.attribution,
                                max(1, len(c_text) // 4),
                                1 if page.table_refs else 0,
                                1 if page.figure_refs else 0,
                            ),
                        )
                        chunk_id = c_cur.lastrowid
                        citation_label = f"{doc.title} v{doc.version}, p.{page.page_number}"
                        if ka_code:
                            citation_label = f"{doc.title} v{doc.version} [{ka_code}], p.{page.page_number}"
                        conn.execute(
                            """
                            INSERT INTO source_references (chunk_id, document_id, page_number, section_title, citation_label)
                            VALUES (?, ?, ?, ?, ?)
                            """,
                            (chunk_id, doc_id, page.page_number, page.section_title, citation_label),
                        )
                        chunks_created += 1
                        if ka_code:
                            ka_chunk_counts[ka_code] = ka_chunk_counts.get(ka_code, 0) + 1

                # Update KA section & chunk counts
                for ka_code, ka_id in ka_id_map.items():
                    sec_cnt = conn.execute(
                        "SELECT COUNT(*) AS c FROM sections WHERE ka_id = ?", (ka_id,)
                    ).fetchone()["c"]
                    conn.execute(
                        "UPDATE knowledge_areas SET section_count = ?, chunk_count = ? WHERE id = ?",
                        (sec_cnt, ka_chunk_counts.get(ka_code, 0), ka_id),
                    )

                quality_score = round(
                    doc.extracted_pages / max(1, doc.page_count), 4
                )
                conn.execute(
                    """
                    INSERT INTO extraction_quality
                    (document_id, total_pages, extracted_pages, empty_or_scanned_pages, failed_pages,
                     duplicate_pages, table_refs, figure_refs, quality_score, review_notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        doc_id,
                        doc.page_count,
                        doc.extracted_pages,
                        len(doc.empty_or_scanned_pages),
                        len(doc.failed_pages),
                        len(doc.duplicate_pages),
                        doc.total_table_refs,
                        doc.total_figure_refs,
                        quality_score,
                        f"Scanned/empty pages: {len(doc.empty_or_scanned_pages)}; failed pages: {len(doc.failed_pages)}",
                    ),
                )

                completed_at = datetime.now(timezone.utc).isoformat()
                conn.execute(
                    """
                    INSERT INTO ingestion_history
                    (document_id, doc_key, sha256, action, status, pages_processed, chunks_created, started_at, completed_at)
                    VALUES (?, ?, ?, ?, 'SUCCESS', ?, ?, ?, ?)
                    """,
                    (doc_id, doc.doc_key, doc.sha256, action, doc.extracted_pages, chunks_created, now, completed_at),
                )
                conn.commit()
                return {
                    "action": action,
                    "document_id": doc_id,
                    "doc_key": doc.doc_key,
                    "chunks_created": chunks_created,
                    "pages_processed": doc.extracted_pages,
                }
            except Exception as exc:
                conn.rollback()
                # Log failure outside rolled-back transaction
                try:
                    with self.connect() as err_conn:
                        err_conn.execute(
                            """
                            INSERT INTO ingestion_history
                            (document_id, doc_key, sha256, action, status, pages_processed, chunks_created, error_message, started_at, completed_at)
                            VALUES (?, ?, ?, 'INGEST', 'FAILED', 0, 0, ?, ?, ?)
                            """,
                            (
                                existing["id"] if existing else None,
                                doc.doc_key,
                                doc.sha256,
                                str(exc)[:500],
                                now,
                                datetime.now(timezone.utc).isoformat(),
                            ),
                        )
                        err_conn.commit()
                except Exception:
                    pass
                raise
