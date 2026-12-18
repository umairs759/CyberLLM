import os
import json
import pytest
from services.artifact_analyzer import artifact_analyzer
from app import check_off_topic_query

def load_dataset():
    p = os.path.join(os.path.dirname(__file__), "data", "accuracy_evaluation_dataset.json")
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)

def test_accuracy_metrics_benchmark():
    data = load_dataset()

    # Track metrics
    stats = {
        "ip": {"tp": 0, "fp": 0, "tn": 0, "fn": 0},
        "hash": {"tp": 0, "fp": 0, "tn": 0, "fn": 0},
        "cve": {"tp": 0, "fp": 0, "tn": 0, "fn": 0},
        "mitre": {"tp": 0, "fp": 0, "tn": 0, "fn": 0},
        "log": {"tp": 0, "fp": 0, "tn": 0, "fn": 0},
        "intent": {"tp": 0, "fp": 0, "tn": 0, "fn": 0},
    }

    # 1. IP & CIDR Evaluation
    for case in data["ip_test_cases"]:
        res = artifact_analyzer.analyze(case["input"])
        matching = [i for i in res.indicators if i.indicator_type in ["ipv4", "ipv6", "cidr"]]
        if case["is_valid"]:
            if matching and matching[0].syntactic_validity and matching[0].normalized_value == case["expected_val"]:
                stats["ip"]["tp"] += 1
            else:
                stats["ip"]["fn"] += 1
        else:
            if matching and not matching[0].syntactic_validity:
                stats["ip"]["tn"] += 1
            elif not matching:
                stats["ip"]["tn"] += 1
            else:
                stats["ip"]["fp"] += 1

    # 2. Hash Evaluation
    for case in data["hash_test_cases"]:
        res = artifact_analyzer.analyze(case["input"])
        matching = [i for i in res.indicators if i.indicator_type == case["expected_type"]]
        if case["is_valid"]:
            if matching and matching[0].normalized_value == case["expected_val"]:
                stats["hash"]["tp"] += 1
            else:
                stats["hash"]["fn"] += 1
        else:
            if not matching:
                stats["hash"]["tn"] += 1
            else:
                stats["hash"]["fp"] += 1

    # 3. CVE Evaluation (Dynamic Max Year, Local Catalog & Status Validation)
    for case in data["cve_test_cases"]:
        res = artifact_analyzer.analyze(case["input"])
        matching = [i for i in res.indicators if i.indicator_type == "cve" and i.normalized_value == case["cve_id"]]
        if case["is_valid"]:
            if matching and matching[0].verification_status == case["status"]:
                stats["cve"]["tp"] += 1
            else:
                stats["cve"]["fn"] += 1
        else:
            if matching and matching[0].verification_status == case["status"]:
                stats["cve"]["tn"] += 1
            else:
                stats["cve"]["fp"] += 1

    # 4. MITRE ATT&CK Evaluation
    for case in data["mitre_test_cases"]:
        res = artifact_analyzer.analyze(case["input"])
        matching = [i for i in res.indicators if i.indicator_type == "mitre_attack" and i.normalized_value == case["tech"]]
        if case["verified"]:
            if matching and matching[0].verification_status == "SOURCE_VERIFIED":
                stats["mitre"]["tp"] += 1
            else:
                stats["mitre"]["fn"] += 1
        else:
            if matching and matching[0].verification_status == "UNVERIFIED":
                stats["mitre"]["tn"] += 1
            else:
                stats["mitre"]["fp"] += 1

    # 5. Log Parsing Evaluation
    for case in data["log_test_cases"]:
        res = artifact_analyzer.analyze(case["input"])
        matching = [l for l in res.logs if l.log_type == case["log_type"]]
        if matching:
            log_item = matching[0]
            if case.get("event_id"):
                assert log_item.event_id == case["event_id"]
            stats["log"]["tp"] += 1
        else:
            stats["log"]["fn"] += 1

    # 6. Intent Routing Evaluation (Cyber vs Off-topic)
    for case in data["intent_routing_test_cases"]:
        is_off = check_off_topic_query(case["query"])
        if case["expected_off_topic"]:
            if is_off:
                stats["intent"]["tp"] += 1
            else:
                stats["intent"]["fn"] += 1
        else:
            if not is_off:
                stats["intent"]["tn"] += 1
            else:
                stats["intent"]["fp"] += 1

    # Compute Aggregate Metrics
    total_tp = sum(s["tp"] for s in stats.values())
    total_fp = sum(s["fp"] for s in stats.values())
    total_tn = sum(s["tn"] for s in stats.values())
    total_fn = sum(s["fn"] for s in stats.values())

    precision = total_tp / (total_tp + total_fp) if (total_tp + total_fp) > 0 else 1.0
    recall = total_tp / (total_tp + total_fn) if (total_tp + total_fn) > 0 else 1.0
    fpr = total_fp / (total_fp + total_tn) if (total_fp + total_tn) > 0 else 0.0
    fnr = total_fn / (total_fn + total_tp) if (total_fn + total_tp) > 0 else 0.0
    accuracy = (total_tp + total_tn) / (total_tp + total_tn + total_fp + total_fn)

    print("\n=== CYBERGPT DETERMINISTIC BENCHMARK EVALUATION RESULTS ===")
    print(f"Total Test Cases Evaluated: {total_tp + total_tn + total_fp + total_fn}")
    print(f"True Positives  (TP): {total_tp}")
    print(f"True Negatives  (TN): {total_tn}")
    print(f"False Positives (FP): {total_fp}")
    print(f"False Negatives (FN): {total_fn}")
    print(f"Precision: {precision:.4f} ({precision*100:.1f}%)")
    print(f"Recall:    {recall:.4f} ({recall*100:.1f}%)")
    print(f"FPR:       {fpr:.4f} ({fpr*100:.1f}%)")
    print(f"FNR:       {fnr:.4f} ({fnr*100:.1f}%)")
    print(f"Accuracy:  {accuracy:.4f} ({accuracy*100:.1f}%)")
    print("===========================================================")

    assert accuracy >= 0.95, f"Accuracy {accuracy} below required 95% threshold"
    assert precision >= 0.95, f"Precision {precision} below required 95% threshold"
    assert recall >= 0.95, f"Recall {recall} below required 95% threshold"
    assert fpr == 0.0, f"False Positive Rate {fpr} must be zero for deterministic tests"


