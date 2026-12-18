"use client";

import React, { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { ArrowRight, ArrowUpDown, RefreshCw, Search, Sparkles } from "lucide-react";
import { api, ApiClientError } from "@/lib/api";
import type { SystemStatus, WatchlistWallet } from "@/lib/types";
import {
  AddressChip,
  BandChip,
  CoverageBadge,
  DataAsOf,
  EmptyState,
  ErrorState,
  formatKindClass,
  formatUtcDateTime,
  MetricCard,
} from "@/components/ui";
import { Reveal } from "@/components/MotionPrimitives";
import { OnboardingGuide } from "@/components/OnboardingGuide";
import { WatchlistGlossary } from "@/components/WatchlistGlossary";

const BANDS: { key: string; label: string }[] = [
  { key: "ALL", label: "All" },
  { key: "HIGH", label: "High" },
  { key: "ELEVATED", label: "Elevated" },
  { key: "MODERATE", label: "Moderate" },
  { key: "LOW", label: "Low" },
  { key: "INSUFFICIENT_DATA", label: "Limited Activity" },
];

export default function WatchlistPage() {
  const router = useRouter();
  const [wallets, setWallets] = useState<WatchlistWallet[]>([]);
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [dataAsOf, setDataAsOf] = useState<string | null>(null);
  const [bandFilter, setBandFilter] = useState<string>("ALL");
  const [searchInput, setSearchInput] = useState("");
  const [sortDesc, setSortDesc] = useState(true);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [wRes, sRes] = await Promise.all([api.listWallets(), api.getSystemStatus()]);
      setWallets(wRes.data?.wallets || []);
      setStatus(sRes.data || null);
      setDataAsOf(sRes.meta?.data_as_of || sRes.data?.latest_coverage_at || null);
    } catch (err) {
      setError(
        err instanceof ApiClientError ? err.message : "Failed to connect to SentinelGraph API"
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const filtered = useMemo(() => {
    const q = searchInput.trim().toLowerCase();
    const list = wallets.filter((w) => {
      const matchBand = bandFilter === "ALL" || (w.band || "INSUFFICIENT_DATA") === bandFilter;
      const matchQ =
        !q ||
        w.address.toLowerCase().includes(q) ||
        (w.entity_class || "").toLowerCase().includes(q);
      return matchBand && matchQ;
    });
    return [...list].sort((a, b) => {
      const sa = a.score ?? -1;
      const sb = b.score ?? -1;
      return sortDesc ? sb - sa : sa - sb;
    });
  }, [wallets, bandFilter, searchInput, sortDesc]);

  const bandCounts = useMemo(() => {
    const counts: Record<string, number> = {
      HIGH: 0,
      ELEVATED: 0,
      MODERATE: 0,
      LOW: 0,
      INSUFFICIENT_DATA: 0,
    };
    for (const w of wallets) {
      const b = (w.band || "INSUFFICIENT_DATA").toUpperCase();
      counts[b] = (counts[b] || 0) + 1;
    }
    return counts;
  }, [wallets]);

  const onSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const q = searchInput.trim();
    if (/^0x[a-fA-F0-9]{40}$/.test(q)) {
      router.push(`/wallet/${q.toLowerCase()}`);
    }
  };

  const snap = status?.label_snapshots?.[0];
  const snapDate = snap?.published_at
    ? new Date(snap.published_at).toISOString().slice(0, 10)
    : "—";

  return (
    <div className="space-y-6 sm:space-y-8">
      {/* Hero Header */}
      <Reveal className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#00ff88]/10 border border-[#00ff88]/25 text-[#00ff88] text-[11px] font-mono">
              <Sparkles className="w-3 h-3" />
              REAL ON-CHAIN EVIDENCE · ZERO FABRICATED DATA
            </div>
            <div className="inline-flex items-center px-2.5 py-1 rounded-full bg-white/[0.04] border border-white/[0.12] text-white/75 text-[11px] font-mono">
              WINDOW: LAST 90 DAYS
            </div>
          </div>
          <h1 className="text-2xl sm:text-3xl font-semibold tracking-tight text-white">
            Watchlist &amp; Coverage
          </h1>
          <DataAsOf value={dataAsOf} />
        </div>
        <button
          type="button"
          onClick={loadData}
          className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl glass-panel glass-panel-hover text-xs font-medium text-white self-start sm:self-auto min-h-[40px]"
        >
          <RefreshCw className={`w-3.5 h-3.5 text-[#00ff88] ${loading ? "animate-spin" : ""}`} />
          Refresh Feed
        </button>
      </Reveal>

      {/* Search Bar */}
      <Reveal delay={0.05}>
        <form onSubmit={onSearchSubmit} className="flex flex-col sm:flex-row gap-2.5">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-sg-muted absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              placeholder="Filter watchlist or paste any 0x... Ethereum address to inspect / ingest"
              className="w-full pl-10 pr-4 py-3 rounded-xl glass-panel text-sm font-mono text-white placeholder:text-white/40 focus:outline-none focus:border-[#00ff88]/50 transition-colors"
            />
          </div>
          <button
            type="submit"
            disabled={!/^0x[a-fA-F0-9]{40}$/.test(searchInput.trim())}
            className="px-5 py-3 rounded-xl bg-[#00ff88] text-[#050505] text-xs font-semibold hover:bg-[#00e077] disabled:opacity-35 disabled:cursor-not-allowed transition-all shadow-[0_0_20px_rgba(0,255,136,0.2)] min-h-[44px]"
          >
            Inspect Address
          </button>
        </form>
      </Reveal>

      <OnboardingGuide
        storageKey="sg_guide_home_v2"
        heading="Quick Start: How to Use SentinelGraph"
        steps={[
          {
            title: "Search or Paste Any 0x Address",
            detail:
              "Filter the table or paste any Ethereum wallet or smart-contract address above. Unseen addresses are automatically ingested from Ethereum mainnet and added to this shared watchlist.",
          },
          {
            title: "Read the 90-Day Score & Priority",
            detail:
              "Scores (0–100) measure deterministic behavioral signals over the last 90 days. Quiet wallets (<5 recent moves) show Limited Activity (N/A) because SentinelGraph never guesses.",
          },
          {
            title: "Inspect Evidence & Transactions",
            detail:
              "Click Open → on any row to view 30d/90d/180d activity charts, triggered rules (R-01 to R-08), and clickable Etherscan tx_hash receipts for independent verification.",
          },
          {
            title: "Explore Counterparty Connections",
            detail:
              "Trace who a wallet transacts with and how addresses connect across hops. Major public DeFi routers are excluded as bridge hubs to prevent false-positive links.",
          },
          {
            title: "Ask Investigate AI",
            detail:
              "Use the Investigate AI tab to ask questions in plain English. Watch live backend tool calls execute and verify every cited transaction hash with the Grounded badge.",
          },
          {
            title: "Connect External AI via MCP",
            detail:
              "Plug Claude Desktop, Cursor, or any MCP-compatible assistant into our live MCP server so your AI reads real SentinelGraph evidence. See the Docs tab for setup.",
          },
        ]}
      />

      {/* KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
        <Reveal delay={0.08}>
          <MetricCard
            label="Wallets Covered"
            value={wallets.length}
            sub={`High / Elevated: ${bandCounts.HIGH + bandCounts.ELEVATED}`}
          />
        </Reveal>
        <Reveal delay={0.12}>
          <MetricCard
            label="Moderate / Low"
            value={`${bandCounts.MODERATE} / ${bandCounts.LOW}`}
            sub={`Limited activity: ${bandCounts.INSUFFICIENT_DATA}`}
          />
        </Reveal>
        <Reveal delay={0.16}>
          <MetricCard
            label="OFAC Label Snapshot"
            value={snapDate}
            sub={`Treasury publish date · ${snap?.record_count ?? 0} EVM addrs`}
          />
        </Reveal>
        <Reveal delay={0.2}>
          <MetricCard
            label="Core Transactions"
            value={(status?.core_transactions ?? 0).toLocaleString()}
            sub={
              status?.latest_coverage_at
                ? `Updated ${new Date(status.latest_coverage_at).toLocaleDateString()}`
                : "Live Railway Postgres"
            }
          />
        </Reveal>
      </div>

      {error && <ErrorState message={error} />}

      {/* Filter Pills + Sort */}
      <Reveal delay={0.22} className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex flex-wrap gap-1.5">
          {BANDS.map((b) => (
            <button
              key={b.key}
              type="button"
              onClick={() => setBandFilter(b.key)}
              className={`px-3.5 py-1.5 rounded-full text-xs font-medium border transition-all min-h-[34px] ${
                bandFilter === b.key
                  ? "bg-[#00ff88]/15 border-[#00ff88]/45 text-[#00ff88]"
                  : "glass-panel text-white/65 hover:text-white"
              }`}
            >
              {b.label}
            </button>
          ))}
        </div>

        <button
          type="button"
          onClick={() => setSortDesc((v) => !v)}
          className="inline-flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-full text-xs glass-panel glass-panel-hover text-white/75 self-start sm:self-auto min-h-[34px]"
        >
          <ArrowUpDown className="w-3.5 h-3.5 text-[#00ff88]" />
          Score {sortDesc ? "Desc" : "Asc"}
        </button>
      </Reveal>

      {/* Watchlist Data */}
      <WatchlistGlossary />
      {loading ? (
        <div className="glass-panel rounded-2xl p-10 text-center text-xs font-mono text-sg-muted">
          Loading Ethereum mainnet watchlist...
        </div>
      ) : filtered.length === 0 ? (
        <EmptyState
          title="No wallets match this filter"
          description="Clear the band filter or paste any 0x40 hex Ethereum address above to inspect or request ingestion."
        />
      ) : (
        <>
          {/* Mobile Cards (< md) */}
          <div className="grid grid-cols-1 gap-3 md:hidden">
            {filtered.map((w) => (
              <Link
                key={w.address}
                href={`/wallet/${w.address}`}
                className="glass-panel glass-panel-hover rounded-2xl p-4 space-y-3 block"
              >
                <div className="flex items-center justify-between gap-2">
                  <AddressChip address={w.address} />
                  <span className="font-mono text-sm font-semibold text-white">
                    {w.score !== null && w.score !== undefined ? Number(w.score).toFixed(2) : "N/A"}
                  </span>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <BandChip band={w.band} />
                  <CoverageBadge status={w.coverage_status} />
                </div>
                <div className="flex items-center justify-between text-[11px] text-sg-muted pt-1 border-t border-white/[0.06]">
                  <span>
                    {formatKindClass(w.address_kind, w.entity_class)} ·{" "}
                    {(w.movement_count ?? 0).toLocaleString()} movs
                  </span>
                  <span className="text-[#00ff88] inline-flex items-center gap-1">
                    Open <ArrowRight className="w-3 h-3" />
                  </span>
                </div>
              </Link>
            ))}
          </div>

          {/* Desktop / Tablet Table (>= md) */}
          <Reveal delay={0.24} className="hidden md:block overflow-x-auto glass-panel rounded-2xl">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-white/[0.08] bg-white/[0.02] text-white/55 uppercase tracking-wider">
                <tr>
                  <th className="px-4 py-3.5">Address</th>
                  <th className="px-4 py-3.5">Kind / Class</th>
                  <th className="px-4 py-3.5">Review Priority</th>
                  <th className="px-4 py-3.5 text-right">Score</th>
                  <th className="px-4 py-3.5 text-right">Movements</th>
                  <th className="px-4 py-3.5">Coverage</th>
                  <th className="px-4 py-3.5">Last Scored</th>
                  <th className="px-4 py-3.5 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.06]">
                {filtered.map((w) => (
                  <tr key={w.address} className="hover:bg-[#00ff88]/[0.03] transition-colors">
                    <td className="px-4 py-3.5">
                      <AddressChip address={w.address} linkToWallet />
                    </td>
                    <td className="px-4 py-3.5 text-sg-muted">
                      {formatKindClass(w.address_kind, w.entity_class)}
                    </td>
                    <td className="px-4 py-3.5">
                      <BandChip band={w.band} />
                    </td>
                    <td className="px-4 py-3.5 text-right font-mono font-semibold text-white">
                      {w.score !== null && w.score !== undefined ? (
                        Number(w.score).toFixed(2)
                      ) : (
                        <span className="text-sg-muted font-normal">N/A</span>
                      )}
                    </td>
                    <td className="px-4 py-3.5 text-right font-mono text-sg-muted">
                      {(w.movement_count ?? 0).toLocaleString()}
                    </td>
                    <td className="px-4 py-3.5">
                      <CoverageBadge status={w.coverage_status} />
                    </td>
                    <td className="px-4 py-3.5 text-sg-muted whitespace-nowrap">
                      {w.computed_at ? formatUtcDateTime(w.computed_at) : "Pending"}
                    </td>
                    <td className="px-4 py-3.5 text-right">
                      <Link
                        href={`/wallet/${w.address}`}
                        className="inline-flex items-center gap-1 text-[#00ff88] hover:underline font-medium"
                      >
                        Open <ArrowRight className="w-3 h-3" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Reveal>
        </>
      )}
    </div>
  );
}
