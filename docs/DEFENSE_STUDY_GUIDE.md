# SentinelGraph: Defense Study Guide & Live Demo Playbook

> **Read this before your defense.** Every technical term is explained in plain English, backed by visual diagrams, and mapped directly to what the capstone graders are scoring.

---

## 1. The 30-Second Elevator Pitch (Say This First)

> *"SentinelGraph is an AI-native Ethereum wallet intelligence platform. Instead of letting an AI guess or make up answers about a crypto wallet, SentinelGraph pulls real Ethereum mainnet transactions and official government sanctions lists into PostgreSQL, runs 8 transparent, rule-based checks with exact transaction-hash proof, and exposes that intelligence through a REST API, an MCP server (`2026-07-28`), a Grounded AI Investigator, and a live web dashboard."*

---

## 2. How the Graders Score You (Where Your Marks Come From)

From `DATA ENGINEERING CAPSTONE PROJECTS.md`, your grade is **100% engineering-focused** (not just UI polish):

| Grading Area | Weight | What You Show to Earn Full Marks |
| --- | :---: | --- |
| **1. Data Engineering & Ingestion** | **25%** | Real Etherscan V2 + OFAC SDN XML ingestion, rate-limit protection, resumable block-window backfill, **1-hour auto-refresh**, and **live on-demand ingestion** of a random wallet. |
| **2. API & MCP Implementation** | **20%** | 20+ FastAPI REST endpoints (`/docs`), plus a live Streamable HTTP **MCP server** with **11 tools, 8 resources, and 4 prompts** (`https://sentinelgraph-mcp.joshuatochinwachi.online/mcp`). |
| **3. Data Modeling & Quality** | **15%** | 4 PostgreSQL schemas (`ops`, `raw`, `core`, `risk`) + 7 **dbt** models (`marts`) + automated Data Quality checks (`DQ-01`..`DQ-12`). |
| **4. Intelligence & Analytical Engine** | **15%** | 8 deterministic rules (`R-01`–`R-08`), `0–100` scoring, `OBSERVED` vs. `INFERRED` separation, and clickable Etherscan `tx_hash` proof. |
| **5. AI Integration** | **10%** | `/investigate` AI chat calling real backend tools (Groq/Gemini/OpenRouter cascade) + **Grounding Check** (`Ungrounded: 0`). |
| **6. Deployment & Documentation** | **10%** | Live on Vercel + Railway + custom domains, comprehensive `README.md`, and interactive `/docs` page. |
| **7. Presentation & Defense** | **5%** | Clear problem → architecture → live demo → honest limitations. |

**Key takeaway:** **60% of your grade** is **Data Pipeline + Database + API + MCP**. Spend most of your demo showing real data flowing from Ethereum → Postgres → Rules → MCP/AI!

---

## 3. Big-Picture Architecture (Visual Sketch)

```text
+-----------------------------------------------------------------------------+
|                         1. REAL-WORLD DATA SOURCES                          |
|   [ Etherscan V2 API ]          [ OFAC SDN XML ]        [ Blockscout PRO ]  |
|   (Real ETH Mainnet Txs)     (Official Blacklist)      (DQ Reconciliation)  |
+-------------+---------------------------+-----------------------+-----------+
              |                           |                       |
              v                           v                       v
+-----------------------------------------------------------------------------+
|                    2. PYTHON PIPELINE (INGEST + NORMALIZE)                  |
|   - Rate-limited & resumable          - Auto-refreshes every 1 hour         |
|   - On-demand ingestion for ANY random 0x wallet in seconds                 |
+-------------------------------------+---------------------------------------+
                                      |
                                      v
+-----------------------------------------------------------------------------+
|                    3. POSTGRESQL 16 (4 SCHEMAS + DBT MARTS)                 |
|   ops.*  (jobs, coverage, DQ, AI traces)                                    |
|   raw.*  (immutable provider JSON - can replay anytime)                     |
|   core.* (clean addresses, transactions, token transfers, labels)           |
|   marts.* (dbt views & tables: daily/hourly activity, counterparties)       |
|   risk.* (deterministic scoring_runs, findings, finding_evidence)           |
+--------------------+------------------------------------+-------------------+
                     |                                    |
                     v                                    v
+-------------------------------------+  +------------------------------------+
|       4. DETERMINISTIC ENGINE       |  |         5. INTERFACES              |
|   - 8 transparent rules (R-01..R-08)|  |  - FastAPI REST API (/api/v1/*)    |
|   - OBSERVED vs INFERRED separation |  |  - MCP Server (11 tools, /mcp)     |
|   - Neutral "Review Priority" bands |  |  - Grounded AI Chat (/investigate) |
+-------------------------------------+  |  - Next.js Dashboard (Vercel)      |
                                         +------------------------------------+
```

