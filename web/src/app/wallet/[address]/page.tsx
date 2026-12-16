"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, ChevronDown, ChevronRight, Download, Loader2, Network } from "lucide-react";
import { api, ApiClientError } from "@/lib/api";
import type {
  CommonCounterpartiesData,
  CounterpartyItem,
  Finding,
  JobStatus,
  RelationshipsData,
  RiskData,
  TransactionItem,
  WalletProfile,
} from "@/lib/types";
import {
  AddressChip,
  BandChip,
  CoverageBadge,
  DataAsOf,
  EmptyState,
  ErrorState,
  EvidenceKindChip,
  MetricCard,
  TxHashLink,
} from "@/components/ui";

type TabKey = "overview" | "findings" | "relationships" | "transactions" | "method";

export default function WalletDetailPage() {
  const params = useParams<{ address: string }>();
  const address = (params?.address || "").toLowerCase();

  const [windowDays, setWindowDays] = useState<number>(90);
  const [tab, setTab] = useState<TabKey>("overview");

  const [risk, setRisk] = useState<RiskData | null>(null);
  const [profile, setProfile] = useState<WalletProfile | null>(null);
  const [dataAsOf, setDataAsOf] = useState<string | null>(null);
  const [notIngested, setNotIngested] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [job, setJob] = useState<JobStatus | null>(null);
  const [ingesting, setIngesting] = useState(false);

  // Relationships & counterparties
  const [depth, setDepth] = useState(2);
  const [rels, setRels] = useState<RelationshipsData | null>(null);
  const [counterparties, setCounterparties] = useState<CounterpartyItem[]>([]);
  const [compareAddr, setCompareAddr] = useState("");
  const [commonRes, setCommonRes] = useState<CommonCounterpartiesData | null>(null);
  const [compareErr, setCompareErr] = useState<string | null>(null);

  // Transactions
  const [txs, setTxs] = useState<TransactionItem[]>([]);
  const [txCursor, setTxCursor] = useState<string | null>(null);
  const [txDir, setTxDir] = useState<string>("");
  const [txLoading, setTxLoading] = useState(false);

  const loadCore = useCallback(async () => {
    if (!address) return;
    setLoading(true);
    setError(null);
    setNotIngested(false);
    try {
      const res = await api.getWalletSummary(address, windowDays);
      setRisk(res.data.summary);
      setProfile(res.data.profile_meta);
      setDataAsOf(res.meta.data_as_of);
    } catch (err) {
      if (err instanceof ApiClientError && err.code === "WALLET_NOT_INGESTED") {
        setNotIngested(true);
      } else {
        setError(err instanceof ApiClientError ? err.message : "Failed to load wallet");
      }
    } finally {
      setLoading(false);
    }
  }, [address, windowDays]);

  useEffect(() => {
    loadCore();
  }, [loadCore]);

  useEffect(() => {
    if (tab === "relationships" && !notIngested && address) {
      Promise.all([
        api.getWalletRelationships(address, depth, windowDays),
        api.getWalletCounterparties(address, 25),
      ])
        .then(([rRes, cRes]) => {
          setRels(rRes.data);
          setCounterparties(cRes.data.counterparties);
        })
        .catch(() => {});
    }
  }, [tab, address, depth, windowDays, notIngested]);

  const loadTxs = useCallback(
    async (cursor?: string | null, append = false) => {
      if (!address || notIngested) return;
      setTxLoading(true);
      try {
        const res = await api.getWalletTransactions(address, {
          direction: txDir || undefined,
          limit: 50,
          cursor,
        });
        setTxs((prev) => (append ? [...prev, ...res.data.transactions] : res.data.transactions));
        setTxCursor(res.data.next_cursor);
      } finally {
        setTxLoading(false);
      }
    },
    [address, txDir, notIngested]
  );

  useEffect(() => {
    if (tab === "transactions" && !notIngested) {
      loadTxs(null, false);
    }
  }, [tab, txDir, notIngested, loadTxs]);

  const handleRequestIngestion = async () => {
    setIngesting(true);
    setError(null);
    try {
      const res = await api.requestIngestion(address, 180);
      setJob(res.data);
      const jobId = res.data.job_id;
      const timer = setInterval(async () => {
        try {
          const j = await api.getJobStatus(jobId);
          setJob(j.data);
          if (["SUCCEEDED", "PARTIAL", "FAILED", "CANCELLED"].includes(j.data.status)) {
            clearInterval(timer);
            setIngesting(false);
            if (j.data.status === "SUCCEEDED" || j.data.status === "PARTIAL") {
              loadCore();
            }
          }
        } catch {
          clearInterval(timer);
          setIngesting(false);
        }
      }, 3000);
    } catch (err) {
      setIngesting(false);
      setError(err instanceof ApiClientError ? err.message : "Failed to queue ingestion");
    }
  };

  const handleCompare = async (e: React.FormEvent) => {
    e.preventDefault();
    setCompareErr(null);
    setCommonRes(null);
    try {
      const res = await api.getCommonCounterparties(address, compareAddr.trim(), windowDays);
      setCommonRes(res.data);
    } catch (err) {
      setCompareErr(err instanceof ApiClientError ? err.message : "Comparison failed");
    }
  };

  if (loading) {
    return (
      <div className="bg-sg-surface1 border border-sg-border rounded-lg p-8 text-center text-xs text-sg-muted">
        Loading wallet intelligence for {address}...
      </div>
    );
  }

  if (notIngested) {
    return (
      <div className="space-y-4">
        <Link href="/" className="inline-flex items-center gap-1.5 text-xs text-sg-muted hover:text-sg-text">
          <ArrowLeft className="w-3.5 h-3.5" /> Back to Watchlist
        </Link>
        <div className="bg-sg-surface1 border border-sg-border rounded-lg p-6 space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <div>
              <h1 className="text-lg font-semibold text-sg-text">Wallet Not Yet Ingested</h1>
              <div className="mt-1">
                <AddressChip address={address} full />
              </div>
            </div>
            <button
              type="button"
              onClick={handleRequestIngestion}
              disabled={ingesting}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-sg-accent text-sg-bg text-xs font-semibold hover:bg-sg-accentStrong disabled:opacity-50"
            >
              {ingesting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5" />}
              {ingesting ? "Ingesting..." : "Request Ingestion (180d)"}
            </button>
          </div>
          <p className="text-xs text-sg-muted">
            SentinelGraph does not fabricate or guess wallet metrics. Request ingestion to fetch
            Ethereum mainnet history from Etherscan, normalize movements, and compute deterministic risk findings.
          </p>
          {job && (
            <div className="bg-sg-surface2 border border-sg-border rounded p-3 text-xs font-mono">
              Job {job.job_id}: <span className="text-sg-accent">{job.status}</span>
              {job.error && <div className="text-sg-fail mt-1">{job.error}</div>}
            </div>
          )}
          {error && <ErrorState message={error} />}
        </div>
      </div>
    );
  }

  if (error || !risk || !profile) {
    return <ErrorState message={error || "Wallet data unavailable"} />;
  }

  const m = profile.metrics;
  const cov = m["M-18_coverage"];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <Link href="/" className="inline-flex items-center gap-1.5 text-xs text-sg-muted hover:text-sg-text">
          <ArrowLeft className="w-3.5 h-3.5" /> Back to Watchlist
        </Link>
        <Link
          href={`/investigate?wallet=${address}`}
          className="text-xs text-sg-accent hover:underline font-medium"
        >
          Ask AI Investigator about this wallet →
        </Link>
      </div>

      {/* Header */}
      <div className="bg-sg-surface1 border border-sg-border rounded-lg p-5 space-y-4">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
          <div className="space-y-2">
            <AddressChip address={address} full />
            <div className="flex flex-wrap items-center gap-2">
              <BandChip band={risk.risk_band} />
              <CoverageBadge status={cov?.status} />
              <span className="text-xs font-mono px-2 py-0.5 rounded bg-sg-surface2 border border-sg-border text-sg-muted">
                {risk.entity_class}
              </span>
              {risk.warnings.map((w) => (
                <span
                  key={w}
                  className="text-[11px] font-mono px-2 py-0.5 rounded bg-sg-warn/10 border border-sg-warn/40 text-sg-warn"
                >
                  {w}
                </span>
              ))}
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-4">
            <div className="text-right">
              <div className="text-[11px] uppercase tracking-wider text-sg-muted">Risk Score</div>
              <div className="text-3xl font-mono font-bold text-sg-text">
                {risk.risk_score !== null ? Number(risk.risk_score).toFixed(2) : "—"}
                <span className="text-xs text-sg-muted font-normal"> / 100</span>
              </div>
            </div>

            <div className="flex items-center gap-1 bg-sg-surface2 border border-sg-border rounded-lg p-1">
              {[30, 90, 180].map((d) => (
                <button
                  key={d}
                  type="button"
                  onClick={() => setWindowDays(d)}
                  className={`px-2.5 py-1 rounded text-xs font-mono ${
                    windowDays === d
                      ? "bg-sg-accent text-sg-bg font-semibold"
                      : "text-sg-muted hover:text-sg-text"
                  }`}
                >
                  {d}d
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pt-2 border-t border-sg-border text-xs text-sg-muted">
          <DataAsOf value={dataAsOf || risk.scored_at} windowDays={windowDays} />
          <span className="font-mono">Ruleset {risk.ruleset_version}</span>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-1 border-b border-sg-border">
        {(
          [
            ["overview", "Overview"],
            ["findings", `Findings (${risk.findings.length})`],
            ["relationships", "Relationships"],
            ["transactions", "Transactions"],
            ["method", "Method"],
          ] as [TabKey, string][]
        ).map(([k, label]) => (
          <button
            key={k}
            type="button"
            onClick={() => setTab(k)}
            className={`px-4 py-2 text-xs font-medium border-b-2 transition-colors ${
              tab === k
                ? "border-sg-accent text-sg-accent"
                : "border-transparent text-sg-muted hover:text-sg-text"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {/* Tab 1: Overview */}
      {tab === "overview" && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
            <MetricCard
              label="Total Transactions"
              value={m["M-01_tx_count_total"] ?? 0}
              sub={`In: ${m["M-02_movements_in"] ?? 0} · Out: ${m["M-02_movements_out"] ?? 0}`}
            />
            <MetricCard
              label="ETH Inflow / Outflow"
              value={`${Number(m["M-05_total_in_eth"] ?? 0).toFixed(3)} / ${Number(
                m["M-06_total_out_eth"] ?? 0
              ).toFixed(3)}`}
              sub="Native ETH"
            />
            <MetricCard
              label="Unique Counterparties"
              value={m["M-14_unique_counterparties"] ?? 0}
            />
            <MetricCard
              label="Burstiness (CV)"
              value={
                m["M-15_burstiness_cv"] !== null && m["M-15_burstiness_cv"] !== undefined
                  ? Number(m["M-15_burstiness_cv"]).toFixed(2)
                  : "—"
              }
              sub="Inter-tx timing coefficient"
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <BarSeriesCard
              title="Daily Activity (Window)"
              items={(m["M-16_daily_series"] || []).slice(-21).map((d) => ({
                label: d.date.slice(5),
                value: d.tx_count,
              }))}
            />
            <BarSeriesCard
              title="Hour-of-Day Distribution (UTC)"
              items={(m["M-16_hour_of_day_utc"] || []).map((h) => ({
                label: String(h.hour).padStart(2, "0"),
                value: h.tx_count,
              }))}
            />
          </div>

          <div className="bg-sg-surface1 border border-sg-border rounded-lg p-4 space-y-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-sg-muted">
              Known Protocol Interactions
            </h3>
            {(m["M-17_protocol_interactions"] || []).length === 0 ? (
              <div className="text-xs text-sg-muted">No curated protocol contract interactions in this window.</div>
            ) : (
              <div className="flex flex-wrap gap-2">
                {(m["M-17_protocol_interactions"] || []).map((p) => (
                  <div
                    key={p.address}
                    className="flex items-center gap-2 px-3 py-1.5 rounded bg-sg-surface2 border border-sg-border text-xs"
                  >
                    <span className="font-medium text-sg-text">{p.label}</span>
                    <span className="font-mono text-sg-muted">({p.tx_count} txs)</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 2: Findings */}
      {tab === "findings" && (
        <div className="space-y-4">
          {risk.findings.length === 0 ? (
            <EmptyState
              title="No rules fired in this window"
              description={`Coverage is ${cov?.status || "UNKNOWN"} across ${
                m["M-01_tx_count_total"] ?? 0
              } transactions in the ${windowDays}-day window.`}
            />
          ) : (
            risk.findings.map((f) => <FindingCard key={f.finding_id} finding={f} />)
          )}

          {risk.explanation?.formula && (
            <div className="bg-sg-surface1 border border-sg-border rounded-lg p-4 text-xs font-mono text-sg-muted">
              Score formula: {risk.explanation.formula}
            </div>
          )}
        </div>
      )}

      {/* Tab 3: Relationships */}
      {tab === "relationships" && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-xs">
              <Network className="w-4 h-4 text-sg-accent" />
              <span className="font-medium">Ego Graph Depth:</span>
              {[1, 2].map((d) => (
                <button
                  key={d}
                  type="button"
                  onClick={() => setDepth(d)}
                  className={`px-2.5 py-1 rounded font-mono border ${
                    depth === d
                      ? "bg-sg-surface2 border-sg-accent text-sg-accent"
                      : "bg-sg-surface1 border-sg-border text-sg-muted"
                  }`}
                >
                  {d}-hop
                </button>
              ))}
            </div>
            {rels?.truncated && (
              <span className="text-xs font-mono text-sg-warn">
                Graph truncated to bounded node limit
              </span>
            )}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="bg-sg-surface1 border border-sg-border rounded-lg p-4 space-y-3">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-sg-muted">
                Top Counterparties ({counterparties.length})
              </h3>
              <div className="overflow-x-auto max-h-80">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-sg-border text-sg-muted">
                    <tr>
                      <th className="py-2">Address</th>
                      <th className="py-2 text-right">Txs</th>
                      <th className="py-2 text-right">In / Out</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-sg-border">
                    {counterparties.map((cp) => (
                      <tr key={cp.counterparty}>
                        <td className="py-2">
                          <AddressChip address={cp.counterparty} linkToWallet />
                        </td>
                        <td className="py-2 text-right font-mono">{cp.tx_count}</td>
                        <td className="py-2 text-right font-mono text-sg-muted">
                          {cp.in_count} / {cp.out_count}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="bg-sg-surface1 border border-sg-border rounded-lg p-4 space-y-3">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-sg-muted">
                Common Counterparties Comparison
              </h3>
              <form onSubmit={handleCompare} className="flex gap-2">
                <input
                  type="text"
                  value={compareAddr}
                  onChange={(e) => setCompareAddr(e.target.value)}
                  placeholder="0x... second address"
                  className="flex-1 px-3 py-1.5 rounded bg-sg-surface2 border border-sg-border text-xs font-mono text-sg-text"
                />
                <button
                  type="submit"
                  className="px-3 py-1.5 rounded bg-sg-accent text-sg-bg text-xs font-semibold"
                >
                  Compare
                </button>
              </form>
              {compareErr && <div className="text-xs text-sg-fail">{compareErr}</div>}
              {commonRes && (
                <div className="space-y-2 text-xs">
                  <div className="font-mono text-sg-text">
                    Shared: {commonRes.shared_count} · Jaccard:{" "}
                    {commonRes.jaccard_similarity.toFixed(4)}
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {commonRes.shared_counterparties.map((a) => (
                      <AddressChip key={a} address={a} linkToWallet />
                    ))}
                  </div>
                </div>
              )}

              {(rels?.connected_groups || []).length > 0 && (
                <div className="pt-3 border-t border-sg-border space-y-2">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-semibold text-sg-muted uppercase">
                      Connected Groups
                    </span>
                    <EvidenceKindChip kind="INFERRED" />
                  </div>
                  {rels?.connected_groups?.map((g) => (
                    <div
                      key={g.group_id}
                      className="p-2 rounded bg-sg-surface2 border border-sg-border text-xs space-y-1"
                    >
                      <div className="font-mono text-sg-inferred">{g.reason}</div>
                      <div className="flex flex-wrap gap-1">
                        {g.members.slice(0, 6).map((mAddr) => (
                          <AddressChip key={mAddr} address={mAddr} linkToWallet />
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Tab 4: Transactions */}
      {tab === "transactions" && (
        <div className="space-y-3">
          <div className="flex items-center gap-2">
            {["", "IN", "OUT"].map((d) => (
              <button
                key={d || "ALL"}
                type="button"
                onClick={() => setTxDir(d)}
                className={`px-3 py-1 rounded text-xs font-mono border ${
                  txDir === d
                    ? "bg-sg-surface2 border-sg-accent text-sg-accent"
                    : "bg-sg-surface1 border-sg-border text-sg-muted"
                }`}
              >
                {d || "ALL"}
              </button>
            ))}
          </div>

          <div className="overflow-x-auto bg-sg-surface1 border border-sg-border rounded-lg">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-sg-border bg-sg-surface2/60 text-sg-muted">
                <tr>
                  <th className="px-4 py-2.5">Time (UTC)</th>
                  <th className="px-4 py-2.5">Tx Hash</th>
                  <th className="px-4 py-2.5">Dir</th>
                  <th className="px-4 py-2.5">From</th>
                  <th className="px-4 py-2.5">To</th>
                  <th className="px-4 py-2.5 text-right">Amount</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sg-border">
                {txs.map((t, idx) => (
                  <tr key={`${t.tx_hash}-${idx}`} className="hover:bg-sg-surface2/40">
                    <td className="px-4 py-2.5 font-mono text-sg-muted">
                      {new Date(t.block_time).toISOString().replace(".000Z", "Z")}
                    </td>
                    <td className="px-4 py-2.5">
                      <TxHashLink hash={t.tx_hash} />
                    </td>
                    <td className="px-4 py-2.5 font-mono">{t.direction}</td>
                    <td className="px-4 py-2.5">
                      <AddressChip address={t.from_address} linkToWallet />
                    </td>
                    <td className="px-4 py-2.5">
                      <AddressChip address={t.to_address} linkToWallet />
                    </td>
                    <td className="px-4 py-2.5 text-right font-mono">
                      {t.amount_display} {t.asset_symbol_untrusted || "ETH"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {txCursor && (
            <button
              type="button"
              disabled={txLoading}
              onClick={() => loadTxs(txCursor, true)}
              className="px-4 py-2 rounded bg-sg-surface1 border border-sg-border text-xs text-sg-text hover:bg-sg-surface2"
            >
              {txLoading ? "Loading..." : "Load More"}
            </button>
          )}
        </div>
      )}

      {/* Tab 5: Method */}
      {tab === "method" && (
        <div className="bg-sg-surface1 border border-sg-border rounded-lg p-5 space-y-4 text-xs">
          <div className="font-mono text-sg-text">
            Ruleset: {risk.ruleset_version} · SHA-256: {risk.ruleset_hash}
          </div>
          <div className="space-y-1">
            <div className="font-semibold text-sg-muted uppercase">Limitations</div>
            <ul className="list-disc pl-5 space-y-1 text-sg-muted">
              {(risk.limitations || risk.explanation?.limitations || []).map((l, i) => (
                <li key={i}>{l}</li>
              ))}
            </ul>
          </div>
          <Link href="/methodology" className="inline-block text-sg-accent hover:underline">
            View full Methodology &amp; Rule Catalogue →
          </Link>
        </div>
      )}
    </div>
  );
}

function BarSeriesCard({
  title,
  items,
}: {
  title: string;
  items: { label: string; value: number }[];
}) {
  const max = Math.max(1, ...items.map((i) => i.value));
  return (
    <div className="bg-sg-surface1 border border-sg-border rounded-lg p-4 space-y-3">
      <div className="text-xs font-semibold uppercase tracking-wider text-sg-muted">{title}</div>
      {items.length === 0 ? (
        <div className="text-xs text-sg-muted">No activity in this window.</div>
      ) : (
        <div className="flex items-end gap-1 h-28 pt-2">
          {items.map((item) => (
            <div
              key={item.label}
              className="flex-1 flex flex-col items-center justify-end h-full group"
              title={`${item.label}: ${item.value} txs`}
            >
              <div
                className="w-full bg-sg-accent/80 group-hover:bg-sg-accent rounded-t transition-all"
                style={{ height: `${Math.max(4, Math.round((item.value / max) * 100))}%` }}
              />
              <span className="mt-1 text-[9px] font-mono text-sg-muted truncate max-w-full">
                {item.label}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function FindingCard({ finding }: { finding: Finding }) {
  const [showLim, setShowLim] = useState(false);
  return (
    <div className="bg-sg-surface1 border border-sg-border rounded-lg p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-mono text-xs font-bold text-sg-accent">{finding.rule_id}</span>
          <span className="text-sm font-semibold text-sg-text">{finding.rule_name}</span>
          <EvidenceKindChip kind={finding.evidence_kind} />
          <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-sg-surface2 border border-sg-border text-sg-muted">
            {finding.severity} · {finding.confidence} conf
          </span>
        </div>
        <div className="font-mono text-xs text-sg-text">
          +{Number(finding.score_contribution).toFixed(2)} pts ({finding.occurrences}x)
        </div>
      </div>

      <div className="text-sm text-sg-text">{finding.headline}</div>
      <div className="text-xs text-sg-muted">{finding.reasoning}</div>

      <button
        type="button"
        onClick={() => setShowLim((v) => !v)}
        className="inline-flex items-center gap-1 text-xs text-sg-muted hover:text-sg-text"
      >
        {showLim ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
        Rule Limitations
      </button>
      {showLim && <div className="text-xs text-sg-muted bg-sg-surface2 p-2.5 rounded">{finding.limitations}</div>}

      {finding.evidence.length > 0 && (
        <div className="overflow-x-auto border-t border-sg-border pt-3">
          <table className="w-full text-left text-xs">
            <thead className="text-sg-muted">
              <tr>
                <th className="py-1.5 pr-3">Tx Hash</th>
                <th className="py-1.5 pr-3">From</th>
                <th className="py-1.5 pr-3">To</th>
                <th className="py-1.5 pr-3">Amount</th>
                <th className="py-1.5">Role</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-sg-border">
              {finding.evidence.map((ev, idx) => (
                <tr key={idx}>
                  <td className="py-1.5 pr-3">
                    {ev.tx_hash ? <TxHashLink hash={ev.tx_hash} /> : "—"}
                  </td>
                  <td className="py-1.5 pr-3">
                    {ev.from_address ? <AddressChip address={ev.from_address} linkToWallet /> : "—"}
                  </td>
                  <td className="py-1.5 pr-3">
                    {ev.to_address ? <AddressChip address={ev.to_address} linkToWallet /> : "—"}
                  </td>
                  <td className="py-1.5 pr-3 font-mono">{ev.amount_display || "—"}</td>
                  <td className="py-1.5 font-mono text-sg-muted">{ev.role || ev.evidence_type}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
