"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AnimatePresence, motion } from "framer-motion";
import {
  Activity,
  ArrowRight,
  Bot,
  CheckCircle2,
  Database,
  FileSearch,
  GitBranch,
  Globe,
  Layers,
  Lock,
  Search,
  ShieldCheck,
  Sparkles,
  Terminal,
  Users,
  Zap,
} from "lucide-react";
import { api } from "@/lib/api";
import type { SystemStatus } from "@/lib/types";
import { SentinelLogo } from "@/components/ui";
import { Reveal } from "@/components/MotionPrimitives";

const SHOWCASE_MODES = [
  {
    id: "engine",
    label: "1. On-Chain Risk & Graph Engine",
    short: "Risk & Graph",
    icon: GitBranch,
  },
  {
    id: "ai",
    label: "2. Grounded Investigator AI",
    short: "AI Chat",
    icon: Bot,
  },
  {
    id: "mcp",
    label: "3. Remote MCP (Claude & Cursor)",
    short: "MCP Server",
    icon: Terminal,
  },
] as const;

type ShowcaseMode = (typeof SHOWCASE_MODES)[number]["id"];

export default function LandingPage() {
  const router = useRouter();
  const [addressInput, setAddressInput] = useState("");
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [activeMode, setActiveMode] = useState<ShowcaseMode>("engine");
  const [userPausedMode, setUserPausedMode] = useState(false);

  useEffect(() => {
    api
      .getSystemStatus()
      .then((res) => setStatus(res.data || null))
      .catch(() => {});
  }, []);

  // Auto-cycle the 3-tab showcase unless the user manually selects one
  useEffect(() => {
    if (userPausedMode) return;
    const order: ShowcaseMode[] = ["engine", "ai", "mcp"];
    const timer = setInterval(() => {
      setActiveMode((prev) => order[(order.indexOf(prev) + 1) % order.length]);
    }, 5200);
    return () => clearInterval(timer);
  }, [userPausedMode]);

  const onInspectSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const q = addressInput.trim();
    if (/^0x[a-fA-F0-9]{40}$/.test(q)) {
      router.push(`/wallet/${q.toLowerCase()}`);
    } else {
      router.push("/watchlist");
    }
  };

  const snap = status?.label_snapshots?.[0];
  const snapDate = snap?.published_at
    ? new Date(snap.published_at).toISOString().slice(0, 10)
    : "Live Sync";

  return (
    <div className="space-y-16 sm:space-y-24 pb-10">
      {/* ── 1. CINEMATIC HERO ────────────────────────────────────────────────── */}
      <section className="relative overflow-hidden rounded-3xl glass-panel px-5 py-10 sm:px-10 sm:py-16 lg:px-14 lg:py-20">
        {/* Animated Radar & On-Chain Graph SVG Backdrop */}
        <div className="pointer-events-none absolute inset-0 overflow-hidden opacity-45">
          <svg
            viewBox="0 0 1200 620"
            className="w-full h-full object-cover"
            fill="none"
            aria-hidden="true"
          >
            <defs>
              <radialGradient id="heroGlow" cx="50%" cy="45%" r="55%">
                <stop offset="0%" stopColor="#00ff88" stopOpacity="0.18" />
                <stop offset="100%" stopColor="#050505" stopOpacity="0" />
              </radialGradient>
            </defs>
            <rect width="1200" height="620" fill="url(#heroGlow)" />
            {/* Animated Orbital Rings */}
            <motion.circle
              cx="600"
              cy="310"
              r="180"
              stroke="#00ff88"
              strokeOpacity="0.12"
              strokeDasharray="6 10"
              animate={{ rotate: 360 }}
              transition={{ duration: 48, repeat: Infinity, ease: "linear" }}
              style={{ transformOrigin: "600px 310px" }}
            />
            <motion.circle
              cx="600"
              cy="310"
              r="300"
              stroke="#00ff88"
              strokeOpacity="0.08"
              strokeDasharray="4 14"
              animate={{ rotate: -360 }}
              transition={{ duration: 72, repeat: Infinity, ease: "linear" }}
              style={{ transformOrigin: "600px 310px" }}
            />
            {/* Animated Graph Edges */}
            {[
              "M 140 160 Q 370 110 600 310",
              "M 1060 170 Q 820 120 600 310",
              "M 190 480 Q 410 420 600 310",
              "M 1020 490 Q 800 410 600 310",
            ].map((d, i) => (
              <motion.path
                key={i}
                d={d}
                stroke="#00ff88"
                strokeWidth="1.5"
                strokeOpacity="0.28"
                strokeDasharray="8 8"
                animate={{ strokeDashoffset: [0, -32] }}
                transition={{ duration: 3 + i * 0.4, repeat: Infinity, ease: "linear" }}
              />
            ))}
            {/* Pulsing Network Nodes */}
            {[
              { cx: 140, cy: 160 },
              { cx: 1060, cy: 170 },
              { cx: 190, cy: 480 },
              { cx: 1020, cy: 490 },
            ].map((n, i) => (
              <motion.circle
                key={i}
                cx={n.cx}
                cy={n.cy}
                r="6"
                fill="#00ff88"
                animate={{ scale: [1, 1.45, 1], opacity: [0.45, 0.95, 0.45] }}
                transition={{ duration: 2.6, delay: i * 0.5, repeat: Infinity }}
              />
            ))}
          </svg>
        </div>

        <div className="relative z-10 max-w-4xl mx-auto text-center space-y-6">
          <motion.div
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
            className="flex flex-col items-center gap-3"
          >
            <motion.div
              animate={{
                boxShadow: [
                  "0 0 20px rgba(0,255,136,0.22)",
                  "0 0 42px rgba(0,255,136,0.45)",
                  "0 0 20px rgba(0,255,136,0.22)",
                ],
              }}
              transition={{ duration: 3, repeat: Infinity, ease: "easeInOut" }}
              className="rounded-2xl p-1"
            >
              <SentinelLogo className="w-14 h-14 sm:w-16 sm:h-16" />
            </motion.div>

            <div className="inline-flex items-center gap-2 px-3.5 py-1 rounded-full bg-[#00ff88]/10 border border-[#00ff88]/30 text-[#00ff88] text-[11px] font-mono">
              <Sparkles className="w-3.5 h-3.5" />
              REAL ETHEREUM MAINNET INTELLIGENCE · ZERO FABRICATED DATA
            </div>
          </motion.div>

          <motion.h1
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55, delay: 0.08 }}
            className="text-3xl sm:text-5xl lg:text-6xl font-bold tracking-tight text-white leading-[1.1]"
          >
            See the{" "}
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-[#00ff88] via-[#7bffbe] to-[#00c96b]">
              Truth Behind Every Wallet
            </span>{" "}
            Before You Transact
          </motion.h1>

          <motion.p
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55, delay: 0.16 }}
            className="text-sm sm:text-base text-white/75 max-w-2xl mx-auto leading-relaxed"
          >
            SentinelGraph turns confusing Ethereum blockchain transfers and U.S. Treasury sanctions
            lists into clear, verifiable risk scores, plain-English explanations, and clickable
            on-chain receipts — built for everyday crypto users, compliance analysts, and AI agents
            alike.
          </motion.p>

          {/* Instant Hero Search + Primary CTAs */}
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55, delay: 0.24 }}
            className="max-w-2xl mx-auto space-y-4 pt-2"
          >
            <form onSubmit={onInspectSubmit} className="flex flex-col sm:flex-row gap-2.5">
              <div className="relative flex-1">
                <Search className="w-4 h-4 text-sg-muted absolute left-4 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={addressInput}
                  onChange={(e) => setAddressInput(e.target.value)}
                  placeholder="Paste any 0x... Ethereum wallet or contract address"
                  className="w-full pl-11 pr-4 py-3.5 rounded-xl bg-[#050806]/90 border border-white/15 text-xs sm:text-sm font-mono text-white placeholder:text-white/40 focus:outline-none focus:border-[#00ff88]/60 transition-colors"
                />
              </div>
              <button
                type="submit"
                className="inline-flex items-center justify-center gap-2 px-6 py-3.5 rounded-xl bg-[#00ff88] text-[#050505] text-xs sm:text-sm font-semibold hover:bg-[#00e077] transition-all shadow-[0_0_26px_rgba(0,255,136,0.3)] shrink-0"
              >
                {/^0x[a-fA-F0-9]{40}$/.test(addressInput.trim())
                  ? "Inspect Address"
                  : "Launch Watchlist"}
                <ArrowRight className="w-4 h-4" />
              </button>
            </form>

            <div className="flex flex-wrap items-center justify-center gap-2.5 text-xs">
              <Link
                href="/watchlist"
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl glass-panel glass-panel-hover text-white font-medium"
              >
                <Activity className="w-3.5 h-3.5 text-[#00ff88]" />
                Open Watchlist &amp; Coverage
              </Link>
              <Link
                href="/investigate"
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl glass-panel glass-panel-hover text-white font-medium"
              >
                <Bot className="w-3.5 h-3.5 text-[#00ff88]" />
                Ask Investigator AI
              </Link>
              <Link
                href="/docs#mcp"
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl glass-panel glass-panel-hover text-[#00ff88] font-medium"
              >
                <Terminal className="w-3.5 h-3.5" />
                Connect Claude / MCP
              </Link>
            </div>
          </motion.div>

          {/* Live Production Telemetry Strip */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 0.6, delay: 0.35 }}
            className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 pt-4 border-t border-white/[0.08] text-left"
          >
            {[
              {
                label: "Covered Wallets",
                val: status?.watched_or_covered_wallets ?? "16+",
                sub: "Baseline + live searches",
              },
              {
                label: "Indexed Movements",
                val: status?.core_transactions ? status.core_transactions.toLocaleString() : "14,000+",
                sub: "ETH, internal & ERC-20",
              },
              {
                label: "OFAC SDN Snapshot",
                val: snapDate,
                sub: `${snap?.record_count ?? 127} sanctioned EVM addrs`,
              },
              {
                label: "Auto-Refresh Cadence",
                val: "Every 1h",
                sub: "Live Treasury + Etherscan",
              },
            ].map((item) => (
              <div
                key={item.label}
                className="p-3 rounded-xl bg-white/[0.03] border border-white/[0.07]"
              >
                <div className="text-[10px] font-mono uppercase tracking-wider text-sg-muted">
                  {item.label}
                </div>
                <div className="text-lg font-mono font-bold text-white mt-0.5">{item.val}</div>
                <div className="text-[10px] text-white/50 truncate">{item.sub}</div>
              </div>
            ))}
          </motion.div>
        </div>
      </section>

      {/* ── 2. INTERACTIVE 3-MODE LIVE SHOWCASE ──────────────────────────────── */}
      <Reveal className="space-y-5">
        <div className="text-center max-w-2xl mx-auto space-y-2">
          <div className="text-[11px] font-mono uppercase tracking-widest text-[#00ff88]">
            One Platform · Three Ways to Investigate
          </div>
          <h2 className="text-2xl sm:text-3xl font-semibold text-white tracking-tight">
            From Raw Blockchain Hex to Auditable Proof
          </h2>
          <p className="text-xs sm:text-sm text-sg-muted">
            Click any stage below to preview how SentinelGraph scores wallets, answers questions
            without hallucinations, and plugs directly into Claude or ChatGPT.
          </p>
        </div>

        {/* Mode Switcher Pills */}
        <div className="flex flex-wrap justify-center gap-2">
          {SHOWCASE_MODES.map((m) => {
            const Icon = m.icon;
            const active = activeMode === m.id;
            return (
              <button
                key={m.id}
                type="button"
                onClick={() => {
                  setUserPausedMode(true);
                  setActiveMode(m.id);
                }}
                className={`inline-flex items-center gap-2 px-4 py-2.5 rounded-xl text-xs font-medium border transition-all ${
                  active
                    ? "bg-[#00ff88]/15 border-[#00ff88]/50 text-[#00ff88] shadow-[0_0_20px_rgba(0,255,136,0.15)]"
                    : "glass-panel text-white/70 hover:text-white"
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                <span className="hidden sm:inline">{m.label}</span>
                <span className="sm:hidden">{m.short}</span>
              </button>
            );
          })}
        </div>

        {/* Animated Stage Card */}
        <div className="glass-panel rounded-3xl p-5 sm:p-8 min-h-[300px] flex items-center">
          <AnimatePresence mode="wait">
            {activeMode === "engine" && (
              <motion.div
                key="engine"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                transition={{ duration: 0.25 }}
                className="w-full grid grid-cols-1 lg:grid-cols-4 gap-4 items-center"
              >
                {[
                  {
                    step: "01. Extract",
                    title: "Etherscan V2 + OFAC",
                    desc: "Fetches normal ETH, internal calls, ERC-20 tokens, and live U.S. Treasury SDN XML.",
                    tag: "Rate-Limited & Resumable",
                  },
                  {
                    step: "02. Transform",
                    title: "Normalize & dbt Marts",
                    desc: "Validates 0x hashes, quarantines bad records, and builds daily/hourly activity marts.",
                    tag: "12 Automated DQ Checks",
                  },
                  {
                    step: "03. Score",
                    title: "Rules R-01 to R-08",
                    desc: "Detects bursts, rapid pass-through, fan-out, and OFAC touches with DeFi hub exclusion.",
                    tag: "0–100 Deterministic",
                  },
                  {
                    step: "04. Verify",
                    title: "Clickable Etherscan Proof",
                    desc: "Separates OBSERVED transfers from INFERRED 2-hop paths with exact tx_hash receipts.",
                    tag: "Zero Guesswork",
                  },
                ].map((c, idx) => (
                  <motion.div
                    key={c.step}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: idx * 0.08 }}
                    className="p-4 rounded-2xl bg-white/[0.03] border border-white/[0.08] space-y-2 h-full"
                  >
                    <div className="text-[11px] font-mono font-bold text-[#00ff88]">{c.step}</div>
                    <div className="text-sm font-semibold text-white">{c.title}</div>
                    <p className="text-xs text-sg-muted leading-relaxed">{c.desc}</p>
                    <span className="inline-block text-[10px] font-mono px-2 py-0.5 rounded-full bg-[#00ff88]/10 border border-[#00ff88]/25 text-[#00ff88]">
                      {c.tag}
                    </span>
                  </motion.div>
                ))}
              </motion.div>
            )}

            {activeMode === "ai" && (
              <motion.div
                key="ai"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                transition={{ duration: 0.25 }}
                className="w-full grid grid-cols-1 lg:grid-cols-2 gap-6 items-center"
              >
                <div className="space-y-3">
                  <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#00ff88]/10 border border-[#00ff88]/25 text-[#00ff88] text-[11px] font-mono">
                    <ShieldCheck className="w-3.5 h-3.5" />
                    ZERO-HALLUCINATION GROUNDING
                  </div>
                  <h3 className="text-xl font-semibold text-white">
                    Ask Questions in Plain English. Verify Every Hash.
                  </h3>
                  <p className="text-xs sm:text-sm text-sg-muted leading-relaxed">
                    Generic AI chatbots invent fake wallet balances and transaction IDs.
                    SentinelGraph&apos;s Investigator AI executes real database tool calls, remembers
                    your conversation history, and verifies every single{" "}
                    <code className="text-[#00ff88]">0x</code> hash against tool outputs before
                    displaying its reply.
                  </p>
                  <Link
                    href="/investigate"
                    className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#00ff88] hover:underline"
                  >
                    Try Investigator AI now <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                </div>

                <div className="p-4 rounded-2xl bg-[#040705] border border-white/[0.1] space-y-2.5 font-mono text-xs">
                  <div className="p-2.5 rounded-xl bg-[#00ff88]/10 border border-[#00ff88]/30 text-white ml-6">
                    Why did 0x16be...5c6e score 59.00 Elevated?
                  </div>
                  <div className="p-2 rounded-lg bg-white/[0.03] border border-white/[0.07] text-[11px] text-[#00ff88]">
                    ⚙ Calling get_wallet_risk_score(0x16be...5c6e, 90d) · 38ms
                  </div>
                  <div className="p-3 rounded-xl bg-white/[0.04] border border-white/[0.08] text-white/90 font-sans text-xs space-y-1.5">
                    <div>
                      Triggered <strong className="text-white">R-06 Rapid Pass-Through</strong> and{" "}
                      <strong className="text-white">R-07 Fan-Out</strong> across 4,893 movements.
                      No OFAC sanctions exposure observed.
                    </div>
                    <div className="inline-flex items-center gap-1 text-[10px] font-mono text-[#00ff88]">
                      <CheckCircle2 className="w-3 h-3" /> Grounded · Ungrounded: 0
                    </div>
                  </div>
                </div>
              </motion.div>
            )}

            {activeMode === "mcp" && (
              <motion.div
                key="mcp"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                transition={{ duration: 0.25 }}
                className="w-full grid grid-cols-1 lg:grid-cols-2 gap-6 items-center"
              >
                <div className="space-y-3">
                  <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#00ff88]/10 border border-[#00ff88]/25 text-[#00ff88] text-[11px] font-mono">
                    <Globe className="w-3.5 h-3.5" />
                    16 TOOLS · STREAMABLE HTTP MCP
                  </div>
                  <h3 className="text-xl font-semibold text-white">
                    Plug SentinelGraph Directly Into Claude, ChatGPT, or Cursor
                  </h3>
                  <p className="text-xs sm:text-sm text-sg-muted leading-relaxed">
                    Connect our public MCP endpoint in 30 seconds. Your external AI assistant can
                    even trigger <code className="text-[#00ff88]">request_wallet_ingestion</code>{" "}
                    for any unseen Ethereum address, persist it to PostgreSQL, and read the exact
                    same deterministic risk findings as the web UI.
                  </p>
                  <Link
                    href="/docs#mcp"
                    className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#00ff88] hover:underline"
                  >
                    See iPhone Claude demo &amp; setup guide <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                </div>

                <div className="p-4 rounded-2xl bg-[#040705] border border-white/[0.1] space-y-2 font-mono text-[11px]">
                  <div className="text-sg-muted">https://sentinelgraph-mcp.joshuatochinwachi.online/mcp</div>
                  <div className="grid grid-cols-2 gap-2 pt-1">
                    {[
                      "request_wallet_ingestion",
                      "get_wallet_risk_score",
                      "list_watchlist_wallets",
                      "get_common_counterparties",
                      "get_wallet_transactions",
                      "get_data_quality_checks",
                    ].map((t) => (
                      <div
                        key={t}
                        className="px-2.5 py-1.5 rounded-lg bg-white/[0.03] border border-white/[0.08] text-[#00ff88] truncate"
                      >
                        {t}
                      </div>
                    ))}
                  </div>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </Reveal>

      {/* ── 3. WHO USES SENTINELGRAPH ────────────────────────────────────────── */}
      <Reveal className="space-y-6">
        <div className="text-center max-w-2xl mx-auto space-y-2">
          <div className="text-[11px] font-mono uppercase tracking-widest text-[#00ff88]">
            Built For Everyone
          </div>
          <h2 className="text-2xl sm:text-3xl font-semibold text-white tracking-tight">
            No DeFi PhD Required
          </h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {[
            {
              icon: Users,
              title: "Everyday Crypto Users",
              desc: "Paste any wallet or smart-contract address before sending funds. Plain-English badges and acronym guides explain OFAC sanctions, User Wallets vs. Smart Contracts, and activity bursts clearly.",
              cta: "Search a wallet",
              href: "/watchlist",
            },
            {
              icon: FileSearch,
              title: "Compliance & Risk Analysts",
              desc: "Review deterministic 0–100 priority scores across 30d/90d/180d windows, inspect 1-hop and 2-hop counterparty graphs, and verify every finding with clickable Etherscan tx_hash receipts.",
              cta: "Explore methodology",
              href: "/methodology",
            },
            {
              icon: Layers,
              title: "Data & AI Engineers",
              desc: "Inspect an auditable Extract → Transform → Load + dbt warehouse with 12 automated Data Quality checks, SHA-256 lineage, and a rate-limited 16-tool Streamable HTTP MCP server.",
              cta: "Read architecture docs",
              href: "/docs",
            },
          ].map((card) => {
            const Icon = card.icon;
            return (
              <div
                key={card.title}
                className="glass-panel glass-panel-hover rounded-2xl p-6 flex flex-col justify-between space-y-4"
              >
                <div className="space-y-3">
                  <div className="w-10 h-10 rounded-xl bg-[#00ff88]/10 border border-[#00ff88]/30 flex items-center justify-center text-[#00ff88]">
                    <Icon className="w-5 h-5" />
                  </div>
                  <h3 className="text-base font-semibold text-white">{card.title}</h3>
                  <p className="text-xs text-sg-muted leading-relaxed">{card.desc}</p>
                </div>
                <Link
                  href={card.href}
                  className="inline-flex items-center gap-1.5 text-xs font-medium text-[#00ff88] hover:underline pt-2"
                >
                  {card.cta} <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            );
          })}
        </div>
      </Reveal>

      {/* ── 4. ANIMATED SMILEY MASCOT & HONESTY PROMISE ──────────────────────── */}
      <Reveal>
        <div className="glass-panel rounded-3xl p-6 sm:p-8 border-[#00ff88]/25 flex flex-col md:flex-row items-center gap-6">
          <motion.div
            animate={{ y: [0, -6, 0], rotate: [-4, 4, -4] }}
            transition={{ duration: 2.2, repeat: Infinity, ease: "easeInOut" }}
            className="shrink-0"
          >
            <svg
              viewBox="0 0 64 64"
              className="w-16 h-16 sm:w-20 sm:h-20 drop-shadow-[0_0_18px_rgba(0,255,136,0.45)]"
              fill="none"
              aria-hidden="true"
            >
              <circle cx="32" cy="32" r="27" fill="#071a10" stroke="#00ff88" strokeWidth="3" />
              <motion.ellipse
                cx="23"
                cy="26"
                rx="3"
                ry="3.6"
                fill="#00ff88"
                animate={{ scaleY: [1, 1, 0.15, 1, 1] }}
                transition={{ duration: 3.4, repeat: Infinity, times: [0, 0.45, 0.5, 0.55, 1] }}
              />
              <motion.ellipse
                cx="41"
                cy="26"
                rx="3"
                ry="3.6"
                fill="#00ff88"
                animate={{ scaleY: [1, 1, 0.15, 1, 1] }}
                transition={{ duration: 3.4, repeat: Infinity, times: [0, 0.45, 0.5, 0.55, 1] }}
              />
              <path
                d="M21 37 C25 44, 39 44, 43 37"
                stroke="#00ff88"
                strokeWidth="3"
                strokeLinecap="round"
              />
            </svg>
          </motion.div>

          <div className="flex-1 text-center md:text-left space-y-2">
            <div className="inline-flex items-center gap-1.5 text-xs font-mono font-semibold text-[#00ff88]">
              <Lock className="w-3.5 h-3.5" />
              HONEST BY DESIGN · NO SYNTHETIC SCORES
            </div>
            <h3 className="text-lg sm:text-xl font-semibold text-white">
              Quiet Wallets Stay Honest. Rich Wallets Ingest Live With Real-Time Progress.
            </h3>
            <p className="text-xs sm:text-sm text-sg-muted leading-relaxed">
              If an address has fewer than 5 recent movements, SentinelGraph shows{" "}
              <span className="text-white font-medium">Limited Activity (N/A)</span> instead of
              making up numbers. And when you search a brand-new wallet with thousands of
              transactions, our live progress bar and animated guide keep you updated every second
              until scoring completes.
            </p>
          </div>

          <div className="flex flex-col sm:flex-row md:flex-col gap-2.5 shrink-0">
            <Link
              href="/watchlist"
              className="inline-flex items-center justify-center gap-2 px-5 py-3 rounded-xl bg-[#00ff88] text-[#050505] text-xs font-semibold hover:bg-[#00e077] transition-all shadow-[0_0_20px_rgba(0,255,136,0.25)]"
            >
              Open Watchlist <Zap className="w-3.5 h-3.5" />
            </Link>
            <Link
              href="/status"
              className="inline-flex items-center justify-center gap-2 px-5 py-3 rounded-xl glass-panel glass-panel-hover text-xs font-medium text-white"
            >
              <Database className="w-3.5 h-3.5 text-[#00ff88]" />
              Live System Status
            </Link>
          </div>
        </div>
      </Reveal>
    </div>
  );
}
