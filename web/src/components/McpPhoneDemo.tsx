"use client";

import React, { useEffect, useRef, useState } from "react";
import { motion } from "framer-motion";
import {
  ArrowUp,
  CheckCircle2,
  Pause,
  Play,
  Plus,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  Wifi,
  Wrench,
} from "lucide-react";
import { handleSmartScrollWheel } from "@/components/MotionPrimitives";

interface PhoneMessage {
  id: string;
  role: "user" | "tool" | "assistant";
  text: string;
  meta?: string;
}

interface PhoneTurn {
  prompt: string;
  tools: { text: string; meta: string }[];
  reply: string;
  badge: string;
}

const CLAUDE_MCP_TURNS: PhoneTurn[] = [
  {
    prompt:
      "Check 0x16beb8782c2607fd90ca93f3119df12c00255c6e on SentinelGraph, ingest its history if needed, and give me the full risk report.",
    tools: [
      {
        text: "get_wallet_profile(0x16be...5c6e)",
        meta: "24 ms · WALLET_NOT_INGESTED",
      },
      {
        text: "request_wallet_ingestion(days=365, wait=20)",
        meta: "Ingested 4,893 moves · SUCCEEDED",
      },
      {
        text: "get_wallet_risk_score(window_days=90)",
        meta: "41 ms · Score 59.00 · ELEVATED",
      },
    ],
    reply:
      "Ingestion complete & persisted to SentinelGraph.\n• Score: 59.00 / 100 (Priority: Elevated)\n• Pattern consistent with rapid pass-through & high fan-out (R-06, R-07)\n• OFAC direct touch: None observed",
    badge: "SentinelGraph MCP · Grounded",
  },
  {
    prompt: "Compare its counterparties with 0xd8da6bf26964af9d7eed9e03e53415d37aa96045 over 90d.",
    tools: [
      {
        text: "get_common_counterparties(a, b, 90d)",
        meta: "53 ms · Shared: 2 · Jaccard: 0.0112",
      },
    ],
    reply:
      "Found 2 shared counterparties (Jaccard similarity: 0.0112). Major public DeFi routers are excluded as bridge hubs to prevent false transitive links.",
    badge: "OBSERVED · Hub-Excluded",
  },
  {
    prompt: "Show all Elevated/High watchlist wallets and verify DQ checks.",
    tools: [
      {
        text: "list_watchlist_wallets(band='ELEVATED')",
        meta: "19 ms · 1 match",
      },
      {
        text: "get_data_quality_checks()",
        meta: "22 ms · DQ-01..DQ-12 PASS",
      },
    ],
    reply:
      "• 0x16be...5c6e: 59.00 Elevated (Complete)\n• All 12 automated Data Quality checks (DQ-01..DQ-12) report PASS.",
    badge: "16 Tools · 100% Real Data",
  },
];