```mermaid
flowchart LR
  ES["Etherscan V2\n(Real ETH Txs)"] --> ING["Python Ingest\n(1h Auto + On-Demand)"]
  OFAC["OFAC SDN XML\n(Sanctions List)"] --> ING
  ING --> DB["PostgreSQL + dbt\n(ops / raw / core / marts / risk)"]
  DB --> ENG["Risk Engine\n(R-01..R-08)"]
  ENG --> API["FastAPI REST API"]
  API --> MCP["MCP Server\n(11 Tools)"]
  API --> UI["Next.js Web UI"]
  API --> AI["Grounded AI Chat"]
```

---

## 4. Plain-English Guide to Every Confusing Term

If a non-Web3 person (or a grader) asks *"What does this mean?"*, use these exact simple explanations:

### A. Why Those 12 Watchlist Wallets? (And Why 14+ Total?)
Think of the **12 Watchlist Wallets** like a **calibration test kit** for a metal detector. Before you scan a stranger's bag, you test the machine on known items:

```text
  12 Curated Benchmark Wallets (config/watchlist.yaml)
  ├── 6 OFAC-Sanctioned Wallets ----> "Does our alarm catch blacklisted wallets?"
  ├── 1 Active Public Control   ----> "Does a famous normal user (Vitalik) stay LOW?"
  ├── 4 Busy DeFi Routers       ----> "Do huge public apps (Uniswap/Lido) get excluded
  │                                    so innocent users aren't falsely flagged?"
  └── 1 Burn Address (0x..dead) ----> "Does a dead/burn sink get handled cleanly?"

  + Any Random Wallet Searched  ----> "Auto-ingested on demand in seconds!"
    (e.g. 0x16beb8...5c6e)          (Watchlist grows dynamically as users investigate)
```

### B. Everyday Definitions

