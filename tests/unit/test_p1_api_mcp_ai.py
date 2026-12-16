"""Unit tests for Phase 1 API endpoints, MCP tool schemas, and AI loop."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from sentinelgraph.ai_client.loop import run_agent_turn
from sentinelgraph.api.main import app
from sentinelgraph.mcp_server.server import get_data_status, get_wallet_risk_score, mcp


def test_api_wallet_risk_invalid_address() -> None:
    """AC-API-03: invalid address returns 422 INVALID_ADDRESS."""
    client = TestClient(app)
    resp = client.get("/api/v1/wallets/not-an-address/risk")
    assert resp.status_code == 422
    body = resp.json()
    assert body["error"]["code"] == "INVALID_ADDRESS"
    assert "request_id" in body["error"]


def test_api_wallet_risk_not_ingested() -> None:
    """AC-API-03: unknown valid address returns 404 WALLET_NOT_INGESTED with hint."""
    client = TestClient(app)
    addr = "0x" + "9" * 40
    resp = client.get(f"/api/v1/wallets/{addr}/risk")
    assert resp.status_code == 404
    body = resp.json()
    assert body["error"]["code"] == "WALLET_NOT_INGESTED"
    assert "hint" in body["error"]


def test_mcp_server_registers_phase1_tools() -> None:
    """T1.8: MCP server exposes get_data_status and get_wallet_risk_score."""
    assert mcp.name == "sentinelgraph"
    assert callable(get_data_status)
    assert callable(get_wallet_risk_score)


@pytest.mark.asyncio
@respx.mock
async def test_ai_loop_executes_tool_and_records_trace() -> None:
    """T1.9: AI loop calls tool_executor, handles 429 cascade, and records trace."""
    providers = [
        {
            "name": "Groq",
            "base_url": "https://api.groq.com/openai/v1",
            "api_key": "test-groq",
            "models": ["llama-3.3-70b-versatile"],
        },
        {
            "name": "Gemini",
            "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
            "api_key": "test-gemini",
            "models": ["gemini-2.5-flash"],
        },
    ]

    # Groq 429s -> cascades to Gemini -> tool call -> final answer
    respx.post("https://api.groq.com/openai/v1/chat/completions").mock(
        return_value=httpx.Response(429, json={"error": "rate_limit"})
    )
    gemini_route = respx.post(
        "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
    ).mock(
        side_effect=[
            httpx.Response(
                200,
                json={
                    "choices": [
                        {
                            "message": {
                                "role": "assistant",
                                "content": "",
                                "tool_calls": [
                                    {
                                        "id": "call_1",
                                        "type": "function",
                                        "function": {
                                            "name": "get_wallet_risk_score",
                                            "arguments": json.dumps({"address": "0x" + "1" * 40}),
                                        },
                                    }
                                ],
                            }
                        }
                    ]
                },
            ),
            httpx.Response(
                200,
                json={
                    "choices": [
                        {
                            "message": {
                                "role": "assistant",
                                "content": "Review priority score is 45.00 (ELEVATED).",
                            }
                        }
                    ]
                },
            ),
        ]
    )

    async def fake_executor(name: str, args: dict[str, Any]) -> dict[str, Any]:
        assert name == "get_wallet_risk_score"
        return {"data": {"score": 45.0, "band": "ELEVATED", "address": args["address"]}}

    res = await run_agent_turn(
        "Check risk for 0x" + "1" * 40,
        tool_executor=fake_executor,
        providers=providers,
    )

    assert gemini_route.call_count == 2
    assert res.provider == "Gemini"
    assert res.model == "gemini-2.5-flash"
    assert len(res.tool_trace) == 1
    assert res.tool_trace[0].name == "get_wallet_risk_score"
    assert "45.00" in res.answer
