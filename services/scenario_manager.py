"""
CyberGPT Centralized Scenario & Lab Manager
===========================================
Loads and serves all 33 structured lab scenarios and 58 questions across 8 categories:
  1. active-directory (6 labs, 9 questions)
  2. cloud-iam        (3 labs, 6 questions)
  3. logs-siem        (3 labs, 6 questions)
  4. network-dns-tls  (3 labs, 6 questions)
  5. password-auth    (3 labs, 6 questions)
  6. phishing         (6 labs, 8 questions)
  7. soc-endpoint     (6 labs, 11 questions)
  8. web-appsec       (3 labs, 6 questions)

Security & Accuracy Requirements:
  - All answer keys (correct_index, explanation) remain strictly server-side.
  - Public listing and detail APIs do not expose answers before submission.
  - Evaluation endpoint validates answer index and returns post-incident forensic breakdown.
  - Exposes LAB_REPOSITORY for knowledge_engine cross-referencing.
"""

import os
import glob
import json
import logging
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)

# Category constants
CATEGORY_ACTIVE_DIRECTORY = "Active Directory"
CATEGORY_CLOUD_IAM = "Cloud/IAM"
CATEGORY_LOGS_SIEM = "Logs/SIEM"
CATEGORY_NETWORK_DNS_TLS = "Network/DNS-TLS"
CATEGORY_PASSWORD_AUTH = "Password/Auth"
CATEGORY_PHISHING = "Phishing"
CATEGORY_SOC_ENDPOINT = "SOC/Endpoint"
CATEGORY_WEB_APPSEC = "Web AppSec"

ALL_CATEGORIES = [
    CATEGORY_ACTIVE_DIRECTORY,
    CATEGORY_CLOUD_IAM,
    CATEGORY_LOGS_SIEM,
    CATEGORY_NETWORK_DNS_TLS,
    CATEGORY_PASSWORD_AUTH,
    CATEGORY_PHISHING,
    CATEGORY_SOC_ENDPOINT,
    CATEGORY_WEB_APPSEC,
]


@dataclass
class Scenario:
    id: str
    category: str
    difficulty: str
    title: str
    description: str
    telemetry: str
    question: str
    options: List[str]
    correct_index: int
    hints: List[str]
    explanation: str
    iocs: List[str] = field(default_factory=list)
    mitre_tactics: List[str] = field(default_factory=list)
    mitre_attack: List[str] = field(default_factory=list)
    learning_objectives: List[str] = field(default_factory=list)
    estimated_minutes: int = 15
    questions: List[Dict[str, Any]] = field(default_factory=list)
    lab_type: str = "soc"

    def to_dict(self, include_answers: bool = False) -> Dict[str, Any]:
        """Export dictionary representation with optional answer hiding."""
        data = {
            "id": self.id,
            "category": self.category,
            "difficulty": self.difficulty,
            "title": self.title,
            "description": self.description,
            "telemetry": self.telemetry,
            "question": self.question,
            "options": list(self.options),
            "hints": list(self.hints),
            "iocs": list(self.iocs),
            "mitre_tactics": list(self.mitre_tactics),
            "mitre_attack": list(self.mitre_attack),
            "learning_objectives": list(self.learning_objectives),
            "estimated_minutes": self.estimated_minutes,
            "lab_type": self.lab_type,
        }

        # Sanitize questions list for multi-question interfaces
        sanitized_questions = []
        for q in self.questions:
            q_copy = {
                "question": q.get("question", ""),
                "options": list(q.get("options", [])),
                "hints": list(q.get("hints", [])),
            }
            if include_answers:
                q_copy["correct_index"] = q.get("correct_index")
                q_copy["explanation"] = q.get("explanation", "")
            sanitized_questions.append(q_copy)
        data["questions"] = sanitized_questions
        data["total_questions"] = len(sanitized_questions)

        if include_answers:
            data["correct_index"] = self.correct_index
            data["explanation"] = self.explanation

        return data


