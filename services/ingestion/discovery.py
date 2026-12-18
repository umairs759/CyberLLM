"""
Autonomous Knowledge Source Discovery & Licensing Classification.

Discovers PDF knowledge sources inside the authorized project directory,
computes SHA-256 hashes, detects duplicates, reads PDF metadata, and
classifies licensing (OGL v3.0 vs. Copyrighted/Restricted).
"""

from __future__ import annotations

import hashlib
import os
import shutil
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from pypdf import PdfReader

from services.ingestion.path_utils import PROJECT_ROOT, resolve_safe_path

EXCLUDED_DIRS: Set[str] = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    "knowledge",  # skip generated knowledge/index etc.
    "test-results",
}

CYBOK_ATTRIBUTION = (
    "CyBOK Version 1.2.0 © Crown Copyright, The National Cyber Security Centre 2026, "
    "licensed under the Open Government Licence: "
    "http://www.nationalarchives.gov.uk/doc/open-government-licence/."
)

LICENSE_OGL_3 = "OGL-3.0"
LICENSE_RESTRICTED = "COPYRIGHTED_RESTRICTED"
LICENSE_UNKNOWN = "UNKNOWN"


@dataclass
class SourceDocumentInfo:
    doc_key: str
    title: str
    file_path: str
    relative_path: str
    sha256: str
    file_size_bytes: int
    version: str
    license_type: str
    attribution: str
    is_restricted: bool
    is_valid: bool
    page_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    is_duplicate_of: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class DiscoveryReport:
    discovered: List[SourceDocumentInfo] = field(default_factory=list)
    missing_expected: List[Dict[str, str]] = field(default_factory=list)
    duplicates: List[Dict[str, str]] = field(default_factory=list)
    copied_to_sources: List[Dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "discovered": [d.to_dict() for d in self.discovered],
            "missing_expected": self.missing_expected,
            "duplicates": self.duplicates,
            "copied_to_sources": self.copied_to_sources,
        }


