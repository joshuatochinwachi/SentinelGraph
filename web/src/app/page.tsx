"use client";

import React, { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Search, ArrowUpDown, RefreshCw } from "lucide-react";
import { api, ApiClientError } from "@/lib/api";
import type { SystemStatus, WatchlistWallet } from "@/lib/types";
import {
  AddressChip,
  BandChip,
  CoverageBadge,
  DataAsOf,
  EmptyState,
  ErrorState,
  MetricCard,
} from "@/components/ui";

const BANDS = ["ALL", "HIGH", "ELEVATED", "MODERATE", "LOW", "INSUFFICIENT_DATA"] as const;

export default function DashboardPage() {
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
      setWallets(wRes.data.wallets);
      setStatus(sRes.data);
      setDataAsOf(sRes.meta.data_as_of || sRes.data.latest_coverage_at);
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
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-sg-text">Watchlist &amp; Coverage</h1>
          <DataAsOf value={dataAsOf} />
        </div>
        <button
          type="button"
          onClick={loadData}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-sg-surface1 border border-sg-border text-xs text-sg-text hover:bg-sg-surface2 self-start"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      <form onSubmit={onSearchSubmit} className="flex flex-col sm:flex-row gap-2">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-sg-muted absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            placeholder="Filter watchlist or enter any 0x... Ethereum address to inspect / ingest"
            className="w-full pl-9 pr-4 py-2.5 rounded-lg bg-sg-surface1 border border-sg-border text-sm font-mono text-sg-text placeholder:text-sg-muted focus:outline-none focus:border-sg-accent"
          />
        </div>
        <button
          type="submit"
          disabled={!/^0x[a-fA-F0-9]{40}$/.test(searchInput.trim())}
          className="px-4 py-2.5 rounded-lg bg-sg-accent text-sg-bg text-xs font-semibold hover:bg-sg-accentStrong disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
        >
          Inspect Address
        </button>
      </form>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <MetricCard
          label="Wallets Covered"
          value={wallets.length}
          sub={`High/Elevated: ${bandCounts.HIGH + bandCounts.ELEVATED}`}
        />
        <MetricCard
          label="Moderate / Low"
          value={`${bandCounts.MODERATE} / ${bandCounts.LOW}`}
          sub={`Insufficient data: ${bandCounts.INSUFFICIENT_DATA}`}
        />
        <MetricCard
          label="OFAC Label Snapshot"
          value={snapDate}
          sub={`${snap?.source || "OFAC SDN"} (${snap?.record_count ?? 0} addrs)`}
        />
        <MetricCard
          label="Core Transactions"
          value={(status?.core_transactions ?? 0).toLocaleString()}
          sub={
            status?.latest_coverage_at
              ? `Coverage: ${new Date(status.latest_coverage_at).toLocaleDateString()}`
              : "Live Postgres"
          }
        />
      </div>

      {error && <ErrorState message={error} />}

      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap gap-1.5">
          {BANDS.map((b) => (
            <button
              key={b}
              type="button"
              onClick={() => setBandFilter(b)}
              className={`px-2.5 py-1 rounded text-xs font-mono border transition-colors ${
                bandFilter === b
                  ? "bg-sg-surface2 border-sg-accent text-sg-accent"
                  : "bg-sg-surface1 border-sg-border text-sg-muted hover:text-sg-text"
              }`}
            >
              {b}
            </button>
          ))}
        </div>

        <button
          type="button"
          onClick={() => setSortDesc((v) => !v)}
          className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded text-xs bg-sg-surface1 border border-sg-border text-sg-muted hover:text-sg-text"
        >
          <ArrowUpDown className="w-3.5 h-3.5" />
          Score {sortDesc ? "Desc" : "Asc"}
        </button>
      </div>

      {loading ? (
        <div className="bg-sg-surface1 border border-sg-border rounded-lg p-8 text-center text-xs text-sg-muted">
          Loading watchlist...
        </div>
      ) : filtered.length === 0 ? (
        <EmptyState
          title="No wallets match this filter"
          description="Clear the band filter or enter any 0x40 hex Ethereum address above to inspect or request ingestion."
        />
      ) : (
        <div className="overflow-x-auto bg-sg-surface1 border border-sg-border rounded-lg">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-sg-border bg-sg-surface2/60 text-sg-muted uppercase tracking-wider">
              <tr>
                <th className="px-4 py-3">Address</th>
                <th className="px-4 py-3">Kind / Class</th>
                <th className="px-4 py-3">Review Priority</th>
                <th className="px-4 py-3 text-right">Score</th>
                <th className="px-4 py-3 text-right">Movements</th>
                <th className="px-4 py-3">Coverage</th>
                <th className="px-4 py-3">Last Scored</th>
                <th className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-sg-border">
              {filtered.map((w) => (
                <tr key={w.address} className="hover:bg-sg-surface2/40 transition-colors">
                  <td className="px-4 py-3">
                    <AddressChip address={w.address} linkToWallet />
                  </td>
                  <td className="px-4 py-3 font-mono text-sg-muted">
                    {w.address_kind || "UNKNOWN"}
                    {w.entity_class && w.entity_class !== "NONE" ? ` · ${w.entity_class}` : ""}
                  </td>
                  <td className="px-4 py-3">
                    <BandChip band={w.band} />
                  </td>
                  <td className="px-4 py-3 text-right font-mono font-semibold text-sg-text">
                    {w.score !== null && w.score !== undefined ? Number(w.score).toFixed(2) : "—"}
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-sg-muted">
                    {w.movement_count.toLocaleString()}
                  </td>
                  <td className="px-4 py-3">
                    <CoverageBadge status={w.coverage_status} />
                  </td>
                  <td className="px-4 py-3 font-mono text-sg-muted">
                    {w.computed_at ? new Date(w.computed_at).toLocaleString() : "—"}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <Link
                      href={`/wallet/${w.address}`}
                      className="text-sg-accent hover:underline font-medium"
                    >
                      Open →
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
