# DECISIONS: SentinelGraph

Decision log. **Append and supersede. Never delete.**

Statuses: `ACCEPTED` (Josh confirmed, or fixed by the brief), `PROPOSED` (recommended in the SPEC, awaiting Josh), `OPEN` (needs an answer, no recommendation yet), `SUPERSEDED` (replaced, link to the new entry).

Only ACCEPTED entries are binding. PROPOSED entries are **not** decisions. Do not build on them without asking.

Entry template:

```
### DEC-NNN <title>
- Status: ACCEPTED | PROPOSED | OPEN | SUPERSEDED
- Date: YYYY-MM-DD
- Question ID: Q-xx (if any)
- Context:
- Options considered:
- Decision / Recommendation:
- Consequences:
- Decided by: Josh | brief | agent with Josh's approval
```

---

## A. Fixed by the brief (ACCEPTED)

### DEC-001 Project is SentinelGraph (Project 06)
- Status: ACCEPTED (Q-03 confirmed by Josh 2026-12-15)
- Date: 2026-12-15
- Context: Josh was assigned Project 06, Wallet Intelligence and Suspicious Activity Detection Infrastructure. Project 03 "DeFi Sentinel" is a different project.
- Decision: Build SentinelGraph per brief.
- Decided by: Josh, brief

### DEC-002 MCP is mandatory
- Status: ACCEPTED
- Date: 2026-12-15
- Decision: An MCP server with tools, resources and prompts, connected to a real AI client, is required. The live demo must retrieve real results from our backend.
- Decided by: brief

### DEC-003 AI does not calculate authoritative data
- Status: ACCEPTED
- Date: 2026-12-15
- Decision: Deterministic backend services compute all metrics, risk scores and detections. AI orchestrates and narrates.
- Decided by: brief (Section 6)

### DEC-004 Explainable risk scoring with language limits
- Status: ACCEPTED
- Date: 2026-12-15
- Decision: Every risk indicator includes behaviour, evidence, tx references, reason and limitations. No claim that a wallet is criminal or definitively malicious.
- Decided by: brief (Project 06 F and Section 10)

### DEC-005 Read-only system
- Status: ACCEPTED
- Date: 2026-12-15
- Decision: No automated financial transactions. No signing keys.
- Decided by: brief (Section 10)

### DEC-006 Required deliverables and weights
- Status: ACCEPTED
- Date: 2026-12-15
- Decision: 14 deliverables (SPEC 2.5). Assessment weights: ingestion 25, API and MCP 20, data modelling 15, engine 15, AI 10, deployment and docs 10, presentation 5.
- Decided by: brief

### DEC-007 Project state files
- Status: ACCEPTED
- Date: 2026-12-15
- Decision: `docs/state/` with AGENT_RULES.md, STATE.md, DECISIONS.md and CHANGELOG.md is used on this project so any agent or IDE can resume.
- Decided by: Josh

---

## B. G0 questions (block everything after P0)

### DEC-010 Deadlines (Q-01)
- Status: ACCEPTED
- Date: 2026-12-15
- Question ID: Q-01
- Answer: Deadline is 2026-12-23 at 23:59 UTC (internal freeze: 2026-12-23 at 23:00 UTC). Plan to the SPEC 18.6 eight-day calendar and the 18.4 cut line from day one.
- Context: Brief says submission 2026-12-12 and demo day 2026-12-14. Josh confirmed the extended deadline.
- Decided by: Josh

### DEC-011 Solo or team (Q-02)
- Status: ACCEPTED
- Date: 2026-12-15
- Answer: Solo.
- Context: Brief describes team-based projects. Project 06 has no named assignee in the brief.

### DEC-012 Chain scope (Q-04)
- Status: ACCEPTED
- Date: 2026-12-15
- Answer: Ethereum mainnet only.
- Recommendation: A) Ethereum mainnet only, chain-agnostic schema.
- Alternatives: B) Ethereum plus Base. C) other.

### DEC-013 Provider keys available (Q-05)
- Status: ACCEPTED
- Date: 2026-12-15
- Question ID: Q-05
- Answer: Keys present in `.env` (names only): `ETHERSCAN_API_KEY`, `GROQ_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY`, `ANTHROPIC_API_KEY` (not free; free tiers only per DEC-034). Blockscout key is not set yet.
- Decided by: Josh

### DEC-014 Hosting (Q-06)
- Status: ACCEPTED
- Date: 2026-12-15
- Answer: Railway Postgres for the DB, Railway for the FastAPI backend (and MCP and worker), Vercel for the frontend. Note: if the frontend is Streamlit (Q-25) it cannot run on Vercel and moves to Railway.
- Recommendation: A) Railway for API, MCP and worker. Managed Postgres (Supabase or Railway). Vercel for web.
- Alternatives: B) Fly.io. C) single VPS.

