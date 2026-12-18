# CHANGELOG: SentinelGraph

**Append only. Newest entry at the top. One entry per working session, even if nothing shipped.**

Entry format:

```
## YYYY-MM-DD HH:MM (UTC) | <agent and model if known> | <phase and task IDs>
### Done
- ...
### Changed files (high level)
- ...
### Decisions made or opened
- DEC-... 
### Tests and checks
- lint: pass/fail | types: pass/fail | tests: x passed, y failed | dbt: pass/fail
### Problems and surprises
- ...
### Handover
- Next action:
```

---

## 2026-12-17 13:32 (UTC) | Antigravity | P5–P6: YieldSage UI Revamp, Continuous-Loop Walkthrough, Custom Domains & Observability
### Done
- Added structured, non-spammy `structlog` logging (`logging_config.py`, `api/main.py`, `mcp_server/server.py`) with `X-Request-ID` tracing and `/health` probe suppression.
- Wired FastAPI `BackgroundTasks` for `POST /api/v1/wallets/{address}/ingestion` and expanded `/api/v1/chat` to 7 tools.
- Fixed `streamable_http_app(host=host)` in `mcp_server/server.py` to resolve `421 Invalid Host header` on Railway.
- Revamped `web/` in YieldSage's `#050505` + `#00ff88` glassmorphic aesthetic (`MouseGradientBackground`, `LenisProvider`, `Reveal`, responsive mobile cards/drawer, `InvestigatorWalkthrough` continuous loop, `OnboardingGuide`), and aligned frontend types with live API schemas.
- Updated all production URLs to custom domains: `https://sentinelgraph.joshuatochinwachi.online`, `https://sentinelgraph-api.joshuatochinwachi.online`, and `https://sentinelgraph-mcp.joshuatochinwachi.online/mcp`.
- Added 6h background watchlist & DQ refresh (`refresh_service.py`), `WatchlistGlossary`, inline SVG `SentinelLogo` + `icon.svg`, API/MCP root endpoints + favicons, comprehensive YieldSage-style `README.md`, and `/docs` page with full Claude/Cursor MCP setup guide.
- Reorganized backend ETL pipeline into explicit `extract/`, `transform/`, and `load/` packages (`src/sentinelgraph/{extract,transform,load}/`) with updated imports across `src/` and `tests/`, and polished UI formatting (Title Case badges/classes, clean UTC timestamps, `N/A` score presentation).
### Changed files (high level)
- `src/sentinelgraph/logging_config.py`, `src/sentinelgraph/api/main.py`, `src/sentinelgraph/ai_client/loop.py`, `src/sentinelgraph/mcp_server/server.py`, `scripts/smoke_prod.py`, `web/**`, `README.md`, `docs/**`
### Handover
- Next action: Run `smoke_prod.py` against custom domains and rehearse live walkthrough at `https://sentinelgraph.joshuatochinwachi.online`.

## 2026-12-16 11:22 (UTC) | Antigravity | P5–P6: Railway + Vercel Live Deployment, Web UI & Final Docs
### Done
- Deployed `sentinelgraph-api` (`https://sentinelgraph-production.up.railway.app`) and `sentinelgraph-mcp` (`https://sentinelgraph-mcp-production.up.railway.app/mcp`) on Railway with managed PostgreSQL 16.
- Seeded Railway Postgres with real OFAC SDN XML (`127` EVM addresses), 12 watchlist wallets (`safe_to_block=26642173`), `dbt build` (`PASS=23 WARN=0 ERROR=0`), and `sg calibrate`.
- Built Phase 5 Next.js 15 Investigator UI (`web/`) with all 5 routes (`/`, `/wallet/[address]`, `/investigate`, `/methodology`, `/status`), Appendix C dark theme, typed API client, `typecheck` + `next build` passing, and deployed to Vercel (`https://sentinel-graph-ruddy.vercel.app`) with Railway `CORS_ORIGINS` updated.
- Fixed `/api/v1/status` path in `web/src/lib/api.ts`.
- Completed Phase 6 documentation (`README.md`, `docs/data-model.md`, `docs/methodology.md`, `docs/PRESENTATION_OUTLINE.md`).
### Changed files (high level)
- `web/**`, `README.md`, `docs/data-model.md`, `docs/methodology.md`, `docs/PRESENTATION_OUTLINE.md`, `docs/state/STATE.md`, `docs/state/CHANGELOG.md`
### Tests and checks
- `web`: `tsc --noEmit` PASS | `next build` PASS (7/7 static + `/wallet/[address]`)
- `dbt build` (Railway Postgres): `PASS=23 WARN=0 ERROR=0`
### Handover
- Next action: Commit & push final docs/state updates, verify `https://sentinel-graph-ruddy.vercel.app` live end-to-end, and rehearse defense walkthrough (`docs/PRESENTATION_OUTLINE.md`).

