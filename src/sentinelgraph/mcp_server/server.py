"""SentinelGraph MCP Server (T1.8: Phase 1 walking skeleton).

Uses official mcp 2.3.0 MCPServer (2026-07-28 stateless spec).
Calls the SentinelGraph REST API (DEC-031) over httpx.
"""

from __future__ import annotations

import os
from typing import Any

import httpx
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("sentinelgraph")


def _api_base() -> str:
    return os.getenv("SG_API_BASE_URL", "http://localhost:8000").rstrip("/")


@mcp.tool()
def get_data_status() -> dict[str, Any]:
    """Return SentinelGraph data freshness, coverage counts, and label snapshot metadata.

    Use this first to confirm whether data is available and up to date.
    Read-only. Never invents data.
    """
    with httpx.Client(timeout=15.0) as client:
        resp = client.get(f"{_api_base()}/api/v1/status")
        return dict(resp.json())


@mcp.tool()
def get_wallet_risk_score(
    address: str,
    window_days: int = 90,
    recompute: bool = False,
) -> dict[str, Any]:
    """Return the deterministic rule-based review-priority score (0-100) and band for an EVM wallet.

    Use for wallet risk triage. Never states that a wallet is criminal or malicious.
    If the wallet is not ingested, returns WALLET_NOT_INGESTED with next-step guidance.
    """
    with httpx.Client(timeout=20.0) as client:
        resp = client.get(
            f"{_api_base()}/api/v1/wallets/{address}/risk",
            params={"window_days": window_days, "recompute": str(recompute).lower()},
        )
        return dict(resp.json())


def main() -> None:
    """Run MCP server using MCP_TRANSPORT (stdio or streamable-http)."""
    transport = os.getenv("MCP_TRANSPORT", "stdio")
    if transport == "streamable-http":
        mcp.run(transport="streamable-http")
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
