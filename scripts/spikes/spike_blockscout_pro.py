"""Phase 0 T0.3b Blockscout PRO API Spike (keyed api.blockscout.com).

Uses Python stdlib + certifi. Reads BLOCKSCOUT_API_KEY from .env without printing it.
Tests both Native REST v2 (/api/v2/addresses/{addr}/token-transfers?chain_id=1)
and Etherscan-compatible (/v2/api?chain_id=1&module=account&action=tokentx)
to observe HTTP status, rate-limit/credit headers, and log_index availability.
"""

from __future__ import annotations

import json
import os
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

try:
    import certifi

    _SSL_CTX = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    _SSL_CTX = ssl.create_default_context()

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "tests" / "fixtures" / "spikes"
TEST_ADDR = "0xd8da6bf26964af9d7eed9e03e53415d37aa96045"  # vitalik.eth


def load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def fetch(url: str, headers: dict[str, str] | None = None) -> dict:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "SentinelGraph-Spike/0.1",
            "Accept": "application/json",
            **(headers or {}),
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20, context=_SSL_CTX) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            resp_headers = {
                k.lower(): v
                for k, v in resp.headers.items()
                if any(
                    tok in k.lower()
                    for tok in ("rate", "credit", "limit", "remaining", "reset", "retry")
                )
            }
            try:
                body = json.loads(raw)
            except json.JSONDecodeError:
                body = raw[:300]
            return {"http_status": resp.status, "headers": resp_headers, "body": body}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        return {"http_status": e.code, "headers": dict(e.headers), "body": raw[:400]}
    except Exception as e:
        return {"http_status": 0, "headers": {}, "body": f"{type(e).__name__}: {e}"}


def main() -> None:
    load_dotenv(ROOT / ".env")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    key = os.getenv("BLOCKSCOUT_API_KEY", "").strip()
    if not key:
        print("[ERROR] BLOCKSCOUT_API_KEY not found in .env")
        return

    report: dict = {"blockscout_key_present": True, "tests": {}}

    # 1. Native REST v2 with Bearer header
    url_v2 = f"https://api.blockscout.com/api/v2/addresses/{TEST_ADDR}/token-transfers?chain_id=1"
    res_v2 = fetch(url_v2, headers={"Authorization": f"Bearer {key}"})
    body_v2 = res_v2.get("body")
    summary_v2: dict = {
        "http_status": res_v2["http_status"],
        "rate_credit_headers": res_v2["headers"],
    }
    if isinstance(body_v2, dict) and isinstance(body_v2.get("items"), list):
        items = body_v2["items"]
        summary_v2["count"] = len(items)
        summary_v2["has_next_page_params"] = bool(body_v2.get("next_page_params"))
        summary_v2["first_item_keys"] = list(items[0].keys()) if items else []
        summary_v2["has_log_index"] = "log_index" in (items[0] if items else {})
        (OUT_DIR / "blockscout_pro_v2_token_transfers.json").write_text(
            json.dumps({"items": items[:3], "next_page_params": body_v2.get("next_page_params")}, indent=2),
            encoding="utf-8",
        )
    else:
        summary_v2["body_preview"] = str(body_v2)[:300]
    report["tests"]["native_v2_bearer"] = summary_v2
    time.sleep(0.3)

    # 2. Etherscan-compatible /v2/api
    params = urllib.parse.urlencode(
        {
            "chain_id": "1",
            "module": "account",
            "action": "tokentx",
            "address": TEST_ADDR,
            "page": "1",
            "offset": "5",
            "apikey": key,
        }
    )
    url_compat = f"https://api.blockscout.com/v2/api?{params}"
    res_compat = fetch(url_compat)
    body_compat = res_compat.get("body")
    summary_compat: dict = {
        "http_status": res_compat["http_status"],
        "rate_credit_headers": res_compat["headers"],
    }
    if isinstance(body_compat, dict):
        rlist = body_compat.get("result")
        summary_compat["status"] = body_compat.get("status")
        summary_compat["message"] = body_compat.get("message")
        summary_compat["count"] = len(rlist) if isinstance(rlist, list) else None
        summary_compat["first_item_keys"] = (
            list(rlist[0].keys()) if isinstance(rlist, list) and rlist else []
        )
        summary_compat["has_logIndex"] = (
            "logIndex" in rlist[0] if isinstance(rlist, list) and rlist else False
        )
    else:
        summary_compat["body_preview"] = str(body_compat)[:300]
    report["tests"]["etherscan_compat_v2"] = summary_compat

    out_path = OUT_DIR / "blockscout_pro_spike_report.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"\nSaved to {out_path}")


if __name__ == "__main__":
    main()
