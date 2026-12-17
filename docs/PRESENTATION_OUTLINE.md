# SentinelGraph Capstone Presentation Outline

1. **Problem & Motivation:** On-chain investigations require reproducible evidence, not black-box risk scores or ungrounded LLM summaries.
2. **Architecture:** Etherscan V2 + OFAC SDN XML -> PostgreSQL (`ops`, `raw`, `core`, `risk`) -> dbt `marts` -> FastAPI + MCP (`2026-07-28`) -> Next.js UI.
3. **Data Engineering & Quality:** Resumable block-window ingestion, deterministic SHA-256 natural keys, `sg rebuild-core`, 12 `DQ` checks + 16 dbt tests.
4. **Deterministic Risk Engine:** `R-01`..`R-08` (`ruleset.yaml`), `OBSERVED` vs `INFERRED` separation, hub exclusion, `input_hash`/`output_hash` auditability.
5. **REST API & MCP Server:** 16+ versioned REST endpoints + 11 MCP tools, 8 resources, 4 prompts over `streamable-http`.
6. **Grounded AI Investigator:** Multi-provider cascade (Groq -> Gemini -> OpenRouter), live tool trace panel, deterministic `grounded/derived/ungrounded` post-processor.
7. **Live Demo Flow:**
   - Open `https://sentinelgraph.joshuatochinwachi.online` -> Watchlist & Coverage + `/status` (DQ checks, OFAC snapshot).
   - Inspect Vitalik (`0xd8da6bf26964af9d7eed9e03e53415d37aa96045`) -> Overview, Findings + Etherscan tx links, Relationships, Transactions.
   - Open `/investigate` -> Ask a question -> show live Tool Trace + Grounded badge.
   - Show `/methodology` and `https://sentinelgraph-mcp.joshuatochinwachi.online/mcp`.
8. **Limitations & Next Steps:** Windowed backfill vs full-archive, ERC-20 price oracle, automated scheduled refresh.