## 2026-12-16 08:02 (UTC) | Antigravity (Gemini 4 Hydrogen Medium) | P4: T4.1–T4.7 (Gate G-P4 / M4 REACHED)
### Done
- Implemented `T4.1`–`T4.2`: Complete REST API (`api/main.py`, `api/auth.py`, `services/api_service.py`) with `X-API-Key` SHA-256 auth, per-key sliding-window rate limiting, cursor pagination, async ingestion jobs (`ops.jobs`), and `job_worker.py`.
- Implemented `T4.3` & `T4.7`: Complete `MCPServer` (`mcp==2.3.0`, `2026-07-28` spec) with all 11 tools, 8 resources, 4 prompts, snake_case `ToolAnnotations`, and `docs/MCP_CONNECT.md`.
- Implemented `T4.4`–`T4.6`: `grounding.py` (verifies AI-cited tx hashes and addresses against tool results), `/api/v1/chat` with `ops.chat_traces` persistence, and `test_p4_api_mcp_grounding.py`.
### Changed files (high level)
- `src/sentinelgraph/api/{auth,main}.py`, `src/sentinelgraph/services/{api_service,job_worker}.py`, `src/sentinelgraph/mcp_server/server.py`, `src/sentinelgraph/ai_client/grounding.py`, `src/sentinelgraph/config.py`, `docs/MCP_CONNECT.md`, `tests/unit/test_p4_api_mcp_grounding.py`, `docs/state/*`.
### Decisions made or opened
- None.
### Tests and checks
- lint: pass (`ruff check`, `ruff format --check`, 50 files) | types: pass (`mypy src`, 36 files) | tests: 38 passed (`SG_ENV=test pytest -q`)
### Problems and surprises
- `mcp==2.3.0` `ToolAnnotations` uses snake_case kwargs (`read_only_hint`, `destructive_hint`, `idempotent_hint`).
### Handover
- Next action: Commit Phase 4 (`feat(p4): complete REST API, MCP server, AI grounding, and MCP_CONNECT.md (G-P4 / M4)`) and begin **P5 UI** (`web/` Next.js app, time-boxed per `DEC-036`).

---

## 2026-12-16 07:53 (UTC) | Antigravity (Gemini 4 Hydrogen Medium) | P3: T3.1–T3.7 (Gate G-P3 / M3 REACHED)
### Done
- Implemented `T3.1`–`T3.2`: `models.py` (`WalletWindow`, `load_ruleset`, `load_banned_vocabulary`), `profile.py` (`M-01`..`M-18`), and full Appendix E `config/ruleset.yaml` (`2026.12.0`).
- Implemented `T3.3`–`T3.5`: `rules.py` (`R-01`..`R-07` with skip conditions, evidence rows, and neutral limitations) and `graph.py` (NetworkX ego graph, hub exclusion, `OBSERVED` edges, `INFERRED` connected groups, common counterparties, bounded paths).
- Implemented `T3.6`–`T3.7`: `scoring.py` (SPEC 9.6 formula + canonical `input_hash`/`output_hash`), `explain.py`, wired `WalletWindow` into `risk_service.py`, and ran `sg calibrate` across all 12 watchlist wallets.
### Changed files (high level)
- `config/ruleset.yaml`, `src/sentinelgraph/engine/{models,profile,rules,graph,scoring,explain}.py`, `src/sentinelgraph/services/risk_service.py`, `src/sentinelgraph/cli.py`, `tests/unit/test_p3_engine.py`, `docs/state/*`.
### Decisions made or opened
- None (Appendix E defaults kept as baseline per `DEC-028`).
### Tests and checks
- lint: pass | types: pass (`mypy src`, 32 files) | tests: 34 passed (`SG_ENV=test pytest -q`) | live calibration: 12 wallets scored
### Problems and surprises
- Recent 200k-block window (~27 days) has 0–1 movements for the 6 OFAC-listed addresses (dormant), while `vitalik.eth` (654 movs -> `LOW 4.50`) and 4 high-volume controls (`INSUFFICIENT_DATA`, 0 false positives) behaved as designed.
### Handover
- Next action: Commit Phase 3 (`feat(p3): complete deterministic intelligence engine and calibration (G-P3 / M3)`) and begin **P4 API, MCP and AI integration** (`T4.1`–`T4.7`).

