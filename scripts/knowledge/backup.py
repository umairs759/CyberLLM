#!/usr/bin/env python3
"""Create, verify, or restore the local knowledge SQLite database safely."""

from __future__ import annotations

import argparse
import os
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from services.ingestion.database import DEFAULT_BACKUP_DIR, DEFAULT_DB_PATH, KnowledgeDatabase
from services.ingestion.path_utils import PROJECT_ROOT
from services.ingestion.recovery import verify_database_integrity


def inside_project(path: Path) -> Path:
    resolved = path.resolve()
    resolved.relative_to(PROJECT_ROOT.resolve())
    return resolved


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--backup", action="store_true", help="create and verify a timestamped backup")
    actions.add_argument("--verify", type=Path, help="verify an existing database or backup")
    actions.add_argument("--restore", type=Path, help="restore a verified database backup; stop the app first")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--backup-dir", type=Path, default=DEFAULT_BACKUP_DIR)
    args = parser.parse_args()
    db_path = inside_project(args.db)
    backup_dir = inside_project(args.backup_dir)
    db = KnowledgeDatabase(db_path, backup_dir)

    if args.backup:
        result = db.create_backup()
        if not result:
            print("Database file not found; no backup created.")
            return 2
        print(f"Verified backup created: {result.relative_to(PROJECT_ROOT)}")
        return 0

    source = inside_project(args.verify or args.restore)
    status = verify_database_integrity(KnowledgeDatabase(source, backup_dir))
    if not status.get("healthy"):
        print("Database verification failed.")
        return 2
    if args.verify:
        print(f"Verified: {status['documents']} documents, {status['chunks']} chunks, SQLite and FTS healthy.")
        return 0

    if not db_path.is_file():
        print("Active database is missing; refusing in-place restore.")
        return 2
    if source == db_path:
        print("Restore source must be different from the active database.")
        return 2
    rollback = None
    if verify_database_integrity(db).get("healthy"):
        rollback = db.create_backup()
    else:
        from datetime import datetime, timezone
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        rollback = backup_dir / f"{db_path.stem}_unverified_pre_restore_{stamp}.db"
        backup_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(db_path, rollback)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=".knowledge-restore-", suffix=".db", dir=db_path.parent)
    os.close(fd)
    temp_path = Path(temp_name)
    try:
        with sqlite3.connect(str(source)) as src, sqlite3.connect(str(temp_path)) as dst:
            src.backup(dst)
        check = verify_database_integrity(KnowledgeDatabase(temp_path, backup_dir))
        if not check.get("healthy"):
            print("Temporary restore copy failed verification; active database was not replaced.")
            return 2
        for suffix in ("-wal", "-shm"):
            Path(str(db_path) + suffix).unlink(missing_ok=True)
        os.replace(temp_path, db_path)
    finally:
        temp_path.unlink(missing_ok=True)
    print(f"Restored verified backup. Pre-restore copy: {rollback.relative_to(PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, sqlite3.DatabaseError) as exc:
        print(f"Operation stopped safely ({type(exc).__name__}).", file=sys.stderr)
        raise SystemExit(2)