### DEC-015 Repository (Q-07)
- Status: ACCEPTED
- Date: 2026-12-15
- Question ID: Q-07
- Answer: Single public monorepo named `SentinelGraph`, already created. MIT `LICENSE` added. `.gitignore` updated to remove `/docs`, add `docs/reference/` (keeping `yieldsage_ai_service.py` out of the public repo), and keep `.env` ignored. Run gitleaks from the start.
- Recommendation: monorepo, private until submission, MIT license. Name to be given by Josh.
- Decided by: Josh

### DEC-016 IDE and agent (Q-08)
- Status: ACCEPTED
- Date: 2026-12-15
- Answer: Antigravity IDE and the LLMs available there.

---

## C. G1 questions (block the named phase)

### DEC-020 Postgres host (Q-09, gate P0)
- Status: ACCEPTED
- Date: 2026-12-15
- Question ID: Q-09
- Decision: Railway Postgres, following DEC-014.
- Decided by: Josh (ACCEPT batch)

### DEC-021 Graph storage (Q-10, gate P0)
- Status: ACCEPTED
- Date: 2026-12-15
- Question ID: Q-10
- Decision: A) PostgreSQL edge tables plus NetworkX. Neo4j excluded unless explicitly requested later. Justification in SPEC 4.2.
- Decided by: Josh (ACCEPT batch)

### DEC-022 Orchestration (Q-11, gate P0)
- Status: ACCEPTED
- Date: 2026-12-15
- Question ID: Q-11
- Decision: A) Typer CLI plus cron or GitHub Actions schedule.
- Decided by: Josh (ACCEPT batch)

### DEC-023 Normalisation placement (Q-12, gate P0)
- Status: ACCEPTED
- Date: 2026-12-15
- Question ID: Q-12
- Decision: A) Python validates and loads `core`. dbt builds marts.
- Decided by: Josh (ACCEPT batch)

### DEC-024 Label sources beyond OFAC (Q-13, gate P1)
- Status: ACCEPTED
- Date: 2026-12-15
- Question ID: Q-13
- Decision: B) OFAC plus a small curated YAML with a citation per entry if time permits, else A) OFAC only.
- Decided by: Josh (ACCEPT REST)

### DEC-025 Protocol registry (Q-14, gate P2)
- Status: ACCEPTED
- Date: 2026-12-16
- Question ID: Q-14
- Decision: 4 Ethereum mainnet protocols in `config/protocol_registry.yaml` (Uniswap V3, Aave V3, Lido, Curve), all contract addresses verified from official docs.
- Decided by: Josh (accepted agent recommendation)

### DEC-026 USD valuation (Q-15, gate P2)
- Status: ACCEPTED
- Date: 2026-12-15
- Question ID: Q-15
- Decision: A) Stablecoin allowlist at 1.00 USD, ETH in ETH, no price feed.
- Decided by: Josh (ACCEPT REST)

### DEC-027 Demo watchlist (Q-16, gate P2)
- Status: ACCEPTED
- Date: 2026-12-16
- Question ID: Q-16
- Decision: 12 real Ethereum mainnet addresses in `config/watchlist.yaml` (OFAC-listed, public active control, high-volume infrastructure controls, burn control; zero personal wallets).
- Decided by: Josh (accepted agent recommendation)

### DEC-028 Rule parameters, weights and bands (Q-17, gate P3)
- Status: ACCEPTED
- Date: 2026-12-15
- Question ID: Q-17
- Decision: A) Accept SPEC Appendix E as starting values and calibrate on the watchlist, logging each change.
- Open sub-question: should R-04 bypass the recurrence factor (SPEC 9.6 calibration warning)? To be settled during P3 calibration.
- Decided by: Josh (ACCEPT REST)

### DEC-029 Band names and language policy (Q-18, gate P3)
- Status: ACCEPTED
- Date: 2026-12-15
- Question ID: Q-18
- Decision: A) LOW, MODERATE, ELEVATED, HIGH, INSUFFICIENT_DATA. Vocabulary per SPEC 15.4.
- Decided by: Josh (ACCEPT REST)

### DEC-030 API auth and demo exposure (Q-19, gate P4)
- Status: ACCEPTED
- Date: 2026-12-15
- Question ID: Q-19
- Decision: A) API keys, demo UI behind a simple shared access gate.
- Decided by: Josh (ACCEPT REST)

### DEC-031 MCP to data path (Q-20, gate P4)
- Status: ACCEPTED
- Date: 2026-12-15
- Question ID: Q-20
- Decision: A) MCP server calls the REST API.
- Decided by: Josh (ACCEPT REST)

