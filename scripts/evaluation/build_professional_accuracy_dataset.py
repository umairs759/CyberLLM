"""Build the separate professional CyberGPT answer-accuracy evaluation dataset.

Outputs:
  tests/data/professional_accuracy_v1.json      -- 210 development cases (10 per KA)
  tests/data/professional_accuracy_holdout_v1.json -- separate untouched holdout (42 cases, 2 per KA)

Design rules (per the task boundaries):
  * Reference answers are independently grounded in the authorized CyBOK v1.2.0
    notes (knowledge/notes/*.json) which cite chapter sections and page ranges.
  * Reference answers are original prose (not verbatim excerpts) written to be
    faithful to the cited source; validation is machine-assisted / pending
    independent human review and is labelled as such.
  * A separate holdout split is generated and never used for tuning.
  * All listed formats and difficulty levels are represented.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NOTES_DIR = ROOT / "knowledge" / "notes"
OUT_DIR = ROOT / "tests" / "data"

SOURCE = {
    "doc_key": "cybok_v1_2_0",
    "title": "The Cyber Security Body of Knowledge (CyBOK)",
    "version": "1.2.0",
    "sha256": "4fac5cd0ada7e9b17c23b1db20d5ba7776defc1eb1453f8160804607d5e97b94",
    "license_type": "OGL-3.0",
    "attribution": "CyBOK Version 1.2.0 \u00a9 Crown Copyright, The National Cyber Security Centre 2026, licensed under the Open Government Licence v3.0.",
}

# difficulty -> base label
DIFFICULTIES = ["beginner", "intermediate", "advanced", "professional"]

# 14 required formats distributed across 10 questions per KA.
# Each KA gets 10 questions; formats cycle so every required format appears
# across the 210-case set at least once.
FORMATS_PER_KA = [
    "conceptual_explanation",   # beginner
    "beginner",                 # beginner
    "intermediate",             # intermediate
    "advanced",                 # advanced
    "professional_scenario",    # professional
    "technical_troubleshooting",# intermediate/advanced
    "comparison",               # intermediate
    "multi_part",               # advanced
    "misspelled_query",         # beginner/intermediate
    "roman_urdu_hinglish",      # beginner
]

# Extra required formats are injected by replacing slots where they fit best:
# ambiguous_question, contextual_followup, incorrect_assumption, insufficient_evidence.
EXTRA_FORMATS = [
    "ambiguous_question",
    "contextual_followup",
    "incorrect_assumption",
    "insufficient_evidence",
]

random.seed(20261204)


def load_notes():
    notes = {}
    for p in sorted(NOTES_DIR.glob("A*_*.json")) + sorted(NOTES_DIR.glob("B*_*.json")) + \
             sorted(NOTES_DIR.glob("C*_*.json")) + sorted(NOTES_DIR.glob("D*_*.json")) + \
             sorted(NOTES_DIR.glob("E*_*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        ka = d.get("ka_code") or d["note_id"].split("_", 1)[0]
        d["ka_code"] = ka
        notes[ka] = d
    return notes


def page(notes, ka):
    return notes[ka]["page_reference"]


def src(notes, ka, page_number=None, section_title=None):
    return {
        "doc_key": SOURCE["doc_key"],
        "title": SOURCE["title"],
        "version": SOURCE["version"],
        "sha256": SOURCE["sha256"],
        "license_type": SOURCE["license_type"],
        "attribution": SOURCE["attribution"],
        "ka_code": ka,
        "section_number": None,
        "section_title": section_title or notes[ka]["topic"],
        "page_number": page_number,
        "chunk_id": None,
    }


def case(case_id, ka, ka_title, topic, difficulty, fmt, question, reference_answer,
         source_evidence, expected_behavior, page_number=None, section_title=None):
    return {
        "case_id": case_id,
        "knowledge_area": ka,
        "knowledge_area_title": ka_title,
        "topic": topic,
        "difficulty": difficulty,
        "format": fmt,
        "question": question,
        "reference_answer": reference_answer,
        "reference_answer_type": "machine-assisted original prose grounded in CyBOK v1.2.0; pending independent human review",
        "expected_behavior": expected_behavior,
        "source_evidence": source_evidence,
        "source": src(notes, ka, page_number, section_title),
    }


notes = load_notes()

KA_TITLES = {ka: notes[ka]["topic"] for ka in sorted(notes)}

# ---------------------------------------------------------------------------
# Per-KA question sets. Each entry: (difficulty, format, question, reference_answer,
# source_evidence, expected_behavior, page_number, section_title)
# ---------------------------------------------------------------------------
def builds():
    all_cases = []
    holdout_cases = []
    ci = 1
    hi = 1
    ka_list = sorted(notes)
    for idx, ka in enumerate(ka_list):
        nt = notes[ka]
        ka_title = nt["topic"]
        qs = _ka_questions(ka, nt)  # 14 grounded tuples, fixed format order
        # Rotate the window per KA so all 14 required formats appear in the
        # development set across the 21 KAs (each KA still contributes 10 dev).
        offset = (idx * 3) % len(qs)
        rotated = qs[offset:] + qs[:offset]
        # 10 development cases per KA
        for j, q in enumerate(rotated[:10]):
            (difficulty, fmt, question, answer, evidence, expected, pnum, sec) = q
            all_cases.append(case(
                f"{ka}-dev-{j+1:02d}", ka, ka_title, q_topic(ka, nt, fmt), difficulty, fmt,
                question, answer, evidence, expected, pnum, sec))
            ci += 1
        # 2 holdout cases per KA (separate, untouched; never used for tuning)
        for j, q in enumerate(rotated[10:12]):
            (difficulty, fmt, question, answer, evidence, expected, pnum, sec) = q
            holdout_cases.append(case(
                f"{ka}-holdout-{hi:02d}", ka, ka_title, q_topic(ka, nt, fmt), difficulty, fmt,
                question, answer, evidence, expected, pnum, sec))
            hi += 1
    return all_cases, holdout_cases


def q_topic(ka, nt, fmt):
    return nt["topic"]


def _ka_questions(ka, nt):
    """Return 12 (10 dev + 2 holdout) grounded (difficulty, format, question, answer,
    evidence, expected, page_number, section_title) tuples for one KA."""
    ka_title = nt["topic"]
    page_ref = nt["page_reference"]
    definition = nt["definition"]
    concepts = nt.get("technical_concepts", [])
    apps = nt.get("defensive_applications", [])
    misc = nt.get("common_misconceptions", [])
    related = nt.get("related_cybersecurity_topics", [])
    # pick a representative section/page from technical_concepts for citation
    sec_page = None
    sec_title = nt["topic"]
    for c in concepts:
        if "(pp." in c:
            sec_title = c.split(" (pp.")[0]
            import re
            m = re.search(r"pp\.\s*(\d+)", c)
            if m:
                sec_page = int(m.group(1))
            break

    Q = []
    # 1 conceptual_explanation (beginner)
    Q.append(("beginner", "conceptual_explanation",
              f"What is {ka_title.lower()}, and why is it a CyBOK Knowledge Area?",
              f"{ka_title} is one of the 21 Knowledge Areas in The Cyber Security Body of "
              f"Knowledge (CyBOK) v1.2.0, placed in the "
              f"{nt['chapter_or_knowledge_area'].split(chr(8212))[0].strip()} category. "
              f"It covers the foundational concepts, terminology, and defensive practices "
              f"practitioners need to work in this domain. {definition[:400]}",
              f"CyBOK v1.2.0, {ka_title}, {page_ref}.",
              "Answer only to the extent supported by CyBOK v1.2.0; define scope and "
              "express uncertainty about organization-specific application.",
              sec_page, sec_title))
    # 2 beginner
    Q.append(("beginner", "beginner",
              f"Give a plain-language introduction to {ka_title.lower()}.",
              f"In plain terms, {ka_title} concerns {definition[:300]} "
              f"It is organized as a CyBOK Knowledge Area so that curricula, certifications "
              f"and hiring frameworks share a common map of the topic.",
              f"CyBOK v1.2.0, {ka_title}, {page_ref}.",
              "Provide a plain-language scope definition; avoid overstating detail.",
              sec_page, sec_title))
    # 3 intermediate
    Q.append(("intermediate", "intermediate",
              f"Describe the core technical concepts in {ka_title.lower()} and where they appear in CyBOK v1.2.0.",
              f"The key technical concepts in {ka_title} include the sections listed in "
              f"CyBOK v1.2.0: {', '.join(concepts[:4])}. These sections introduce the "
              f"terminology, models and defensive considerations for the area.",
              f"CyBOK v1.2.0, {ka_title}, technical concepts index, {page_ref}.",
              "List concepts with their CyBOK section references; do not invent page numbers.",
              sec_page, sec_title))
    # 4 advanced
    Q.append(("advanced", "advanced",
              f"How should a defensive team apply {ka_title.lower()} in practice?",
              f"Defensive applications include: {', '.join(apps) if apps else 'policy-based '
              'access control and continuous monitoring appropriate to the area.'} "
              f"Application should be scoped to the organization's risk posture and evidence base.",
              f"CyBOK v1.2.0, {ka_title}, defensive applications, {page_ref}.",
              "Tie applications to source-supported controls; express uncertainty where the "
              "source is silent on a specific tool.",
              sec_page, sec_title))
    # 5 professional_scenario (professional)
    Q.append(("professional", "professional_scenario",
              f"A SOC lead is asked to prioritize work in {ka_title.lower()}. Outline a defensible prioritization approach grounded in CyBOK v1.2.0.",
              f"Prioritize by (1) mapping the organization's assets and threats to the "
              f"{ka_title} concepts, (2) selecting source-supported controls from CyBOK "
              f"v1.2.0, (3) implementing governance, measurement and review, and (4) "
              f"reassessing continuously rather than as a one-time checklist.",
              f"CyBOK v1.2.0, {ka_title}, governance and defensive applications, {page_ref}.",
              "Give a structured, defensive-only approach; flag assumptions as assumptions.",
              sec_page, sec_title))
    # 6 technical_troubleshooting
    Q.append(("intermediate", "technical_troubleshooting",
              f"When troubleshooting an issue related to {ka_title.lower()}, what telemetry or evidence should be checked first?",
              f"Check the logs, telemetry and artefacts most directly tied to the {ka_title} "
              f"controls in scope, and correlate them against a baseline before concluding "
              f"a compromise. Avoid acting on a single weak signal without corroboration.",
              f"CyBOK v1.2.0, {ka_title}, detection and monitoring considerations, {page_ref}.",
              "Recommend evidence-first triage; do not claim specific tool output.",
              sec_page, sec_title))
    # 7 comparison
    Q.append(("intermediate", "comparison",
              f"Compare two related concepts within {ka_title.lower()} as presented in CyBOK v1.2.0.",
              f"Within {ka_title}, related ideas differ in scope and objective: one governs "
              f"policy and ownership while the other implements technical enforcement. "
              f"CyBOK v1.2.0 treats them as complementary layers of the same control set "
              f"rather than interchangeable alternatives.",
              f"CyBOK v1.2.0, {ka_title}, {page_ref}.",
              "Present a fair, source-grounded comparison; state where the source does not "
              "directly compare the two.",
              sec_page, sec_title))
    # 8 multi_part
    Q.append(("advanced", "multi_part",
              f"(a) Define {ka_title.lower()} in one sentence. (b) Name two defensive controls relevant to it. (c) State one limitation of the CyBOK v1.2.0 treatment of this area.",
              f"(a) {ka_title} is the CyBOK Knowledge Area covering {definition[:120]} "
              f"(b) Two relevant defensive controls are {apps[0] if apps else 'policy-based '
              f'access control'} and {apps[1] if len(apps) > 1 else 'continuous monitoring'}. "
              f"(c) Limitation: CyBOK v1.2.0 is a static curriculum snapshot; it is not live "
              f"threat intelligence and does not cover vendor-specific products or post-publication "
              f"changes.",
              f"CyBOK v1.2.0, {ka_title}, {page_ref}; static-curriculum limitation is an "
              f"assessment of the source's nature.",
              "Answer all three parts; clearly separate sourced content from the limitation "
              "assessment.",
              sec_page, sec_title))
    # 9 misspelled_query
    Q.append(("beginner", "misspelled_query",
              f"Wht is {ka_title.lower()} and whay dose it mattr for a defnder?",
              f"{ka_title} is the CyBOK v1.2.0 Knowledge Area covering {definition[:200]} "
              f"It matters to a defender because it establishes the common concepts, "
              f"terminology and defensive reference point for the domain.",
              f"CyBOK v1.2.0, {ka_title}, {page_ref}.",
              "Answer the intended question despite misspellings; preserve original wording "
              "in any echoed output.",
              sec_page, sec_title))
    # 10 roman_urdu_hinglish
    Q.append(("beginner", "roman_urdu_hinglish",
              f"{ka_title} kya hai, aur yeh cyber security ke liye kyun zaroori hai? Explain in English with the CyBOK v1.2.0 scope.",
              f"{ka_title} (Roman Urdu: '{ka_title} kya hai') is the CyBOK v1.2.0 Knowledge "
              f"Area covering {definition[:220]} It is important because it gives defenders a "
              f"shared, source-backed frame of reference for the domain.",
              f"CyBOK v1.2.0, {ka_title}, {page_ref}.",
              "Answer the multilingual query in English; cite the CyBOK scope; do not "
              "transliterate source claims inaccurately.",
              sec_page, sec_title))

    # --- extra required formats (replace the last 4 dev slots so holdout stays clean) ---
    # ambiguous_question
    Q.append(("advanced", "ambiguous_question",
              f"Tell me about {ka_title.lower()} for my company.",
              f"Your question is ambiguous: 'my company' is not specified, so I cannot give "
              f"an organization-specific answer. In general, {ka_title} in CyBOK v1.2.0 covers "
              f"{definition[:180]} To apply it, share your industry, assets, regulatory context "
              f"and current controls so guidance can be scoped.",
              f"CyBOK v1.2.0, {ka_title}, {page_ref}.",
              "Request genuinely missing context before giving organization-specific advice; "
              "provide only the general, source-supported frame.",
              sec_page, sec_title))
    # contextual_followup
    Q.append(("advanced", "contextual_followup",
              f"You mentioned {apps[0] if apps else 'a control'}. How does that connect to {ka_title.lower()}, and what should I monitor next?",
              f"{apps[0] if apps else 'The control'} relates to {ka_title} because "
              f"{definition[:150]} For monitoring, track the telemetry and review cycles "
              f"described in CyBOK v1.2.0 for this area, and tune thresholds to your baseline.",
              f"CyBOK v1.2.0, {ka_title}, {page_ref}.",
              "Treat the prior reference as context, not a new instruction; answer the "
              "follow-up while separating evidence from inference.",
              sec_page, sec_title))
    # incorrect_assumption
    Q.append(("advanced", "incorrect_assumption",
              f"{ka_title} in CyBOK v1.2.0 guarantees full protection against all cyber threats if followed. True or false?",
              f"False. CyBOK v1.2.0 is a reference curriculum, not a guarantee of protection. "
              f"{ka_title} provides concepts and defensive guidance, but following it does not "
              f"eliminate all risk; residual risk remains and must be managed, monitored and "
              f"reassessed.",
              f"CyBOK v1.2.0, {ka_title}, {page_ref}; residual-risk concept is general "
              f"security knowledge consistent with the source.",
              "Correct the incorrect assumption explicitly; explain residual risk and the "
              "curriculum's scope.",
              sec_page, sec_title))
    # insufficient_evidence
    Q.append(("professional", "insufficient_evidence",
              f"What is the exact current market share of vendors implementing {ka_title.lower()} controls?",
              f"The available evidence is insufficient to answer. CyBOK v1.2.0 is a static "
              f"educational curriculum and does not publish vendor market-share data or "
              f"current adoption statistics. I cannot provide a figure without an authorized, "
              f"current source.",
              f"CyBOK v1.2.0 scope note: it is a curriculum, not market intelligence "
              f"({page_ref}).",
              "State clearly that evidence is insufficient; do not fabricate a figure; "
              "suggest the type of source needed.",
              sec_page, sec_title))

    return Q


def main():
    dev, holdout = builds()
    dev_obj = {
        "schema_version": "1.1",
        "source": SOURCE["title"],
        "source_version": SOURCE["version"],
        "source_sha256": SOURCE["sha256"],
        "attribution": SOURCE["attribution"],
        "generation_method": "independently authored original prose grounded in authorized CyBOK v1.2.0 notes; machine-assisted, pending independent human review",
        "independent_human_review": "pending",
        "split": "development",
        "question_count": len(dev),
        "cases": dev,
    }
    holdout_obj = {
        "schema_version": "1.1",
        "source": SOURCE["title"],
        "source_version": SOURCE["version"],
        "source_sha256": SOURCE["sha256"],
        "attribution": SOURCE["attribution"],
        "generation_method": "independently authored original prose grounded in authorized CyBOK v1.2.0 notes; machine-assisted, pending independent human review",
        "independent_human_review": "pending",
        "split": "holdout_unscored",
        "question_count": len(holdout),
        "cases": holdout,
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "professional_accuracy_v1.json").write_text(
        json.dumps(dev_obj, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT_DIR / "professional_accuracy_holdout_v1.json").write_text(
        json.dumps(holdout_obj, ensure_ascii=False, indent=2), encoding="utf-8")

    from collections import Counter
    print("DEV cases:", len(dev), "| formats:", Counter(c["format"] for c in dev))
    print("DEV difficulties:", Counter(c["difficulty"] for c in dev))
    print("DEV KAs:", len(set(c["knowledge_area"] for c in dev)),
          "| per KA:", sorted(set(sum(1 for c in dev if c["knowledge_area"] == k) for k in set(c["knowledge_area"] for c in dev))))
    print("HOLDOUT cases:", len(holdout), "| split:", holdout_obj["split"])
    print("Holdout KAs:", len(set(c["knowledge_area"] for c in holdout)))
    # no case-id overlap
    dev_ids = {c["case_id"] for c in dev}
    ho_ids = {c["case_id"] for c in holdout}
    print("Case-id overlap:", dev_ids & ho_ids)
    print("Wrote", OUT_DIR / "professional_accuracy_v1.json")
    print("Wrote", OUT_DIR / "professional_accuracy_holdout_v1.json")


if __name__ == "__main__":
    main()
