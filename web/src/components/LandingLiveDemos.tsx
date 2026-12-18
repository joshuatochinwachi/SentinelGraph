"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  Activity,
  ArrowRight,
  Bot,
  CheckCircle2,
  Search,
  ShieldCheck,
  Terminal,
  Wrench,
} from "lucide-react";

const WATCHLIST_STEPS = [
  {
    query: "0x16beb8782c2607fd90ca93f3119df12c00255c6e",
    stage: "Ingesting Etherscan V2 feeds (4,893 moves)...",
    pct: 64,
    rows: [
      { addr: "0xd8da...6045", band: "Priority: Low", score: "4.50", cov: "Complete", hot: false },
      { addr: "0x8589...da16", band: "Limited Activity", score: "N/A", cov: "Complete", hot: false },
    ],
  },
  {
    query: "0x16beb8782c2607fd90ca93f3119df12c00255c6e",
    stage: "Scored R-01..R-08 · Persisted to Watchlist",
    pct: 100,
    rows: [
      { addr: "0x16be...5c6e", band: "Priority: Elevated", score: "59.00", cov: "Complete", hot: true },
      { addr: "0xd8da...6045", band: "Priority: Low", score: "4.50", cov: "Complete", hot: false },
      { addr: "0x8589...da16", band: "Limited Activity", score: "N/A", cov: "Complete", hot: false },
    ],
  },
];

const AI_SCRIPT = [
  {
    q: "Check 0x16be...5c6e for rapid pass-through and OFAC exposure.",
    tool: "get_wallet_risk_score(0x16be...5c6e, 90d)",
    a: "Score 59.00 (Elevated). R-06 & R-07 fired across 4,893 movements. Zero OFAC touch observed.",
  },
  {
    q: "Does 0xd8da...6045 share counterparties with it?",
    tool: "get_common_counterparties(0x16be..., 0xd8da...)",
    a: "2 shared counterparties (Jaccard 0.0112). Public DeFi routers excluded as bridge hubs.",
  },
];

const MCP_FRAMES = [
  { dir: "REQ", method: "tools/call → request_wallet_ingestion", detail: "days=365 · wait_seconds=20" },
  { dir: "RES", method: "200 OK · SUCCEEDED (4,893 movements)", detail: "persisted to ops + core + risk" },
  { dir: "REQ", method: "tools/call → get_wallet_risk_score", detail: "window_days=90 · deterministic" },
  { dir: "RES", method: "59.00 Elevated · Grounded (16 tools)", detail: "streamed to Claude / Cursor" },
];