### DEC-032 MCP transports (Q-21, gate P4)
- Status: ACCEPTED
- Date: 2026-12-15
- Question ID: Q-21
- Decision: A) Streamable HTTP plus stdio. Final spec revision target decided after the SDK spike (SPEC 11.1).
- Decided by: Josh (ACCEPT REST)

### DEC-033 AI client approach (Q-22, gate P4)
- Status: ACCEPTED
- Date: 2026-12-15
- Question ID: Q-22
- Decision: Both: A) in-app chat with MCP client, trace and grounding badge (using the Groq/Gemini/OpenRouter cascade), and B) Claude chat (free plan) connected to the deployed MCP server as the external-client proof (SPEC 12.8).
- Decided by: Josh (ACCEPT REST)

### DEC-034 LLM provider, model, budget (Q-23, gate P4)
- Status: ACCEPTED
- Date: 2026-12-15
- Answer: Josh wants to use Claude for free through a Claude chat connected to the MCP server (SPEC 12.8). If that cannot work, the in-app chat uses the Groq, Gemini and OpenRouter cascade pattern from his YieldSage ai_service.py (SPEC 12.7). The reference file goes to docs/reference/yieldsage_ai_service.py.
- Agent actions: study the reference file and report findings before reusing anything. Verify every model identifier against provider docs. Verify in the MCP spike whether the free Claude plan accepts header-based keys and works with the SDK's spec revision.
- Budget: free tiers only. No paid key without Josh's approval.

### DEC-035 AI may request ingestion (Q-24, gate P4)
- Status: ACCEPTED
- Date: 2026-12-15
- Question ID: Q-24
- Decision: A) Yes, budgeted.
- Decided by: Josh (ACCEPT REST)

### DEC-036 Frontend stack (Q-25, gate P5)
- Status: ACCEPTED
- Date: 2026-12-15
- Answer: Next.js on Vercel, polished in the style of YieldSage. Josh overruled the Streamlit recommendation.
- Conditions agreed in the SPEC: UI is built last, first complete version time-boxed to 1.5 working days, polish only after Gate G-P4 with leftover time (SPEC 13.0). Josh supplies YieldSage design tokens and conventions (Q-26).

### DEC-037 Ingestion defaults (Q-29, gate P1)
- Status: ACCEPTED
- Date: 2026-12-15
- Question ID: Q-29
- Decision: 180 days of history, 50,000 records per wallet per feed.
- Decided by: Josh (ACCEPT REST)

---

## D. G2 questions (answer later)

### DEC-040 Branding (Q-26)
- Status: ACCEPTED
- Date: 2026-12-15
- Question ID: Q-26
- Decision: Default dark investigative theme and text wordmark (`SentinelGraph`).
- Decided by: Josh (ACCEPT REST)

### DEC-041 Presenter and format (Q-27): OPEN.

### DEC-042 Retention (Q-28)
- Status: ACCEPTED
- Date: 2026-12-15
- Question ID: Q-28
- Decision: Chat traces 30 days, keep last 20 scoring runs per wallet.
- Decided by: Josh (ACCEPT REST)

### DEC-043 License (Q-30)
- Status: ACCEPTED
- Date: 2026-12-15
- Question ID: Q-30
- Decision: MIT for code, data sources cited.
- Decided by: Josh (ACCEPT REST)

---

## E. Technical findings to record during Phase 0 (fill in, do not guess)

