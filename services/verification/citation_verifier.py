"""
Deterministic Citation & Grounding Verification.

Verifies that every cited (doc_key, page_number, ka_code) actually exists
in the indexed knowledge database, preventing invented page references and
incorrect source attributions.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from services.ingestion.database import DEFAULT_DB_PATH, KnowledgeDatabase
from services.retrieval.retriever import RetrievalResult

CLAIM_BOOK_SUPPORTED = "BOOK_SUPPORTED"
CLAIM_VERIFIED_SOURCE = "VERIFIED_SOURCE"
CLAIM_GENERATED_EXPLANATION = "GENERATED_EXPLANATION"
CLAIM_UNSUPPORTED = "UNSUPPORTED_OR_UNCERTAIN"

PAGE_CITE_RE = re.compile(r"\bp\.\s*(\d+)\b", re.IGNORECASE)


@dataclass
class VerifiedCitation:
    doc_key: str
    page_number: int
    ka_code: Optional[str]
    valid: bool
    reason: str
    claim_type: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class CitationVerifier:
    """Validates citations against the authoritative SQLite knowledge index."""

    def __init__(self, db_path: Path = DEFAULT_DB_PATH) -> None:
        self.db = KnowledgeDatabase(db_path)

    def verify_citation(
        self,
        doc_key: str,
        page_number: int,
        ka_code: Optional[str] = None,
    ) -> VerifiedCitation:
        """Check whether (doc_key, page_number, [ka_code]) exists in knowledge.db."""
        if page_number <= 0:
            return VerifiedCitation(
                doc_key=doc_key,
                page_number=page_number,
                ka_code=ka_code,
                valid=False,
                reason="Page number must be >= 1.",
                claim_type=CLAIM_UNSUPPORTED,
            )

        if not self.db.db_path.exists():
            return VerifiedCitation(
                doc_key=doc_key,
                page_number=page_number,
                ka_code=ka_code,
                valid=False,
                reason="Knowledge database does not exist.",
                claim_type=CLAIM_UNSUPPORTED,
            )

        with self.db.connect() as conn:
            doc = conn.execute(
                "SELECT id, page_count, is_restricted FROM documents WHERE doc_key = ?",
                (doc_key,),
            ).fetchone()
            if not doc:
                return VerifiedCitation(
                    doc_key=doc_key,
                    page_number=page_number,
                    ka_code=ka_code,
                    valid=False,
                    reason=f"Unknown document '{doc_key}'.",
                    claim_type=CLAIM_UNSUPPORTED,
                )

            if page_number > doc["page_count"]:
                return VerifiedCitation(
                    doc_key=doc_key,
                    page_number=page_number,
                    ka_code=ka_code,
                    valid=False,
                    reason=f"Page {page_number} exceeds document page count ({doc['page_count']}).",
                    claim_type=CLAIM_UNSUPPORTED,
                )

            row = conn.execute(
                "SELECT ka_code FROM chunks WHERE document_id = ? AND page_number = ? LIMIT 1",
                (doc["id"], page_number),
            ).fetchone()
            if not row:
                return VerifiedCitation(
                    doc_key=doc_key,
                    page_number=page_number,
                    ka_code=ka_code,
                    valid=False,
                    reason=f"No indexed content on page {page_number} of '{doc_key}'.",
                    claim_type=CLAIM_UNSUPPORTED,
                )

            if ka_code and row["ka_code"] and row["ka_code"] != ka_code:
                return VerifiedCitation(
                    doc_key=doc_key,
                    page_number=page_number,
                    ka_code=ka_code,
                    valid=False,
                    reason=f"Page {page_number} belongs to {row['ka_code']}, not {ka_code}.",
                    claim_type=CLAIM_UNSUPPORTED,
                )

            claim_type = CLAIM_VERIFIED_SOURCE if doc["is_restricted"] else CLAIM_BOOK_SUPPORTED
            return VerifiedCitation(
                doc_key=doc_key,
                page_number=page_number,
                ka_code=row["ka_code"],
                valid=True,
                reason="Verified against indexed document page.",
                claim_type=claim_type,
            )

    def verify_retrieval_result(self, result: RetrievalResult) -> Dict[str, Any]:
        """Verify all chunks in a RetrievalResult."""
        checks: List[Dict[str, Any]] = []
        all_valid = True
        for chunk in result.chunks:
            vc = self.verify_citation(chunk.doc_key, chunk.page_number, chunk.ka_code)
            checks.append(vc.to_dict())
            if not vc.valid:
                all_valid = False
        return {
            "all_citations_valid": all_valid and len(checks) > 0,
            "checked_count": len(checks),
            "checks": checks,
        }

    def strip_unverified_page_references(
        self,
        text: str,
        allowed_pages: set[int],
    ) -> str:
        """Remove or flag any page citations in generated text not in `allowed_pages`."""
        def _repl(match: re.Match) -> str:
            page_num = int(match.group(1))
            if page_num in allowed_pages:
                return match.group(0)
            return "[unverified page ref removed]"

        return PAGE_CITE_RE.sub(_repl, text)