---

## 2026-12-16 07:36 (UTC) | Antigravity (Gemini 4 Hydrogen Medium) | P2: T2.1–T2.8 (Gate G-P2 / M2 REACHED)
### Done
- Implemented `T2.1`–`T2.4`: `txlistinternal`, `tokentx`, `eth_getCode` EOA/CONTRACT detection, `core.assets` with verified `config/stablecoins.yaml` (USDC, USDT, DAI), `DEC-052` deterministic surrogate keys, resumable gap/bisection/finality-buffer planner (`planner.py`), and keyed Blockscout PRO `DQ-05` reconciliation (`blockscout.py`).
- Implemented `T2.5`–`T2.6`: full 7-model dbt layer (`int_value_movements`, `int_activity_events`, `mart_wallet_daily_activity`, `mart_wallet_edges_daily`, `mart_counterparty_stats`, `mart_label_matches`, `mart_wallet_hourly_activity`) + `dbt docs generate`, and Python `DQ-01`..`DQ-12` suite (`sg dq`).
- Implemented `T2.7`–`T2.8`: verified `config/protocol_registry.yaml` (Uniswap V3, Aave V3, Lido, Curve), `config/watchlist.yaml` (12 real mainnet wallets), `sg ingest-watchlist`, and `sg rebuild` from `raw`.
- Populated `sentinelgraph_dev` (`safe_to_block=26641326`), `dbt build` (`PASS=23`), `sg dq` (all MUST checks PASS).
### Changed files (high level)
- `config/{stablecoins,protocol_registry,watchlist}.yaml`, `dbt/models/*`, `src/sentinelgraph/{ingest,normalize,dq,cli.py}`, `tests/{unit,integration}/test_p2_*.py`, `docs/state/*`.
### Decisions made or opened
- `DEC-025` (Q-14) and `DEC-027` (Q-16) -> `ACCEPTED`.
### Tests and checks
- lint: pass | types: pass (`mypy src`, 26 files) | tests: 30 passed (`SG_ENV=test pytest -q`) | dbt: `PASS=23 WARN=0 ERROR=0`
### Problems and surprises
- `page_size=100` on high-volume contracts caused excessive bisection; updated `planner.py` to skip bisection when `max_records_per_wallet` would already be hit and defaulted `page_size=1000` with progress logging.
### Handover
- Next action: Commit Phase 2 (`feat(p2): complete data foundation, full dbt marts, DQ suite, and rebuild (G-P2 / M2)`) and begin **P3 Intelligence engine** (`T3.1`–`T3.7`).

---

