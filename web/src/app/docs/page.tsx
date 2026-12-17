"use client";

import React, { useState } from "react";
import Link from "next/link";
import { motion, AnimatePresence } from "framer-motion";
import {
  ArrowLeft,
  BarChart2,
  BookOpen,
  Bot,
  ChevronDown,
  Cpu,
  Database,
  ExternalLink,
  HelpCircle,
  Layers,
  ShieldCheck,
  Terminal,
  TrendingUp,
} from "lucide-react";

const SECTIONS = [
  { id: "intro", label: "What is SentinelGraph", icon: BookOpen },
  { id: "how-it-works", label: "How It Works", icon: Layers },
  { id: "dashboard", label: "Dashboard Guide", icon: BarChart2 },
  { id: "metrics", label: "Every Metric Explained", icon: TrendingUp },
  { id: "ai-intel", label: "Grounded AI & Scoring", icon: Cpu },
  { id: "mcp", label: "MCP Server", icon: Bot },
  { id: "pipeline", label: "Data Pipeline & Refresh", icon: Database },
  { id: "api-ref", label: "API Reference", icon: Terminal },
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
      className="rounded-xl p-4 my-4"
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
      <div className="text-xs leading-relaxed text-white/75">{children}</div>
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
        <Link href="/" className="inline-flex items-center gap-1.5 text-xs text-sg-muted hover:text-white">
          <ArrowLeft className="w-3.5 h-3.5" /> Back to Watchlist
        </Link>
        <a
          href="https://sentinelgraph-api.joshuatochinwachi.online/docs"
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1.5 text-xs font-mono text-[#00ff88] hover:underline"
        >
          Interactive Swagger API Docs <ExternalLink className="w-3.5 h-3.5" />
        </a>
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
        <div className="lg:col-span-9 space-y-10">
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
            <Callout type="tip" title="Plain-English Guarantee">
              Unlike black-box risk scores or generic chatbots, SentinelGraph never invents balances,
              dates, or transaction hashes. Every finding points directly to the real Etherscan
              transaction hash that caused it—or honestly reports{" "}
              <code className="text-[#00ff88]">INSUFFICIENT_DATA</code> when a wallet had no recent
              activity.
            </Callout>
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
                  body: "Intelligence is served to this Next.js UI, external AI clients via MCP (2026-07-28), and the built-in AI Investigator with grounding checks.",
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
            <ul className="space-y-2 text-xs text-white/80 leading-relaxed list-disc pl-5">
              <li>
                <strong>Watchlist (/):</strong> Browse monitored Ethereum addresses, filter by
                review priority band, or paste any <code className="text-[#00ff88]">0x...</code>{" "}
                address to inspect or queue on-demand ingestion.
              </li>
              <li>
                <strong>Wallet Detail (/wallet/[address]):</strong> Switch between 30d, 90d, and
                180d windows across Overview charts, Findings + Etherscan evidence links,
                Relationships (counterparty overlap &amp; ego graph), and Transactions.
              </li>
              <li>
                <strong>Investigate AI (/investigate):</strong> Ask questions in plain English,
                watch live tool calls in the Tool Trace panel, and verify every cited hash with the
                Grounded badge.
              </li>
            </ul>
          </section>

          <section id="metrics" className="space-y-3">
            <h2 className="text-xl font-semibold text-white">Every Metric &amp; Status Explained</h2>
            <p className="text-xs text-sg-muted">Click any card below to expand full details.</p>
            <div className="space-y-2.5">
              <ExpandableMetric
                label="Kind / Class"
                abbr="EOA · CONTRACT · UNKNOWN"
                example="CONTRACT · HIGH_VOLUME_ENTITY"
                description="Identifies whether an address is an externally owned wallet (EOA), a smart contract, or UNKNOWN (0 recent transactions / not yet probed)."
                detail="HIGH_VOLUME_ENTITY flags major DEX routers (like Uniswap or Lido) so they are excluded as bridge hubs in multi-hop graph scoring."
              />
              <ExpandableMetric
                label="Review Priority & Score"
                abbr="0–100 · BAND"
                example="Review priority: Low (4.50)"
                description="Deterministic sum of triggered rules R-01..R-08: LOW (0–19), MODERATE (20–44), ELEVATED (45–69), HIGH (70–100)."
                detail="A dash (—) with INSUFFICIENT_DATA means the wallet had too few movements in the ingested window. SentinelGraph never guesses a score."
              />
              <ExpandableMetric
                label="Coverage Status"
                abbr="COMPLETE · TRUNCATED · PARTIAL"
                example="COMPLETE"
                description="COMPLETE means all transactions in the block window were fetched. TRUNCATED means the feed was intentionally capped for high-volume infrastructure."
                detail="PARTIAL indicates an incomplete feed or rate-limit interruption that will be retried on the next 6-hour refresh."
              />
              <ExpandableMetric
                label="Evidence Kind"
                abbr="OBSERVED vs INFERRED"
                example="OBSERVED"
                description="OBSERVED marks direct on-chain transactions and official OFAC SDN matches. INFERRED marks multi-hop graph paths or connected groups."
                detail="Separating observed proof from inferred relationships is a core compliance and analyst-safety requirement."
              />
            </div>
          </section>

          <section id="ai-intel" className="glass-panel rounded-2xl p-6 space-y-3">
            <h2 className="text-xl font-semibold text-white">Grounded AI &amp; Neutral Language</h2>
            <p className="text-xs leading-relaxed text-white/80">
              The AI Investigator cascades across Groq, Gemini, and OpenRouter. After generating an
              answer, a deterministic post-processor checks every <code className="text-[#00ff88]">0x</code>{" "}
              transaction hash and address against the turn&apos;s actual tool results and displays{" "}
              <span className="text-[#00ff88] font-mono">Grounded · Ungrounded: 0</span>.
            </p>
            <Callout type="info" title="Neutral Language Policy">
              SentinelGraph never calls an address &ldquo;criminal&rdquo; or &ldquo;malicious&rdquo;.
              It reports patterns consistent with specific rules that warrant analyst review.
            </Callout>
          </section>

          <section id="mcp" className="glass-panel rounded-2xl p-6 space-y-3">
            <h2 className="text-xl font-semibold text-white">
              Model Context Protocol (MCP 2026-07-28)
            </h2>
            <p className="text-xs leading-relaxed text-white/80">
              External AI assistants (Claude Connectors, Cursor, Antigravity) can connect directly to
              SentinelGraph&apos;s remote Streamable HTTP server:
            </p>
            <div className="p-3 rounded-xl bg-[#050505] border border-white/[0.08] font-mono text-xs text-[#00ff88] break-all">
              https://sentinelgraph-mcp.joshuatochinwachi.online/mcp
            </div>
            <p className="text-xs text-sg-muted">
              Exposes <strong>11 tools</strong> (10 read-only + 1 budgeted ingestion),{" "}
              <strong>8 methodology/status/wallet resources</strong>, and{" "}
              <strong>4 investigation prompts</strong>.
            </p>
          </section>

          <section id="pipeline" className="glass-panel rounded-2xl p-6 space-y-3">
            <h2 className="text-xl font-semibold text-white">Data Pipeline &amp; 6-Hour Auto-Refresh</h2>
            <p className="text-xs leading-relaxed text-white/80">
              The Railway API runs an automatic background scheduler every{" "}
              <strong className="text-[#00ff88]">6 hours</strong> to incrementally sync the 12
              watchlist wallets from Etherscan V2, normalize transfers, run the Data Quality suite
              (DQ-01..DQ-12), and refresh deterministic risk scores.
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
                  Why do some OFAC wallets show INSUFFICIENT_DATA?
                </div>
                <p className="text-sg-muted mt-0.5">
                  Because SentinelGraph only uses real Ethereum mainnet data. Historical sanctioned
                  addresses with 0 transactions in the recent block window are honestly marked
                  INSUFFICIENT_DATA instead of inventing a synthetic score.
                </p>
              </div>
              <div>
                <div className="font-semibold text-white">Can SentinelGraph move funds?</div>
                <p className="text-sg-muted mt-0.5">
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
