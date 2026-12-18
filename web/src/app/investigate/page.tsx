"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { AlertTriangle, ArrowDown, Bot, Loader2, Send, ShieldCheck, Wrench } from "lucide-react";
import { api, ApiClientError } from "@/lib/api";
import type { ChatResponse, ToolTraceItem, WatchlistWallet } from "@/lib/types";
import { ErrorState, shortHex } from "@/components/ui";
import { handleSmartScrollWheel, Reveal } from "@/components/MotionPrimitives";
import { InvestigatorWalkthrough } from "@/components/InvestigatorWalkthrough";
import { MarkdownMessage } from "@/components/MarkdownMessage";

interface ChatTurn {
  role: "user" | "assistant";
  content: string;
  meta?: ChatResponse;
}

const SUGGESTED_PROMPTS = [
  "What is the current data freshness, covered wallet count, and OFAC label snapshot status?",
  "Give me the risk score, behavioral profile, and findings for 0xd8da6bf26964af9d7eed9e03e53415d37aa96045 over 90 days.",
  "Check whether 0x8589427373d6d84e98730d7795d8f6f8731fda16 has sufficient data or any OFAC sanctions labels.",
  "Why is high-volume router 0x68b3465833fb72a70ecdf485e0e4c7bd8665fc45 capped and excluded as a bridge hub?",
  "Compare counterparties and Jaccard similarity between 0xd8da6bf26964af9d7eed9e03e53415d37aa96045 and 0x68b3465833fb72a70ecdf485e0e4c7bd8665fc45.",
  "List all watchlist wallets sorted by review priority and highlight any Elevated or High priority addresses.",
];