## 2026-12-16 06:38 (UTC) | Antigravity (Gemini 4 Hydrogen Medium) | P1: T1.1–T1.9 (Gate G-P1 / M1 REACHED)
### Done
- Implemented `T1.1`–`T1.4`: `TokenBucketLimiter`, `DailyBudgetTracker`, `EtherscanClient` (with `redact_params` and in-body error handling), immutable `raw` store, `core` normaliser (`tx_normalizer.py` with `*_untrusted` sanitization and `ops.rejected_records`), and streaming `OFAC` SDN loader.
- Implemented `T1.5`–`T1.6`: minimal `dbt/` project (`int_value_movements`, `mart_label_matches`), `config/ruleset.yaml`, `config/vocabulary.yaml`, and deterministic `R-04` engine (`r04.py`).
- Implemented `T1.7`–`T1.9`: `risk_service.py`, FastAPI `/api/v1/status` and `/api/v1/wallets/{address}/risk`, `sg` CLI (`ingest-ofac`, `ingest-wallet`, `score`), `MCPServer` (`get_data_status`, `get_wallet_risk_score`), and bounded multi-provider LLM cascade (`loop.py` + `config/llm_providers.yaml`).
- Verified live walking skeleton on `sentinelgraph_dev` (`sg ingest-ofac`, `sg ingest-wallet`, `dbt build`, `sg score`).
### Changed files (high level)
- `src/sentinelgraph/{ingest,normalize,engine,services,api,mcp_server,ai_client,cli.py}`, `dbt/*`, `config/{ruleset,vocabulary,llm_providers}.yaml`, `tests/{unit,integration}/*`, `docs/state/*`.
### Decisions made or opened
- `DEC-056` updated with `PostgreSQL 16.16`, `dbt-core==1.13.0-b1`, `dbt-postgres==1.11.0`.
### Tests and checks
- lint: pass (`ruff check`, `ruff format --check`) | types: pass (`mypy src`, 15 files) | tests: 19 passed (`SG_ENV=test pytest -q`) | dbt: `PASS=7 WARN=0 ERROR=0` (dev & test)
### Problems and surprises
- `0x8589427373d6d84e98730d7795d8f6f8731fda16` had `< 10` movements in the last 90 days (`INSUFFICIENT_DATA`), confirming the minimum-activity guard works honestly.
### Handover
- Next action: Commit Phase 1 (`feat(p1): complete walking skeleton end-to-end (G-P1 / M1)`) and begin **P2 Data foundation** (`T2.1` internal + ERC-20 feeds, `core.assets`, EOA/contract detection).

---

## 2026-12-15 09:40 (UTC) | Antigravity (Gemini 4 Hydrogen Medium) | P0: T0.7, T0.8 (Gate G-P0 / M0 REACHED)
### Done
- Recorded `DEC-056` (pinned Python 3.11.9 dependencies) and `DEC-052` (Etherscan `tokentx` primary + surrogate key, Blockscout PRO `/v2/api` for DQ-05).
- Fixed `pyproject.toml` build backend to `hatchling` (workaround for `setuptools` `$h` path bug) and `alembic.ini` logger `qualname`.
- Created initial Alembic migration `0001_initial` (`raw`, `core`, `marts`, `risk`, `ops` schemas & tables) and `src/sentinelgraph/db.py` (`assert_safe_test_db` guard).
- Verified `alembic upgrade head`, `downgrade base`, `upgrade head`, `ruff`, `mypy`, and `pytest -q` (4 passed) on PostgreSQL 16.16 (`sentinelgraph_dev` & `sentinelgraph_test`).
### Changed files (high level)
- `pyproject.toml`, `alembic.ini`, `migrations/env.py`, `migrations/script.py.mako`, `migrations/versions/0001_initial_schemas_ops_core_risk.py`, `src/sentinelgraph/db.py`, `tests/integration/test_db_migration.py`, `.github/workflows/ci.yml`, `docs/state/*`.
### Decisions made or opened
- `DEC-052` ACCEPTED (Fallback B), `DEC-056` RECORDED.
### Tests and checks
- lint: pass (`ruff check`, `ruff format --check`) | types: pass (`mypy src`, 6 files) | tests: 4 passed (`SG_ENV=test pytest -q`) | alembic: pass (`upgrade` + `downgrade` + `upgrade`)
### Problems and surprises
- `setuptools` fails on `$h` in `C:\Users\Jo$h\...`; resolved by using `hatchling`.
- Password `@` in `DATABASE_URL` must be URL-encoded as `%40`.
### Handover
- Next action: Commit Phase 0 (`chore(p0): complete phase 0 spikes, scaffold, and initial migration (AC-DB-01..03)`) and begin **P1 Walking skeleton** (`T1.1` Etherscan normal-tx adapter with rate limiter and in-body error handling).

---