export function LandingLiveDemos() {
  const [tick, setTick] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => setTick((t) => (t + 1) % 12), 1400);
    return () => clearInterval(timer);
  }, []);

  const wlPhase = tick % 4 < 2 ? 0 : 1;
  const wl = WATCHLIST_STEPS[wlPhase];

  const aiIdx = Math.floor(tick / 4) % AI_SCRIPT.length;
  const aiStep = tick % 4; // 0=typing q, 1=tool, 2..3=answer
  const aiTurn = AI_SCRIPT[aiIdx];

  const mcpVisible = (tick % 4) + 1;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
      {/* 1. Animated Watchlist & On-Demand Scan */}
      <div className="glass-panel rounded-2xl p-5 flex flex-col justify-between space-y-4">
        <div className="space-y-3">
          <div className="flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-white">
              <Activity className="w-3.5 h-3.5 text-[#00ff88]" />
              Live Watchlist &amp; Scan
            </span>
            <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-[#00ff88]/10 border border-[#00ff88]/25 text-[#00ff88]">
              AUTO-INGEST
            </span>
          </div>

          <div className="rounded-xl bg-[#050806] border border-white/[0.08] p-3 space-y-2.5 h-[220px] overflow-hidden">
            <div className="flex items-center gap-2 px-2.5 py-1.5 rounded-lg bg-white/[0.04] border border-white/[0.08] text-[10px] font-mono text-white/80">
              <Search className="w-3 h-3 text-[#00ff88] shrink-0" />
              <span className="truncate">{wl.query}</span>
            </div>

            <div className="space-y-1">
              <div className="flex justify-between text-[10px] font-mono">
                <span className="text-sg-muted truncate">{wl.stage}</span>
                <span className="text-[#00ff88]">{wl.pct}%</span>
              </div>
              <div className="w-full h-1.5 rounded-full bg-white/[0.07] overflow-hidden">
                <motion.div
                  animate={{ width: `${wl.pct}%` }}
                  transition={{ duration: 0.5 }}
                  className="h-full bg-[#00ff88] rounded-full"
                />
              </div>
            </div>

            <div className="space-y-1.5 pt-1">
              {wl.rows.map((r) => (
                <motion.div
                  key={r.addr}
                  initial={{ opacity: 0, y: 4 }}
                  animate={{ opacity: 1, y: 0 }}
                  className={`flex items-center justify-between px-2.5 py-1.5 rounded-lg border text-[10px] font-mono ${
                    r.hot
                      ? "bg-[#F08A3C]/10 border-[#F08A3C]/35 text-white"
                      : "bg-white/[0.02] border-white/[0.06] text-white/75"
                  }`}
                >
                  <span className="truncate">{r.addr}</span>
                  <span className={r.hot ? "text-[#FF9E57]" : "text-sg-muted"}>{r.band}</span>
                  <span className="font-semibold text-white">{r.score}</span>
                </motion.div>
              ))}
            </div>
          </div>
        </div>

        <Link
          href="/watchlist"
          className="inline-flex items-center justify-between px-3.5 py-2.5 rounded-xl bg-white/[0.04] hover:bg-[#00ff88]/10 border border-white/[0.08] hover:border-[#00ff88]/35 text-xs font-medium text-white transition-colors"
        >
          <span>Open Watchlist &amp; Coverage</span>
          <ArrowRight className="w-3.5 h-3.5 text-[#00ff88]" />
        </Link>
      </div>

      {/* 2. Animated Investigator AI Chat */}
      <div className="glass-panel rounded-2xl p-5 flex flex-col justify-between space-y-4">
        <div className="space-y-3">
          <div className="flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-white">
              <Bot className="w-3.5 h-3.5 text-[#00ff88]" />
              Investigator AI Chat
            </span>
            <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-[#00ff88]/10 border border-[#00ff88]/25 text-[#00ff88]">
              GROUNDED
            </span>
          </div>

          <div className="rounded-xl bg-[#050806] border border-white/[0.08] p-3 space-y-2 h-[220px] overflow-hidden flex flex-col justify-end">
            <motion.div
              key={`q-${aiIdx}`}
              initial={{ opacity: 0, y: 4 }}
              animate={{ opacity: 1, y: 0 }}
              className="ml-6 p-2 rounded-xl bg-[#00ff88]/12 border border-[#00ff88]/30 text-[11px] text-white leading-snug"
            >
              {aiTurn.q}
            </motion.div>

            {aiStep >= 1 && (
              <motion.div
                initial={{ opacity: 0, x: -4 }}
                animate={{ opacity: 1, x: 0 }}
                className="px-2.5 py-1.5 rounded-lg bg-white/[0.03] border border-white/[0.07] text-[10px] font-mono text-[#00ff88] flex items-center gap-1.5 truncate"
              >
                <Wrench className="w-3 h-3 shrink-0" />
                <span className="truncate">{aiTurn.tool}</span>
              </motion.div>
            )}

            {aiStep >= 2 ? (
              <motion.div
                initial={{ opacity: 0, y: 4 }}
                animate={{ opacity: 1, y: 0 }}
                className="mr-3 p-2.5 rounded-xl bg-white/[0.04] border border-white/[0.09] text-[11px] text-white/90 space-y-1.5 leading-snug"
              >
                <div>{aiTurn.a}</div>
                <div className="inline-flex items-center gap-1 text-[9px] font-mono text-[#00ff88]">
                  <ShieldCheck className="w-3 h-3" /> Grounded · Ungrounded: 0
                </div>
              </motion.div>
            ) : (
              <div className="text-[10px] font-mono text-sg-muted flex items-center gap-1.5 px-1">
                <span className="w-1.5 h-1.5 rounded-full bg-[#00ff88] animate-ping" />
                Running backend verification...
              </div>
            )}
          </div>
        </div>

        <Link
          href="/investigate"
          className="inline-flex items-center justify-between px-3.5 py-2.5 rounded-xl bg-white/[0.04] hover:bg-[#00ff88]/10 border border-white/[0.08] hover:border-[#00ff88]/35 text-xs font-medium text-white transition-colors"
        >
          <span>Ask Investigator AI</span>
          <ArrowRight className="w-3.5 h-3.5 text-[#00ff88]" />
        </Link>
      </div>

      {/* 3. Animated Remote MCP Stream */}
      <div className="glass-panel rounded-2xl p-5 flex flex-col justify-between space-y-4">
        <div className="space-y-3">
          <div className="flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-white">
              <Terminal className="w-3.5 h-3.5 text-[#00ff88]" />
              Remote MCP Stream
            </span>
            <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-[#00ff88]/10 border border-[#00ff88]/25 text-[#00ff88]">
              16 TOOLS
            </span>
          </div>

          <div className="rounded-xl bg-[#050806] border border-white/[0.08] p-3 space-y-2 h-[220px] overflow-hidden font-mono text-[10px]">
            <div className="flex items-center justify-between text-sg-muted pb-1.5 border-b border-white/[0.07]">
              <span className="truncate">sentinelgraph-mcp.joshuatochinwachi.online</span>
              <span className="inline-flex items-center gap-1 text-[#00ff88] shrink-0">
                <CheckCircle2 className="w-2.5 h-2.5" /> LIVE
              </span>
            </div>

            <div className="space-y-1.5">
              {MCP_FRAMES.slice(0, mcpVisible).map((f, i) => (
                <motion.div
                  key={`${f.method}-${i}`}
                  initial={{ opacity: 0, x: 6 }}
                  animate={{ opacity: 1, x: 0 }}
                  className="p-2 rounded-lg bg-white/[0.03] border border-white/[0.07] space-y-0.5"
                >
                  <div className="flex items-center gap-1.5">
                    <span
                      className={`px-1.5 py-0.5 rounded text-[9px] font-bold ${
                        f.dir === "REQ"
                          ? "bg-white/10 text-white"
                          : "bg-[#00ff88]/15 text-[#00ff88]"
                      }`}
                    >
                      {f.dir}
                    </span>
                    <span className="text-white/90 truncate">{f.method}</span>
                  </div>
                  <div className="text-sg-muted pl-1 truncate">{f.detail}</div>
                </motion.div>
              ))}
            </div>
          </div>
        </div>

        <Link
          href="/docs#mcp"
          className="inline-flex items-center justify-between px-3.5 py-2.5 rounded-xl bg-white/[0.04] hover:bg-[#00ff88]/10 border border-white/[0.08] hover:border-[#00ff88]/35 text-xs font-medium text-[#00ff88] transition-colors"
        >
          <span>Connect Claude / MCP</span>
          <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      </div>
    </div>
  );
}
