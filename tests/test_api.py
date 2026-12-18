"""
Tests for Complete CyberGPT API Contracts
"""
import pytest
import app as app_module
from app import app
from app import SERVER_CHAT_MEMORY, _push_message
from services.llm_service import LLMResponse, ModelTier, TokenUsage

@pytest.fixture
def client():
    app.config["TESTING"] = True
    instance = app.test_client()
    token = instance.get("/api/session").get_json()["csrf_token"]
    instance.environ_base["HTTP_X_CSRFTOKEN"] = token
    return instance

def test_api_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "ok"
    assert set(data) == {"status"}

def test_api_scenarios_listing(client):
    res = client.get("/api/scenarios")
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert data["count"] == 33
    assert len(data["categories"]) >= 8

def test_api_scenario_detail_sanitization(client):
    res = client.get("/api/scenarios/soc-01")
    assert res.status_code == 200
    sc = res.get_json()["scenario"]
    assert sc["id"] == "soc-01"
    # Ensure answer keys are not leaked in detail API
    assert "correct_index" not in sc
    assert "explanation" not in sc

def test_api_scenario_evaluate(client):
    res = client.post("/api/scenarios/soc-01/evaluate", json={"selected_index": 2})
    assert res.status_code == 200
    ev = res.get_json()["evaluation"]
    assert "correct" in ev
    assert "explanation" in ev

def test_api_password_audit(client):
    res = client.post("/api/password/audit", json={"password": "admin"})
    assert res.status_code == 200
    data = res.get_json()
    assert data["audit"]["original_score"] == 0
    assert len(data["guidance"]["algorithm"]) > 0

def test_api_cheatsheets(client):
    res = client.get("/api/cheatsheets")
    assert res.status_code == 200
    assert "beginner" in res.get_json()["tiers"]

    res_tier = client.get("/api/cheatsheets/intermediate")
    assert res_tier.status_code == 200
    assert len(res_tier.get_json()["sheet"]["matrices"]) > 0

def test_api_report_export(client):
    res = client.post("/api/report/export", json={
        "title": "Incident 2026-001",
        "summary": "Suspicious login attempt",
        "indicators": [{"indicator_type": "ipv4", "normalized_value": "198.51.100.1", "verification_status": "SYNTAX_VALID", "confidence": 0.95}],
    })
    assert res.status_code == 200
    data = res.get_json()
    assert "Incident 2026-001" in data["content"]
    assert "198.51.100.1" in data["content"]

def test_api_stats(client):
    res = client.get("/api/stats")
    assert res.status_code == 200
    data = res.get_json()
    assert data == {"success": True, "status": "ok"}

def test_api_clear_history(client):
    res = client.post("/api/clear-history", json={})
    assert res.status_code == 200
    assert res.get_json()["success"] is True

def test_identity_queries_use_documented_deterministic_response(client):
    res = client.post("/api/chat", json={
        "message": "who is your developer", "mode": "cyber", "session_id": "identity-contract-test"
    })
    assert res.status_code == 200
    data = res.get_json()
    reply = data.get("reply", "")
    assert data.get("model_used") == "deterministic-identity"
    assert data.get("tokens_used") == 0
    assert "CyberGPT" in reply and "Muhammad Umair" in reply
    assert data.get("offline_grounded") is True
    SERVER_CHAT_MEMORY.pop("identity-contract-test", None)


def test_clear_history_removes_only_the_requested_session(client):
    with client.session_transaction() as cookie_session:
        owned_id = cookie_session["chat_session_id"]
    other_id = "unrelated-internal-test-session"
    _push_message(owned_id, "user", "first session")
    _push_message(other_id, "user", "second session")
    response = client.post("/api/clear-history", json={"session_id": other_id})
    assert response.status_code == 200
    assert owned_id not in SERVER_CHAT_MEMORY
    assert other_id in SERVER_CHAT_MEMORY
    SERVER_CHAT_MEMORY.pop(other_id, None)


def test_public_session_and_status_endpoints_do_not_return_session_or_inventory(client):
    bootstrap = client.get("/api/session").get_json()
    assert bootstrap["csrf_token"]
    assert "chat_session_id" not in str(bootstrap)
    assert "session_id" not in str(bootstrap)
    status = client.get("/api/knowledge/status").get_json()
    assert set(status) == {"search_readiness", "knowledge_areas_covered", "knowledge_areas_total"}
    assert "indexed_documents" not in status and "path" not in str(status).lower()


def test_chat_asks_for_topic_when_followup_has_no_session_context(client):
    response = client.post("/api/chat", json={"message": "What about its prevention?"})
    assert response.status_code == 200
    data = response.get_json()
    assert data["model_used"] == "query-clarification"
    assert "Which security topic" in data["reply"]
    assert data["query_understanding"]["needs_clarification"] is True


def test_current_or_environment_specific_query_skips_static_ontology(client, monkeypatch):
    ontology_calls = []
    monkeypatch.setattr(
        app_module.knowledge_engine,
        "answer",
        lambda query: ontology_calls.append(query) or {"markdown": "stale local answer", "confidence": 1.0},
    )
    failed = LLMResponse(
        content="", model_used="offline-test", tier=ModelTier.BALANCED,
        token_usage=TokenUsage(), latency_ms=1, success=False,
        error="provider unavailable",
    )
    monkeypatch.setattr(app_module.llm_service, "chat_sync", lambda *args, **kwargs: failed)
    response = client.post("/api/chat", json={
        "message": "What is the latest prevention configuration for SQL injection in our organization today?"
    })
    assert response.status_code == 200
    assert ontology_calls == []
    assert "can’t verify a current or organization-specific answer" in response.get_json()["reply"]


def test_followup_context_is_not_shared_between_browser_sessions(client):
    second_client = app.test_client()
    second_bootstrap = second_client.get("/api/session").get_json()
    second_client.environ_base["HTTP_X_CSRFTOKEN"] = second_bootstrap["csrf_token"]
    with client.session_transaction() as owner_session:
        owner_id = owner_session["chat_session_id"]
    with second_client.session_transaction() as other_session:
        other_id = other_session["chat_session_id"]
    _push_message(owner_id, "user", "Explain SQL injection")
    response = second_client.post("/api/chat", json={"message": "What about it?"})
    data = response.get_json()
    assert response.status_code == 200
    assert data["model_used"] == "query-clarification"
    assert data["query_understanding"]["context_used"] is False
    assert owner_id != other_id
    SERVER_CHAT_MEMORY.pop(owner_id, None)
    SERVER_CHAT_MEMORY.pop(other_id, None)
