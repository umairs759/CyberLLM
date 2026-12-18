"""
Tests for NVIDIA NIM Enterprise Reliability & Failover
"""
import pytest
import asyncio
from types import SimpleNamespace
from services.llm_service import (
    llm_service,
    ModelTier,
    TokenUsage,
    LLMResponse,
    TIER_MODELS,
    TIER_MAX_TOKENS,
    compute_grounding_confidence,
)

def test_distinct_model_profiles():
    # Verify profiles are configured
    assert ModelTier.FLASH in TIER_MODELS
    assert ModelTier.BALANCED in TIER_MODELS
    assert ModelTier.PRO in TIER_MODELS
    # Pro model uses deep reasoning model
    assert TIER_MODELS[ModelTier.PRO] == "openai/gpt-oss-20b"
    assert TIER_MAX_TOKENS[ModelTier.FLASH] < TIER_MAX_TOKENS[ModelTier.PRO]

def test_token_usage_dataclass():
    usage = TokenUsage(prompt_tokens=50, completion_tokens=100, total_tokens=150)
    assert usage.total_tokens == 150

def test_llm_response_serialization():
    resp = LLMResponse(
        content="Incident contained.",
        model_used="test-model",
        tier=ModelTier.BALANCED,
        token_usage=TokenUsage(10, 20, 30),
        latency_ms=120.5,
        success=True,
    )
    d = resp.to_dict()
    assert d["success"] is True
    assert d["reply"] == "Incident contained."
    assert d["tokens_used"] == 30
    assert d["tier"] == "balanced"

def test_confidence_computation():
    conf_full = compute_grounding_confidence(
        indicators=[1, 2], has_logs=True, cybok_grounded=True, model_succeeded=True
    )
    assert conf_full >= 0.90

    conf_minimal = compute_grounding_confidence(
        indicators=[], has_logs=False, cybok_grounded=False, model_succeeded=False
    )
    assert conf_minimal <= 0.40

@pytest.mark.asyncio
async def test_validate_api_key_format():
    res_bad = await llm_service.validate_api_key("sk-invalid-prefix")
    assert res_bad["valid"] is False
    assert "Invalid format" in res_bad["error"]

    res_empty = await llm_service.validate_api_key("")
    assert res_empty["valid"] is False


@pytest.mark.asyncio
async def test_provider_failure_body_is_never_logged_or_returned(monkeypatch, caplog):
    secret = "nvapi-test-provider-secret-9988776655"
    class Response:
        status = 503
        async def read(self):
            return f"provider echoed {secret}".encode()
        async def __aenter__(self):
            return self
        async def __aexit__(self, *_):
            return False
    class Session:
        def post(self, *_args, **_kwargs):
            return Response()
    monkeypatch.setattr(llm_service, "_ensure_session", lambda: Session())
    result = await llm_service._call_model(
        "nvidia/nemotron-3-super-120b-a12b", {"messages": []}, ModelTier.BALANCED, secret
    )
    assert not result.success and result.error == "HTTP 503"
    assert secret not in caplog.text and "provider echoed" not in caplog.text
    assert secret not in result.to_dict()["error"]