export default function InvestigatePage() {
  const [messages, setMessages] = useState<ChatTurn[]>([]);
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [wallets, setWallets] = useState<WatchlistWallet[]>([]);
  const [activeTrace, setActiveTrace] = useState<ToolTraceItem[]>([]);
  const [hasWalletParam, setHasWalletParam] = useState(false);
  const chatScrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (chatScrollRef.current) {
      chatScrollRef.current.scrollTop = chatScrollRef.current.scrollHeight;
    }
  }, [messages, loading]);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const w = (params.get("wallet") || "").trim().toLowerCase();
    if (/^0x[a-f0-9]{40}$/.test(w)) {
      setHasWalletParam(true);
      setInput(
        `Assess wallet ${w} over 90 days: summarize its risk score, triggered rules, top counterparties, and any OFAC or coverage findings.`
      );
    }
    api
      .listWallets()
      .then((res) => setWallets(res.data?.wallets || []))
      .catch(() => {});
  }, []);

  const sendMessage = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || loading) return;

    setError(null);
    setMessages((prev) => [...prev, { role: "user", content: trimmed }]);
    setInput("");
    setLoading(true);

    try {
      const res = await api.chat(trimmed, sessionId);
      setSessionId(res.data.session_id);
      setActiveTrace(res.data.tool_trace || []);
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: res.data.answer, meta: res.data },
      ]);
    } catch (err) {
      setError(
        err instanceof ApiClientError
          ? `${err.code}: ${err.message}`
          : "Failed to reach SentinelGraph AI endpoint"
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-5">
      <Reveal className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl sm:text-3xl font-semibold tracking-tight text-white">
            Investigator AI
          </h1>
          <p className="mt-1 text-xs text-sg-muted">
            Grounded multi-provider assistant backed strictly by SentinelGraph tools and deterministic DB state.{" "}
            <Link href="/docs#mcp" className="text-[#00ff88] hover:underline font-mono">
              Connect Claude / Cursor via MCP →
            </Link>
          </p>
        </div>

        {wallets.length > 0 && (
          <select
            defaultValue=""
            onChange={(e) => {
              if (e.target.value) {
                setInput(
                  `Assess wallet ${e.target.value} over 90 days and cite any findings or coverage limits.`
                );
              }
            }}
            className="px-3.5 py-2 rounded-xl glass-panel text-xs font-mono text-white w-full sm:w-auto focus:outline-none focus:border-[#00ff88]/50"
          >
            <option value="" className="bg-[#0c0c0c]">
              Insert watchlist wallet...
            </option>
            {wallets.map((w) => (
              <option key={w.address} value={w.address} className="bg-[#0c0c0c]">
                {shortHex(w.address)} ({w.band || "INSUFFICIENT_DATA"})
              </option>
            ))}
          </select>
        )}
      </Reveal>

      <InvestigatorWalkthrough defaultExpanded={!hasWalletParam} />

      {/* Animated Pointer to Live AI Chatbot */}
      <div className="flex justify-center">
        <button
          type="button"
          onClick={() =>
            document.getElementById("live-ai-chat")?.scrollIntoView({ behavior: "smooth" })
          }
          className="group inline-flex items-center gap-3 px-5 py-2.5 rounded-full bg-[#00ff88]/10 border border-[#00ff88]/35 hover:bg-[#00ff88]/15 hover:border-[#00ff88]/60 transition-all shadow-[0_0_24px_rgba(0,255,136,0.14)]"
        >
          <motion.span
            animate={{ scale: [1, 1.15, 1] }}
            transition={{ duration: 1.8, repeat: Infinity, ease: "easeInOut" }}
            className="inline-flex items-center justify-center w-6 h-6 rounded-full bg-[#00ff88]/20 text-[#00ff88]"
          >
            <Bot className="w-3.5 h-3.5" />
          </motion.span>
          <span className="text-xs font-medium text-white">
            Live Investigator AI Chatbot Below
            <span className="hidden sm:inline text-white/65 font-normal">
              {" "}
              — ask any question or run a prompt
            </span>
          </span>
          <motion.span
            animate={{ y: [0, 5, 0] }}
            transition={{ duration: 1.2, repeat: Infinity, ease: "easeInOut" }}
            className="text-[#00ff88]"
          >
            <ArrowDown className="w-4 h-4" />
          </motion.span>
        </button>
      </div>

      <div id="live-ai-chat" className="grid grid-cols-1 lg:grid-cols-3 gap-4 items-stretch">
        {/* Left: Conversation */}
        <div className="lg:col-span-2 glass-panel rounded-2xl flex flex-col min-h-0 h-[540px] lg:h-[68vh]">
          <div
            ref={chatScrollRef}
            onWheel={handleSmartScrollWheel}
            className="flex-1 min-h-0 overflow-y-auto p-4 sm:p-5 space-y-4"
          >
            {messages.length === 0 && (
              <div className="space-y-3 py-4">
                <div className="text-xs text-sg-muted">Try a suggested investigation prompt:</div>
                <div className="flex flex-col gap-2">
                  {SUGGESTED_PROMPTS.map((p) => (
                    <button
                      key={p}
                      type="button"
                      onClick={() => sendMessage(p)}
                      className="text-left p-3.5 rounded-xl glass-panel glass-panel-hover text-xs text-white/90"
                    >
                      {p}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((m, idx) => (
              <div
                key={idx}
                className={`rounded-2xl p-4 text-sm ${
                  m.role === "user"
                    ? "bg-[#00ff88]/10 border border-[#00ff88]/30 ml-4 sm:ml-10"
                    : "bg-white/[0.03] border border-white/[0.08] mr-2 sm:mr-6 space-y-2.5"
                }`}
              >
                <div className="text-[11px] font-mono uppercase text-sg-muted mb-1">
                  {m.role === "user"
                    ? "Analyst"
                    : `SentinelGraph AI (${m.meta?.provider}/${m.meta?.model})`}
                </div>
                {m.role === "user" ? (
                  <div className="whitespace-pre-wrap text-xs leading-relaxed text-white/95 break-words">
                    {m.content}
                  </div>
                ) : (
                  <MarkdownMessage content={m.content} />
                )}

                {m.meta?.grounding && (
                  <div className="pt-2.5 border-t border-white/[0.08] flex flex-wrap items-center gap-2 text-[11px] font-mono">
                    {m.meta.grounding.grounded ? (
                      <span className="inline-flex items-center gap-1.5 text-[#00ff88]">
                        <ShieldCheck className="w-3.5 h-3.5" />
                        Grounded · Checked {m.meta.grounding.checked_tx_count} tx hashes,{" "}
                        {m.meta.grounding.checked_address_count} addresses · Ungrounded: 0
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1.5 text-[#F2C94C]">
                        <AlertTriangle className="w-3.5 h-3.5" />
                        Ungrounded items:{" "}
                        {[
                          ...(m.meta.grounding.ungrounded_tx_hashes || []),
                          ...(m.meta.grounding.ungrounded_addresses || []),
                        ].join(", ")}
                      </span>
                    )}
                  </div>
                )}
              </div>
            ))}

            {loading && (
              <div className="flex items-center gap-2 text-xs text-sg-muted font-mono">
                <Loader2 className="w-4 h-4 animate-spin text-[#00ff88]" />
                Running tool calls and grounding check...
              </div>
            )}

            {error && <ErrorState message={error} />}
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage(input);
            }}
            className="p-3 sm:p-4 border-t border-white/[0.08] flex gap-2"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about a wallet's risk score, findings, or system status..."
              className="flex-1 px-3.5 py-2.5 rounded-xl bg-white/[0.04] border border-white/[0.09] text-xs text-white placeholder:text-white/40 focus:outline-none focus:border-[#00ff88]/50"
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#00ff88] text-[#050505] text-xs font-semibold hover:bg-[#00e077] disabled:opacity-35 min-h-[40px]"
            >
              <Send className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Send</span>
            </button>
          </form>
        </div>

        {/* Right: Tool Trace Panel */}
        <div className="glass-panel rounded-2xl p-4 sm:p-5 flex flex-col min-h-0 max-h-[380px] lg:max-h-none lg:h-[68vh]">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-white/70 pb-3 border-b border-white/[0.08]">
            <Wrench className="w-3.5 h-3.5 text-[#00ff88]" />
            Tool Trace ({activeTrace.length})
          </div>

          <div
            onWheel={handleSmartScrollWheel}
            className="flex-1 min-h-0 overflow-y-auto pt-3 space-y-2.5"
          >
            {activeTrace.length === 0 ? (
              <div className="text-xs text-sg-muted leading-relaxed">
                Tool calls executed by the assistant for the latest turn will appear here with
                arguments and latency.
              </div>
            ) : (
              activeTrace.map((t, i) => (
                <div
                  key={i}
                  className="p-3 rounded-xl bg-white/[0.03] border border-white/[0.08] text-xs space-y-1"
                >
                  <div className="flex items-center justify-between font-mono">
                    <span className="text-[#00ff88] font-semibold">{t.name}</span>
                    <span className="text-sg-muted">{t.latency_ms} ms</span>
                  </div>
                  <div className="font-mono text-[11px] text-sg-muted break-all">
                    args: {JSON.stringify(t.args)}
                  </div>
                  <div
                    className={`font-mono text-[11px] ${
                      t.is_error ? "text-[#FF6B63]" : "text-[#00ff88]"
                    }`}
                  >
                    status: {t.is_error ? "ERROR" : "OK"}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
