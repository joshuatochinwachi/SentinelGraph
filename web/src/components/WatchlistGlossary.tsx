"use client";

import React, { useState } from "react";
import { BookOpen, ChevronDown, ChevronUp } from "lucide-react";

const GLOSSARY_ITEMS = [
  {
    term: "OFAC & Sanctioned Wallets",
    meaning:
      "Addresses listed on the U.S. Treasury OFAC SDN sanctions list. Included in the watchlist to test direct sanctions detection (R-04). Quiet sanctioned wallets show INSUFFICIENT_DATA if inactive in the 90d window.",
  },
  {
    term: "EOA vs. Contract & Control Wallets",
    meaning:
      "EOA = human private-key wallet; CONTRACT = smart-contract code; UNKNOWN = 0 recent txs / not yet probed. Public controls (e.g., 0xd8da...6045) verify benign active wallets score LOW without false positives.",
  },
  {
    term: "HIGH_VOLUME_ENTITY",
    meaning:
      "Major public DeFi routers/protocols (Uniswap, Lido, etc.). Intentionally capped (TRUNCATED) and excluded as bridge hubs in multi-hop graph traversal so normal DeFi traffic does not trigger false risk.",
  },
  {
    term: "Review Priority & Score (0–100 or —)",
    meaning:
      "Neutral analyst priority: LOW (0–19), MODERATE (20–44), ELEVATED (45–69), HIGH (70–100). A dash (—) means INSUFFICIENT_DATA — SentinelGraph never invents scores for sparse activity.",
  },
  {
    term: "Movements & Coverage",
    meaning:
      "Normalized ETH, internal, and ERC-20 transfers in the window. COMPLETE = full feed fetched; TRUNCATED = intentionally capped for high-volume routers; PARTIAL = incomplete feed awaiting retry.",
  },
  {
    term: "Last Scored & 1h Auto-Refresh",
    meaning:
      "Timestamp of the latest deterministic scoring run. The backend refreshes watchlist feeds, DQ checks, and scores automatically every 1 hour, and any new searched 0x address is ingested on demand.",
  },
];

export function WatchlistGlossary() {
  const [open, setOpen] = useState(false);

  return (
    <div className="glass-panel rounded-2xl overflow-hidden">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="w-full px-4 sm:px-5 py-3 flex items-center justify-between gap-3 text-left hover:bg-white/[0.02] transition-colors"
      >
        <span className="inline-flex items-center gap-2 text-xs font-medium text-white">
          <BookOpen className="w-3.5 h-3.5 text-[#00ff88]" />
          Metrics &amp; Table Glossary (Column &amp; Status Guide)
        </span>
        <span className="inline-flex items-center gap-1 text-[11px] font-mono text-[#00ff88]">
          {open ? (
            <>
              Hide <ChevronUp className="w-3.5 h-3.5" />
            </>
          ) : (
            <>
              Explain Columns <ChevronDown className="w-3.5 h-3.5" />
            </>
          )}
        </span>
      </button>

      {open && (
        <div className="px-4 sm:px-5 pb-4 pt-2 border-t border-white/[0.08] grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {GLOSSARY_ITEMS.map((item) => (
            <div
              key={item.term}
              className="p-3 rounded-xl bg-white/[0.03] border border-white/[0.07] space-y-1"
            >
              <div className="text-xs font-mono font-semibold text-[#00ff88]">{item.term}</div>
              <p className="text-[11px] text-sg-muted leading-relaxed">{item.meaning}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
