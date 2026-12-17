"use client";

import React, { useEffect, useRef, useState } from "react";
import { motion, useInView } from "framer-motion";
import {
  Check,
  Copy,
  Cpu,
  Database,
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
    delayMs: 900,
  },
  {
    id: "t2",
    role: "tool_event",
    text: "MCP tools/call → get_wallet_risk_score(address=0xd8da...6045, window_days=90)",
    toolMeta: "81 ms · R-01..R-08",
    delayMs: 850,
  },
  {
    id: "a1",
    role: "assistant",
    text:
      "Review priority: LOW (Score: 4.50 / 100) across 655 movements (90d window, COMPLETE coverage).\n\n" +
      "• Observed Finding [R-02]: High-frequency transaction burst detected (pattern consistent with automated/active usage; warrants review only in context).\n" +
      "• Sanctions Check [R-04 / R-05]: 0 direct or 2-hop OFAC SDN matches.",
    grounding: "Grounded · 1 address verified · 0 ungrounded",
    delayMs: 1200,
  },
  {
    id: "u2",
    role: "user",
    text: "Can I verify how MCP clients like Claude or Cursor connect to this?",
    delayMs: 1800,
  },
  {
    id: "t3",
    role: "tool_event",
    text: "MCP resources/read → sentinelgraph://methodology/scoring",
    toolMeta: "48 ms · ruleset 2026.12.0",
    delayMs: 800,
  },
  {
    id: "a2",
    role: "assistant",
    text:
      "Yes! SentinelGraph exposes 11 read/budgeted tools, 8 resources, and 4 prompts over Streamable HTTP (MCP 2026-07-28).\n\n" +
      "Connect any compatible client to:\nhttps://sentinelgraph-mcp-production.up.railway.app/mcp",
    grounding: "Grounded · MCP 2.3.0 live",
    delayMs: 1100,
  },
];

const MCP_URL = "https://sentinelgraph-mcp-production.up.railway.app/mcp";

