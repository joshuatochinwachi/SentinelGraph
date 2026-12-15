# STATE: SentinelGraph

**Single source of truth for where the project is right now.** Rewrite this file at the end of every session. Keep it short and true.

| Field | Value |
| --- | --- |
| Last updated | 2026-12-15 |
| Updated by | Antigravity (Gemini 4 Hydrogen Medium) — P0 Batch 1 & spike prep |
| SPEC version | 0.2.0 (`docs/SENTINELGRAPH_DOCUMENTATION.md`) |
| Current phase | **P0 Research, spike and scaffolding** (IN PROGRESS) |
| Current milestone | M0 Ready to build (in progress) |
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
| G-P0 | Spike results recorded, CI green on empty app | IN PROGRESS |
| G-P1 (M1) | Walking skeleton demo | NOT STARTED |
| G-P2 (M2) | Data foundation, DQ all MUST pass | NOT STARTED |
| G-P3 (M3) | Intelligence, determinism test green | NOT STARTED |
| G-P4 (M4) | API, MCP, AI, golden harness | NOT STARTED |
| G-P6 (M5) | Deploy, docs, rehearsal | NOT STARTED |

## 3. Task board

Status values: TODO, IN PROGRESS, BLOCKED, DONE. Evidence column links acceptance IDs to proof (test name, command, screenshot path).

### Phase 0

| Task | Status | Notes | Evidence |
| --- | --- | --- | --- |
| T0.1 Audit repository and report | IN PROGRESS | Docs/gitignore/LICENSE audited; waiting on Josh's `git status` / `git log` / tool check | |
| T0.2 Collect G0 answers into DECISIONS.md | DONE | All G0 + `ACCEPT REST` recorded in `DECISIONS.md` | `DECISIONS.md` |
| T0.3 Provider spike (Etherscan V2, Blockscout), save fixtures | IN PROGRESS | `scripts/spikes/spike_providers.py` ready for Josh to run | |
| T0.4 OFAC spike | IN PROGRESS | `scripts/spikes/spike_ofac.py` ready for Josh to run | |
| T0.5 MCP spike (SDK and spec revision) | IN PROGRESS | PyPI `mcp` 2.3.0 (`2026-07-28` spec) found; `scripts/spikes/spike_mcp.py` ready | |
| T0.6 Hosting spike | DONE | Railway & Vercel free-tier limits recorded in `DEC-057` | `DECISIONS.md` (`DEC-057`) |
| T0.7 Scaffold repo, CI, pre-commit, Docker Compose | TODO | Ready after T0.1/T0.3–T0.5 outputs | |
| T0.8 Initial Alembic migration | TODO | Needs T0.3 field map verification | |

### Phases 1 to 6

Not started. See SPEC Section 18.3 for task lists. Copy tasks into this table as each phase begins.

## 4. What works

Nothing runs yet.

## 5. What is broken or risky right now

- Deadline and team size unknown.
- Provider free-tier limits and the MCP spec revision changed recently. Spike required before any ingestion or MCP code (SPEC 6 and 11.1).

## 6. Environment status

| Item | Status |
| --- | --- |
| GitHub repo | Public monorepo SentinelGraph exists (Josh). MIT license pending |
| Postgres (local) | Not set up |
| Postgres (hosted) | Not chosen |
| Etherscan key | Set in `.env` (Josh). Agent must confirm it works and is git-ignored |
| Blockscout key | Unknown |
| LLM keys | Free-tier keys (Groq, Gemini, OpenRouter) exist from YieldSage. Confirm which to reuse. Claude free plan chat is the preferred external client |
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