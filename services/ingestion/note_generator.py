"""
Autonomous Original Educational Note Generator.

Generates structured educational notes for each indexed CyBOK Knowledge Area
using strictly source-supported content from the SQLite knowledge database,
with verified page references and explicit separation of source-supported
material vs. general defensive context.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from services.ingestion.database import KnowledgeDatabase
from services.ingestion.path_utils import PROJECT_ROOT

# Supplementary defensive context (explicitly labeled as GENERAL_MODEL_KNOWLEDGE)
KA_DEFENSIVE_CONTEXT: Dict[str, Dict[str, Any]] = {
    "A1": {
        "defensive_applications": ["Enterprise risk registers", "ISO/IEC 27001 ISMS scoping", "Vulnerability management prioritization"],
        "common_misconceptions": ["Risk management is not a one-time compliance checklist; it requires continuous reassessment."],
        "related_topics": ["Law & Regulation (A2)", "Security Operations & Incident Management (B7)"],
    },
    "A2": {
        "defensive_applications": ["Breach notification playbooks", "Cross-border data transfer controls", "Contractual security clauses"],
        "common_misconceptions": ["Compliance with a regulation does not automatically equal technical security."],
        "related_topics": ["Privacy & Online Rights (A4)", "Forensics (B8)"],
    },
    "A3": {
        "defensive_applications": ["Phishing-resistant MFA rollout", "Usable security policy design", "Security culture measurement"],
        "common_misconceptions": ["Users are not simply 'the weakest link'; poorly designed security workflows cause workarounds."],
        "related_topics": ["Risk Management & Governance (A1)", "Authentication, Authorisation & Accountability (C13)"],
    },
    "A4": {
        "defensive_applications": ["Data minimization", "Differential privacy & anonymization", "Privacy-by-design architecture reviews"],
        "common_misconceptions": ["Removing direct identifiers (names/emails) alone rarely prevents re-identification."],
        "related_topics": ["Law & Regulation (A2)", "Cryptography (C9)"],
    },
    "B5": {
        "defensive_applications": ["EDR behavioral detection", "Application allow-listing", "Malware sandboxing & YARA rules"],
        "common_misconceptions": ["Signature-based antivirus alone cannot detect polymorphic or living-off-the-land attacks."],
        "related_topics": ["Adversarial Behaviours (B6)", "Operating Systems & Virtualisation Security (C10)"],
    },
    "B6": {
        "defensive_applications": ["MITRE ATT&CK threat-informed defense", "Threat hunting hypotheses", "Deception & honeytokens"],
        "common_misconceptions": ["Attackers rarely rely solely on zero-days; misconfigurations and stolen credentials dominate."],
        "related_topics": ["Malware & Attack Technologies (B5)", "Security Operations & Incident Management (B7)"],
    },
    "B7": {
        "defensive_applications": ["SIEM correlation & SOAR playbooks", "SANS PICERL incident response", "Tabletop exercises"],
        "common_misconceptions": ["More alerts do not improve security; uncalibrated telemetry causes alert fatigue."],
        "related_topics": ["Forensics (B8)", "Adversarial Behaviours (B6)"],
    },
    "B8": {
        "defensive_applications": ["Forensic disk/memory acquisition", "Chain-of-custody preservation", "Timeline reconstruction"],
        "common_misconceptions": ["Rebooting a compromised host destroys volatile memory evidence needed for root-cause analysis."],
        "related_topics": ["Security Operations & Incident Management (B7)", "Law & Regulation (A2)"],
    },
    "C9": {
        "defensive_applications": ["AEAD ciphers (AES-GCM, ChaCha20-Poly1305)", "Post-quantum migration planning", "Formal security proofs"],
        "common_misconceptions": ["Encryption provides confidentiality, not necessarily integrity or authenticity without MAC/AEAD."],
        "related_topics": ["Applied Cryptography (E17)", "Formal Methods for Security (C12)"],
    },
    "C10": {
        "defensive_applications": ["Kernel hardening & ASLR/DEP", "Least-privilege containers & hypervisors", "Mandatory Access Control (SELinux/AppArmor)"],
        "common_misconceptions": ["Containers do not provide the same isolation boundary as hardware-virtualized VMs by default."],
        "related_topics": ["Software Security (D14)", "Hardware Security (E19)"],
    },
    "C11": {
        "defensive_applications": ["Byzantine-resilient consensus", "Zero Trust service-to-service mTLS", "Cloud IAM & isolation"],
        "common_misconceptions": ["Perimeter firewalls do not protect internal east-west traffic in distributed microservices."],
        "related_topics": ["Network Security (E18)", "Authentication, Authorisation & Accountability (C13)"],
    },
    "C12": {
        "defensive_applications": ["Protocol model checking (Tamarin/ProVerif)", "Static verification of critical kernels", "Access-control policy verification"],
        "common_misconceptions": ["Formal verification proves properties against a model; assumptions outside the model still require testing."],
        "related_topics": ["Cryptography (C9)", "Secure Software Lifecycle (D16)"],
    },
    "C13": {
        "defensive_applications": ["FIDO2/WebAuthn MFA", "OAuth 2.0 / OIDC token validation", "Centralized audit logging"],
        "common_misconceptions": ["Authentication (who you are) is not authorisation (what you are permitted to do)."],
        "related_topics": ["Web & Mobile Security (D15)", "Human Factors (A3)"],
    },
    "D14": {
        "defensive_applications": ["Memory-safe languages", "Compiler mitigations (CFI, stack canaries)", "Fuzzing & SAST"],
        "common_misconceptions": ["Input sanitization at the UI alone cannot prevent memory corruption or backend logic flaws."],
        "related_topics": ["Secure Software Lifecycle (D16)", "Operating Systems & Virtualisation Security (C10)"],
    },
    "D15": {
        "defensive_applications": ["CSP & SameSite cookies", "Parameterized queries against SQLi", "Mobile certificate pinning & secure storage"],
        "common_misconceptions": ["HTTPS protects transport confidentiality but does not prevent XSS, CSRF, or SQL injection."],
        "related_topics": ["Authentication, Authorisation & Accountability (C13)", "Software Security (D14)"],
    },
    "D16": {
        "defensive_applications": ["Threat modeling in design", "SBOM & dependency scanning", "Automated CI/CD security gates"],
        "common_misconceptions": ["Penetration testing at release cannot substitute for secure design and continuous SDLC checks."],
        "related_topics": ["Software Security (D14)", "Risk Management & Governance (A1)"],
    },
    "E17": {
        "defensive_applications": ["TLS 1.3 deployment", "HSM-backed key management", "Automated certificate rotation"],
        "common_misconceptions": ["Using strong algorithms with weak random number generators or hardcoded keys breaks the entire system."],
        "related_topics": ["Cryptography (C9)", "Network Security (E18)"],
    },
    "E18": {
        "defensive_applications": ["Micro-segmentation", "DNSSEC & BGP RPKI", "Encrypted traffic metadata & IDS/IPS monitoring"],
        "common_misconceptions": ["Network segmentation alone is insufficient if lateral movement over allowed admin ports is unmonitored."],
        "related_topics": ["Distributed Systems Security (C11)", "Physical Layer & Telecommunications Security (E21)"],
    },
    "E19": {
        "defensive_applications": ["TPM measured boot", "Hardware Security Modules (HSMs)", "Side-channel & fault-injection countermeasures"],
        "common_misconceptions": ["Software security controls can be undermined if firmware or physical hardware trust anchors are compromised."],
        "related_topics": ["Operating Systems & Virtualisation Security (C10)", "Applied Cryptography (E17)"],
    },
    "E20": {
        "defensive_applications": ["IT/OT Purdue model segmentation", "Safety-security co-engineering", "Passive ICS protocol monitoring"],
        "common_misconceptions": ["Air-gapped OT networks are frequently bridged by maintenance laptops, USBs, or vendor remote access."],
        "related_topics": ["Network Security (E18)", "Hardware Security (E19)"],
    },
    "E21": {
        "defensive_applications": ["5G/LTE signaling security", "RF jamming/spoofing detection", "TEMPEST & physical link protection"],
        "common_misconceptions": ["Higher-layer encryption does not hide physical-layer traffic presence, timing, or jamming availability risks."],
        "related_topics": ["Network Security (E18)", "Cyber-Physical Systems Security (E20)"],
    },
}


def _extract_sentences(text: str, max_sentences: int = 4) -> str:
    """Extract clean, readable sentences from raw PDF chunk text."""
    clean = re.sub(r"\s+", " ", text).strip()
    # Strip common CyBOK page header/footer noise
    clean = re.sub(r"The Cyber Security Body Of Knowledge www\.cybok\.org", "", clean, flags=re.IGNORECASE).strip()
    sentences = re.split(r"(?<=[.!?])\s+", clean)
    picked = [s.strip() for s in sentences if len(s.strip()) > 35][:max_sentences]
    return " ".join(picked) if picked else clean[:500]


def _write_restricted_notes_framework(db: KnowledgeDatabase, notes_dir: Path) -> Dict[str, Any]:
    """Create a source-aware notes scaffold without exposing or inventing restricted content."""
    with db.connect() as conn:
        doc = conn.execute(
            "SELECT id, doc_key, title, version, license_type FROM documents WHERE doc_key='sev3'"
        ).fetchone()
        notes: List[Dict[str, Any]] = []
        if doc:
            rows = conn.execute(
                """SELECT title, start_page, end_page FROM chapters
                   WHERE document_id=? ORDER BY start_page""",
                (doc["id"],),
            ).fetchall()
            rows += conn.execute(
                """SELECT title, start_page, end_page FROM sections
                   WHERE document_id=? ORDER BY start_page""",
                (doc["id"],),
            ).fetchall()
            notes = [
                {
                    "topic": row["title"],
                    "definition": "",
                    "explanation": "",
                    "important_terminology": [],
                    "technical_concepts": [],
                    "defensive_applications": [],
                    "practical_examples": [],
                    "common_misconceptions": [],
                    "related_cybersecurity_topics": [],
                    "source_document": f"{doc['title']} ({doc['version']})",
                    "chapter_or_section": row["title"],
                    "page_reference": f"pp. {row['start_page']}–{row['end_page']}",
                    "verification_status": "SOURCE_REFERENCE_VERIFIED_SUMMARY_PENDING",
                }
                for row in rows
            ]

    scaffold = {
        "source_document": "Security Engineering: A Guide to Building Dependable Distributed Systems (3rd Edition)",
        "license_type": "COPYRIGHTED_RESTRICTED",
        "source_status": "INDEXED_REFERENCE_SCAFFOLD_ONLY" if doc else "SOURCE_MISSING",
        "expected_source_path": "knowledge_sources/restricted/SEv3.pdf",
        "content_policy": "Do not store or publish verbatim textbook passages. Write independent summaries only after verifying them against the authorized source.",
        "note_fields": [
            "topic", "definition", "explanation", "important_terminology", "technical_concepts",
            "defensive_applications", "practical_examples", "common_misconceptions",
            "related_cybersecurity_topics", "source_document", "chapter_or_section",
            "page_reference", "verification_status",
        ],
        "notes": notes,
    }
    (notes_dir / "restricted_sev3_notes_framework.json").write_text(json.dumps(scaffold, indent=2), encoding="utf-8")
    markdown = [
        "# Security Engineering, Third Edition — Original Notes Framework", "",
        f"- **Source status**: {scaffold['source_status']}",
        "- **Classification**: Copyrighted and restricted", "- **Expected authorized PDF**: `knowledge_sources/restricted/SEv3.pdf`", "",
        "No textbook contents or page references have been inferred. After the authorized PDF is available, the pipeline can add verified chapter and section pointers. Independently written summaries remain blank until supported by the source.", "",
    ]
    if notes:
        markdown += ["## Available structural references", ""]
        markdown += [f"- {n['chapter_or_section']} ({n['page_reference']})" for n in notes]
    (notes_dir / "restricted_sev3_notes_framework.md").write_text("\n".join(markdown) + "\n", encoding="utf-8")
    return scaffold


def generate_educational_notes(
    db: KnowledgeDatabase,
    project_root: Path = PROJECT_ROOT,
) -> Dict[str, Any]:
    """Generate structured original educational notes for all indexed Knowledge Areas."""
    notes_dir = project_root / "knowledge" / "notes"
    notes_dir.mkdir(parents=True, exist_ok=True)
    _write_restricted_notes_framework(db, notes_dir)

    generated: List[Dict[str, Any]] = []
    now = datetime.now(timezone.utc).isoformat()

    with db.connect() as conn:
        ka_rows = conn.execute(
            """
            SELECT ka.id, ka.ka_code, ka.title, ka.category, ka.start_page, ka.end_page,
                   ka.section_count, ka.chunk_count, d.doc_key, d.title AS doc_title,
                   d.version, d.license_type, d.attribution, d.is_restricted
            FROM knowledge_areas ka
            JOIN documents d ON d.id = ka.document_id
            ORDER BY ka.start_page ASC
            """
        ).fetchall()

        for ka in ka_rows:
            if ka["is_restricted"]:
                continue

            sections = conn.execute(
                """
                SELECT section_number, title, start_page, end_page
                FROM sections
                WHERE ka_id = ?
                ORDER BY start_page ASC
                """,
                (ka["id"],),
            ).fetchall()

            sample_chunks = conn.execute(
                """
                SELECT page_number, section_title, content
                FROM chunks
                WHERE ka_id = ? AND LENGTH(content) > 120
                ORDER BY page_number ASC, chunk_index ASC
                LIMIT 6
                """,
                (ka["id"],),
            ).fetchall()

            intro_text = _extract_sentences(sample_chunks[0]["content"], 3) if sample_chunks else ""
            detail_text = _extract_sentences(sample_chunks[1]["content"], 3) if len(sample_chunks) > 1 else intro_text

            sec_titles = [
                re.sub(r"^\d+(?:\.\d+)*\s*", "", s["title"]).strip()
                for s in sections[:10]
            ]
            key_terms = [s for s in sec_titles if len(s) < 65][:6]
            ctx = KA_DEFENSIVE_CONTEXT.get(ka["ka_code"], {})

            slug = re.sub(r"[^a-z0-9]+", "_", ka["title"].lower()).strip("_")
            note_id = f"{ka['ka_code']}_{slug}"

            note = {
                "note_id": note_id,
                "topic": ka["title"],
                "definition": (
                    f"{ka['title']} ({ka['ka_code']}) is a core Knowledge Area in {ka['doc_title']} v{ka['version']} "
                    f"within the '{ka['category']}' category. {intro_text}"
                ).strip(),
                "explanation": (
                    f"In CyBOK v{ka['version']}, this Knowledge Area spans pages {ka['start_page']}–{ka['end_page']} "
                    f"across {ka['section_count']} indexed sections. {detail_text}"
                ).strip(),
                "important_terminology": key_terms,
                "technical_concepts": [
                    f"{s['title']} (pp. {s['start_page']}–{s['end_page']})"
                    for s in sections[:8]
                ],
                "defensive_applications": ctx.get("defensive_applications", ["Defensive architecture & risk reduction"]),
                "practical_examples": [
                    f"Referenced in CyBOK {ka['ka_code']} section '{s['title']}' (p.{s['start_page']})"
                    for s in sections[:3]
                ],
                "common_misconceptions": ctx.get("common_misconceptions", []),
                "related_cybersecurity_topics": ctx.get("related_topics", []),
                "source_document": f"{ka['doc_title']} v{ka['version']} ({ka['license_type']})",
                "chapter_or_knowledge_area": f"{ka['ka_code']} — {ka['title']} ({ka['category']})",
                "page_reference": f"pp. {ka['start_page']}–{ka['end_page']}",
                "verification_status": {
                    "core_definition_and_sections": "SOURCE_SUPPORTED",
                    "defensive_applications_and_misconceptions": "GENERAL_MODEL_KNOWLEDGE",
                    "attribution": ka["attribution"],
                },
                "generated_at": now,
            }

            json_path = notes_dir / f"{note_id}.json"
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(note, f, indent=2)

            md_lines = [
                f"# {ka['ka_code']}: {ka['title']}",
                "",
                f"- **Source Document**: {note['source_document']}",
                f"- **Knowledge Area**: {note['chapter_or_knowledge_area']}",
                f"- **Page Reference**: {note['page_reference']}",
                f"- **Verification**: Core content `SOURCE_SUPPORTED`; supplementary defensive context `GENERAL_MODEL_KNOWLEDGE`",
                "",
                "## Definition (Source-Supported)",
                note["definition"],
                "",
                "## Explanation (Source-Supported)",
                note["explanation"],
                "",
                "## Important Terminology",
                *[f"- {t}" for t in note["important_terminology"]],
                "",
                "## Technical Concepts & Sections",
                *[f"- {c}" for c in note["technical_concepts"]],
                "",
                "## Defensive Applications (General Model Knowledge)",
                *[f"- {d}" for d in note["defensive_applications"]],
                "",
                "## Practical Examples",
                *[f"- {p}" for p in note["practical_examples"]],
                "",
                "## Common Misconceptions (General Model Knowledge)",
                *[f"- {m}" for m in note["common_misconceptions"]],
                "",
                "## Related Cybersecurity Topics",
                *[f"- {r}" for r in note["related_cybersecurity_topics"]],
                "",
                f"> Attribution: {ka['attribution']}",
            ]
            md_path = notes_dir / f"{note_id}.md"
            with open(md_path, "w", encoding="utf-8") as f:
                f.write("\n".join(md_lines) + "\n")

            generated.append({
                "note_id": note_id,
                "ka_code": ka["ka_code"],
                "title": ka["title"],
                "page_reference": note["page_reference"],
                "json_file": str(json_path.relative_to(project_root)),
                "md_file": str(md_path.relative_to(project_root)),
            })

    index_payload = {
        "total_notes": len(generated),
        "generated_at": now,
        "notes": generated,
    }
    with open(notes_dir / "notes_index.json", "w", encoding="utf-8") as f:
        json.dump(index_payload, f, indent=2)

    return index_payload
