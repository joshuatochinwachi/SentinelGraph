"use client";

import React, { useState } from "react";
import Link from "next/link";
import { motion, AnimatePresence } from "framer-motion";
import {
  ArrowLeft,
  BarChart2,
  BookOpen,
  Bot,
  Check,
  ChevronDown,
  Copy,
  Cpu,
  Database,
  ExternalLink,
  HelpCircle,
  Layers,
  ShieldCheck,
  Terminal,
  TrendingUp,
} from "lucide-react";
import { McpPhoneDemo } from "@/components/McpPhoneDemo";

const MCP_URL = "https://sentinelgraph-mcp.joshuatochinwachi.online/mcp";

const SECTIONS = [
  { id: "intro", label: "What is SentinelGraph", icon: BookOpen },
  { id: "how-it-works", label: "How It Works", icon: Layers },
  { id: "dashboard", label: "Dashboard & Wallet Guide", icon: BarChart2 },
  { id: "metrics", label: "Every Metric Explained", icon: TrendingUp },
  { id: "terminology", label: "Key Terminology (OFAC, EOA)", icon: BookOpen },
  { id: "rules", label: "Risk Rules (R-01 to R-08)", icon: ShieldCheck },
  { id: "mcp", label: "Connect & Use MCP", icon: Bot },
  { id: "ai-intel", label: "Grounded AI Investigator", icon: Cpu },
  { id: "pipeline", label: "Data Pipeline & 6h Refresh", icon: Database },
  { id: "api-ref", label: "REST API Reference", icon: Terminal },
  { id: "faq", label: "FAQ", icon: HelpCircle },
];

function Callout({
  type = "info",
  title,
  children,
}: {
  type?: "info" | "tip" | "warning";
  title?: string;
  children: React.ReactNode;
}) {
  const styles = {
    info: {
      bg: "rgba(99,179,237,0.06)",
      border: "rgba(99,179,237,0.22)",
      color: "#63b3ed",
    },
    tip: {
      bg: "rgba(0,255,136,0.06)",
      border: "rgba(0,255,136,0.22)",
      color: "#00ff88",
    },
    warning: {
      bg: "rgba(246,173,85,0.06)",
      border: "rgba(246,173,85,0.22)",
      color: "#f6ad55",
    },
  }[type];

  return (
    <div
      className="rounded-xl p-4 my-3"
      style={{ background: styles.bg, border: `1px solid ${styles.border}` }}
    >
      {title && (
        <div
          className="text-[11px] font-bold uppercase tracking-wider mb-1.5 font-mono"
          style={{ color: styles.color }}
        >
          {title}
        </div>
      )}
      <div className="text-xs leading-relaxed text-white/80">{children}</div>
    </div>
  );
}

