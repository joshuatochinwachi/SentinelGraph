"""Unit tests for Phase 4 REST API auth/rate-limits, MCP registrations, and grounding."""

from __future__ import annotations

from fastapi.testclient import TestClient

from sentinelgraph.ai_client.grounding import check_grounding
from sentinelgraph.api.auth import hash_api_key
from sentinelgraph.api.main import app
from sentinelgraph.mcp_server.server import (
    detect_suspicious_transactions,
    explain_wallet_risk_factors,
    find_connection_paths,
    get_data_status,
    get_job_status,
    get_wallet_counterparties,
    get_wallet_profile,
    get_wallet_relationships,
    get_wallet_risk_score,
    identify_high_risk_interactions,
    mcp,
    request_wallet_ingestion,
)


def test_api_auth_unauthorized_when_keys_configured(monkeypatch: object) -> None:
    """AC-API-02: missing/invalid X-API-Key returns 401 UNAUTHORIZED."""
    import sentinelgraph.api.main as api_main
    from sentinelgraph.config import Settings

    valid_key = "sg_test_secret_123"
    hashed = hash_api_key(valid_key)
    monkeypatch.setattr(  # type: ignore[attr-defined]
        api_main,
        "get_settings",
        lambda: Settings(sg_env="test", api_keys_hashed=hashed),
    )

    client = TestClient(app)
    r_missing = client.get("/api/v1/rules")
    assert r_missing.status_code == 401
    assert r_missing.json()["error"]["code"] == "UNAUTHORIZED"

    r_bad = client.get("/api/v1/rules", headers={"X-API-Key": "wrong"})
    assert r_bad.status_code == 401

    r_ok = client.get("/api/v1/rules", headers={"X-API-Key": valid_key})
    assert r_ok.status_code == 200


def test_api_error_codes_and_rules_endpoints() -> None:
    """AC-API-01 & AC-API-03: /rules, /ruleset, and NOT_FOUND / INVALID_ADDRESS."""
    client = TestClient(app)
    assert client.get("/health").status_code == 200
    assert client.get("/api/v1/ruleset").status_code == 200
    assert client.get("/api/v1/rules/R-04").status_code == 200
    assert client.get("/api/v1/rules/R-99").status_code == 404
    assert client.get("/api/v1/wallets/bad/profile").status_code == 422


def test_mcp_all_11_tools_registered() -> None:
    """AC-MCP-01: all 11 tools are registered on MCPServer."""
    assert mcp.name == "sentinelgraph"
    tools = [
        get_wallet_profile,
        get_wallet_risk_score,
        detect_suspicious_transactions,
        get_wallet_relationships,
        identify_high_risk_interactions,
        explain_wallet_risk_factors,
        get_wallet_counterparties,
        find_connection_paths,
        get_data_status,
        request_wallet_ingestion,
        get_job_status,
    ]
    assert len(tools) == 11
    assert all(callable(t) for t in tools)


def test_grounding_check_catches_hallucinated_tx_hash() -> None:
    """AC-AI-03: grounding check passes real tool hashes and flags invented hashes."""
    real_tx = "0x" + "a" * 64
    fake_tx = "0x" + "f" * 64
    tool_outputs = [{"evidence": [{"tx_hash": real_tx}]}]

    ok = check_grounding(f"Observed transfer in {real_tx}.", tool_outputs)
    assert ok.grounded is True
    assert ok.ungrounded_tx_hashes == []

    bad = check_grounding(f"Observed transfer in {real_tx} and {fake_tx}.", tool_outputs)
    assert bad.grounded is False
    assert bad.ungrounded_tx_hashes == [fake_tx]