| Term on Screen | Plain-English Meaning |
| --- | --- |
| **OFAC / Sanctioned Wallet** | **OFAC** is a U.S. Treasury government office that publishes an official public blacklist (**SDN List**) of sanctioned crypto wallets (e.g., sanctioned mixers like Tornado Cash). SentinelGraph downloads this official list automatically. |
| **EOA vs. Contract** | **EOA** = A regular human wallet controlled by a private key (like MetaMask). **Contract** = Automated program code on Ethereum (like Uniswap). **UNKNOWN** = Had 0 recent txs so its type wasn't probed yet. |
| **Control Wallet** | A known normal wallet (like Vitalik Buterin's public address `0xd8da...6045`) included to prove SentinelGraph **does not falsely accuse** normal active users (`Score 4.50 · Low`). |
| **HIGH_VOLUME_ENTITY** | Huge public apps (Uniswap, Lido, Curve) that thousands of people use every day. We mark them as infrastructure and cap them (`TRUNCATED`) so using Uniswap doesn't accidentally link two strangers together. |
| **OBSERVED vs. INFERRED** | **OBSERVED** = Direct, undeniable fact on the blockchain (e.g., Wallet A sent 1 ETH to Wallet B in `tx_hash 0x...`). **INFERRED** = Indirect multi-hop graph connection (A → B → C). We always separate them. |
| **INSUFFICIENT_DATA (`—`)** | The wallet had fewer than 10 movements in the 90-day window (or is capped infrastructure). Instead of making up a fake number, SentinelGraph honestly says `INSUFFICIENT_DATA`. |
| **Review Priority (Not "Criminal")** | Ethical rule (#9 in the brief): Scores (`0–100`) measure **review priority** (`LOW`, `MODERATE`, `ELEVATED`, `HIGH`), never legal guilt. |

---

## 5. How Any Random Person Uses SentinelGraph (User Flow)

```text
  [ User opens https://sentinelgraph.joshuatochinwachi.online ]
                        |
                        v
     +------------------+------------------+
     |                                     |
     v                                     v
  Pick a Watchlist Wallet         Paste ANY Random 0x Address
     |                                     |
     |                                     v
     |                         [ Auto-Ingests from Etherscan ]
     |                         (No button click needed! ~5-15s)
     v                                     |
  [ Wallet Report Opens ] <----------------+
     ├── Overview Tab     (Total txs, ETH in/out, daily & hourly charts)
     ├── Findings Tab     (Which rules R-01..R-08 fired + Etherscan tx links)
     ├── Relationships    (Top counterparties + compare two wallets)
     └── Transactions     (Raw filterable transfer history)
```

---

## 6. How MCP Works (Why It's 20% of Your Grade)

### What is MCP in 2 Sentences?
Normally, every AI app (Claude, Cursor, custom chatbots) needs custom glue code to talk to your database. **Model Context Protocol (MCP)** is a universal USB-C port for AI: you build **one** MCP server (`sentinelgraph-mcp`), and **any** AI assistant can plug in, discover your tools, and fetch real verified data without ever writing SQL.

```text
  +--------------------+       HTTPS (JSON-RPC)       +------------------------+
  |  External AI App   |  <------------------------>  |   sentinelgraph-mcp    |
  | (Claude / Cursor / |    MCP Spec: 2026-07-28      |  11 Tools · 8 Resources|
  |  Antigravity / AI) |    Streamable HTTP (/mcp)    |  4 Investigation Prompts|
  +--------------------+                              +-----------+------------+
                                                                  | httpx
                                                                  v
                                                      +------------------------+
                                                      |   sentinelgraph-api    |
                                                      |  FastAPI + PostgreSQL  |
                                                      +------------------------+
```

### How the Grounded AI Investigator Works (`/investigate`)
1. User asks a question (e.g., *"Check `0xd8da...6045` over 90 days"*).
2. The AI **cannot** answer from memory — it calls our backend tools (`get_wallet_profile`, `get_wallet_risk_score`, etc.).
3. Our **multi-provider cascade** (`Groq` → `Gemini` → `OpenRouter`) writes a clear summary.
4. Our **Grounding Check (`grounding.py`)** scans every `0x` transaction hash and `0x` address in the AI's answer and proves `Ungrounded: 0`!

---

## 7. Your Exact 4-Minute Live Demo Script

### Step 1 — Home Watchlist (`https://sentinelgraph.joshuatochinwachi.online`)
- Point out the KPI cards (**14 wallets covered**, **13,462+ real transactions**, **OFAC snapshot**, **1-hour auto-refresh**).
- Click **Explain Columns** briefly to show the built-in Glossary.
- Click **Open →** on `0x16beb8...5c6e` (`Score 59.00 · Elevated`) or Vitalik (`4.50 · Low`).
- Show the **Findings** tab and click one Etherscan `tx_hash` link to prove every finding is backed by real blockchain evidence.

### Step 2 — Live Random Wallet Ingestion (Crucial!)
- Go back to `/` and paste any random active Ethereum address into the search bar (keep one handy, e.g., Coinbase hot wallet `0x71660c4005ba85c37ccec55d0c4493e66fe775d3` or another friend's wallet) and click **Inspect Address**.
- Show that SentinelGraph **automatically queues and ingests** it live from Etherscan, scores it, and opens the full report.

### Step 3 — Grounded AI + Live Tool Trace (`/investigate`)
- Show the **continuous-loop MCP simulation** at the top explaining how MCP works.
- Scroll to the live chat, click a suggested prompt, and point out:
  1. The **Tool Trace** panel on the right (real backend tool calls + latency in ms).
  2. The **Grounded · Ungrounded: 0** badge under the AI's response.

### Step 4 — API, MCP & System Status (`/status`, `/docs`, `/mcp`)
- Open **`/status`** to show live `DQ` checks, ruleset SHA-256 hash, and OFAC snapshot metadata.
- Show **`https://sentinelgraph-api.joshuatochinwachi.online/docs`** (Swagger UI) and **`https://sentinelgraph-mcp.joshuatochinwachi.online`** (MCP root + `11` tools).
- *(Bonus if asked)*: Run `python scripts/smoke_prod.py` in your terminal to show **24/24 live production checks passing**!

---

## 8. Likely Grader Questions & Short Confident Answers

1. **Q: Why did you choose PostgreSQL + dbt instead of Neo4j?**
   *A:* Our core workload is relational ledger queries, aggregations, and auditable SQL views. PostgreSQL handles 4 clean schemas (`ops`, `raw`, `core`, `risk`), dbt builds tested `marts`, and NetworkX builds bounded 1–3 hop ego graphs in Python without operating a second database server.

2. **Q: Why do some OFAC wallets show `INSUFFICIENT_DATA`?**
   *A:* Because we never fabricate data. Several OFAC-sanctioned addresses had fewer than 10 movements in the 90-day scoring window, so our engine honestly reports `INSUFFICIENT_DATA` instead of inventing a score.

3. **Q: How do you stop the AI from hallucinating?**
   *A:* Two layers: first, the AI only receives structured JSON from our deterministic backend tools; second, our `check_grounding` post-processor verifies every `0x` transaction hash and address in the final text against the tool outputs (`Ungrounded: 0`).

4. **Q: What does `2026-07-28` on your MCP server mean?**
   *A:* It is the Model Context Protocol specification revision served by the official `mcp==2.3.0` Python SDK over stateless Streamable HTTP (`/mcp`).

5. **Q: What are the current limitations and next steps?**
   *A:* Currently we cover Ethereum mainnet only, cap massive infrastructure routers (`TRUNCATED`) to protect free-tier API budgets, and don't yet integrate live fiat price oracles for every obscure ERC-20 token (`DECIMALS_UNKNOWN` / `_untrusted` warnings). Next steps would be multi-chain support and full archive-node streaming.
