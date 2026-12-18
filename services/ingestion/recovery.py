"""
Automatic Repair, Integrity Verification, and Recovery for Knowledge DB.
"""

from __future__ import annotations

import logging
import shutil
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

from services.ingestion.database import KnowledgeDatabase

logger = logging.getLogger(__name__)


def verify_database_integrity(db: KnowledgeDatabase) -> Dict[str, Any]:
    """Run SQLite PRAGMA integrity_check, schema validation, and FTS5 integrity check."""
    if not db.db_path.exists():
        return {"healthy": False, "reason": "Database file does not exist", "missing_tables": []}

    schema_ok, missing = db.validate_schema()
    if not schema_ok:
        return {"healthy": False, "reason": f"Missing tables: {missing}", "missing_tables": missing}

    try:
        with db.connect() as conn:
            res = conn.execute("PRAGMA integrity_check;").fetchone()
            integrity_msg = res[0] if res else "unknown"
            if integrity_msg != "ok":
                return {"healthy": False, "reason": f"PRAGMA integrity_check failed: {integrity_msg}", "missing_tables": []}

            # Verify FTS5 index consistency
            conn.execute("INSERT INTO chunks_fts(chunks_fts) VALUES('integrity-check');")
            doc_count = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
            chunk_count = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
            return {
                "healthy": True,
                "integrity": "ok",
                "documents": doc_count,
                "chunks": chunk_count,
                "missing_tables": [],
            }
    except sqlite3.DatabaseError as exc:
        return {"healthy": False, "reason": f"SQLite error: {exc}", "missing_tables": []}


def rebuild_fts_index(db: KnowledgeDatabase) -> bool:
    """Rebuild FTS5 index from the authoritative `chunks` table."""
    try:
        with db.connect() as conn:
            conn.execute("INSERT INTO chunks_fts(chunks_fts) VALUES('rebuild');")
            conn.commit()
        return True
    except Exception as exc:
        logger.error("FTS5 rebuild failed: %s", exc)
        return False


def restore_latest_backup(db: KnowledgeDatabase) -> Optional[Path]:
    """Restore the most recent valid SQLite backup if the active DB is corrupted."""
    if not db.backup_dir.exists():
        return None
    backups = sorted(db.backup_dir.glob(f"{db.db_path.stem}_*.db"), reverse=True)
    for bkp in backups:
        try:
            candidate = KnowledgeDatabase(bkp, db.backup_dir)
            if verify_database_integrity(candidate).get("healthy"):
                shutil.copy2(bkp, db.db_path)
                logger.info("Restored knowledge database from verified backup: %s", bkp.name)
                return bkp
        except Exception:
            continue
    return None


def repair_if_needed(db: KnowledgeDatabase) -> Dict[str, Any]:
    """Inspect DB health and automatically repair (rebuild FTS or restore backup)."""
    status = verify_database_integrity(db)
    if status["healthy"]:
        return {"repaired": False, "status": status}

    logger.warning("Knowledge DB unhealthy (%s); attempting recovery...", status.get("reason"))

    # Attempt 1: FTS rebuild if only FTS is out of sync
    if db.db_path.exists() and not status.get("missing_tables"):
        if rebuild_fts_index(db):
            recheck = verify_database_integrity(db)
            if recheck["healthy"]:
                return {"repaired": True, "method": "fts_rebuild", "status": recheck}

    # Attempt 2: Restore latest verified backup
    restored = restore_latest_backup(db)
    if restored:
        recheck = verify_database_integrity(db)
        if recheck["healthy"]:
            return {"repaired": True, "method": f"backup_restore:{restored.name}", "status": recheck}

    # Preserve the only active copy for operator-led recovery. Never replace
    # an unhealthy populated index with an empty schema automatically.
    return {"repaired": False, "requires_operator": True, "status": status}
