"use client";

import React, { useState } from "react";
import { BookOpen, ChevronDown, ChevronUp } from "lucide-react";

const GLOSSARY_ITEMS = [
  {
    term: "OFAC & Sanctioned Wallets",
    meaning:
      "Addresses listed on the U.S. Treasury OFAC SDN sanctions list. Included in the watchlist to verify direct sanctions detection (R-04). Quiet sanctioned wallets show Limited Activity if inactive in the 90-day window.",
  },
  {
    term: "Wallet Kind & Control Wallets",
    meaning:
      "EOA = personal private-key wallet; Smart Contract = deployed on-chain contract; Unclassified = 0 recent txs or not yet probed. Public controls (e.g., 0xd8da...6045) verify benign active wallets score Priority: Low without false positives.",
  },
  {
    term: "High-Volume Router",
    meaning:
      "Major public DeFi routers and protocols (Uniswap, Lido, etc.). Intentionally capped (Truncated) and excluded as bridge hubs in multi-hop graph traversal so normal DeFi traffic does not trigger false risk.",
  },
  {
    term: "Review Priority & Score (0–100 or N/A)",
    meaning:
      "Neutral analyst priority: Low (0–19), Moderate (20–44), Elevated (45–69), High (70–100). N/A means Limited Activity — SentinelGraph never invents or guesses scores when activity is sparse.",
  },
  {
    term: "Movements & Coverage",
    meaning:
      "Normalized ETH, internal, and ERC-20 transfers in the window. Complete = full feed fetched; Truncated = intentionally capped for high-volume routers; Partial = incomplete feed awaiting retry.",
  },
  {
    term: "Last Scored & 1h Auto-Refresh",
    meaning:
      "UTC timestamp of the latest deterministic scoring run. The backend refreshes watchlist feeds, data-quality checks, and scores automatically every 1 hour, and any newly searched 0x address is ingested on demand.",
  },
];

export function WatchlistGlossary() {
  const [open, setOpen] = useState(true);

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
