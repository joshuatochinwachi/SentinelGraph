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