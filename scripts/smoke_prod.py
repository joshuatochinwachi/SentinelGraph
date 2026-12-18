"""Live production smoke test against Railway API and Railway MCP."""

from __future__ import annotations

import json
import sys
import time
from typing import Any

import httpx

API_BASE = "https://sentinelgraph-api.joshuatochinwachi.online"
MCP_URL = "https://sentinelgraph-mcp.joshuatochinwachi.online/mcp"

VITALIK = "0xd8da6bf26964af9d7eed9e03e53415d37aa96045"
DEAD = "0x000000000000000000000000000000000000dead"
OFAC_TORNADO = "0x8589427373d6d84e98730d7795d8f6f8731fda16"
UNINGESTED = "0x1111111111111111111111111111111111111111"


def _check_get(
    client: httpx.Client,
    name: str,
    path: str,
    expected_status: int = 200,
) -> tuple[bool, dict[str, Any]]:
    t0 = time.perf_counter()
    try:
        r = client.get(f"{API_BASE}{path}")
        ms = round((time.perf_counter() - t0) * 1000, 1)
        ok = r.status_code == expected_status
        req_id = r.headers.get("X-Request-ID", "-")
        tag = "PASS" if ok else "FAIL"
        print(f"[{tag}] GET {name:38s} -> {r.status_code} ({ms} ms) req_id={req_id}")
        if not ok:
            print(f"       body: {r.text[:300]}")
        return ok, (
            r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
        )
    except Exception as exc:
        print(f"[FAIL] GET {name:38s} -> EXCEPTION: {exc}")
        return False, {}


def _check_chat(client: httpx.Client) -> bool:
    t0 = time.perf_counter()
    payload = {"message": f"Get the risk score for {VITALIK} over 90 days and state the band."}
    try:
        r = client.post(f"{API_BASE}/api/v1/chat", json=payload, timeout=60.0)
        ms = round((time.perf_counter() - t0) * 1000, 1)
        req_id = r.headers.get("X-Request-ID", "-")
        if r.status_code != 200:
            print(f"[FAIL] POST /api/v1/chat -> {r.status_code} ({ms} ms) req_id={req_id}")
            print(f"       body: {r.text[:400]}")
            return False
        data = r.json().get("data", {})
        print(
            f"[PASS] POST /api/v1/chat -> 200 ({ms} ms) req_id={req_id} "
            f"provider={data.get('provider')}/{data.get('model')} "
            f"tools={len(data.get('tool_trace', []))} "
            f"grounded={data.get('grounding', {}).get('grounded')}"
        )
        return True
    except Exception as exc:
        print(f"[FAIL] POST /api/v1/chat -> EXCEPTION: {exc}")
        return False


def _parse_mcp_response(resp: httpx.Response) -> dict[str, Any]:
    ct = resp.headers.get("content-type", "")
    if "application/json" in ct:
        return dict(resp.json())
    # Streamable HTTP may return SSE `data: {...}` lines
    for line in resp.text.splitlines():
        if line.startswith("data: "):
            return dict(json.loads(line[6:]))
    return {"raw": resp.text[:300]}


