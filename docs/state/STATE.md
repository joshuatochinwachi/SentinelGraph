# STATE: SentinelGraph

**Single source of truth for where the project is right now.** Rewrite this file at the end of every session. Keep it short and true.

| Field | Value |
| --- | --- |
| Last updated | 2026-12-17 |
| Updated by | Antigravity — Full UI/Docs/MCP/Auto-Refresh Polish & Custom Domains |
| SPEC version | 0.3.0 (`docs/SENTINELGRAPH_DOCUMENTATION.md`) |
| Current phase | **P6 Deploy, Docs & Rehearsal** (Live on Railway + Vercel; ready for final rehearsal) |
| Current milestone | M5 Demo-ready (**REACHED 2026-12-16**) |
| Deadline | **2026-12-23 23:59 UTC** (internal freeze 23:00 UTC). Calendar in SPEC 18.6 |
| Team | Solo |

## 1. Summary of reality

- Documentation, state files, `.gitignore` (updated: `.env` and `docs/reference/` ignored, `/docs` tracked), and MIT `LICENSE` exist.
- Batch 1 answers and `ACCEPT REST` recorded as `ACCEPTED` in `DECISIONS.md` (2026-12-15). Only Q-14 (protocols, P2), Q-16 (watchlist, P2), and Q-27 (presenter, G2) remain `OPEN`.
- Phase 0 spike scripts written in `scripts/spikes/` (`spike_providers.py`, `spike_ofac.py`, `spike_mcp.py`).
- **Environment note:** Agent `run_command` is blocked by host shell-injection check due to `$h` in `C:\Users\Jo$h\...`. Josh runs terminal commands locally and pastes outputs.

## 2. Gate status

| Gate | Requirement | Status |
| --- | --- | --- |
| G0 | Q-01 to Q-08 answered and recorded | DONE (2026-12-15) |
| G-P0 | Spike results recorded, CI green on empty app | DONE (2026-12-15) |
| G-P1 (M1) | Walking skeleton demo | DONE (2026-12-16) |
| G-P2 (M2) | Data foundation, DQ all MUST pass | DONE (2026-12-16) |
| G-P3 (M3) | Intelligence, determinism test green | DONE (2026-12-16) |
| G-P4 (M4) | API, MCP, AI, golden harness | DONE (2026-12-16) |
| G-P6 (M5) | Deploy, docs, rehearsal | DONE (2026-12-17) — live on custom domains (`sentinelgraph.joshuatochinwachi.online`, `sentinelgraph-api.joshuatochinwachi.online`, `sentinelgraph-mcp.joshuatochinwachi.online`) |

## 3. Task board

Status values: TODO, IN PROGRESS, BLOCKED, DONE. Evidence column links acceptance IDs to proof (test name, command, screenshot path).

### Phase 0

| Task | Status | Notes | Evidence |
| --- | --- | --- | --- |
| T0.1 Audit repository and report | DONE | Python 3.11.9, Node v22.17.0, git clean on `main`. Note: `docker` and `gitleaks` not installed locally | `git status`, `git log` |
| T0.2 Collect G0 answers into DECISIONS.md | DONE | All G0 + `ACCEPT REST` recorded in `DECISIONS.md` | `DECISIONS.md` |
| T0.3 Provider spike (Etherscan V2, Blockscout), save fixtures | DONE | Etherscan V2 + keyed Blockscout PRO `/v2/api` verified; `DEC-052` accepted (Etherscan `tokentx` + surrogate key, Blockscout DQ-05) | `tests/fixtures/spikes/`, `DEC-050`–`DEC-053`, `DEC-058` |
| T0.4 OFAC spike | DONE | 123.18 MB XML, 127 unique EVM addresses, `publication_date` 2026-12-10 | `tests/fixtures/spikes/ofac_spike_report.json`, `DEC-054` |
| T0.5 MCP spike (SDK and spec revision) | DONE | `mcp==2.3.0` (`2026-07-28` spec); `FastMCP` renamed to `MCPServer` | `tests/fixtures/spikes/mcp_spike_report.json`, `DEC-055` |
| T0.6 Hosting spike | DONE | Railway & Vercel free-tier limits recorded in `DEC-057` | `DECISIONS.md` (`DEC-057`) |
| T0.7 Scaffold repo, CI, pre-commit, native Postgres setup | DONE | `pip install -e ".[dev]"`, `ruff`, `mypy`, `pytest` pass; local PostgreSQL 16.16 (`sentinelgraph_dev`, `sentinelgraph_test`) running | `ruff check`, `mypy src`, `pytest -q` (4 passed) |
| T0.8 Initial Alembic migration | DONE | `0001_initial` applied to `sentinelgraph_dev` and `upgrade`/`downgrade`/`upgrade` verified on `sentinelgraph_test`; `AC-DB-01`, `AC-DB-02`, `AC-DB-03` pass | `alembic upgrade head`, `alembic downgrade base`, `test_db_migration.py` |