def compute_sha256(file_path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _inspect_pdf(pdf_path: Path) -> Dict[str, Any]:
    """Validate PDF header and extract metadata + first-page sample text."""
    size = pdf_path.stat().st_size
    if size == 0:
        return {"valid": False, "error": "Empty file (0 bytes)"}

    with open(pdf_path, "rb") as f:
        header = f.read(8)
    if not header.startswith(b"%PDF-"):
        return {"valid": False, "error": "Invalid PDF signature (missing %PDF- header)"}

    try:
        reader = PdfReader(str(pdf_path))
        if reader.is_encrypted:
            return {"valid": False, "error": "PDF is encrypted and cannot be read without a password"}
        page_count = len(reader.pages)
        raw_meta = reader.metadata or {}
        meta = {
            str(k).lstrip("/"): str(v)
            for k, v in raw_meta.items()
            if v is not None
        }
        sample_text = ""
        for idx in range(min(3, page_count)):
            try:
                sample_text += "\n" + (reader.pages[idx].extract_text() or "")
            except Exception:
                pass
        return {
            "valid": True,
            "page_count": page_count,
            "metadata": meta,
            "sample_text": sample_text,
            "error": None,
        }
    except Exception as exc:
        return {"valid": False, "error": f"PDF parse failure: {exc}"}


def classify_document(pdf_path: Path, rel_path: str, meta: Dict[str, Any], sample_text: str) -> Dict[str, Any]:
    """Identify CyBOK v1.2.0 or Security Engineering 3rd Edition and assign licensing."""
    name_lower = pdf_path.name.lower()
    title_meta = str(meta.get("Title", "")).lower()
    sample_lower = sample_text.lower()

    is_cybok = (
        "cybok" in name_lower
        or "cyber security body of knowledge" in title_meta
        or "cyber security body of knowledge" in sample_lower
    )
    if is_cybok:
        version = "1.2.0" if ("1.2.0" in name_lower or "version 1.2.0" in sample_lower) else "unknown"
        normalized_sample = " ".join(sample_lower.split())
        has_ogl = "open government licence v3.0" in normalized_sample or "open government license v3.0" in normalized_sample
        is_expected_version = version == "1.2.0"
        return {
            "doc_key": f"cybok_v{version.replace('.', '_')}" if version != "unknown" else pdf_path.stem.lower(),
            "title": "The Cyber Security Body of Knowledge (CyBOK)",
            "version": version,
            "license_type": LICENSE_OGL_3 if has_ogl and is_expected_version else LICENSE_UNKNOWN,
            "attribution": CYBOK_ATTRIBUTION if has_ogl and is_expected_version else "Verify version and licensing before use.",
            "is_restricted": not (has_ogl and is_expected_version),
            "target_subdir": "licensed",
            "canonical_name": f"CyBOK_v{version}.pdf" if version != "unknown" else pdf_path.name,
        }

    is_sev3 = (
        "sev3" in name_lower
        or "security engineering" in name_lower
        or "security engineering" in title_meta
        or "ross anderson" in sample_lower
    )
    if is_sev3 or "restricted/" in rel_path.replace("\\", "/"):
        return {
            "doc_key": "sev3" if is_sev3 else pdf_path.stem.lower().replace(" ", "_"),
            "title": "Security Engineering: A Guide to Building Dependable Distributed Systems (3rd Ed.)"
            if is_sev3
            else (meta.get("Title") or pdf_path.stem),
            "version": "3rd Edition" if is_sev3 else "1.0",
            "license_type": LICENSE_RESTRICTED,
            "attribution": "Copyrighted restricted material — Ross Anderson (Wiley). Do not redistribute.",
            "is_restricted": True,
            "target_subdir": "restricted",
            "canonical_name": "SEv3.pdf" if is_sev3 else pdf_path.name,
        }

    return {
        "doc_key": pdf_path.stem.lower().replace(" ", "_"),
        "title": meta.get("Title") or pdf_path.stem,
        "version": "1.0",
        "license_type": LICENSE_UNKNOWN,
        "attribution": "Verify licensing before public distribution.",
        "is_restricted": True,  # safe default: restrict unknown licenses
        "target_subdir": "original",
        "canonical_name": pdf_path.name,
    }


def discover_sources(project_root: Path = PROJECT_ROOT, scan_root: bool = True) -> DiscoveryReport:
    """Discover all PDFs in knowledge_sources/ and optionally the project root."""
    root = project_root.resolve()
    sources_dir = root / "knowledge_sources"
    report = DiscoveryReport()

    candidate_files: List[Path] = []
    if sources_dir.exists():
        for p in sorted(sources_dir.rglob("*.pdf")):
            if p.is_file():
                candidate_files.append(p)

    if scan_root:
        for dirpath, dirnames, filenames in os.walk(root):
            # Prune excluded directories and knowledge_sources (already scanned)
            dirnames[:] = [
                d for d in sorted(dirnames)
                if d not in EXCLUDED_DIRS and (Path(dirpath) / d) != sources_dir
            ]
            for fn in sorted(filenames):
                if fn.lower().endswith(".pdf"):
                    candidate_files.append(Path(dirpath) / fn)

    seen_hashes: Dict[str, str] = {}
    seen_doc_keys: Set[str] = set()

    for pdf_path in candidate_files:
        safe_path = resolve_safe_path(pdf_path, base_dir=root, must_exist=True)
        rel_path = str(safe_path.relative_to(root))
        sha256 = compute_sha256(safe_path)
        size = safe_path.stat().st_size
        inspection = _inspect_pdf(safe_path)

        meta = inspection.get("metadata", {})
        sample_text = inspection.get("sample_text", "")
        cls = classify_document(safe_path, rel_path, meta, sample_text)

        # Copy non-knowledge_sources PDFs into knowledge_sources/<subdir>/ (never delete original)
        in_knowledge_sources = rel_path.startswith("knowledge_sources/")
        if not in_knowledge_sources and inspection["valid"]:
            dest_dir = sources_dir / cls["target_subdir"]
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest_path = dest_dir / cls["canonical_name"]
            if not dest_path.exists():
                shutil.copy2(safe_path, dest_path)
                report.copied_to_sources.append({
                    "source": rel_path,
                    "destination": str(dest_path.relative_to(root)),
                })
                safe_path = dest_path
                rel_path = str(dest_path.relative_to(root))

        dup_of = None
        if sha256 in seen_hashes:
            dup_of = seen_hashes[sha256]
            report.duplicates.append({
                "file": rel_path,
                "duplicate_of": dup_of,
                "sha256": sha256,
            })
        else:
            seen_hashes[sha256] = rel_path

        info = SourceDocumentInfo(
            doc_key=cls["doc_key"],
            title=cls["title"],
            file_path=str(safe_path),
            relative_path=rel_path,
            sha256=sha256,
            file_size_bytes=size,
            version=cls["version"],
            license_type=cls["license_type"],
            attribution=cls["attribution"],
            is_restricted=cls["is_restricted"],
            is_valid=bool(inspection["valid"]),
            page_count=int(inspection.get("page_count", 0)),
            metadata=meta,
            error=inspection.get("error"),
            is_duplicate_of=dup_of,
        )
        report.discovered.append(info)
        if info.is_valid and not dup_of:
            seen_doc_keys.add(info.doc_key)

    # Check expected core sources
    if "cybok_v1_2_0" not in seen_doc_keys:
        report.missing_expected.append({
            "doc_key": "cybok_v1_2_0",
            "title": "CyBOK Version 1.2.0",
            "expected_path": "knowledge_sources/licensed/CyBOK_v1.2.0.pdf",
            "license_type": LICENSE_OGL_3,
            "reason": "CyBOK v1.2.0 PDF not found in knowledge_sources/licensed/.",
        })
    if "sev3" not in seen_doc_keys:
        report.missing_expected.append({
            "doc_key": "sev3",
            "title": "Security Engineering: A Guide to Building Dependable Distributed Systems (3rd Edition)",
            "expected_path": "knowledge_sources/restricted/SEv3.pdf",
            "license_type": LICENSE_RESTRICTED,
            "reason": (
                "User-supplied copyrighted textbook PDF was not found inside the local project "
                "workspace. Place the authorized PDF at knowledge_sources/restricted/SEv3.pdf "
                "and re-run ingestion."
            ),
        })

    return report