| ID | Finding to record | Status |
| --- | --- | --- |
| DEC-050 | Etherscan V2 effective rate limit, page cap, pagination behaviour and endpoint coverage for chain 1 on the free tier | RECORDED (2026-12-15): `https://api.etherscan.io/v2/api?chainid=1` returns HTTP 200 `status="1"` for `txlist`, `txlistinternal`, `tokentx`, and `proxy/eth_getCode` at ~2.2 RPS (`0.45s` delay). Note: on Windows Python 3.11, `certifi` CA bundle is required to avoid `CERTIFICATE_VERIFY_FAILED`. |
| DEC-051 | Etherscan field map for txlist, txlistinternal, tokentx (including identity fields for internal transfers and token transfers) | RECORDED (2026-12-15): `txlist` has `hash`, `blockNumber`, `timeStamp`, `from`, `to`, `value`, `input`, `methodId`, `functionName`, `contractAddress`, `txreceipt_status`, `isError`. `txlistinternal` has `hash`, `traceId`, `type`, `from`, `to`, `value`, `contractAddress`, `isError`, `errCode`. `tokentx` has `hash`, `from`, `contractAddress`, `to`, `value`, `tokenName`, `tokenSymbol`, `tokenDecimal`, `transactionIndex`, `statusRep` — **NO `logIndex` field**. |
| DEC-052 | Token transfer natural key (log index available or not) and which provider supplies token transfers | **ACCEPTED (2026-12-15, Fallback B):** Etherscan V2 `tokentx` is primary with a deterministic surrogate natural key `sha256(chain_id, tx_hash, block_number, contract_address, from_addr, to_addr, value_raw, occurrence_ordinal_in_tx)` plus a documented idempotency test. Keyed Blockscout PRO `/v2/api?chain_id=1&module=account&action=tokentx` (5 RPS, ~20–40 credits/call, 100k credits/day) is used for DQ-05 cross-check reconciliation. |
| DEC-053 | Blockscout endpoints used, credit costs, pagination | RECORDED (2026-12-15): Keyed `https://api.blockscout.com/v2/api?chain_id=1&module=account&action=tokentx` returned HTTP `200`, `x-ratelimit-limit: 5` RPS, `x-credits-remaining: 99960` (40 credits used across 2 calls -> ~20–40 credits/call), no `logIndex`. Keyed `/api/v2/addresses/{addr}/token-transfers?chain_id=1` returned `404 {"error":"Network not supported"}`. Public `eth.blockscout.com/api/v2` returned `log_index` in `T0.3`, but per Josh we do not rely on unkeyed public hosts. |
| DEC-054 | OFAC SDN XML parsing approach, EVM address count, listing date availability | RECORDED (2026-12-15): Streaming `ET.iterparse` on `SDN_ADVANCED.XML` (129,168,826 bytes, `publication_date` 2026-12-10, `sha256` `6bd2972b...`) yields 1,082 digital currency features and **127 unique EVM addresses** (9 with multiple tickers). `DatePeriod` inside `Feature` had 0 `date_from` entries; listing dates are optional/null in MVP or sourced from `EntryEvent` if needed later. |
| DEC-055 | MCP SDK package, pinned version and the spec revision it implements. Whether to target 2026-07-28 | RECORDED (2026-12-15): `mcp==2.3.0` (Python 3.11+) implements `LATEST_PROTOCOL_VERSION = "2026-07-28"` (stateless). Note: `FastMCP` was renamed to `MCPServer` (`from mcp.server.mcpserver import MCPServer`) in `mcp` v2. Target `2026-07-28`. |
| DEC-056 | Pinned versions of Python, FastAPI, SQLAlchemy, Alembic, dbt, Postgres, Next.js and other dependencies | RECORDED (2026-12-16): Python `3.11.9`, Node `v22.17.0`, PostgreSQL `16.16`, `dbt-core==1.13.0-b1`, `dbt-postgres==1.11.0`, `fastapi==0.168.1`, `sqlalchemy==2.1.10`, `alembic==1.20.1`, `psycopg==3.3.10`, `pydantic==2.14.4`, `pydantic-settings==2.16.4`, `httpx==0.29.0`, `mcp==2.3.0`, `networkx==3.6.1`, `typer==0.29.3`, `structlog==26.1.0`, `uvicorn==0.57.0`, `pyyaml==6.0.5`, `certifi==2026.11.20`, `pytest==9.2.0`, `pytest-asyncio==1.5.0`, `hypothesis==6.174.1`, `respx==0.23.1`, `ruff==0.17.7`, `mypy==2.4.1`. (Next.js pins to be added in P5). |
| DEC-057 | Hosting free-tier limits | RECORDED (2026-12-15): **Railway Free Plan** ($0/mo): $1/mo credit (after 30-day $5 trial), 0.5 GB (500 MB) volume storage, services/DB sleep after 5–10 min idle, max 1 project / **3 services** total (so combine API + AI + worker or run worker via CLI/GitHub Actions alongside Postgres + MCP). **Railway Hobby** ($5/mo): $5 credit, 5 GB volume, 24/7 no sleep. **Vercel Hobby** (free, non-commercial): 100 GB/mo Fast Data Transfer (hard limit), 1M invocations/mo, `maxDuration` up to 300s with Fluid Compute. |
| DEC-058 | Contract versus EOA detection method | RECORDED (2026-12-15): Etherscan V2 `module=proxy&action=eth_getCode&tag=latest` returns HTTP 200 with bytecode (`code_len > 2` for contracts, `0x` / `code_len == 2` for EOAs). |
| DEC-059 | Local Postgres & removal of Docker Compose | **ACCEPTED (2026-12-15):** Docker Compose removed (SPEC v0.3.0). Local dev uses native PostgreSQL 16 (`sentinelgraph_dev` and `sentinelgraph_test`); tests require `SG_ENV=test` + `sentinelgraph_test` guard. CI uses GitHub Actions Postgres 16 service. Railway Postgres is for deployed demo only. |