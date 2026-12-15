"""Phase 0 T0.3 Provider Spike: Etherscan V2 & Blockscout.

Uses Python stdlib only. Reads .env without printing secrets.
Saves redacted sample payloads and a summary report to tests/fixtures/spikes/.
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

# Public well-known addresses for spike testing (no personal wallets)
TEST_WALLETS = {
    "high_volume_vitalik": "0xd8da6bf26964af9d7eed9e03e53415d37aa96045",
    "ofac_tornado_router": "0x8589427373d6d84e98730d7795d8f6f8731fda16",
    "burn_dead": "0x000000000000000000000000000000000000dead",
}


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


def fetch_json(url: str, headers: dict[str, str] | None = None) -> tuple[int, dict | list | str]:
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
            body = resp.read().decode("utf-8", errors="replace")
            try:
                return resp.status, json.loads(body)
            except json.JSONDecodeError:
                return resp.status, body[:500]
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(body)
        except json.JSONDecodeError:
            return e.code, body[:500]
    except Exception as e:
        return 0, f"EXCEPTION: {type(e).__name__}: {e}"


def main() -> None:
    load_dotenv(ROOT / ".env")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    etherscan_key = os.getenv("ETHERSCAN_API_KEY", "").strip()
    blockscout_key = os.getenv("BLOCKSCOUT_API_KEY", "").strip()

    report: dict = {
        "etherscan_key_present": bool(etherscan_key),
        "blockscout_key_present": bool(blockscout_key),
        "etherscan": {},
        "blockscout": {},
    }

    if not etherscan_key:
        print("[ERROR] ETHERSCAN_API_KEY not found in environment or .env")
    else:
        for label, addr in TEST_WALLETS.items():
            wallet_res: dict = {}
            for action in ("txlist", "txlistinternal", "tokentx"):
                params = {
                    "chainid": "1",
                    "module": "account",
                    "action": action,
                    "address": addr,
                    "startblock": "0",
                    "endblock": "99999999",
                    "page": "1",
                    "offset": "5",
                    "sort": "desc",
                    "apikey": etherscan_key,
                }
                url = "https://api.etherscan.io/v2/api?" + urllib.parse.urlencode(params)
                status, data = fetch_json(url)
                time.sleep(0.45)  # ~2.2 RPS (< 2.5 RPS target)

                sample_path = OUT_DIR / f"etherscan_{label}_{action}.json"
                if isinstance(data, dict):
                    res_list = data.get("result")
                    count = len(res_list) if isinstance(res_list, list) else None
                    keys = list(res_list[0].keys()) if isinstance(res_list, list) and res_list else []
                    wallet_res[action] = {
                        "http_status": status,
                        "status": data.get("status"),
                        "message": data.get("message"),
                        "count": count,
                        "first_item_keys": keys,
                    }
                    # Save redacted fixture (apikey was never in response body, only in URL)
                    sample_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
                else:
                    wallet_res[action] = {"http_status": status, "raw_preview": str(data)[:200]}

            # Check eth_getCode via Etherscan V2 proxy
            code_params = {
                "chainid": "1",
                "module": "proxy",
                "action": "eth_getCode",
                "address": addr,
                "tag": "latest",
                "apikey": etherscan_key,
            }
            code_url = "https://api.etherscan.io/v2/api?" + urllib.parse.urlencode(code_params)
            c_status, c_data = fetch_json(code_url)
            time.sleep(0.45)
            if isinstance(c_data, dict):
                code_val = str(c_data.get("result", ""))
                wallet_res["eth_getCode"] = {
                    "http_status": c_status,
                    "is_contract": code_val not in ("", "0x", "0x0"),
                    "code_len": len(code_val),
                }
            report["etherscan"][label] = wallet_res
            print(f"[Etherscan] {label}: {json.dumps(wallet_res)}")

    # Blockscout public v2 check (for field comparison / log_index check)
    for label, addr in list(TEST_WALLETS.items())[:2]:
        bs_res: dict = {}
        for feed in ("transactions", "token-transfers", "internal-transactions"):
            url = f"https://eth.blockscout.com/api/v2/addresses/{addr}/{feed}"
            headers = {"Authorization": f"Bearer {blockscout_key}"} if blockscout_key else {}
            status, data = fetch_json(url, headers=headers)
            time.sleep(0.3)
            if isinstance(data, dict):
                items = data.get("items")
                keys = list(items[0].keys()) if isinstance(items, list) and items else []
                bs_res[feed] = {
                    "http_status": status,
                    "count": len(items) if isinstance(items, list) else None,
                    "has_next_page_params": bool(data.get("next_page_params")),
                    "first_item_keys": keys,
                }
                if isinstance(items, list) and items:
                    trimmed = {"items": items[:3], "next_page_params": data.get("next_page_params")}
                    (OUT_DIR / f"blockscout_{label}_{feed}.json").write_text(
                        json.dumps(trimmed, indent=2), encoding="utf-8"
                    )
            else:
                bs_res[feed] = {"http_status": status, "raw_preview": str(data)[:200]}
        report["blockscout"][label] = bs_res
        print(f"[Blockscout] {label}: {json.dumps(bs_res)}")

    report_path = OUT_DIR / "provider_spike_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nSaved report to {report_path}")


if __name__ == "__main__":
    main()