export function InvestigatorWalkthrough() {
  const sectionRef = useRef<HTMLDivElement>(null);
  const chatScrollRef = useRef<HTMLDivElement>(null);
  const inView = useInView(sectionRef, { once: true, margin: "-80px" });

  const [visibleCount, setVisibleCount] = useState(0);
  const [isThinking, setIsThinking] = useState(false);
  const [runId, setRunId] = useState(0);
  const [copiedUrl, setCopiedUrl] = useState(false);

  useEffect(() => {
    if (!inView) return;
    let cancelled = false;
    setVisibleCount(0);
    setIsThinking(false);

    async function play() {
      for (let i = 0; i < DEMO_SCRIPT.length; i++) {
        if (cancelled) return;
        const step = DEMO_SCRIPT[i];
        if (step.role === "assistant") {
          setIsThinking(true);
          await new Promise((r) => setTimeout(r, 750));
          if (cancelled) return;
          setIsThinking(false);
        } else {
          await new Promise((r) => setTimeout(r, step.delayMs));
          if (cancelled) return;
        }
        setVisibleCount(i + 1);
      }
    }

    play();
    return () => {
      cancelled = true;
    };
  }, [inView, runId]);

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
    <section ref={sectionRef} className="pt-8 border-t border-white/[0.08] space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div className="space-y-1.5">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#00ff88]/10 border border-[#00ff88]/25 text-[#00ff88] text-[11px] font-mono">
            <Sparkles className="w-3 h-3" />
            HOW SENTINELGRAPH AI &amp; MCP WORK
          </div>
          <h2 className="text-xl sm:text-2xl font-semibold tracking-tight text-white">
            Zero-Hallucination Investigation Architecture
          </h2>
        </div>

        <button
          type="button"
          onClick={() => setRunId((n) => n + 1)}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl glass-panel glass-panel-hover text-xs font-mono text-white self-start sm:self-auto"
        >
          {visibleCount < DEMO_SCRIPT.length ? (
            <Play className="w-3.5 h-3.5 text-[#00ff88]" />
          ) : (
            <RotateCcw className="w-3.5 h-3.5 text-[#00ff88]" />
          )}
          Replay Walkthrough
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 items-start">
        {/* Left: Animated Simulator */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={inView ? { opacity: 1, y: 0 } : {}}
          transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
          className="glass-panel rounded-2xl overflow-hidden flex flex-col h-[460px]"
        >
          {/* Simulator Top Bar */}
          <div className="px-4 py-3 border-b border-white/[0.08] bg-white/[0.02] flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <span className="w-2 h-2 rounded-full bg-[#00ff88] animate-pulse" />
              <span className="text-xs font-semibold text-white">
                SentinelGraph Agent · Live Trace Simulation
              </span>
            </div>
            <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-[#00ff88]/10 text-[#00ff88] border border-[#00ff88]/25">
              MCP 2026-07-28
            </span>
          </div>

          {/* Animated Feed */}
          <div ref={chatScrollRef} className="flex-1 overflow-y-auto p-4 space-y-3">
            {visibleSteps.map((step) => {
              if (step.role === "user") {
                return (
                  <motion.div
                    key={step.id}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="ml-6 sm:ml-12 p-3 rounded-2xl bg-[#00ff88]/10 border border-[#00ff88]/30 text-xs text-white"
                  >
                    <div className="text-[10px] font-mono uppercase text-[#00ff88] mb-1">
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
                    initial={{ opacity: 0, scale: 0.97 }}
                    animate={{ opacity: 1, scale: 1 }}
                    className="mx-auto w-full px-3 py-2 rounded-xl bg-white/[0.03] border border-white/[0.08] flex flex-wrap items-center justify-between gap-2 text-[11px] font-mono"
                  >
                    <span className="inline-flex items-center gap-1.5 text-[#00ff88] break-all">
                      <Wrench className="w-3 h-3 shrink-0" />
                      {step.text}
                    </span>
                    <span className="text-white/50 shrink-0">{step.toolMeta}</span>
                  </motion.div>
                );
              }

              return (
                <motion.div
                  key={step.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="mr-4 sm:mr-8 p-3.5 rounded-2xl bg-white/[0.04] border border-white/[0.08] text-xs text-white/90 space-y-2"
                >
                  <div className="text-[10px] font-mono uppercase text-sg-muted">
                    SentinelGraph AI
                  </div>
                  <div className="whitespace-pre-wrap leading-relaxed break-words">{step.text}</div>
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
              <div className="flex items-center gap-2 text-xs font-mono text-sg-muted px-2">
                <span className="flex gap-1">
                  <span className="w-1.5 h-1.5 rounded-full bg-[#00ff88] animate-bounce" />
                  <span className="w-1.5 h-1.5 rounded-full bg-[#00ff88] animate-bounce [animation-delay:120ms]" />
                  <span className="w-1.5 h-1.5 rounded-full bg-[#00ff88] animate-bounce [animation-delay:240ms]" />
                </span>
                Verifying tool outputs...
              </div>
            )}
          </div>
        </motion.div>

        {/* Right: Educational Breakdown + MCP Connection Card */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={inView ? { opacity: 1, y: 0 } : {}}
          transition={{ duration: 0.6, delay: 0.15, ease: [0.22, 1, 0.36, 1] }}
          className="space-y-4"
        >
          {[
            {
              icon: Database,
              title: "1. Real On-Chain Tools Only",
              desc: "The AI never queries the internet or guesses wallet balances. It only invokes deterministic SentinelGraph tools backed by PostgreSQL & Etherscan V2.",
            },
            {
              icon: Cpu,
              title: "2. Multi-Provider Resilient Cascade",
              desc: "Routes across Groq, Gemini, and OpenRouter automatically so rate limits never interrupt an investigation.",
            },
            {
              icon: ShieldCheck,
              title: "3. Deterministic Grounding Verifier",
              desc: "Every 0x transaction hash and address in the AI reply is cross-checked against tool results before rendering the Grounded badge.",
            },
            {
              icon: Terminal,
              title: "4. Connect Any External MCP Client",
              desc: "Use Claude Connectors, Cursor, or Antigravity with SentinelGraph's 11 tools, 8 resources, and 4 prompts over Streamable HTTP.",
            },
          ].map((item, idx) => {
            const Icon = item.icon;
            return (
              <div
                key={idx}
                className="glass-panel glass-panel-hover rounded-2xl p-4 flex items-start gap-3.5"
              >
                <div className="w-9 h-9 rounded-xl bg-[#00ff88]/10 border border-[#00ff88]/25 flex items-center justify-center shrink-0 mt-0.5">
                  <Icon className="w-4 h-4 text-[#00ff88]" />
                </div>
                <div className="space-y-1">
                  <div className="text-sm font-semibold text-white">{item.title}</div>
                  <div className="text-xs text-sg-muted leading-relaxed">{item.desc}</div>
                </div>
              </div>
            );
          })}

          {/* Copyable MCP Endpoint */}
          <div className="glass-panel rounded-2xl p-4 space-y-2">
            <div className="text-[11px] font-mono uppercase tracking-wider text-sg-muted">
              Remote MCP Endpoint (Streamable HTTP)
            </div>
            <div className="flex items-center justify-between gap-2 bg-white/[0.04] border border-white/[0.08] rounded-xl px-3 py-2">
              <code className="text-xs font-mono text-[#00ff88] break-all">{MCP_URL}</code>
              <button
                type="button"
                onClick={copyMcpUrl}
                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-white/[0.06] hover:bg-white/[0.12] text-xs text-white shrink-0"
              >
                {copiedUrl ? (
                  <>
                    <Check className="w-3.5 h-3.5 text-[#00ff88]" /> Copied
                  </>
                ) : (
                  <>
                    <Copy className="w-3.5 h-3.5" /> Copy
                  </>
                )}
              </button>
            </div>
          </div>
        </motion.div>
      </div>
    </section>
  );
}
