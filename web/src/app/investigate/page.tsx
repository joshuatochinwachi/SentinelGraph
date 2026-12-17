"use client";

import React, { useEffect, useState } from "react";
import { Send, Loader2, ShieldCheck, AlertTriangle, Wrench } from "lucide-react";
import { api, ApiClientError } from "@/lib/api";
import type { ChatResponse, ToolTraceItem, WatchlistWallet } from "@/lib/types";
import { ErrorState, shortHex } from "@/components/ui";

interface ChatTurn {
  role: "user" | "assistant";
  content: string;
  meta?: ChatResponse;
}

const SUGGESTED_PROMPTS = [
  "What is the current data freshness and label snapshot status?",
  "Give me the risk score and findings for 0xd8da6bf26964af9d7eed9e03e53415d37aa96045 over 90 days.",
  "Check whether 0x8589427373d6d84e98730d7795d8f6f8731fda16 has sufficient data or any OFAC findings.",
];

export default function InvestigatePage() {
  const [messages, setMessages] = useState<ChatTurn[]>([]);
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [wallets, setWallets] = useState<WatchlistWallet[]>([]);
  const [activeTrace, setActiveTrace] = useState<ToolTraceItem[]>([]);

  useEffect(() => {
    api
      .listWallets()
      .then((res) => setWallets(res.data.wallets))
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
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
        <div>
          <h1 className="text-xl font-semibold text-sg-text">Investigator AI</h1>
          <p className="text-xs text-sg-muted">
            Grounded multi-provider assistant backed strictly by SentinelGraph tools and deterministic DB state.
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
            className="px-3 py-1.5 rounded bg-sg-surface1 border border-sg-border text-xs font-mono text-sg-text"
          >
            <option value="">Insert watchlist wallet...</option>
            {wallets.map((w) => (
              <option key={w.address} value={w.address}>
                {shortHex(w.address)} ({w.band || "INSUFFICIENT_DATA"})
              </option>
            ))}
          </select>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Left: Conversation */}
        <div className="lg:col-span-2 bg-sg-surface1 border border-sg-border rounded-lg flex flex-col h-[68vh]">
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {messages.length === 0 && (
              <div className="space-y-3 py-6">
                <div className="text-xs text-sg-muted">Try a suggested investigation prompt:</div>
                <div className="flex flex-col gap-2">
                  {SUGGESTED_PROMPTS.map((p) => (
                    <button
                      key={p}
                      type="button"
                      onClick={() => sendMessage(p)}
                      className="text-left p-3 rounded-lg bg-sg-surface2 border border-sg-border text-xs text-sg-text hover:border-sg-accent transition-colors"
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
                className={`rounded-lg p-3.5 text-sm ${
                  m.role === "user"
                    ? "bg-sg-accent/15 border border-sg-accent/30 ml-8"
                    : "bg-sg-surface2 border border-sg-border mr-4 space-y-2.5"
                }`}
              >
                <div className="text-[11px] font-mono uppercase text-sg-muted mb-1">
                  {m.role === "user"
                    ? "Analyst"
                    : `SentinelGraph AI (${m.meta?.provider}/${m.meta?.model})`}
                </div>
                <div className="whitespace-pre-wrap text-xs leading-relaxed text-sg-text">
                  {m.content}
                </div>

                {m.meta?.grounding && (
                  <div className="pt-2 border-t border-sg-border flex flex-wrap items-center gap-2 text-[11px] font-mono">
                    {m.meta.grounding.grounded ? (
                      <span className="inline-flex items-center gap-1 text-sg-pass">
                        <ShieldCheck className="w-3.5 h-3.5" />
                        Grounded · Checked {m.meta.grounding.checked_tx_count} tx hashes,{" "}
                        {m.meta.grounding.checked_address_count} addresses · Ungrounded: 0
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-sg-warn">
                        <AlertTriangle className="w-3.5 h-3.5" />
                        Ungrounded items:{" "}
                        {[
                          ...m.meta.grounding.ungrounded_tx_hashes,
                          ...m.meta.grounding.ungrounded_addresses,
                        ].join(", ")}
                      </span>
                    )}
                  </div>
                )}
              </div>
            ))}

            {loading && (
              <div className="flex items-center gap-2 text-xs text-sg-muted font-mono">
                <Loader2 className="w-4 h-4 animate-spin text-sg-accent" />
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
            className="p-3 border-t border-sg-border flex gap-2"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about a wallet's risk score, findings, or system status..."
              className="flex-1 px-3 py-2 rounded-lg bg-sg-surface2 border border-sg-border text-xs text-sg-text placeholder:text-sg-muted focus:outline-none focus:border-sg-accent"
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-sg-accent text-sg-bg text-xs font-semibold hover:bg-sg-accentStrong disabled:opacity-40"
            >
              <Send className="w-3.5 h-3.5" />
              Send
            </button>
          </form>
        </div>

        {/* Right: Tool Trace Panel */}
        <div className="bg-sg-surface1 border border-sg-border rounded-lg p-4 flex flex-col h-[68vh]">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-sg-muted pb-3 border-b border-sg-border">
            <Wrench className="w-3.5 h-3.5 text-sg-accent" />
            Tool Trace ({activeTrace.length})
          </div>

          <div className="flex-1 overflow-y-auto pt-3 space-y-2.5">
            {activeTrace.length === 0 ? (
              <div className="text-xs text-sg-muted">
                Tool calls executed by the assistant for the latest turn will appear here with
                arguments and latency.
              </div>
            ) : (
              activeTrace.map((t, i) => (
                <div
                  key={i}
                  className="p-2.5 rounded bg-sg-surface2 border border-sg-border text-xs space-y-1"
                >
                  <div className="flex items-center justify-between font-mono">
                    <span className="text-sg-accent font-semibold">{t.name}</span>
                    <span className="text-sg-muted">{t.latency_ms} ms</span>
                  </div>
                  <div className="font-mono text-[11px] text-sg-muted break-all">
                    args: {JSON.stringify(t.args)}
                  </div>
                  <div
                    className={`font-mono text-[11px] ${
                      t.is_error ? "text-sg-fail" : "text-sg-pass"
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
