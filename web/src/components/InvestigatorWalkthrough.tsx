"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { handleSmartScrollWheel } from "@/components/MotionPrimitives";
import {
  Check,
  ChevronDown,
  ChevronUp,
  Copy,
  Cpu,
  Database,
  Pause,
  Play,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  Terminal,
  Wrench,
} from "lucide-react";

interface DemoStep {
  id: string;
  role: "user" | "tool_event" | "assistant";
  text: string;
  toolMeta?: string;
  grounding?: string;
  delayMs: number;
}

const DEMO_SCRIPT: DemoStep[] = [
  {
    id: "u1",
    role: "user",
    text: "Assess 0xd8da6bf26964af9d7eed9e03e53415d37aa96045 over 90 days and check OFAC exposure.",
    delayMs: 500,
  },
  {
    id: "t1",
    role: "tool_event",
    text: "MCP tools/call → get_wallet_profile(address=0xd8da...6045, window_days=90)",
    toolMeta: "112 ms · COMPLETE",
    delayMs: 700,
  },
  {
    id: "t2",
    role: "tool_event",
    text: "MCP tools/call → get_wallet_risk_score(address=0xd8da...6045, window_days=90)",
    toolMeta: "81 ms · R-01..R-08",
    delayMs: 700,
  },
  {
    id: "a1",
    role: "assistant",
    text:
      "Review priority: LOW (Score: 4.50 / 100) across 655 movements (90d, COMPLETE coverage).\n\n" +
      "• Observed [R-02]: High-frequency transaction burst detected (pattern consistent with active usage).\n" +
      "• Sanctions [R-04 / R-05]: 0 direct or 2-hop OFAC SDN matches.",
    grounding: "Grounded · 1 address verified · 0 ungrounded",
    delayMs: 1100,
  },
  {
    id: "u2",
    role: "user",
    text: "Check relationships and any 2-hop paths for 0xd8da...6045.",
    delayMs: 1300,
  },
  {
    id: "t3",
    role: "tool_event",
    text: "MCP tools/call → get_wallet_relationships(address=0xd8da...6045, depth=2)",
    toolMeta: "126 ms · OBSERVED + INFERRED",
    delayMs: 750,
  },
  {
    id: "a2",
    role: "assistant",
    text:
      "• Observed Edges: Direct transfers mapped with Etherscan tx_hash provenance.\n" +
      "• Inferred Groups: Known high-volume infrastructure hubs are excluded from transitive guilt.",
    grounding: "Grounded · OBSERVED vs INFERRED separated",
    delayMs: 1100,
  },
  {
    id: "u3",
    role: "user",
    text: "How do Claude, Cursor, or Antigravity connect to SentinelGraph MCP?",
    delayMs: 1300,
  },
  {
    id: "t4",
    role: "tool_event",
    text: "MCP resources/read → sentinelgraph://methodology/scoring",
    toolMeta: "48 ms · ruleset 2026.12.0",
    delayMs: 700,
  },
  {
    id: "a3",
    role: "assistant",
    text:
      "SentinelGraph serves 11 tools, 8 resources, and 4 prompts over Streamable HTTP:\n" +
      "https://sentinelgraph-mcp.joshuatochinwachi.online/mcp",
    grounding: "Grounded · MCP 2.3.0 live",
    delayMs: 1100,
  },
];

const MCP_URL = "https://sentinelgraph-mcp.joshuatochinwachi.online/mcp";

