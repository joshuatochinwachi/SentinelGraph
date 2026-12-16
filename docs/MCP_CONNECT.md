# Connecting to the SentinelGraph MCP Server

SentinelGraph exposes a read-only (plus budgeted ingestion) **Model Context Protocol (MCP)** server built with the official Python `mcp` SDK (`2.3.0`, targeting the `2026-07-28` stateless specification).

## 1. Transports

### A. Local `stdio` (Claude Desktop / MCP Inspector)

```powershell
$env:SG_API_BASE_URL = "http://localhost:8000"
$env:MCP_TRANSPORT = "stdio"
python -m sentinelgraph.mcp_server.server
```

### B. Remote Streamable HTTP (`/mcp`)

```powershell
$env:SG_API_BASE_URL = "http://localhost:8000"
$env:MCP_TRANSPORT = "streamable-http"
python -m sentinelgraph.mcp_server.server
```

*(Start the FastAPI backend first with `uvicorn sentinelgraph.api.main:app --port 8000`.)*

## 2. Claude Desktop Configuration Example

```json
{
  "mcpServers": {
    "sentinelgraph": {
      "command": "C:\\path\\to\\SentinelGraph\\.venv\\Scripts\\python.exe",
      "args": ["-m", "sentinelgraph.mcp_server.server"],
      "env": {
        "SG_API_BASE_URL": "http://localhost:8000",
        "MCP_TRANSPORT": "stdio"
      }
    }
  }
}
```

## 3. Testing with MCP Inspector

```powershell
npx @modelcontextprotocol/inspector python -m sentinelgraph.mcp_server.server
```

## 4. Available Tools (11)

| Tool | Purpose |
| --- | --- |
| `get_wallet_profile` | Behavioural metrics `M-01`..`M-18`, labels, and coverage |
| `get_wallet_risk_score` | Deterministic 0–100 score, band, and top findings |
| `detect_suspicious_transactions` | Findings with concrete transaction evidence rows |
| `get_wallet_relationships` | Bounded ego graph (`OBSERVED` edges, `INFERRED` groups) |
| `identify_high_risk_interactions` | Direct (`R-04`) and optional 2-hop (`R-05`) interactions |
| `explain_wallet_risk_factors` | Backend-generated neutral explanation & limitations |
| `get_wallet_counterparties` | Top counterparties ranked by distinct tx count |
| `find_connection_paths` | Bounded observed transfer paths between two addresses |
| `get_data_status` | Freshness, coverage counts, and OFAC snapshot metadata |
| `request_wallet_ingestion` | Queue budgeted on-demand ingestion job |
| `get_job_status` | Poll async ingestion job status |

## 5. Resources (8) & Prompts (4)

- **Resources:** `sentinelgraph://ruleset/current`, `sentinelgraph://rules/{rule_id}`, `sentinelgraph://labels/sources`, `sentinelgraph://methodology`, `sentinelgraph://limitations`, `sentinelgraph://glossary`, `sentinelgraph://wallets/{address}/profile`, `sentinelgraph://watchlist`.
- **Prompts:** `investigate_wallet`, `compare_wallets`, `explain_risk_score`, `watchlist_review`.

## 6. Data Limitations

- Risk scores are rule-based review-priority indicators, not probabilities or determinations of wrongdoing.
- Free-tier provider limits may truncate high-volume histories; always check `coverage.status` and `truncated`.