def _check_mcp(client: httpx.Client) -> bool:
    headers = {
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
    }
    # 1. initialize
    init_req = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "smoke_prod", "version": "0.1.0"},
        },
    }
    try:
        r1 = client.post(MCP_URL, json=init_req, headers=headers, timeout=20.0)
        sid = r1.headers.get("mcp-session-id")
        if sid:
            headers["mcp-session-id"] = sid
        d1 = _parse_mcp_response(r1)
        ok1 = r1.status_code == 200 and "result" in d1
        print(f"[{'PASS' if ok1 else 'FAIL'}] MCP initialize -> {r1.status_code} session={sid}")
        if not ok1:
            print(f"       body: {r1.text[:300]}")
            return False

        # 2. tools/list
        r2 = client.post(
            MCP_URL,
            json={"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
            headers=headers,
            timeout=20.0,
        )
        d2 = _parse_mcp_response(r2)
        tools = d2.get("result", {}).get("tools", [])
        ok2 = r2.status_code == 200 and len(tools) >= 16
        print(
            f"[{'PASS' if ok2 else 'FAIL'}] MCP tools/list -> {r2.status_code} count={len(tools)}"
        )

        # 3. tools/call get_data_status
        r3 = client.post(
            MCP_URL,
            json={
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "get_data_status", "arguments": {}},
            },
            headers=headers,
            timeout=20.0,
        )
        d3 = _parse_mcp_response(r3)
        ok3 = r3.status_code == 200 and "result" in d3 and not d3["result"].get("isError")
        print(f"[{'PASS' if ok3 else 'FAIL'}] MCP tools/call(get_data_status) -> {r3.status_code}")
        if not ok3:
            print(f"       body: {json.dumps(d3)[:300]}")

        # 4. tools/call get_wallet_risk_score
        r4 = client.post(
            MCP_URL,
            json={
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "get_wallet_risk_score",
                    "arguments": {"address": VITALIK, "window_days": 90},
                },
            },
            headers=headers,
            timeout=20.0,
        )
        d4 = _parse_mcp_response(r4)
        ok4 = r4.status_code == 200 and "result" in d4 and not d4["result"].get("isError")
        print(
            f"[{'PASS' if ok4 else 'FAIL'}] "
            f"MCP tools/call(get_wallet_risk_score) -> {r4.status_code}"
        )
        if not ok4:
            print(f"       body: {json.dumps(d4)[:300]}")
        # 5-10. Full frontend-parity & security checks over live MCP
        extra_ok = True
        extra_calls = [
            ("list_watchlist_wallets", {}),
            ("get_data_quality_checks", {}),
            ("get_ruleset_and_rules", {}),
            ("get_wallet_transactions", {"address": VITALIK, "limit": 5}),
            (
                "get_common_counterparties",
                {"address_a": VITALIK, "address_b": ROUTER, "window_days": 90},
            ),
            (
                "request_wallet_ingestion",
                {"address": VITALIK, "days": 90, "wait_seconds": 8},
            ),
        ]
        for idx, (tname, targs) in enumerate(extra_calls, start=5):
            rx = client.post(
                MCP_URL,
                json={
                    "jsonrpc": "2.0",
                    "id": idx,
                    "method": "tools/call",
                    "params": {"name": tname, "arguments": targs},
                },
                headers=headers,
                timeout=35.0,
            )
            dx = _parse_mcp_response(rx)
            okx = rx.status_code == 200 and "result" in dx and not dx["result"].get("isError")
            print(f"[{'PASS' if okx else 'FAIL'}] MCP tools/call({tname}) -> {rx.status_code}")
            if not okx:
                print(f"       body: {json.dumps(dx)[:300]}")
                extra_ok = False

        # 11. Security check: path traversal blocked at MCP layer
        rsec = client.post(
            MCP_URL,
            json={
                "jsonrpc": "2.0",
                "id": 99,
                "method": "tools/call",
                "params": {
                    "name": "get_wallet_profile",
                    "arguments": {"address": "../../etc/passwd"},
                },
            },
            headers=headers,
            timeout=15.0,
        )
        dsec = _parse_mcp_response(rsec)
        sec_text = json.dumps(dsec)
        ok_sec = rsec.status_code == 200 and "INVALID_ADDRESS" in sec_text
        print(f"[{'PASS' if ok_sec else 'FAIL'}] MCP security(path traversal blocked)")
        if not ok_sec:
            print(f"       body: {sec_text[:300]}")

        return ok1 and ok2 and ok3 and ok4 and extra_ok and ok_sec
    except Exception as exc:
        print(f"[FAIL] MCP check -> EXCEPTION: {exc}")
        return False


def main() -> int:
    results: list[bool] = []
    with httpx.Client(timeout=30.0) as client:
        for name, path, code in [
            ("/health", "/health", 200),
            ("/ready", "/ready", 200),
            ("/api/v1/status", "/api/v1/status", 200),
            ("/api/v1/wallets", "/api/v1/wallets", 200),
            ("wallet summary", f"/api/v1/wallets/{VITALIK}", 200),
            ("wallet profile", f"/api/v1/wallets/{VITALIK}/profile", 200),
            ("wallet activity", f"/api/v1/wallets/{VITALIK}/activity", 200),
            ("wallet transactions", f"/api/v1/wallets/{VITALIK}/transactions?limit=5", 200),
            ("wallet counterparties", f"/api/v1/wallets/{VITALIK}/counterparties?limit=5", 200),
            ("wallet risk", f"/api/v1/wallets/{VITALIK}/risk", 200),
            ("wallet risk-interactions", f"/api/v1/wallets/{VITALIK}/risk-interactions", 200),
            ("wallet relationships", f"/api/v1/wallets/{VITALIK}/relationships?depth=1", 200),
            (
                "common counterparties",
                f"/api/v1/wallets/{VITALIK}/common-counterparties/{DEAD}",
                200,
            ),
            ("paths", f"/api/v1/paths?from={VITALIK}&to={DEAD}", 200),
            ("ruleset", "/api/v1/ruleset", 200),
            ("rules", "/api/v1/rules", 200),
            ("rule R-04", "/api/v1/rules/R-04", 200),
            ("labels sources", "/api/v1/labels/sources", 200),
            ("labels ofac addr", f"/api/v1/labels/{OFAC_TORNADO}", 200),
            ("data-quality latest", "/api/v1/data-quality/latest", 200),
            ("invalid address 422", "/api/v1/wallets/not-an-address", 422),
            ("uningested wallet 404", f"/api/v1/wallets/{UNINGESTED}", 404),
        ]:
            ok, _ = _check_get(client, name, path, expected_status=code)
            results.append(ok)

        results.append(_check_chat(client))
        results.append(_check_mcp(client))

    passed = sum(1 for r in results if r)
    total = len(results)
    print(f"\nSUMMARY: {passed}/{total} live production checks passed.")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