## 2026-12-15 08:05 (UTC) | Antigravity (Gemini 4 Hydrogen Medium) | P0: Batch 2, SPEC v0.3.0, T0.3b & T0.7 fix
### Done
- Recorded Batch 2 answers: `DEC-052` (Blockscout PRO primary for token transfers with `log_index`, Etherscan `tokentx` cross-check) and `DEC-059` (native PostgreSQL 16 for local dev/test, no Docker Compose).
- Bumped SPEC (`docs/SENTINELGRAPH_DOCUMENTATION.md`) to `0.3.0`: updated `FR-OPS-01`, `AC-OPS-04`, `5.4`, `17.2`, `17.3` for native PostgreSQL.
- Fixed `README.md` UTF-16 LE BOM -> clean UTF-8 so `pip install -e ".[dev]"` succeeds.
- Created `scripts/spikes/spike_blockscout_pro.py` for keyed `api.blockscout.com` verification.
### Changed files (high level)
- `README.md`, `.env.example`, `src/sentinelgraph/config.py`, `scripts/spikes/spike_blockscout_pro.py`, `docs/SENTINELGRAPH_DOCUMENTATION.md`, `docs/state/DECISIONS.md`, `docs/state/STATE.md`, `docs/state/CHANGELOG.md`.
### Decisions made or opened
- `DEC-052` ACCEPTED (with keyed Blockscout spike & credit-cost cap conditions).
- `DEC-059` ACCEPTED (native PostgreSQL 16, no Docker Compose).
### Tests and checks
- lint: pending | types: pending | tests: pending (re-running `pip install -e ".[dev]"` after `README.md` encoding fix).
### Handover
- Next action: Josh runs `pip install -e ".[dev]"`, `T0.7` checks, `spike_blockscout_pro.py`, and installs/creates local PostgreSQL 16 (`sentinelgraph_dev` & `sentinelgraph_test`), then confirms so agent proceeds with `T0.8`.

---

## 2026-12-15 06:28 (UTC) | Antigravity (Gemini 4 Hydrogen Medium) | P0: T0.3, T0.4, T0.5, T0.7
### Done
- Verified Etherscan V2 (`txlist`, `txlistinternal`, `tokentx`, `eth_getCode`), Blockscout v2 (`transactions`, `token-transfers`), OFAC SDN XML (`127` unique EVM addresses), and `mcp==2.3.0` (`2026-07-28` spec, `MCPServer` class).
- Recorded `DEC-050`, `DEC-051`, `DEC-053`, `DEC-054`, `DEC-055`, `DEC-058` in `DECISIONS.md` and wrote `docs/data-sources.md`.
- Scaffolded `T0.7`: `pyproject.toml`, `.env.example`, `.pre-commit-config.yaml`, `.github/workflows/ci.yml`, `docker-compose.yml`, `Makefile`, `src/sentinelgraph/` (`/health` + `sg` CLI), `tests/unit/test_health.py`.
### Changed files (high level)
- `docs/data-sources.md`, `docs/state/*`, `pyproject.toml`, `.env.example`, `.pre-commit-config.yaml`, `.github/workflows/ci.yml`, `docker-compose.yml`, `Makefile`, `src/sentinelgraph/*`, `tests/unit/test_health.py`.
### Decisions made or opened
- `DEC-052` opened: Etherscan `tokentx` omits `logIndex`; Blockscout `token-transfers` includes `log_index`.
### Tests and checks
- lint: pending | types: pending | tests: pending (Josh to run in `.venv`)
### Problems and surprises
- `mcp==2.3.0` renamed `FastMCP` to `MCPServer` (`mcp.server.mcpserver.MCPServer`).
- Etherscan V2 `tokentx` has no `logIndex`; Blockscout `internal-transactions` timed out at 20s.
### Handover
- Next action: Josh runs `T0.7` install & checks and answers `QUESTION BATCH 2` (`DEC-052` and Postgres target for `T0.8`).

---

