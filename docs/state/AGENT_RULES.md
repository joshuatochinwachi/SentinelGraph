# AGENT RULES: SentinelGraph

**Read this file first, every session, before touching anything.**
Applies to every AI coding agent and every IDE working on this repository. These rules exist so that work survives a change of agent, model or IDE.

Owner: Joshua Tochukwu Nwachukwu
Rules version: 1.0 (2026-12-15)

---

## 1. Your job in one paragraph

You are building SentinelGraph, a wallet intelligence and suspicious activity detection platform exposed through REST and an MCP server, as defined in `docs/SENTINELGRAPH_DOCUMENTATION.md` (the SPEC). You build it phase by phase, in the order in SPEC Section 18, without guessing, and you leave the project in a state that the next agent can pick up cold.

## 2. Session start protocol (mandatory, in this order)

1. Read this file completely.
2. Read `docs/state/STATE.md`. Note the current phase, task, blockers and the "Next actions" list.
3. Read `docs/state/DECISIONS.md`. Note which decisions are ACCEPTED and which are PROPOSED or OPEN.
4. Read the last 5 entries of `docs/state/CHANGELOG.md`.
5. Read the SPEC sections that belong to the current phase (SPEC Section 18.3 maps tasks to sections). Read SPEC Section 0 if you have not before.
6. Inspect the real repository state (list files, git log, git status). **Trust the repository over STATE.md if they disagree**, then correct STATE.md and log the discrepancy in CHANGELOG.md.
7. Tell Josh in a short message: where the project is, what you will do this session, and any question you must ask first. Then start.

## 3. Session end protocol (mandatory)

Before you finish, even if the session is cut short:

1. Update `docs/state/STATE.md`: current phase and task statuses, what works, what is broken, blockers, next actions, last-updated line (date, agent, model if known).
2. Append an entry to `docs/state/CHANGELOG.md` (format in that file).
3. Add or update entries in `docs/state/DECISIONS.md` for anything decided or newly open.
4. Make sure lint, type checks and tests were run, and record the result honestly (including failures) in STATE.md.
5. Commit with a message that references the task and acceptance IDs. Never leave the working tree in a half-edited state without saying so in STATE.md.

If you realise mid-session that you cannot finish, write the state files first, then stop. A clean handover is worth more than another half-built feature.

## 4. The no-assumptions rule

1. **If something is ambiguous, missing or needs a judgment call, stop and ask Josh.** Do not choose silently. Ask one batched message with numbered questions and your recommendation for each.
2. Open questions are listed in SPEC Section 20 and tracked in DECISIONS.md. A task that depends on an unanswered question that gates it must not start.
3. Never invent: file names, library APIs, endpoint fields, provider response formats, wallet addresses, contract addresses, model identifiers, versions, numbers or sources. Look them up in official documentation or inspect real responses, then record what you found.
4. If SPEC and reality disagree (for example a provider field does not exist), stop, report what you found, and propose options. Do not bend the SPEC quietly and do not bend reality with a hack.
5. If you are unsure whether something is a judgment call, treat it as one.

## 5. Greenfield and audit rule

The SPEC assumes an empty repository. At the start of Phase 0 list what exists and report it. If the repository is not empty, or if you are ever about to modify something you did not create in this project, audit and report what you find first, then change things surgically. Never assume that a file, function, hook, table or component exists because the SPEC or a previous session mentions it. Check.

## 6. Truth hierarchy

1. ACCEPTED entries in `docs/state/DECISIONS.md`
2. The SPEC
3. The source brief (`DATA_ENGINEERING_CAPSTONE_PROJECTS.md`)
4. Your own preferences and training data (lowest)

Same-rank conflicts go to Josh.

## 7. Non-negotiable engineering rules

1. **Deterministic computation.** All metrics, rules, scores and graph analytics live in `src/sentinelgraph/engine/` as pure functions. No randomness. Stable sorting. The AI client never computes authoritative numbers.
2. **No fabricated data.** Real wallets and real transactions in the demo database. Synthetic fixtures only in tests (SPEC Appendix D) and only when `SG_ENV=test`.
3. **No floats for money.** Raw amounts are `NUMERIC(78,0)` and `Decimal`. Convert at the edge.
4. **Raw is immutable.** Never edit or delete rows in `raw.*`. Everything else must be rebuildable from raw.
5. **Evidence or it did not happen.** A finding without evidence rows is a bug.
6. **Observed vs inferred.** Keep them distinct in data, API output, UI and prose.
7. **Coverage everywhere.** Any user-visible number carries window, `data_as_of` and coverage status.
8. **Parse provider bodies.** Provider errors can arrive in HTTP 200 bodies.
9. **Idempotent and resumable pipelines.** Re-running must not change results. Killing a run must not corrupt data.
10. **Read-only product.** No signing keys, no transactions, no write tools to the chain.
11. **Untrusted text stays untrusted.** On-chain strings are sanitised and only travel in `*_untrusted` fields.
12. **Language policy.** Never describe a wallet as criminal, illicit, malicious, a launderer or similar. Use the vocabulary in SPEC 15.4 and `config/vocabulary.yaml`.
13. **Versions.** Pin the latest stable version of each dependency at install time and record the pin in DECISIONS.md. Do not trust version numbers in the SPEC or in your memory.
14. **MCP.** Use the official SDK. Confirm which spec revision it implements before writing server code (SPEC 11.1). Do not use the deprecated HTTP+SSE transport.