def _find_labs_directory() -> str:
    """Locate data/labs directory from module location or project root."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    candidate = os.path.join(base_dir, "data", "labs")
    if os.path.isdir(candidate):
        return candidate
    alt = os.path.join(os.getcwd(), "data", "labs")
    if os.path.isdir(alt):
        return alt
    return candidate


def load_all_labs() -> Tuple_Dict:
    """
    Load all lab JSON files and build LAB_REPOSITORY and SCENARIO_REPOSITORY.
    Returns:
        Tuple of (LAB_REPOSITORY, SCENARIO_REPOSITORY)
    """
    labs_dir = _find_labs_directory()
    lab_repo: Dict[str, Dict[str, Any]] = {}
    scenario_repo: Dict[str, Scenario] = {}

    if not os.path.isdir(labs_dir):
        logger.error(f"Labs directory not found: {labs_dir}")
        return lab_repo, scenario_repo

    pattern = os.path.join(labs_dir, "*.json")
    json_files = sorted(glob.glob(pattern))

    for fpath in json_files:
        try:
            with open(fpath, "r", encoding="utf-8") as fp:
                file_data = json.load(fp)
            
            top_category = file_data.get("category", "General")
            raw_labs = file_data.get("labs", [])

            for raw in raw_labs:
                lab_id = raw.get("id")
                if not lab_id:
                    continue

                category = raw.get("category") or top_category
                difficulty = raw.get("difficulty", "Intermediate")
                title = raw.get("title", lab_id)
                desc = raw.get("scenario") or raw.get("description", "")
                telemetry = raw.get("telemetry", "")
                iocs = raw.get("iocs", [])
                mitre_tactics = raw.get("mitre_tactics", [])
                mitre_attack = raw.get("mitre_attack", [])
                learning_objs = raw.get("learning_objectives", [])
                est_minutes = raw.get("estimated_minutes", 15)
                lab_type = raw.get("lab_type") or ("phishing" if lab_id.startswith("phish") else "soc")

                questions_list = raw.get("questions", [])
                if questions_list:
                    primary_q = questions_list[0]
                    question_text = primary_q.get("question", "")
                    options = primary_q.get("options", [])
                    correct_idx = primary_q.get("correct_index", 0)
                    hints = primary_q.get("hints", [])
                    explanation = primary_q.get("explanation", "")
                else:
                    question_text = raw.get("question", "")
                    options = raw.get("options", [])
                    correct_idx = raw.get("correct_index", 0)
                    hints = raw.get("hints", [])
                    explanation = raw.get("explanation", "")

                # Store raw dict in LAB_REPOSITORY
                raw_copy = dict(raw)
                raw_copy["category"] = category
                raw_copy["lab_type"] = lab_type
                lab_repo[lab_id] = raw_copy

                # Instantiate Scenario object for SCENARIO_REPOSITORY
                scenario_obj = Scenario(
                    id=lab_id,
                    category=category,
                    difficulty=difficulty,
                    title=title,
                    description=desc,
                    telemetry=telemetry,
                    question=question_text,
                    options=options,
                    correct_index=correct_idx,
                    hints=hints,
                    explanation=explanation,
                    iocs=iocs,
                    mitre_tactics=mitre_tactics,
                    mitre_attack=mitre_attack,
                    learning_objectives=learning_objs,
                    estimated_minutes=est_minutes,
                    questions=questions_list,
                    lab_type=lab_type,
                )
                scenario_repo[lab_id] = scenario_obj

        except Exception as e:
            logger.error(f"Failed to load lab file {fpath}: {e}")

    logger.info(f"Loaded {len(scenario_repo)} scenarios across {len(json_files)} categories.")
    return lab_repo, scenario_repo


# Initialize global repositories
Tuple_Dict = Any
LAB_REPOSITORY, SCENARIO_REPOSITORY = load_all_labs()


# ============================================================================
# Repository Query Functions
# ============================================================================

def get_all_scenarios(include_answers: bool = False) -> List[Dict[str, Any]]:
    """Return all scenarios formatted for client consumption."""
    return [sc.to_dict(include_answers=include_answers) for sc in SCENARIO_REPOSITORY.values()]


def get_scenario(scenario_id: str, include_answers: bool = False) -> Optional[Dict[str, Any]]:
    """Retrieve scenario by ID with optional answer keys."""
    sc = SCENARIO_REPOSITORY.get(scenario_id)
    if sc is None:
        return None
    return sc.to_dict(include_answers=include_answers)


def get_categories(lab_type: Optional[str] = None) -> List[str]:
    """List distinct categories, optionally filtered by lab_type."""
    cats = set()
    for sc in SCENARIO_REPOSITORY.values():
        if lab_type is None or sc.lab_type == lab_type:
            cats.add(sc.category)
    return sorted(list(cats))


def get_scenarios_by_category(category: str, include_answers: bool = False) -> List[Dict[str, Any]]:
    """Filter scenarios by category name."""
    if category in ["All", "All Labs", ""]:
        return get_all_scenarios(include_answers=include_answers)
    return [
        sc.to_dict(include_answers=include_answers)
        for sc in SCENARIO_REPOSITORY.values()
        if sc.category.lower() == category.lower()
    ]


def get_scenarios(
    lab_type: Optional[str] = None,
    category: Optional[str] = None,
    include_answers: bool = False,
) -> List[Dict[str, Any]]:
    """
    Query scenarios with optional lab_type ('phishing', 'soc') and category filter.
    """
    results = []
    for sc in SCENARIO_REPOSITORY.values():
        if lab_type and sc.lab_type != lab_type:
            continue
        if category and category not in ["All", "All Labs", ""]:
            if sc.category.lower() != category.lower():
                continue
        results.append(sc.to_dict(include_answers=include_answers))
    return results


def get_phishing_scenarios(category: str = "All Labs", include_answers: bool = False) -> List[Dict[str, Any]]:
    """Specialized query for Phishing triage tab."""
    return get_scenarios(lab_type="phishing", category=category, include_answers=include_answers)


def get_soc_scenarios(category: str = "All", include_answers: bool = False) -> List[Dict[str, Any]]:
    """Specialized query for SOC drills tab."""
    return get_scenarios(lab_type="soc", category=category, include_answers=include_answers)


def evaluate_answer(scenario_id: str, selected_index: int, question_index: int = 0) -> Dict[str, Any]:
    """
    Evaluate a submitted answer index server-side.
    Returns:
        Evaluation dictionary with verdict, explanation, and forensic context.
    """
    sc = SCENARIO_REPOSITORY.get(scenario_id)
    if not sc:
        return {"success": False, "error": f"Scenario '{scenario_id}' not found"}

    # Handle multi-question scenarios
    if sc.questions and 0 <= question_index < len(sc.questions):
        target_q = sc.questions[question_index]
        correct_idx = target_q.get("correct_index", 0)
        explanation = target_q.get("explanation", sc.explanation)
        options_count = len(target_q.get("options", []))
    else:
        correct_idx = sc.correct_index
        explanation = sc.explanation
        options_count = len(sc.options)

    if not isinstance(selected_index, int) or selected_index < 0 or selected_index >= options_count:
        return {
            "success": False,
            "error": f"Invalid option index: {selected_index}. Must be between 0 and {options_count - 1}."
        }

    is_correct = (selected_index == correct_idx)

    return {
        "success": True,
        "scenario_id": sc.id,
        "question_index": question_index,
        "correct": is_correct,
        "selected_index": selected_index,
        "correct_index": correct_idx,
        "explanation": explanation,
        "iocs": list(sc.iocs),
        "mitre_tactics": list(sc.mitre_tactics),
        "mitre_attack": list(sc.mitre_attack),
    }


# Backwards-compatible dictionary accessor used in existing app.py
scenario_manager = {
    "all": get_all_scenarios,
    "list": get_scenarios,
    "filter": lambda lab="all", category="All Labs": get_scenarios(lab_type=None if lab == "all" else lab, category=category),
    "get": get_scenario,
    "evaluate": evaluate_answer,
    "categories": get_categories,
    "phishing": get_phishing_scenarios,
    "soc": get_soc_scenarios,
}


class ScenarioManager:
    """Class wrapper for object-oriented consumers."""
    @staticmethod
    def get_all(include_answers: bool = False):
        return get_all_scenarios(include_answers=include_answers)

    @staticmethod
    def get(scenario_id: str, include_answers: bool = False):
        return get_scenario(scenario_id, include_answers=include_answers)

    @staticmethod
    def evaluate(scenario_id: str, selected_index: int, question_index: int = 0):
        return evaluate_answer(scenario_id, selected_index, question_index=question_index)


def get_scenario_manager() -> ScenarioManager:
    return ScenarioManager()