## 2026-12-15 06:10 (UTC) | Antigravity (Gemini 4 Hydrogen Medium) | P0: T0.1, T0.2, T0.3–T0.6 prep
### Done
- Updated `.gitignore` (removed `/docs`, added `docs/reference/`, kept `.env`) and created MIT `LICENSE`.
- Recorded Batch 1 answers and `ACCEPT REST` in `DECISIONS.md` (`DEC-010`, `DEC-013`, `DEC-015`, `DEC-020`–`DEC-024`, `DEC-026`, `DEC-028`–`DEC-033`, `DEC-035`, `DEC-037`, `DEC-040`, `DEC-042`, `DEC-043`).
- Completed T0.6 hosting spike and recorded Railway Free/Hobby and Vercel Hobby limits in `DEC-057`.
- Created Phase 0 spike scripts in `scripts/spikes/` (`spike_providers.py`, `spike_ofac.py`, `spike_mcp.py`) for Josh to execute locally.
### Changed files (high level)
- `.gitignore`, `LICENSE`, `docs/state/DECISIONS.md`, `docs/state/STATE.md`, `docs/state/CHANGELOG.md`, `scripts/spikes/spike_*.py`.
### Decisions made or opened
- `DEC-010`, `DEC-013`, `DEC-015`, `DEC-020`–`DEC-024`, `DEC-026`, `DEC-028`–`DEC-033`, `DEC-035`, `DEC-037`, `DEC-040`, `DEC-042`, `DEC-043` -> `ACCEPTED`.
- `DEC-057` recorded.
### Tests and checks
- lint: n/a | types: n/a | tests: n/a | dbt: n/a (no app code yet; `run_command` blocked by `$h` in workspace path).
### Problems and surprises
- `run_command` triggers `Shell Injection Detected` due to `$h` in `C:\Users\Jo$h\...`; Josh will run terminal commands locally and paste results.
### Handover
- Next action: Josh runs the T0.1 audit + T0.3/T0.4/T0.5 spike commands in his terminal, then agent records `DEC-050`–`DEC-055` and scaffolds the repo (T0.7–T0.8).

---

## 2026-12-15 | Claude (documentation update) | Pre-P0
### Done
- Recorded G0 answers and the Q-01, Q-23 and Q-25 answers in DECISIONS.md and SPEC section 20.7.
- SPEC bumped to 0.2.0: deadline 2026-12-23, Next.js on Vercel with a UI time-box (13.0), LLM provider strategy (12.7), Claude free-plan connector path (12.8), eight-day calendar (18.6), updated env variable list.
- Verified from Anthropic's support documentation that custom remote MCP connectors are available on the Free plan (one connector, public HTTPS on port 443, connection made from Anthropic's servers).
### Decisions made or opened
- DEC-010 ACCEPTED (23 Dec). DEC-034 ACCEPTED. DEC-036 ACCEPTED. DEC-033 updated to cover both clients.
- Remaining PROPOSED items wait for Josh's "ACCEPT REST" or edits.
### Problems and surprises
- Not verified: header-based keys on the free Claude plan, and whether the free Claude client works with the MCP spec revision our SDK serves. The Phase 0 MCP spike must settle both.
### Handover
- Next action: Josh adds the reference file and repo hygiene items listed in STATE.md, then pastes Prompt 1 into Antigravity.

---

## 2026-12-15 | Claude (documentation session) | Pre-P0
### Done
- Read the Analytic Sages capstone brief and selected Project 06 SentinelGraph.
- Verified provider and protocol facts against primary sources (Etherscan V2 limits and changelog, Blockscout limits and best practices, OFAC SDN data format, MCP specification 2026-07-28 changelog). Sources listed in SPEC Appendix I.
- Wrote `docs/SENTINELGRAPH_DOCUMENTATION.md` v0.1.0 (SPEC).
- Created `docs/state/` files: AGENT_RULES.md, STATE.md, DECISIONS.md, CHANGELOG.md.
- Wrote the reusable agent kickoff prompt.
### Changed files (high level)
- docs only. No code.
### Decisions made or opened
- DEC-001 to DEC-007 recorded as fixed by the brief or by Josh.
- DEC-010 to DEC-043 recorded as OPEN or PROPOSED, awaiting Josh.
- DEC-050 to DEC-058 reserved for Phase 0 spike findings.
### Tests and checks
- none (no code)
### Problems and surprises
- Brief deadlines (2026-12-12 submission, 2026-12-14 demo) have passed. Josh reports an extension of about one week from 2026-12-15.
- MCP spec revision 2026-07-28 made the protocol stateless and deprecated HTTP+SSE. Older tutorials and some SDK versions may not match.
- Etherscan free tier is narrowed to selected chains and still changing. Documentation pages disagree on calls per second.
### Handover
- Next action: new agent follows AGENT_RULES session start, audits the repo, asks Josh the G0 batch (SPEC 20.2 and 20.6), then starts Phase 0 spikes.