export function McpPhoneDemo() {
  const scrollRef = useRef<HTMLDivElement>(null);
  const [paused, setPaused] = useState(false);
  const [runId, setRunId] = useState(0);
  const [messages, setMessages] = useState<PhoneMessage[]>([]);
  const [typedText, setTypedText] = useState("");
  const [thinking, setThinking] = useState(false);

  const pausedRef = useRef(paused);
  pausedRef.current = paused;

  useEffect(() => {
    let cancelled = false;

    const sleep = (ms: number) =>
      new Promise<void>((resolve) => {
        const start = Date.now();
        const tick = () => {
          if (cancelled) return resolve();
          if (!pausedRef.current && Date.now() - start >= ms) return resolve();
          setTimeout(tick, 50);
        };
        tick();
      });

    async function runLoop() {
      while (!cancelled) {
        setMessages([]);
        setTypedText("");
        setThinking(false);
        await sleep(600);

        for (let tIdx = 0; tIdx < CLAUDE_MCP_TURNS.length; tIdx++) {
          if (cancelled) break;
          const turn = CLAUDE_MCP_TURNS[tIdx];

          // Realistic character-by-character typing in the iPhone composer
          for (let i = 1; i <= turn.prompt.length; i++) {
            if (cancelled) break;
            setTypedText(turn.prompt.slice(0, i));
            await sleep(i % 5 === 0 ? 34 : 20);
          }
          await sleep(320);
          if (cancelled) break;

          setTypedText("");
          setMessages((prev) => [
            ...prev,
            { id: `u-${tIdx}`, role: "user", text: turn.prompt },
          ]);

          for (let k = 0; k < turn.tools.length; k++) {
            setThinking(true);
            await sleep(550);
            if (cancelled) break;
            setThinking(false);
            setMessages((prev) => [
              ...prev,
              {
                id: `t-${tIdx}-${k}`,
                role: "tool",
                text: turn.tools[k].text,
                meta: turn.tools[k].meta,
              },
            ]);
          }

          setThinking(true);
          await sleep(650);
          if (cancelled) break;
          setThinking(false);
          setMessages((prev) => [
            ...prev,
            {
              id: `a-${tIdx}`,
              role: "assistant",
              text: turn.reply,
              meta: turn.badge,
            },
          ]);
          await sleep(1400);
        }

        await sleep(3200);
      }
    }

    runLoop();
    return () => {
      cancelled = true;
    };
  }, [runId]);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, thinking]);

  return (
    <div className="glass-panel rounded-2xl p-4 sm:p-6 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-0.5">
          <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#00ff88]">
            <Sparkles className="w-3.5 h-3.5" />
            Live Mobile Simulation: Claude + SentinelGraph MCP
          </div>
          <p className="text-[11px] text-sg-muted">
            Watch how connecting SentinelGraph as a custom connector lets Claude ingest unseen
            wallets, run 90d scoring, compare counterparties, and verify DQ checks on the fly.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setPaused((p) => !p)}
            className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-white/[0.05] hover:bg-white/[0.1] text-[11px] font-mono text-white/85"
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
            onClick={() => setRunId((r) => r + 1)}
            className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-white/[0.05] hover:bg-white/[0.1] text-[11px] font-mono text-white/85"
          >
            <RotateCcw className="w-3 h-3 text-[#00ff88]" /> Restart
          </button>
        </div>
      </div>

      {/* Centered iPhone 14 Pro Frame */}
      <div className="flex justify-center py-1">
        <div className="relative w-full max-w-[360px] rounded-[46px] p-[11px] bg-gradient-to-b from-[#2b2f2d] via-[#151816] to-[#232724] shadow-[0_24px_70px_rgba(0,0,0,0.75),0_0_40px_rgba(0,255,136,0.12)] border border-white/15">
          {/* Inner Screen */}
          <div className="relative bg-[#060907] rounded-[36px] overflow-hidden border border-white/[0.08] flex flex-col h-[560px]">
            {/* iPhone Status Bar + Dynamic Island */}
            <div className="px-6 pt-3 pb-2 flex items-center justify-between text-[11px] font-semibold text-white/90 shrink-0">
              <span>9:41</span>
              <div className="w-24 h-6 rounded-full bg-black border border-white/10 flex items-center justify-end pr-2.5">
                <span className="w-2 h-2 rounded-full bg-[#00ff88] animate-pulse" />
              </div>
              <div className="flex items-center gap-1.5 text-[10px] font-mono text-white/80">
                <Wifi className="w-3 h-3" />
                <span>5G</span>
              </div>
            </div>

            {/* Claude Mobile App Header */}
            <div className="px-4 py-2.5 border-b border-white/[0.08] bg-white/[0.02] flex items-center justify-between shrink-0">
              <div className="flex items-center gap-2">
                <div className="w-7 h-7 rounded-lg bg-[#00ff88]/15 border border-[#00ff88]/35 flex items-center justify-center text-xs font-bold text-[#00ff88]">
                  C
                </div>
                <div>
                  <div className="text-xs font-semibold text-white">Claude Mobile</div>
                  <div className="flex items-center gap-1 text-[10px] font-mono text-[#00ff88]">
                    <CheckCircle2 className="w-2.5 h-2.5" />
                    SentinelGraph MCP · Connected
                  </div>
                </div>
              </div>
              <span className="px-2 py-0.5 rounded-full bg-white/[0.05] border border-white/[0.08] text-[9px] font-mono text-white/60">
                16 tools
              </span>
            </div>

            {/* Chat Feed */}
            <div
              ref={scrollRef}
              onWheel={handleSmartScrollWheel}
              className="flex-1 min-h-0 overflow-y-auto px-3.5 py-3 space-y-2.5"
            >
              {messages.map((m) => {
                if (m.role === "user") {
                  return (
                    <motion.div
                      key={m.id}
                      initial={{ opacity: 0, y: 6 }}
                      animate={{ opacity: 1, y: 0 }}
                      className="ml-8 p-2.5 rounded-2xl rounded-br-sm bg-[#00ff88]/15 border border-[#00ff88]/35 text-[11px] text-white leading-relaxed"
                    >
                      {m.text}
                    </motion.div>
                  );
                }
                if (m.role === "tool") {
                  return (
                    <motion.div
                      key={m.id}
                      initial={{ opacity: 0, x: -4 }}
                      animate={{ opacity: 1, x: 0 }}
                      className="px-2.5 py-1.5 rounded-xl bg-white/[0.03] border border-white/[0.08] font-mono text-[10px] space-y-0.5"
                    >
                      <div className="flex items-center gap-1.5 text-[#00ff88]">
                        <Wrench className="w-2.5 h-2.5 shrink-0" />
                        <span className="truncate">{m.text}</span>
                      </div>
                      {m.meta && <div className="text-sg-muted pl-4">{m.meta}</div>}
                    </motion.div>
                  );
                }
                return (
                  <motion.div
                    key={m.id}
                    initial={{ opacity: 0, y: 6 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="mr-4 p-2.5 rounded-2xl rounded-bl-sm bg-white/[0.04] border border-white/[0.1] text-[11px] text-white/90 whitespace-pre-line leading-relaxed space-y-1.5"
                  >
                    <div>{m.text}</div>
                    {m.meta && (
                      <div className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-[#00ff88]/10 border border-[#00ff88]/25 text-[9px] font-mono text-[#00ff88]">
                        <ShieldCheck className="w-2.5 h-2.5" />
                        {m.meta}
                      </div>
                    )}
                  </motion.div>
                );
              })}

              {thinking && (
                <div className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-white/[0.03] border border-white/[0.08] text-[10px] font-mono text-sg-muted">
                  <span className="w-1.5 h-1.5 rounded-full bg-[#00ff88] animate-ping" />
                  Claude is calling SentinelGraph MCP...
                </div>
              )}
            </div>

            {/* Live Typing Composer Bar */}
            <div className="p-3 border-t border-white/[0.08] bg-[#040705] shrink-0">
              <div className="flex items-end gap-2 rounded-2xl bg-white/[0.04] border border-white/[0.1] px-3 py-2">
                <div className="w-6 h-6 rounded-full bg-[#00ff88]/15 border border-[#00ff88]/30 flex items-center justify-center text-[#00ff88] shrink-0">
                  <Plus className="w-3.5 h-3.5" />
                </div>
                <div className="flex-1 min-h-[20px] max-h-[54px] overflow-hidden text-[11px] text-white/90 leading-snug">
                  {typedText ? (
                    <>
                      {typedText}
                      <span className="inline-block w-1.5 h-3.5 ml-0.5 align-middle bg-[#00ff88] animate-pulse" />
                    </>
                  ) : (
                    <span className="text-white/35">Ask Claude with SentinelGraph MCP...</span>
                  )}
                </div>
                <div
                  className={`w-6 h-6 rounded-full flex items-center justify-center shrink-0 transition-colors ${
                    typedText
                      ? "bg-[#00ff88] text-[#050505]"
                      : "bg-white/[0.08] text-white/35"
                  }`}
                >
                  <ArrowUp className="w-3.5 h-3.5" />
                </div>
              </div>
              <div className="mt-2 mx-auto w-28 h-1 rounded-full bg-white/20" />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