function ExpandableMetric({
  label,
  abbr,
  example,
  description,
  detail,
}: {
  label: string;
  abbr: string;
  example: string;
  description: string;
  detail: string;
}) {
  const [open, setOpen] = useState(false);
  return (
    <div
      onClick={() => setOpen((v) => !v)}
      className="glass-panel glass-panel-hover rounded-xl overflow-hidden cursor-pointer"
    >
      <div className="flex items-center justify-between px-4 sm:px-5 py-3.5 gap-3">
        <div className="min-w-0">
          <div className="text-sm font-semibold text-white flex flex-wrap items-center gap-2">
            {label}
            <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-[#00ff88]/10 text-[#00ff88] border border-[#00ff88]/25">
              {abbr}
            </span>
          </div>
          <div className="text-[11px] font-mono text-sg-muted mt-0.5">
            Example: <span className="text-[#00ff88]">{example}</span>
          </div>
        </div>
        <ChevronDown
          className={`w-4 h-4 text-sg-muted shrink-0 transition-transform duration-200 ${
            open ? "rotate-180" : ""
          }`}
        />
      </div>

      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <div className="px-4 sm:px-5 pb-4 pt-3 border-t border-white/[0.06] space-y-2">
              <p className="text-xs leading-relaxed text-white/85">{description}</p>
              <p className="text-[11px] leading-relaxed text-sg-muted">{detail}</p>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

function CopyBox({ value }: { value: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <div className="flex items-center justify-between gap-2 bg-[#050505] border border-white/[0.08] rounded-xl px-3.5 py-2.5">
      <pre className="text-[11px] font-mono text-[#00ff88] overflow-x-auto whitespace-pre-wrap break-all">
        {value}
      </pre>
      <button
        type="button"
        onClick={() => {
          navigator.clipboard.writeText(value);
          setCopied(true);
          setTimeout(() => setCopied(false), 1600);
        }}
        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-white/[0.07] hover:bg-white/[0.14] text-[11px] text-white shrink-0"
      >
        {copied ? (
          <>
            <Check className="w-3 h-3 text-[#00ff88]" /> Copied
          </>
        ) : (
          <>
            <Copy className="w-3 h-3" /> Copy
          </>
        )}
      </button>
    </div>
  );
}

export default function DocsPage() {
  const [active, setActive] = useState("intro");

  const scrollTo = (id: string) => {
    setActive(id);
    const el = document.getElementById(id);
    if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          href="/watchlist"
          className="inline-flex items-center gap-1.5 text-xs text-sg-muted hover:text-white"
        >
          <ArrowLeft className="w-3.5 h-3.5" /> Back to Watchlist
        </Link>
        <button
          type="button"
          onClick={() => scrollTo("mcp")}
          className="inline-flex items-center gap-1.5 text-xs font-mono text-[#00ff88] hover:underline"
        >
          Connect External AI via MCP <ExternalLink className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* Mobile Section Pills */}
      <div className="lg:hidden flex gap-1.5 overflow-x-auto scrollbar-hide pb-1">
        {SECTIONS.map((s) => (
          <button
            key={s.id}
            type="button"
            onClick={() => scrollTo(s.id)}
            className={`px-3 py-1.5 rounded-full text-xs font-mono whitespace-nowrap border ${
              active === s.id
                ? "bg-[#00ff88]/15 border-[#00ff88]/40 text-[#00ff88]"
                : "glass-panel text-white/65"
            }`}
          >
            {s.label}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Sticky Sidebar */}
        <aside className="hidden lg:block lg:col-span-3 sticky top-24 glass-panel rounded-2xl p-4 space-y-1">
          <div className="text-[10px] font-mono uppercase tracking-widest text-sg-muted px-2.5 pb-2">
            Documentation
          </div>
          {SECTIONS.map((s) => {
            const Icon = s.icon;
            return (
              <button
                key={s.id}
                type="button"
                onClick={() => scrollTo(s.id)}
                className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-xs text-left transition-colors ${
                  active === s.id
                    ? "bg-[#00ff88]/10 text-[#00ff88] border border-[#00ff88]/25"
                    : "text-white/65 hover:text-white hover:bg-white/[0.04] border border-transparent"
                }`}
              >
                <Icon className="w-3.5 h-3.5 shrink-0" />
                <span>{s.label}</span>
              </button>
            );
          })}
        </aside>

        {/* Main Content */}
        <div className="lg:col-span-9 space-y-8">
          <section id="intro" className="glass-panel rounded-2xl p-6 space-y-4">
            <h1 className="text-2xl sm:text-3xl font-semibold text-white tracking-tight">
              What is SentinelGraph?
            </h1>
            <p className="text-sm leading-relaxed text-white/80">
              SentinelGraph is a read-only Ethereum mainnet wallet intelligence platform. It turns
              raw blockchain transactions and official U.S. Treasury sanctions lists (OFAC SDN) into
              clear, auditable behavioural profiles, deterministic review-priority scores, and
              grounded AI explanations.
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-1">
              {[
                {
                  t: "100% Real Mainnet Data",
                  d: "Every transaction and sanctions match comes from Etherscan V2 and official OFAC SDN XML.",
                },
                {
                  t: "Evidence-First Scoring",
                  d: "Every rule finding links directly to exact tx_hash rows and Etherscan URLs.",
                },
                {
                  t: "Zero-Hallucination AI",
                  d: "Both our in-app AI and external MCP clients read only verified backend outputs.",
                },
              ].map((b) => (
                <div
                  key={b.t}
                  className="p-3.5 rounded-xl bg-white/[0.03] border border-white/[0.07] space-y-1"
                >
                  <div className="text-xs font-semibold text-[#00ff88]">{b.t}</div>
                  <p className="text-[11px] text-sg-muted leading-relaxed">{b.d}</p>
                </div>
              ))}
            </div>
          </section>

          <section id="how-it-works" className="glass-panel rounded-2xl p-6 space-y-4">
            <h2 className="text-xl font-semibold text-white">How It Works (4-Stage Pipeline)</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {[
                {
                  step: "01. Extract (Raw)",
                  body: "Etherscan V2 fetches normal transactions, internal transfers, and ERC-20 token transfers. OFAC SDN XML provides official sanctioned EVM addresses.",
                },
                {
                  step: "02. Normalize & dbt Marts",
                  body: "Every transfer is normalized into PostgreSQL core tables and transformed by dbt into daily/hourly activity and counterparty graph marts.",
                },
                {
                  step: "03. Deterministic Scoring",
                  body: "8 transparent rules (R-01 to R-08) evaluate the wallet window and produce a reproducible 0–100 score with row-level evidence.",
                },
                {
                  step: "04. REST, MCP & Grounded AI",
                  body: "Intelligence is served to this Next.js UI, external AI clients via MCP Streamable HTTP, and the built-in AI Investigator with grounding checks.",
                },
              ].map((c) => (
                <div
                  key={c.step}
                  className="p-4 rounded-xl bg-white/[0.03] border border-white/[0.07] space-y-1.5"
                >
                  <div className="text-xs font-mono font-semibold text-[#00ff88]">{c.step}</div>
                  <p className="text-xs text-sg-muted leading-relaxed">{c.body}</p>
                </div>
              ))}
            </div>
          </section>

          <section id="dashboard" className="glass-panel rounded-2xl p-6 space-y-3">
            <h2 className="text-xl font-semibold text-white">Dashboard &amp; Wallet Guide</h2>
            <ul className="space-y-2.5 text-xs text-white/80 leading-relaxed list-disc pl-5">
              <li>
                <strong>Watchlist (/):</strong> Displays all covered Ethereum addresses from the
                shared PostgreSQL database — starting with the 12-address curated benchmark baseline
                (OFAC-sanctioned addresses, major DeFi routers, and benign public controls refreshed
                every 1 hour) plus{" "}
                <span className="text-white font-medium">
                  any Ethereum EOA or smart-contract address searched and ingested by users
                </span>
                . Any newly ingested <code className="text-[#00ff88]">0x...</code> address is
                persisted and scored over the rolling 90-day window and immediately appears in the
                Watchlist table for all visitors.
              </li>
              <li>
                <strong>Wallet Detail (/wallet/[address]):</strong> Switch between{" "}
                <span className="text-white font-medium">30d, 90d, and 180d</span> windows across
                Overview charts (dense 30/90/180-bar Daily Activity + 24h UTC distribution),
                Findings + Etherscan evidence links, Relationships (6-column Top Counterparties,
                1-hop / 2-hop Observed Graph Edges, and Jaccard overlap), and Transactions. Unseen
                addresses automatically show a real-time ingestion progress bar with ETA.
              </li>
              <li>
                <strong>Investigate AI (/investigate):</strong> Ask questions in plain English with
                multi-turn session memory, pre-filled prompts from any wallet page, 6 starter
                prompts, live Tool Trace inspection, and a Grounded verification badge.
              </li>
              <li>
                <strong>System Status (/status):</strong> View live covered wallet count, core
                transactions, OFAC snapshot date, ruleset SHA-256, and Data Quality checks.
              </li>
            </ul>
          </section>

          <section id="metrics" className="space-y-3">
            <h2 className="text-xl font-semibold text-white">Every Metric &amp; Status Explained</h2>
            <p className="text-xs text-sg-muted">Click any card below to expand full details.</p>
            <div className="space-y-2.5">
              <ExpandableMetric
                label="Kind / Class"
                abbr="User Wallet · Smart Contract · Unclassified"
                example="Smart Contract · High-Volume Router"
                description="Identifies whether an address is a personal User Wallet (EOA), a Smart Contract, or Unclassified (0 recent transactions / not yet probed)."
                detail="High-Volume Router flags major DEX routers (like Uniswap or Lido) so they are excluded as bridge hubs in multi-hop graph scoring."
              />
              <ExpandableMetric
                label="Review Priority & Score"
                abbr="0–100 · BAND"
                example="Priority: Low (4.50)"
                description="Deterministic sum of triggered rules R-01..R-08: Priority: Low (0–19), Priority: Moderate (20–44), Priority: Elevated (45–69), Priority: High (70–100)."
                detail="N/A with Limited Activity means the wallet had fewer than 5 movements in the 90-day window. SentinelGraph never guesses a score."
              />
              <ExpandableMetric
                label="Coverage Status"
                abbr="Complete · Capped · Partial · Pending"
                example="Complete"
                description="Complete means all transactions in the block window were fetched. Capped means the feed was intentionally bounded for high-volume infrastructure."
                detail="Partial indicates an incomplete feed or rate-limit interruption that will be retried on the next 1-hour refresh; Pending means not yet ingested."
              />
              <ExpandableMetric
                label="Evidence Kind"
                abbr="OBSERVED vs INFERRED"
                example="OBSERVED"
                description="OBSERVED marks direct on-chain transactions and official OFAC SDN matches. INFERRED marks multi-hop graph paths or connected groups."
                detail="Separating observed proof from inferred relationships prevents false-positive transitive guilt."
              />
              <ExpandableMetric
                label="Burstiness (CV)"
                abbr="M-13 · TIMING"
                example="1.84"
                description="Coefficient of variation of inter-transaction intervals. Higher values indicate clustered bursts of rapid transactions."
                detail="Used alongside minimum transaction thresholds in rule R-02 to distinguish sustained automation from isolated transfers."
              />
            </div>
          </section>

          <section id="terminology" className="glass-panel rounded-2xl p-6 space-y-4">
            <h2 className="text-xl font-semibold text-white">
              Key Blockchain &amp; Compliance Terminology
            </h2>
            <p className="text-xs text-sg-muted leading-relaxed">
              Clear definitions of the domain terms used across the Watchlist, Wallet Reports, and
              Risk Engine.
            </p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {[
                {
                  term: "OFAC & Sanctioned Addresses",
                  body: "OFAC (Office of Foreign Assets Control) is a U.S. Treasury agency that publishes the official SDN (Specially Designated Nationals) sanctions list, which includes specific Ethereum addresses tied to sanctioned entities or mixers. SentinelGraph automatically ingests this official XML feed so rule R-04 can flag direct interactions.",
                },
                {
                  term: "EOA vs. Contract",
                  body: "An EOA (Externally Owned Account) is a standard user wallet controlled by a private key (such as MetaMask). A Contract is autonomous smart-contract code deployed on Ethereum (such as a DEX router, token contract, or multi-sig).",
                },
                {
                  term: "Control Wallets (Calibration Benchmarks)",
                  body: "Known, benign public addresses (such as Vitalik Buterin's public address 0xd8da...6045) included in the benchmark watchlist to verify that active, legitimate wallets receive low scores rather than false-positive high-risk alerts.",
                },
                {
                  term: "HIGH_VOLUME_ENTITY (Infrastructure)",
                  body: "Major public protocols and routers (such as Uniswap or Lido) used by thousands of unrelated users. SentinelGraph tags them so they are intentionally capped (TRUNCATED) and excluded as bridge hubs during multi-hop graph analysis.",
                },
                {
                  term: "OBSERVED vs. INFERRED Evidence",
                  body: "OBSERVED marks direct, immutable facts on Ethereum (e.g., an exact tx_hash transfer or active OFAC SDN match). INFERRED marks multi-hop graph paths or connected clusters. Separating them prevents analysts from treating indirect proximity as direct proof.",
                },
                {
                  term: "INSUFFICIENT_DATA (—)",
                  body: "Displayed when a wallet has fewer than 10 movements in the selected window or is a capped infrastructure contract. SentinelGraph never fabricates or guesses a score when recent evidence is sparse.",
                },
              ].map((item) => (
                <div
                  key={item.term}
                  className="p-4 rounded-xl bg-white/[0.03] border border-white/[0.07] space-y-1.5"
                >
                  <div className="text-xs font-semibold text-[#00ff88]">{item.term}</div>
                  <p className="text-xs text-white/80 leading-relaxed">{item.body}</p>
                </div>
              ))}
            </div>
          </section>

          <section id="rules" className="glass-panel rounded-2xl p-6 space-y-4">
            <h2 className="text-xl font-semibold text-white">Risk Rules (R-01 to R-08)</h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-white/[0.08] text-white/55">
                  <tr>
                    <th className="py-2 pr-3">Rule</th>
                    <th className="py-2 pr-3">Indicator</th>
                    <th className="py-2 pr-3">Evidence</th>
                    <th className="py-2 text-right">Max Pts</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/[0.06]">
                  {[
                    ["R-01", "Newly Active / Low-Age High-Value", "OBSERVED", "12"],
                    ["R-02", "High-Frequency Burst Activity", "OBSERVED", "15"],
                    ["R-03", "Large Value Transfer Outlier", "OBSERVED", "15"],
                    ["R-04", "Direct Sanctioned Counterparty Touch (OFAC)", "OBSERVED", "45"],
                    ["R-05", "Indirect (2-Hop) Sanctioned Exposure", "INFERRED", "25"],
                    ["R-06", "Rapid Pass-Through / Forwarding", "OBSERVED", "20"],
                    ["R-07", "High Fan-Out / Fan-In Concentration", "OBSERVED", "15"],
                    ["R-08", "Novel Counterparty Spike", "OBSERVED", "12"],
                  ].map(([id, name, ev, pts]) => (
                    <tr key={id}>
                      <td className="py-2 pr-3 font-mono text-[#00ff88] font-semibold">{id}</td>
                      <td className="py-2 pr-3 text-white/90">{name}</td>
                      <td className="py-2 pr-3 font-mono text-sg-muted">{ev}</td>
                      <td className="py-2 text-right font-mono text-white">{pts}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section id="mcp" className="glass-panel rounded-2xl p-6 space-y-5">
            <div>
              <h2 className="text-xl font-semibold text-white">
                How to Connect &amp; Use SentinelGraph MCP
              </h2>
              <p className="mt-1.5 text-xs leading-relaxed text-white/80">
                SentinelGraph runs a live <strong>Model Context Protocol (MCP 2026-07-28)</strong>{" "}
                server over Streamable HTTP. Any compatible AI client (Claude, Cursor, Antigravity,
                or custom agents) can connect and call SentinelGraph&apos;s deterministic tools
                directly.
              </p>
            </div>

            <div className="space-y-1.5">
              <div className="text-[11px] font-mono uppercase tracking-wider text-sg-muted">
                Remote MCP Server URL
              </div>
              <CopyBox value={MCP_URL} />
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="p-4 rounded-xl bg-white/[0.03] border border-white/[0.08] space-y-2">
                <div className="text-xs font-semibold text-[#00ff88]">
                  Option A: Connect in Claude (Web / Mobile)
                </div>
                <ol className="text-xs text-white/80 space-y-1.5 list-decimal pl-4 leading-relaxed">
                  <li>
                    Open <strong>claude.ai → Settings → Connectors</strong>.
                  </li>
                  <li>
                    Click <strong>Add custom connector</strong>.
                  </li>
                  <li>
                    Enter Name: <code className="text-[#00ff88]">SentinelGraph</code> and paste the
                    MCP URL above (no custom port).
                  </li>
                  <li>
                    Start a new chat, click the <strong>+</strong> button →{" "}
                    <strong>Connectors</strong>, and toggle <strong>SentinelGraph</strong> on.
                  </li>
                  <li>
                    Ask: <em>&ldquo;Use SentinelGraph to check the risk score of 0xd8da6bf26964af9d7eed9e03e53415d37aa96045.&rdquo;</em>
                  </li>
                </ol>
              </div>

              <div className="p-4 rounded-xl bg-white/[0.03] border border-white/[0.08] space-y-2">
                <div className="text-xs font-semibold text-[#00ff88]">
                  Option B: Cursor / Claude Desktop JSON
                </div>
                <p className="text-[11px] text-sg-muted">
                  Add to your MCP config file:
                </p>
                <CopyBox
                  value={`{
  "mcpServers": {
    "sentinelgraph": {
      "url": "${MCP_URL}"
    }
  }
}`}
                />
              </div>
            </div>

            <McpPhoneDemo />

            <div className="space-y-2">
              <div className="text-xs font-semibold text-white">
                Available Capabilities (16 Tools · 8 Resources · 4 Prompts)
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-[11px] font-mono">
                {[
                  "list_watchlist_wallets",
                  "get_wallet_profile",
                  "get_wallet_risk_score",
                  "detect_suspicious_transactions",
                  "explain_wallet_risk_factors",
                  "identify_high_risk_interactions",
                  "get_wallet_relationships",
                  "get_wallet_counterparties",
                  "get_common_counterparties",
                  "get_wallet_transactions",
                  "find_connection_paths",
                  "request_wallet_ingestion",
                  "get_job_status",
                  "get_data_status",
                  "get_data_quality_checks",
                  "get_ruleset_and_rules",
                ].map((tool) => (
                  <div
                    key={tool}
                    className="px-3 py-2 rounded-lg bg-white/[0.03] border border-white/[0.07] text-[#00ff88]"
                  >
                    {tool}
                  </div>
                ))}
              </div>
            </div>
          </section>

          <section id="ai-intel" className="glass-panel rounded-2xl p-6 space-y-3">
            <h2 className="text-xl font-semibold text-white">Grounded AI &amp; Neutral Language</h2>
            <p className="text-xs leading-relaxed text-white/80">
              The built-in AI Investigator cascades across Groq, Gemini, and OpenRouter. After
              generating an answer, a deterministic post-processor checks every{" "}
              <code className="text-[#00ff88]">0x</code> transaction hash and address against the
              turn&apos;s actual tool results and displays{" "}
              <span className="text-[#00ff88] font-mono">Grounded · Ungrounded: 0</span>.
            </p>
            <Callout type="info" title="Neutral Language Policy">
              SentinelGraph never calls an address &ldquo;criminal&rdquo; or &ldquo;malicious&rdquo;.
              It reports patterns consistent with specific rules that warrant analyst review.
            </Callout>
          </section>

          <section id="pipeline" className="glass-panel rounded-2xl p-6 space-y-3">
            <h2 className="text-xl font-semibold text-white">
              Data Pipeline &amp; 1-Hour Auto-Refresh
            </h2>
            <p className="text-xs leading-relaxed text-white/80">
              The backend runs an automatic background scheduler every{" "}
              <strong className="text-[#00ff88]">1 hour</strong> (and on startup when existing
              coverage is older than 1 hour) to check U.S. Treasury&apos;s live{" "}
              <code className="text-[#00ff88]">SDN_ADVANCED.XML</code> for OFAC updates,
              incrementally sync the 12-address curated benchmark baseline from Etherscan V2,
              normalize transfers, run the Data Quality suite (DQ-01..DQ-12), and refresh
              deterministic risk scores. User-searched addresses are ingested on demand and
              persisted to the shared watchlist.
            </p>
          </section>

          <section id="api-ref" className="glass-panel rounded-2xl p-6 space-y-3">
            <h2 className="text-xl font-semibold text-white">Core REST API Endpoints</h2>
            <div className="space-y-2 font-mono text-xs">
              {[
                ["GET /api/v1/wallets", "List covered/watchlist wallets with scores and coverage"],
                ["GET /api/v1/wallets/{address}", "Wallet summary, risk findings, and profile metrics"],
                ["GET /api/v1/wallets/{address}/relationships", "1–3 hop ego graph (OBSERVED + INFERRED)"],
                ["POST /api/v1/wallets/{address}/ingestion", "Queue async on-demand Etherscan ingestion"],
                ["POST /api/v1/chat", "Grounded multi-provider AI investigator turn"],
                ["GET /api/v1/status", "Freshness, core tx count, and OFAC label snapshots"],
              ].map(([ep, desc]) => (
                <div
                  key={ep}
                  className="flex flex-col sm:flex-row sm:items-center justify-between gap-1 p-2.5 rounded-xl bg-white/[0.03] border border-white/[0.06]"
                >
                  <span className="text-[#00ff88]">{ep}</span>
                  <span className="text-sg-muted font-sans">{desc}</span>
                </div>
              ))}
            </div>
          </section>

          <section id="faq" className="glass-panel rounded-2xl p-6 space-y-3">
            <h2 className="text-xl font-semibold text-white">Frequently Asked Questions</h2>
            <div className="space-y-3 text-xs">
              <div>
                <div className="font-semibold text-white">
                  Why do some OFAC wallets show Limited Activity (N/A)?
                </div>
                <p className="text-sg-muted mt-0.5 leading-relaxed">
                  Because SentinelGraph only uses real Ethereum mainnet data. Historical sanctioned
                  addresses with fewer than 5 movements in the selected window are honestly marked
                  Limited Activity (N/A) instead of inventing a synthetic score.
                </p>
              </div>
              <div>
                <div className="font-semibold text-white">Can SentinelGraph move funds?</div>
                <p className="text-sg-muted mt-0.5 leading-relaxed">
                  No. SentinelGraph is 100% read-only with zero private keys or transaction-signing
                  capabilities.
                </p>
              </div>
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}