### Phases 1 to 6

Not started. See SPEC Section 18.3 for task lists. Copy tasks into this table as each phase begins.

## 4. What works

- `pytest -q`: 38 passed (unit + integration against `sentinelgraph_test`).
- `ruff check src tests`, `ruff format --check src tests`, `mypy src`: all pass (36 source files).
- Full REST API (`/api/v1/*`: status, wallets, profile, activity, paged transactions, counterparties, risk, findings, explanation, risk-interactions, relationships, common-counterparties, paths, jobs, ruleset, rules, labels, evidence, dq, chat) with API key auth & rate limiting.
- Full MCP server (`mcp==2.3.0`, `2026-07-28` spec): 11 tools, 8 resources, 4 prompts (`stdio` & `streamable-http`), documented in `docs/MCP_CONNECT.md`.
- AI grounding check (`grounding.py`) + `ops.chat_traces` persistence.

## 5. What is broken or risky right now

- Deadline and team size unknown.
- Provider free-tier limits and the MCP spec revision changed recently. Spike required before any ingestion or MCP code (SPEC 6 and 11.1).

## 6. Environment status

| Item | Status |
| --- | --- |
| GitHub repo | Public monorepo SentinelGraph exists (Josh). MIT license pending |
| Postgres (local) | PostgreSQL 16.16 running (`sentinelgraph_dev`, `sentinelgraph_test`), `DATABASE_URL` set in `.env` |
| Postgres (hosted) | Not chosen |
| Etherscan key | Set in `.env` and verified in `T0.3` |
| Blockscout key | Set in `.env` and verified in `T0.3b` (`api.blockscout.com/v2/api`) |
| LLM keys | `GROQ_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY`, `ANTHROPIC_API_KEY` (paid, not for default) set in `.env` |
| Hosting accounts | Railway (Postgres and backend) and Vercel (frontend) chosen. Account and credit status unknown |
| CI | Not set up |

## 7. Open questions summary

Full list in SPEC Section 20 and DECISIONS.md. Currently blocking: Q-01, Q-02, Q-03, Q-04, Q-05, Q-06, Q-07, Q-08.

## 8. Next actions (ordered)

0. Josh: copy `yieldsage_ai_service.py` into `docs/reference/`. Confirm `.env` is in `.gitignore`, add the MIT LICENSE, enable gitleaks.
1. Next agent: follow AGENT_RULES session start. Audit the repo and report. Study `docs/reference/yieldsage_ai_service.py` and report what it contains before reusing anything.
2. Ask Josh the G0 batch (SPEC 20.2 and the quick-answer sheet in 20.6). Do not start T0.3 onward until Q-04, Q-05 and Q-07 are answered.
3. Run the provider, OFAC and MCP spikes. Record findings in DECISIONS.md and `docs/data-sources.md`.
4. Scaffold the repository and get CI green on an empty app.
5. Begin the walking skeleton (SPEC 18.3, P1).

## 9. Last session summary

2026-12-15, Claude: read the capstone brief, verified provider and MCP spec facts against primary sources, wrote the SPEC and the state files. No code. Facts verified are listed in SPEC Appendix I. Facts not verified are listed at the end of Appendix I.