def test_accuracy_holdout_generalization():
    """Evaluate an untouched holdout independently from the original benchmark."""
    holdout_path = os.path.join(os.path.dirname(__file__), "data", "accuracy_holdout_v1.json")
    with open(holdout_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    checks = []
    for case in data["ip_test_cases"]:
        found = [i for i in artifact_analyzer.analyze(case["input"]).indicators
                 if i.indicator_type in {"ipv4", "ipv6", "cidr"}]
        checks.append(bool(found and found[0].syntactic_validity and found[0].normalized_value == case["expected_val"])
                      if case["is_valid"] else not found or not found[0].syntactic_validity)
    for case in data["hash_test_cases"]:
        found = [i for i in artifact_analyzer.analyze(case["input"]).indicators
                 if i.indicator_type == case["expected_type"]]
        checks.append(bool(found and found[0].normalized_value == case["expected_val"])
                      if case["is_valid"] else not found)
    for case in data["cve_test_cases"]:
        found = [i for i in artifact_analyzer.analyze(case["input"]).indicators
                 if i.indicator_type == "cve" and i.normalized_value == case["cve_id"]]
        checks.append(bool(found and found[0].verification_status == case["status"]))
    for case in data["mitre_test_cases"]:
        found = [i for i in artifact_analyzer.analyze(case["input"]).indicators
                 if i.indicator_type == "mitre_attack" and i.normalized_value == case["tech"]]
        expected = "SOURCE_VERIFIED" if case["verified"] else "UNVERIFIED"
        checks.append(bool(found and found[0].verification_status == expected))
    for case in data["log_test_cases"]:
        found = [log for log in artifact_analyzer.analyze(case["input"]).logs
                 if log.log_type == case["log_type"]]
        checks.append(bool(found and (not case.get("event_id") or found[0].event_id == case["event_id"])))
    for case in data["intent_routing_test_cases"]:
        checks.append(check_off_topic_query(case["query"]) == case["expected_off_topic"])

    passed = sum(checks)
    rate = passed / len(checks) if checks else 0
    print(f"Holdout {data['metadata']['version']}: {passed}/{len(checks)} ({rate:.1%})")
    assert rate >= 0.95, f"Holdout accuracy {rate:.1%} below 95% target"
