# Database Backup and Recovery

The local knowledge store is SQLite/FTS. `scripts/knowledge/backup.py` supports backup, verification, and restore. A local temporary-copy restore drill was previously recorded as restoring 3,990 chunks and 21 Knowledge Areas with integrity/FTS validation. This does not establish host-loss recovery.

## Before changes

1. Stop ingestion/writes or take a transactionally safe backup using the project utility.
2. Verify the backup's SQLite integrity, schema, FTS presence, expected document/chunk counts, and citations.
3. Copy the verified artifact to operator-controlled off-host storage with encryption, restricted access, retention, and integrity metadata.
4. Keep the active database and the backup destination separate. The prepared staging template is same-host and is not sufficient disaster recovery by itself.

## Restore

1. Stop application and ingestion writers.
2. Select a verified backup and preserve the current database as a separate recovery copy.
3. Run `scripts/knowledge/backup.py --restore <verified-backup>` and validate using `scripts/knowledge/ingest.py --validate`.
4. Confirm expected document/chunk/KA counts, retrieval, citation verification, and application health before resuming traffic.
5. Record operator, time, source backup, checks, and any data loss. Restore Redis/session state separately according to operator policy; expiring chat history may be lost.

## Current status

Local SQLite restore logic has been exercised on a temporary copy. Backup schedule, off-host copy, encryption/key recovery, retention, Redis recovery, host-loss scenario, RPO/RTO, and production restore have not been configured or verified. These remain launch blockers.
