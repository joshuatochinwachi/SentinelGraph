"""Phase 0 T0.5 MCP Spike: Verify installed MCP SDK version, spec revision, and Streamable HTTP support."""

from __future__ import annotations

import importlib.metadata
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "tests" / "fixtures" / "spikes"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    report: dict = {"installed": False}
    try:
        import mcp  # type: ignore

        ver = importlib.metadata.version("mcp")
        report["installed"] = True
        report["mcp_version"] = ver
        report["mcp_dir"] = [a for a in dir(mcp) if not a.startswith("_")]

        try:
            from mcp import types as mcp_types  # type: ignore

            report["protocol_version_const"] = getattr(
                mcp_types, "LATEST_PROTOCOL_VERSION", None
            )
            report["supported_protocol_versions"] = getattr(
                mcp_types, "SUPPORTED_PROTOCOL_VERSIONS", None
            )
        except Exception as e:
            report["types_error"] = repr(e)

        try:
            from mcp.server.fastmcp import FastMCP  # type: ignore

            srv = FastMCP("sentinelgraph-spike")
            report["fastmcp_available"] = True
            report["fastmcp_has_streamable_http_app"] = hasattr(srv, "streamable_http_app")
        except Exception as e:
            report["fastmcp_error"] = repr(e)

    except ImportError as e:
        report["error"] = f"mcp not installed: {e}. Run: pip install mcp"

    out_path = OUT_DIR / "mcp_spike_report.json"
    out_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print(json.dumps(report, indent=2, default=str))


if __name__ == "__main__":
    main()