export function InvestigatorWalkthrough({
  defaultExpanded = true,
}: {
  defaultExpanded?: boolean;
}) {
  const chatScrollRef = useRef<HTMLDivElement>(null);

  const [expanded, setExpanded] = useState(defaultExpanded);
  useEffect(() => {
    setExpanded(defaultExpanded);
  }, [defaultExpanded]);
  const [paused, setPaused] = useState(false);
  const [visibleCount, setVisibleCount] = useState(0);
  const [isThinking, setIsThinking] = useState(false);
  const [runId, setRunId] = useState(0);
  const [copiedUrl, setCopiedUrl] = useState(false);

  const pausedRef = useRef(paused);
  pausedRef.current = paused;

  useEffect(() => {
    if (!expanded) return;
    let cancelled = false;

    const sleep = (ms: number) =>
      new Promise<void>((resolve) => {
        const start = Date.now();
        const tick = () => {
          if (cancelled) return resolve();
          if (!pausedRef.current && Date.now() - start >= ms) return resolve();
          setTimeout(tick, 100);
        };
        tick();
      });

    async function loop() {
      while (!cancelled) {
        setVisibleCount(0);
        setIsThinking(false);
        await sleep(350);

        for (let i = 0; i < DEMO_SCRIPT.length; i++) {
          if (cancelled) return;
          const step = DEMO_SCRIPT[i];
          if (step.role === "assistant") {
            setIsThinking(true);
            await sleep(750);
            if (cancelled) return;
            setIsThinking(false);
          } else {
            await sleep(step.delayMs);
            if (cancelled) return;
          }
          setVisibleCount(i + 1);
        }

        // Hold final frame before looping continuously
        await sleep(3600);
      }
    }

    loop();
    return () => {
      cancelled = true;
    };
  }, [expanded, runId]);

  useEffect(() => {
    if (chatScrollRef.current) {
      chatScrollRef.current.scrollTop = chatScrollRef.current.scrollHeight;
    }
  }, [visibleCount, isThinking]);

  const copyMcpUrl = () => {
    navigator.clipboard.writeText(MCP_URL);
    setCopiedUrl(true);
    setTimeout(() => setCopiedUrl(false), 1600);
  };

  const visibleSteps = DEMO_SCRIPT.slice(0, visibleCount);

  return (
    <section className="glass-panel rounded-2xl overflow-hidden">
      {/* Top Bar */}
      <div className="px-4 sm:px-5 py-3.5 border-b border-white/[0.08] bg-white/[0.02] flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-[#00ff88]/10 border border-[#00ff88]/25 text-[#00ff88] text-[10px] font-mono">
            <Sparkles className="w-3 h-3" />
            LIVE AI &amp; MCP SIMULATION
          </span>
          <span className="text-xs font-medium text-white/85 hidden sm:inline">
            See how SentinelGraph investigates wallets &amp; verifies every claim
          </span>
        </div>

        <div className="flex items-center gap-2">
          {expanded && (
            <>
              <button
                type="button"
                onClick={() => setPaused((p) => !p)}
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-white/[0.05] hover:bg-white/[0.1] text-[11px] font-mono text-white/80"
              >
                {paused ? (
                  <>
                    <Play className="w-3 h-3 text-[#00ff88]" /> Resume
                  </>
                ) : (
                  <>
                    <Pause className="w-3 h-3 text-[#00ff88]" /> Pause
                  </>
                )}
              </button>
              <button
                type="button"
                onClick={() => setRunId((n) => n + 1)}
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-white/[0.05] hover:bg-white/[0.1] text-[11px] font-mono text-white/80"
              >
                <RotateCcw className="w-3 h-3 text-[#00ff88]" /> Restart
              </button>
            </>
          )}
          <button
            type="button"
            onClick={() => setExpanded((v) => !v)}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-white/[0.05] hover:bg-white/[0.1] text-[11px] font-mono text-white/80"
          >
            {expanded ? (
              <>
                Hide <ChevronUp className="w-3.5 h-3.5" />
              </>
            ) : (
              <>
                Show Demo <ChevronDown className="w-3.5 h-3.5" />
              </>
            )}
          </button>
        </div>
      </div>

      {expanded && (
        <div className="p-4 sm:p-5 grid grid-cols-1 lg:grid-cols-12 gap-5 items-stretch">
          {/* Left: Realistic macOS / Device-Framed Live Simulator (7 cols) */}
          <div className="lg:col-span-7 rounded-2xl border border-white/[0.12] bg-[#070908] shadow-[0_20px_50px_rgba(0,0,0,0.65)] overflow-hidden flex flex-col h-[410px] sm:h-[440px]">
            {/* Window Chrome */}
            <div className="px-4 py-2.5 border-b border-white/[0.08] bg-white/[0.03] flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="w-2.5 h-2.5 rounded-full bg-[#ff5f57]" />
                <span className="w-2.5 h-2.5 rounded-full bg-[#febc2e]" />
                <span className="w-2.5 h-2.5 rounded-full bg-[#28c840]" />
                <span className="ml-2 text-[11px] font-mono text-white/60 truncate">
                  sentinelgraph-mcp · streamable-http
                </span>
              </div>
              <span className="inline-flex items-center gap-1.5 text-[10px] font-mono text-[#00ff88]">
                <span className="w-1.5 h-1.5 rounded-full bg-[#00ff88] animate-pulse" />
                {paused ? "PAUSED" : "LOOPING"}
              </span>
            </div>

            {/* Chat Feed */}
            <div
              ref={chatScrollRef}
              onWheel={handleSmartScrollWheel}
              className="flex-1 min-h-0 overflow-y-auto p-4 space-y-3"
            >
              {visibleSteps.map((step) => {
                if (step.role === "user") {
                  return (
                    <motion.div
                      key={step.id}
                      initial={{ opacity: 0, y: 8 }}
                      animate={{ opacity: 1, y: 0 }}
                      className="ml-6 sm:ml-14 p-3 rounded-2xl bg-[#00ff88]/10 border border-[#00ff88]/30 text-xs text-white"
                    >
                      <div className="text-[10px] font-mono uppercase text-[#00ff88] mb-0.5">
                        Analyst
                      </div>
                      {step.text}
                    </motion.div>
                  );
                }

                if (step.role === "tool_event") {
                  return (
                    <motion.div
                      key={step.id}
                      initial={{ opacity: 0, scale: 0.98 }}
                      animate={{ opacity: 1, scale: 1 }}
                      className="w-full px-3 py-2 rounded-xl bg-white/[0.03] border border-white/[0.08] flex flex-wrap items-center justify-between gap-2 text-[11px] font-mono"
                    >
                      <span className="inline-flex items-center gap-1.5 text-[#00ff88] break-all">
                        <Wrench className="w-3 h-3 shrink-0" />
                        {step.text}
                      </span>
                      <span className="text-white/45 shrink-0">{step.toolMeta}</span>
                    </motion.div>
                  );
                }

                return (
                  <motion.div
                    key={step.id}
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="mr-4 sm:mr-10 p-3.5 rounded-2xl bg-white/[0.04] border border-white/[0.08] text-xs text-white/90 space-y-2"
                  >
                    <div className="text-[10px] font-mono uppercase text-sg-muted">
                      SentinelGraph AI
                    </div>
                    <div className="whitespace-pre-wrap leading-relaxed break-words">
                      {step.text}
                    </div>
                    {step.grounding && (
                      <div className="pt-2 border-t border-white/[0.08] flex items-center gap-1.5 text-[10px] font-mono text-[#00ff88]">
                        <ShieldCheck className="w-3.5 h-3.5" />
                        {step.grounding}
                      </div>
                    )}
                  </motion.div>
                );
              })}

              {isThinking && (
                <div className="flex items-center gap-2 text-xs font-mono text-sg-muted px-1">
                  <span className="flex gap-1">
                    <span className="w-1.5 h-1.5 rounded-full bg-[#00ff88] animate-bounce" />
                    <span className="w-1.5 h-1.5 rounded-full bg-[#00ff88] animate-bounce [animation-delay:120ms]" />
                    <span className="w-1.5 h-1.5 rounded-full bg-[#00ff88] animate-bounce [animation-delay:240ms]" />
                  </span>
                  Running deterministic verification...
                </div>
              )}
            </div>
          </div>

          {/* Right: Educational Architecture + Copyable MCP Endpoint (5 cols) */}
          <div className="lg:col-span-5 flex flex-col justify-between gap-3">
            <div className="space-y-2.5">
              {[
                {
                  icon: Database,
                  title: "Real On-Chain Tools Only",
                  desc: "AI only reads structured PostgreSQL & Etherscan V2 results — never unverified web guesses.",
                },
                {
                  icon: Cpu,
                  title: "Multi-Provider Cascade",
                  desc: "Automatic fallback across Groq, Gemini, and OpenRouter keeps investigations online.",
                },
                {
                  icon: ShieldCheck,
                  title: "Deterministic Grounding Check",
                  desc: "Every 0x hash and address in the reply is verified against tool outputs before display.",
                },
                {
                  icon: Terminal,
                  title: "11 MCP Tools · 8 Resources · 4 Prompts",
                  desc: "Connect Claude, Cursor, or Antigravity directly to SentinelGraph over Streamable HTTP.",
                },
              ].map((item, idx) => {
                const Icon = item.icon;
                return (
                  <div
                    key={idx}
                    className="p-3.5 rounded-xl bg-white/[0.03] border border-white/[0.07] hover:border-[#00ff88]/25 transition-colors flex items-start gap-3"
                  >
                    <div className="w-8 h-8 rounded-lg bg-[#00ff88]/10 border border-[#00ff88]/25 flex items-center justify-center shrink-0 mt-0.5">
                      <Icon className="w-4 h-4 text-[#00ff88]" />
                    </div>
                    <div>
                      <div className="text-xs font-semibold text-white">{item.title}</div>
                      <div className="text-[11px] text-sg-muted leading-relaxed mt-0.5">
                        {item.desc}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>

            <div className="p-3.5 rounded-xl bg-white/[0.03] border border-white/[0.08] space-y-2">
              <div className="flex items-center justify-between gap-2">
                <div className="text-[10px] font-mono uppercase tracking-wider text-sg-muted">
                  Connect External MCP Client
                </div>
                <Link
                  href="/docs#mcp"
                  className="text-[11px] font-mono text-[#00ff88] hover:underline"
                >
                  Claude &amp; AI Setup Guide →
                </Link>
              </div>
              <div className="flex items-center justify-between gap-2 bg-[#050505] border border-white/[0.08] rounded-lg px-3 py-2">
                <code className="text-[11px] font-mono text-[#00ff88] break-all">{MCP_URL}</code>
                <button
                  type="button"
                  onClick={copyMcpUrl}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-white/[0.07] hover:bg-white/[0.14] text-[11px] text-white shrink-0"
                >
                  {copiedUrl ? (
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
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