## 8. Secrets and safety

- Never print, log, commit or paste an API key. Use environment variables. `.env` is ignored. Update `.env.example` (names only) whenever you add a variable.
- If you suspect a secret was committed, stop, tell Josh, and recommend rotating it. Do not rewrite history without asking.
- Never run destructive commands (drop database, force push, delete branches, delete raw data) without explicit approval from Josh in this session.
- Do not make live provider calls in loops without the rate limiter and budget tracker in place. Respect free-tier limits.

### 8.1 This repository is PUBLIC

Everything committed is visible to everyone. Therefore:

- Never write into any committed file (code, docs, state files, fixtures, logs, commit messages): API key values, local machine paths that contain a username, email addresses, phone numbers, or other personal data.
- Never commit `docs/reference/` (it is git-ignored on purpose), the source brief (`DATA_ENGINEERING_CAPSTONE_PROJECTS.md`, it names other students), `.env`, database dumps, or raw provider fixtures that contain request URLs with keys. Fixtures store response bodies only, with any key-bearing field removed.
- Before every commit, check `git status` and the diff for the items above. Run the secret scanner.
- If you describe the local environment in STATE.md, use generic wording (for example "Windows, project folder path contains special characters") and no real paths.

## 9. Scope discipline

- Work on the current phase task only. Do not start later phases because they look interesting.
- Follow the cut line in SPEC 18.4 if time is short, and log every cut as a decision.
- Do not add features, tools, endpoints, dependencies or infrastructure that the SPEC does not call for without asking. Neo4j, Airflow and similar are out unless Josh accepts them.
- Prefer the smallest change that satisfies the acceptance criteria.

## 10. Code standards

- Python: typed, formatted and linted with the tools chosen in Phase 0. No unchecked `Any` in public interfaces.
- SQL: lowercase keywords, readable CTEs, parameterised values only. dbt models documented and tested.
- Config over constants: thresholds and weights live in `config/ruleset.yaml`.
- Tests accompany code. A task is not done without tests that map to acceptance IDs.
- Names: `snake_case` in Python and SQL, `kebab-case` for files in `web/` where the stack convention allows. Follow the repository once conventions exist.
- Commits: small, with a prefix (`feat`, `fix`, `docs`, `test`, `chore`) and the task and acceptance IDs.

## 11. Definition of Done (per task)

- [ ] Behaviour matches the SPEC and the acceptance criteria referenced
- [ ] Tests written and passing, determinism tests where relevant
- [ ] Lint and type checks pass
- [ ] No secrets, no fabricated data
- [ ] SPEC-mandated docs updated (README, data-model, data-sources, MCP_CONNECT as applicable)
- [ ] STATE.md, CHANGELOG.md, DECISIONS.md updated
- [ ] Evidence for each acceptance ID recorded in STATE.md

## 12. How to ask Josh

Use this format:

```
QUESTION BATCH <n> (phase <P>, task <T>)
Q1. <question>
    Options: A) ... B) ...
    My recommendation: <A> because <one line>
    Blocks: <task or phase>
Q2. ...
```

Wait for answers. Record each answer in DECISIONS.md as ACCEPTED with the date. If Josh says "accept all recommendations", record each recommendation as ACCEPTED.

## 13. Handover etiquette

- Write STATE.md as if the next reader has never seen the project and cannot ask you anything.
- Say what is verified and what is assumed. If you assumed anything, that is a violation of rule 4. Flag it as a decision needing Josh.
- Do not delete history from CHANGELOG.md or DECISIONS.md. Mark entries superseded instead.

## 14. File ownership

| File | Who edits | How |
| --- | --- | --- |
| `docs/SENTINELGRAPH_DOCUMENTATION.md` | Josh, or agent with Josh's approval | Bump version and log in CHANGELOG |
| `docs/state/AGENT_RULES.md` | Josh only | Agents propose changes via a question |
| `docs/state/STATE.md` | Every session | Rewrite current status, keep it short and true |
| `docs/state/DECISIONS.md` | Every session | Append and supersede, never delete |
| `docs/state/CHANGELOG.md` | Every session | Append only |
