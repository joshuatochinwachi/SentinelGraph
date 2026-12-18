"use client";

import React, { useState } from "react";
import { BookOpen, ChevronDown, ChevronUp } from "lucide-react";

const GLOSSARY_ITEMS = [
  {
    term: "OFAC Label Snapshot (Treasury Date)",
    meaning:
      "Official U.S. Treasury SDN_ADVANCED.XML publication date (checked hourly by SentinelGraph). Treasury updates this file only when sanctions change. Quiet OFAC wallets show Limited Activity if inactive in the 90-day window.",
  },
  {
    term: "Kind / Class (User Wallet · Smart Contract · Unclassified)",
    meaning:
      "User Wallet = private-key wallet (EOA); Smart Contract = deployed on-chain contract; Unclassified = 0 recent txs or not yet probed. Public controls (e.g., 0xd8da...6045) verify benign active wallets score Priority: Low.",
  },
  {
    term: "High-Volume Router",
    meaning:
      "Major public DeFi routers and protocols (Uniswap, Aave, Lido, Curve). Intentionally Capped during ingestion and excluded as bridge hubs in multi-hop graph traversal so normal DeFi traffic does not trigger false risk.",
  },
  {
    term: "Review Priority & Score (0–100 or N/A)",
    meaning:
      "Neutral analyst priority: Priority: Low (0–19), Priority: Moderate (20–44), Priority: Elevated (45–69), Priority: High (70–100). N/A means Limited Activity — SentinelGraph never invents scores for sparse activity.",
  },
  {
    term: "Movements & Coverage (Complete · Capped · Partial · Pending)",
    meaning:
      "Normalized ETH, internal, and ERC-20 transfers in the 90-day window. Complete = full feed fetched; Capped = intentionally bounded for high-volume routers; Partial = incomplete feed awaiting retry; Pending = not yet ingested.",
  },
  {
    term: "Last Scored & 1h Auto-Refresh",
    meaning:
      "UTC timestamp of the latest deterministic scoring run. The backend checks OFAC SDN, refreshes benchmark feeds, runs DQ checks, and re-scores automatically every 1 hour, and ingests any searched 0x address on demand.",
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
        <div className="px-4 sm:px-5 pb-4 pt-3 border-t border-white/[0.08] space-y-3">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
            <div className="p-3.5 rounded-xl bg-[#00ff88]/[0.05] border border-[#00ff88]/25 space-y-1.5">
              <div className="text-xs font-mono font-semibold text-[#00ff88]">
                Evaluation Window: Rolling Last 90 Days (Finalized Blocks)
              </div>
              <p className="text-[11px] sm:text-xs text-white/80 leading-relaxed">
                Every score, review priority, and movement count in this watchlist table is
                computed over a <span className="text-white font-medium">rolling 90-day window</span>{" "}
                anchored to the latest finalized Ethereum block (with a 12-block finality safety
                buffer to avoid reorgs). Using 90 days keeps behavioral risk focused on recent
                activity (bursts, novel counterparties, rapid pass-through, and sanctions
                exposure) rather than years-old history. If a wallet has fewer than 5 movements in
                the last 90 days — even if it was active years ago — it is marked{" "}
                <span className="text-white font-medium">Limited Activity (N/A)</span> instead of a
                guessed score. Click <span className="text-[#00ff88] font-medium">Open →</span> on
                any wallet to switch between <span className="text-white font-medium">7d</span>,{" "}
                <span className="text-white font-medium">30d</span>, and{" "}
                <span className="text-white font-medium">90d</span> windows and inspect full
                evidence.
              </p>
            </div>

            <div className="p-3.5 rounded-xl bg-white/[0.03] border border-white/[0.12] space-y-1.5">
              <div className="text-xs font-mono font-semibold text-[#00ff88]">
                Why These Wallets Are Here (Shared Watchlist + Live Searches)
              </div>
              <p className="text-[11px] sm:text-xs text-white/80 leading-relaxed">
                This table combines a{" "}
                <span className="text-white font-medium">12-address curated benchmark baseline</span>{" "}
                (U.S. Treasury OFAC-sanctioned addresses, major DeFi infrastructure routers such as
                Uniswap, Aave, Lido, and Curve, plus benign public controls like{" "}
                <span className="font-mono text-white/90">0xd8da...6045</span> and{" "}
                <span className="font-mono text-white/90">0x0000...dead</span>) refreshed
                automatically every 1 hour — plus{" "}
                <span className="text-white font-medium">every Ethereum EOA or smart contract</span>{" "}
                searched and ingested on demand. Whenever any user pastes a{" "}
                <span className="font-mono text-[#00ff88]">0x...</span> address into the search bar
                above, SentinelGraph ingests its live mainnet history, computes its 90-day risk
                score, and persists it to the shared database so it appears in this Watchlist
                table for all visitors (sorted by score descending).
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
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

          <div className="pt-2 border-t border-white/[0.08] space-y-2.5">
            <div className="text-xs font-mono font-semibold text-white">
              Plain-English Acronym &amp; Web3 Glossary (For Non-Technical Readers)
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
              {[
                {
                  abbr: "OFAC SDN",
                  full: "Office of Foreign Assets Control — Specially Designated Nationals",
                  plain:
                    "The U.S. Treasury Department's official list of sanctioned individuals, organizations, and crypto wallet addresses.",
                },
                {
                  abbr: "EOA (User Wallet)",
                  full: "Externally Owned Account",
                  plain:
                    "A normal personal crypto wallet controlled by a private key or seed phrase (like MetaMask), not automated code.",
                },
                {
                  abbr: "Smart Contract",
                  full: "On-Chain Program Address",
                  plain:
                    "Automated software deployed on Ethereum (such as a token, vault, or trading app) rather than a human's wallet.",
                },
                {
                  abbr: "DeFi / DEX Router",
                  full: "Decentralized Finance / Decentralized Exchange",
                  plain:
                    "Public crypto apps like Uniswap, Aave, Lido, or Curve used by thousands of people. Excluded as bridge hubs to avoid false guilt.",
                },
                {
                  abbr: "ERC-20 & Internal Txs",
                  full: "Ethereum Token & Contract Transfers",
                  plain:
                    "ERC-20 covers tokens like USDC or USDT; Internal transfers are ETH movements triggered inside a smart contract.",
                },
                {
                  abbr: "Etherscan & tx_hash",
                  full: "Public Block Explorer & Transaction Receipt ID",
                  plain:
                    "Etherscan is Ethereum's public ledger viewer, and tx_hash is the unique receipt ID so anyone can verify our proof.",
                },
                {
                  abbr: "MCP",
                  full: "Model Context Protocol",
                  plain:
                    "An open standard that lets AI assistants (like Claude or Cursor) query SentinelGraph's live verified tools instead of guessing.",
                },
                {
                  abbr: "DQ Checks",
                  full: "Data Quality Verification",
                  plain:
                    "Automated database health checks verifying completeness, schema integrity, and freshness after every hourly refresh.",
                },
              ].map((a) => (
                <div
                  key={a.abbr}
                  className="p-3 rounded-xl bg-white/[0.02] border border-white/[0.06] space-y-1"
                >
                  <div className="text-xs font-mono font-semibold text-[#00ff88]">{a.abbr}</div>
                  <div className="text-[10px] font-medium text-white/85">{a.full}</div>
                  <p className="text-[11px] text-sg-muted leading-relaxed">{a.plain}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
