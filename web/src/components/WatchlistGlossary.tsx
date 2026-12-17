"use client";

import React, { useState } from "react";
import { BookOpen, ChevronDown, ChevronUp } from "lucide-react";

const GLOSSARY_ITEMS = [
  {
    term: "Kind / Class",
    meaning:
      "EOA (human/keyed wallet), CONTRACT (smart contract), or UNKNOWN (not yet probed / 0 recent txs). HIGH_VOLUME_ENTITY marks major DEX routers/protocols so they aren't misflagged.",
  },
  {
    term: "Review Priority",
    meaning:
      "Neutral analyst priority band: LOW (0–19), MODERATE (20–44), ELEVATED (45–69), HIGH (70–100), or INSUFFICIENT_DATA when recent activity is too sparse or capped.",
  },
  {
    term: "Score (0–100 or —)",
    meaning:
      "Deterministic sum of triggered rules (R-01..R-08). A dash (—) means INSUFFICIENT_DATA — SentinelGraph never invents a score when a wallet had 0 recent movements.",
  },
  {
    term: "Movements",
    meaning:
      "Normalized native ETH, internal, and ERC-20 token transfers observed for that wallet inside the current ingested block window.",
  },
  {
    term: "Coverage",
    meaning:
      "COMPLETE = full feed retrieved for the block window. TRUNCATED = intentionally capped at max records (used for huge infrastructure routers like Uniswap/Lido). PARTIAL = feed incomplete.",
  },
  {
    term: "Last Scored & Auto-Refresh",
    meaning:
      "Timestamp of the latest deterministic scoring run. The Railway backend automatically refreshes watchlist feeds, DQ checks, and scores every 6 hours.",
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
          Metrics &amp; Table Glossary — What each column and status means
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
