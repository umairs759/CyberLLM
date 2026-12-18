"""
Tests for Centralized Cybersecurity Labs & Evaluation
"""
import pytest
from services.scenario_manager import (
    scenario_manager,
    LAB_REPOSITORY,
    SCENARIO_REPOSITORY,
    evaluate_answer,
    ALL_CATEGORIES,
)

def test_all_33_labs_loaded():
    assert len(LAB_REPOSITORY) == 33
    assert len(SCENARIO_REPOSITORY) == 33

def test_total_58_questions():
    total_q = sum(len(l.get("questions", [])) for l in LAB_REPOSITORY.values())
    assert total_q == 58

def test_eight_lab_categories_present():
    categories = scenario_manager["categories"]()
    for cat in ALL_CATEGORIES:
        assert cat in categories

def test_answer_keys_withheld_from_client_scenario():
    for sc in scenario_manager["all"]():
        assert "correct_index" not in sc, f"correct_index exposed in {sc.get('id')}"
        assert "explanation" not in sc, f"explanation exposed in {sc.get('id')}"
        for q in sc.get("questions", []):
            assert "correct_index" not in q
            assert "explanation" not in q

def test_evaluation_accuracy():
    # Test correct answer on phish-01 (correct index 2)
    ev_correct = evaluate_answer("phish-01", 2)
    assert ev_correct["success"] is True
    assert ev_correct["correct"] is True
    assert "NIST SP 800-61r2" in ev_correct["explanation"]

    # Test wrong answer on phish-01
    ev_wrong = evaluate_answer("phish-01", 0)
    assert ev_wrong["success"] is True
    assert ev_wrong["correct"] is False

    # Test out-of-range option
    ev_invalid = evaluate_answer("phish-01", 99)
    assert ev_invalid["success"] is False
    assert "Invalid option index" in ev_invalid["error"]
