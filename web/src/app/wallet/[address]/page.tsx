"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { AnimatePresence, motion } from "framer-motion";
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
  formatKindClass,
  formatUtcDateTime,
  formatWarningLabel,
  MetricCard,
  TxHashLink,
} from "@/components/ui";
import { Reveal, handleSmartScrollWheel } from "@/components/MotionPrimitives";
import { OnboardingGuide } from "@/components/OnboardingGuide";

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
  const [displayPct, setDisplayPct] = useState(0);
  const [elapsedSec, setElapsedSec] = useState(0);
  const ingestStartRef = React.useRef<number | null>(null);
  const autoTriggeredRef = React.useRef<string | null>(null);

  const [depth, setDepth] = useState(2);
  const [rels, setRels] = useState<RelationshipsData | null>(null);
  const [counterparties, setCounterparties] = useState<CounterpartyItem[]>([]);
  const [compareAddr, setCompareAddr] = useState("");
  const [commonRes, setCommonRes] = useState<CommonCounterpartiesData | null>(null);
  const [compareErr, setCompareErr] = useState<string | null>(null);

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
          setCounterparties(cRes.data.counterparties || []);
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

  const handleRequestIngestion = useCallback(async () => {
    setIngesting(true);
    setError(null);
    setDisplayPct(4);
    setElapsedSec(0);
    ingestStartRef.current = Date.now();
    try {
      const res = await api.requestIngestion(address, 365);
      setJob(res.data);
      const jobId = res.data.job_id;
      const timer = setInterval(async () => {
        try {
          const j = await api.getJobStatus(jobId);
          setJob(j.data);
          if (["SUCCEEDED", "PARTIAL", "FAILED", "CANCELLED"].includes(j.data.status)) {
            clearInterval(timer);
            if (j.data.status === "SUCCEEDED" || j.data.status === "PARTIAL") {
              setDisplayPct(100);
              setIngesting(false);
              loadCore();
            } else {
              setIngesting(false);
            }
          }
        } catch {
          clearInterval(timer);
          setIngesting(false);
        }
      }, 1500);
    } catch (err) {
      setIngesting(false);
      setError(err instanceof ApiClientError ? err.message : "Failed to queue ingestion");
    }
  }, [address, loadCore]);

  useEffect(() => {
    if (!ingesting) return;
    const backendPct =
      typeof job?.progress?.percent === "number"
        ? job.progress.percent
        : job?.status === "RUNNING"
        ? 8
        : 4;
    const ceiling =
      backendPct < 20
        ? 19
        : backendPct < 40
        ? 38
        : backendPct < 60
        ? 58
        : backendPct < 75
        ? 73
        : backendPct < 86
        ? 84
        : backendPct < 93
        ? 91
        : 97;

    setDisplayPct((prev) => Math.max(prev, backendPct));

    const smoothTimer = setInterval(() => {
      if (ingestStartRef.current) {
        setElapsedSec(Math.floor((Date.now() - ingestStartRef.current) / 1000));
      }
      setDisplayPct((prev) => {
        const floor = Math.max(prev, backendPct);
        if (floor >= ceiling) return floor;
        return Math.min(ceiling, Number((floor + 0.45).toFixed(1)));
      });
    }, 500);

    return () => clearInterval(smoothTimer);
  }, [ingesting, job]);

  useEffect(() => {
    if (notIngested && address && autoTriggeredRef.current !== address && !ingesting) {
      autoTriggeredRef.current = address;
      handleRequestIngestion();
    }
  }, [notIngested, address, ingesting, handleRequestIngestion]);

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
      <div className="glass-panel rounded-2xl p-10 text-center text-xs font-mono text-sg-muted">
        Loading wallet intelligence for {address}...
      </div>
    );
  }

  if (notIngested) {
    return (
      <div className="space-y-4">
        <Link href="/watchlist" className="inline-flex items-center gap-1.5 text-xs text-sg-muted hover:text-white">
          <ArrowLeft className="w-3.5 h-3.5" /> Back to Watchlist
        </Link>
        <div className="glass-panel rounded-2xl p-6 space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <div>
              <h1 className="text-lg font-semibold text-white">Wallet Not Yet Ingested</h1>
              <div className="mt-1.5">
                <AddressChip address={address} full />
              </div>
            </div>
            <button
              type="button"
              onClick={handleRequestIngestion}
              disabled={ingesting}
              className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-[#00ff88] text-[#050505] text-xs font-semibold hover:bg-[#00e077] disabled:opacity-50 min-h-[40px]"
            >
              {ingesting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5" />}
              {ingesting ? "Ingesting..." : "Request Ingestion (Full History)"}
            </button>
          </div>
          <p className="text-xs text-sg-muted leading-relaxed">
            SentinelGraph does not fabricate or guess wallet metrics. Request ingestion to fetch
            Ethereum mainnet history from Etherscan, normalize movements, and compute deterministic risk findings.
          </p>
          {job && (
            <div className="bg-white/[0.04] border border-white/[0.08] rounded-xl p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                <div className="font-mono text-white">
                  {job.progress?.label ||
                    (job.status === "QUEUED"
                      ? "Queued — starting background worker..."
                      : "Ingesting live Ethereum mainnet history...")}
                </div>
                <div className="font-mono font-semibold text-[#00ff88]">
                  {Math.round(displayPct)}%
                </div>
              </div>

              <div className="w-full h-2.5 rounded-full bg-white/[0.08] overflow-hidden">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-[#00c96b] to-[#00ff88] transition-all duration-500 ease-out shadow-[0_0_12px_rgba(0,255,136,0.45)]"
                  style={{ width: `${Math.min(100, Math.max(4, displayPct))}%` }}
                />
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[11px] font-mono">
                {[
                  { name: "1. Extract Feeds", min: 20, done: 75 },
                  { name: "2. Transform", min: 75, done: 86 },
                  { name: "3. Classify", min: 86, done: 93 },
                  { name: "4. Risk Score", min: 93, done: 100 },
                ].map((s) => {
                  const isDone = displayPct >= s.done || job.status === "SUCCEEDED";
                  const isActive = !isDone && displayPct >= s.min;
                  return (
                    <div
                      key={s.name}
                      className={`px-2.5 py-1.5 rounded-lg border text-center transition-colors ${
                        isDone
                          ? "bg-[#00ff88]/15 border-[#00ff88]/40 text-[#00ff88]"
                          : isActive
                          ? "bg-[#00ff88]/5 border-[#00ff88]/25 text-white animate-pulse"
                          : "bg-white/[0.02] border-white/[0.07] text-white/40"
                      }`}
                    >
                      {isDone ? `✓ ${s.name}` : s.name}
                    </div>
                  );
                })}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] font-mono text-sg-muted">
                <span>
                  Elapsed: {elapsedSec}s
                  {typeof job.progress?.records_fetched === "number" &&
                    job.progress.records_fetched > 0 &&
                    ` · ${job.progress.records_fetched.toLocaleString()} records fetched`}
                </span>
                <span>
                  {job.status === "FAILED"
                    ? "Ingestion failed"
                    : displayPct >= 93
                    ? "Est. remaining: a few seconds..."
                    : displayPct >= 20 && elapsedSec >= 4
                    ? `Est. remaining: ~${Math.max(
                        5,
                        Math.min(180, Math.round((elapsedSec / Math.max(10, displayPct)) * (100 - displayPct)))
                      )}s`
                    : "Typical time: ~20s – 2m depending on tx history"}
                </span>
              </div>

              {job.error && <div className="text-xs font-mono text-[#FF6B63] mt-1">{job.error}</div>}

              <AnimatePresence>
                {ingesting && elapsedSec >= 30 && (
                  <motion.div
                    initial={{ opacity: 0, y: 10, scale: 0.97 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    exit={{ opacity: 0, y: -6, scale: 0.98 }}
                    transition={{ duration: 0.35 }}
                    className="mt-2 p-3.5 rounded-xl bg-[#00ff88]/[0.07] border border-[#00ff88]/30 flex items-center gap-3.5"
                  >
                    <motion.div
                      animate={{
                        y: [0, -5, 0],
                        rotate: [-5, 5, -5],
                      }}
                      transition={{
                        duration: 1.6,
                        repeat: Infinity,
                        ease: "easeInOut",
                      }}
                      className="shrink-0"
                    >
                      <svg
                        viewBox="0 0 48 48"
                        className="w-11 h-11 drop-shadow-[0_0_10px_rgba(0,255,136,0.45)]"
                        fill="none"
                        aria-hidden="true"
                      >
                        <circle
                          cx="24"
                          cy="24"
                          r="20"
                          fill="#071a10"
                          stroke="#00ff88"
                          strokeWidth="2.5"
                        />
                        <motion.ellipse
                          cx="17.5"
                          cy="19"
                          rx="2.2"
                          ry="2.6"
                          fill="#00ff88"
                          animate={{ scaleY: [1, 1, 0.15, 1, 1] }}
                          transition={{
                            duration: 3.2,
                            repeat: Infinity,
                            times: [0, 0.45, 0.5, 0.55, 1],
                          }}
                        />
                        <motion.ellipse
                          cx="30.5"
                          cy="19"
                          rx="2.2"
                          ry="2.6"
                          fill="#00ff88"
                          animate={{ scaleY: [1, 1, 0.15, 1, 1] }}
                          transition={{
                            duration: 3.2,
                            repeat: Infinity,
                            times: [0, 0.45, 0.5, 0.55, 1],
                          }}
                        />
                        <path
                          d="M15.5 27.5 C18.5 33, 29.5 33, 32.5 27.5"
                          stroke="#00ff88"
                          strokeWidth="2.5"
                          strokeLinecap="round"
                        />
                      </svg>
                    </motion.div>
                    <div className="space-y-0.5 min-w-0">
                      <div className="text-xs font-semibold text-[#00ff88]">
                        Hang tight — this wallet has a rich on-chain history!
                      </div>
                      <p className="text-[11px] text-white/80 leading-relaxed">
                        Please exercise a little patience while we verify every transaction from
                        Ethereum mainnet. SentinelGraph never guesses data — your full report will
                        load automatically as soon as scoring finishes.
                      </p>
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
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

  const m = profile.metrics || ({} as WalletProfile["metrics"]);
  const cov = m["M-18_coverage"];
  const warnings = profile.warnings || [];
  const findings = risk.findings || [];
  const hourHist = Array.isArray(m["M-16_hour_of_day_utc"]) ? m["M-16_hour_of_day_utc"] : [];
  const dailySeries = Array.isArray(m["M-16_daily_series"]) ? m["M-16_daily_series"] : [];
  const protocols = Array.isArray(m["M-17_protocol_interactions"])
    ? m["M-17_protocol_interactions"]
    : [];

  const dailyMap = new Map<string, number>();
  for (const d of dailySeries) {
    if (d?.date) dailyMap.set(String(d.date).slice(0, 10), Number(d.tx_count ?? 0));
  }
  const anchorRaw = dataAsOf || risk.computed_at;
  const anchorDate = anchorRaw ? new Date(anchorRaw) : new Date();
  const anchorUtcMs = Number.isNaN(anchorDate.getTime())
    ? Date.now()
    : Date.UTC(anchorDate.getUTCFullYear(), anchorDate.getUTCMonth(), anchorDate.getUTCDate());
  const denseDailyItems = Array.from({ length: windowDays }, (_, idx) => {
    const dayDt = new Date(anchorUtcMs - (windowDays - 1 - idx) * 86_400_000);
    const iso = dayDt.toISOString().slice(0, 10);
    const label = dayDt.toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      timeZone: "UTC",
    });
    return {
      label,
      fullLabel: iso,
      value: dailyMap.get(iso) ?? 0,
    };
  });
  const activeDaysCount = denseDailyItems.filter((d) => d.value > 0).length;
  const peakDay = denseDailyItems.reduce(
    (best, cur) => (cur.value > best.value ? cur : best),
    { label: "—", fullLabel: "", value: 0 }
  );
  const hourItems = Array.from({ length: 24 }, (_, hr) => ({
    label: `${String(hr).padStart(2, "0")}:00`,
    value: Number(hourHist[hr] ?? 0),
  }));
  const peakHour = hourItems.reduce(
    (best, cur) => (cur.value > best.value ? cur : best),
    { label: "00:00", value: 0 }
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Link href="/watchlist" className="inline-flex items-center gap-1.5 text-xs text-sg-muted hover:text-white">
          <ArrowLeft className="w-3.5 h-3.5" /> Back to Watchlist
        </Link>
        <Link
          href={`/investigate?wallet=${address}`}
          className="text-xs text-[#00ff88] hover:underline font-medium"
        >
          Ask AI Investigator about this wallet →
        </Link>
      </div>

      {/* Header */}
      <Reveal className="glass-panel rounded-2xl p-5 sm:p-6 space-y-4">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
          <div className="space-y-2.5 min-w-0">
            <AddressChip address={address} full />
            <div className="flex flex-wrap items-center gap-2">
              <BandChip band={risk.band} />
              <CoverageBadge status={cov?.status || risk.coverage_status} />
              <span className="text-xs px-2.5 py-0.5 rounded-full bg-white/[0.04] border border-white/[0.09] text-sg-muted">
                {formatKindClass(profile.address_kind, profile.entity_class)}
              </span>
              {warnings.map((w) => (
                <span
                  key={w}
                  className="text-[11px] px-2.5 py-0.5 rounded-full bg-[#E3B341]/10 border border-[#E3B341]/35 text-[#F2C94C]"
                >
                  {formatWarningLabel(w)}
                </span>
              ))}
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between sm:justify-end gap-4">
            <div className="sm:text-right">
              <div className="text-[11px] uppercase tracking-wider text-sg-muted">Risk Score</div>
              {risk.score !== null && risk.score !== undefined ? (
                <div className="text-3xl font-mono font-bold text-white">
                  {Number(risk.score).toFixed(2)}
                  <span className="text-xs text-sg-muted font-normal"> / 100</span>
                </div>
              ) : (
                <div className="text-sm font-medium text-sg-muted mt-1">
                  N/A · Limited recent activity
                </div>
              )}
            </div>

            <div className="flex items-center gap-1 bg-white/[0.04] border border-white/[0.08] rounded-xl p-1">
              {[30, 90, 180].map((d) => (
                <button
                  key={d}
                  type="button"
                  onClick={() => setWindowDays(d)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-mono transition-colors ${
                    windowDays === d
                      ? "bg-[#00ff88] text-[#050505] font-semibold"
                      : "text-white/65 hover:text-white"
                  }`}
                >
                  {d}d
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pt-3 border-t border-white/[0.08] text-xs text-sg-muted">
          <DataAsOf value={dataAsOf || risk.computed_at} windowDays={windowDays} />
          <span className="font-mono">Ruleset {risk.ruleset_version}</span>
        </div>
      </Reveal>

      {/* Scrollable Tabs */}
      <OnboardingGuide
        storageKey="sg_guide_wallet_v2"
        heading="Reading This Wallet Report"
        steps={[
          {
            title: "OBSERVED vs INFERRED Evidence",
            detail:
              "Direct on-chain transfers and U.S. Treasury OFAC SDN matches are tagged OBSERVED. Multi-hop paths and connected wallet clusters are tagged INFERRED so indirect links are never confused with direct proof.",
          },
          {
            title: "Review Priority & Limited Activity",
            detail:
              "Scores (0–100) indicate analyst review priority (Low, Moderate, Elevated, High), not legal guilt. Limited Activity (N/A) means fewer than 5 movements in the selected window — SentinelGraph never guesses.",
          },
          {
            title: "Switch Time Windows (30d / 90d / 180d)",
            detail:
              "Toggle 30d, 90d, or 180d above to compare recent bursts against longer historical activity. The default 90d window matches the Watchlist & Coverage table.",
          },
          {
            title: "Overview Metrics & Burstiness (CV)",
            detail:
              "Burstiness (CV) measures how tightly clustered transaction timing is (higher = rapid bursts). Daily Activity and Hour-of-Day (UTC) charts show when the address is active.",
          },
          {
            title: "Relationships & Hub Exclusion",
            detail:
              "Inspect Top Counterparties, switch 1-hop vs 2-hop Observed Graph Edges, or compare shared counterparties. Major DeFi routers are excluded as bridge hubs to prevent false-positive links.",
          },
          {
            title: "Findings & Etherscan Proof",
            detail:
              "Open Findings or Transactions to inspect triggered rules (R-01 to R-08), explicit rule limitations, and clickable Etherscan tx_hash receipts to verify every claim independently.",
          },
        ]}
      />

      <div className="flex gap-1 border-b border-white/[0.08] overflow-x-auto scrollbar-hide">
        {(
          [
            ["overview", "Overview"],
            ["findings", `Findings (${findings.length})`],
            ["relationships", "Relationships"],
            ["transactions", "Transactions"],
            ["method", "Method"],
          ] as [TabKey, string][]
        ).map(([k, label]) => (
          <button
            key={k}
            type="button"
            onClick={() => setTab(k)}
            className={`px-4 py-2.5 text-xs font-medium border-b-2 whitespace-nowrap transition-colors ${
              tab === k
                ? "border-[#00ff88] text-[#00ff88]"
                : "border-transparent text-white/60 hover:text-white"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {/* Tab 1: Overview */}
      {tab === "overview" && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
            <MetricCard
              label="Total Transactions"
              value={m["M-01_tx_count_total"] ?? 0}
              sub={`Movements In: ${m["M-04_movement_count_in"] ?? 0} · Out: ${m["M-04_movement_count_out"] ?? 0}`}
            />
            <MetricCard
              label="ETH Inflow / Outflow"
              value={`${Number(m["M-05_volume_native_in_eth"] ?? 0).toFixed(3)} / ${Number(
                m["M-05_volume_native_out_eth"] ?? 0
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
                m["M-13_burstiness"] !== null && m["M-13_burstiness"] !== undefined
                  ? Number(m["M-13_burstiness"]).toFixed(2)
                  : "—"
              }
              sub="Inter-tx timing coefficient"
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <BarSeriesCard
              title={`Daily Activity (${windowDays} Days)`}
              subtitle={`${activeDaysCount} of ${windowDays} days active${
                peakDay.value > 0 ? ` · Peak: ${peakDay.label} (${peakDay.value} txs)` : ""
              }`}
              items={denseDailyItems}
            />
            <BarSeriesCard
              title="Hour-of-Day Distribution (UTC)"
              subtitle={
                peakHour.value > 0
                  ? `24h UTC clock · Peak: ${peakHour.label} UTC (${peakHour.value} txs)`
                  : "24h UTC clock"
              }
              items={hourItems}
            />
          </div>

          <div className="glass-panel rounded-2xl p-5 space-y-2.5">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-sg-muted">
              Known Protocol Interactions
            </h3>
            {protocols.length === 0 ? (
              <div className="text-xs text-sg-muted">
                No curated protocol contract interactions in this window.
              </div>
            ) : (
              <div className="flex flex-wrap gap-2">
                {protocols.map((p) => (
                  <div
                    key={p.protocol}
                    className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-white/[0.04] border border-white/[0.08] text-xs"
                  >
                    <span className="font-medium text-white">{p.protocol}</span>
                    <span className="font-mono text-[#00ff88]">({p.count} txs)</span>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="glass-panel rounded-2xl p-5 space-y-3">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-[#00ff88]">
              Overview Metrics &amp; Charts Guide
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 text-[11px] leading-relaxed">
              <div className="p-3 rounded-xl bg-white/[0.03] border border-white/[0.07] space-y-1">
                <div className="font-mono font-semibold text-white">
                  Total Transactions vs. Movements
                </div>
                <p className="text-sg-muted">
                  Total Transactions counts distinct Ethereum transaction hashes. Movements In / Out
                  counts individual native ETH, internal contract, and ERC-20 token transfers
                  (one transaction can produce multiple movements).
                </p>
              </div>
              <div className="p-3 rounded-xl bg-white/[0.03] border border-white/[0.07] space-y-1">
                <div className="font-mono font-semibold text-white">ETH Inflow / Outflow</div>
                <p className="text-sg-muted">
                  Sum of native ETH received vs. sent across the selected {windowDays}-day window.
                  ERC-20 token transfers are tracked separately in movements and findings.
                </p>
              </div>
              <div className="p-3 rounded-xl bg-white/[0.03] border border-white/[0.07] space-y-1">
                <div className="font-mono font-semibold text-white">
                  Unique Counterparties &amp; Burstiness (CV)
                </div>
                <p className="text-sg-muted">
                  Unique Counterparties counts distinct addresses interacted with. Burstiness (CV)
                  measures timing clustering: &lt; 1.0 indicates steady activity, while &gt; 1.5
                  indicates clustered rapid bursts (used in rule R-02).
                </p>
              </div>
              <div className="p-3 rounded-xl bg-white/[0.03] border border-white/[0.07] space-y-1 md:col-span-2 lg:col-span-3">
                <div className="font-mono font-semibold text-white">
                  Daily Activity ({windowDays} Bars) &amp; Hour-of-Day (UTC)
                </div>
                <p className="text-sg-muted">
                  Daily Activity renders one column per calendar day across the full {windowDays}
                  -day window (30, 90, or 180 bars). Blank spaces indicate 0 transactions on that
                  day; hover any bar for the exact date and count. Hour-of-Day aggregates activity
                  across 00:00–23:00 UTC to reveal automated 24/7 bots vs. human time-zone cycles.
                </p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: Findings */}
      {tab === "findings" && (
        <div className="space-y-4">
          {findings.length === 0 ? (
            <EmptyState
              title="No rules fired in this window"
              description={`Coverage is ${cov?.status || risk.coverage_status} across ${
                m["M-01_tx_count_total"] ?? 0
              } transactions in the ${windowDays}-day window.`}
            />
          ) : (
            findings.map((f) => <FindingCard key={f.finding_id} finding={f} />)
          )}
        </div>
      )}

      {/* Tab 3: Relationships */}
      {tab === "relationships" && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <Network className="w-4 h-4 text-[#00ff88]" />
              <span className="font-medium text-white">Ego Graph Depth:</span>
              {[1, 2].map((d) => (
                <button
                  key={d}
                  type="button"
                  onClick={() => setDepth(d)}
                  className={`px-3 py-1 rounded-full font-mono border transition-colors ${
                    depth === d
                      ? "bg-[#00ff88]/15 border-[#00ff88]/45 text-[#00ff88]"
                      : "glass-panel text-white/60 hover:text-white"
                  }`}
                >
                  {d}-hop
                </button>
              ))}
              {rels && (
                <span className="ml-1 px-2.5 py-1 rounded-full bg-white/[0.04] border border-white/[0.08] font-mono text-[11px] text-sg-muted">
                  {rels.nodes?.length ?? 0} nodes · {rels.edges?.length ?? 0} edges
                </span>
              )}
            </div>
            {rels?.truncated && (
              <span className="text-xs font-mono text-[#F2C94C]">
                Graph capped to bounded node limit
              </span>
            )}
          </div>

          {/* Full-width Top Counterparties Table */}
          <div className="glass-panel rounded-2xl p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-sg-muted">
                Top Counterparties ({counterparties.length})
              </h3>
              <span className="text-[11px] font-mono text-sg-muted">
                Direct 1-hop interactions ranked by transaction count
              </span>
            </div>
            {counterparties.length === 0 ? (
              <div className="text-xs text-sg-muted">No counterparties found in this window.</div>
            ) : (
              <div
                onWheel={handleSmartScrollWheel}
                className="overflow-x-auto max-h-96 overflow-y-auto"
              >
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-white/[0.08] text-white/55 sticky top-0 bg-[#080d0a]">
                    <tr>
                      <th className="py-2.5 pr-4 font-medium">Counterparty</th>
                      <th className="py-2.5 pr-4 font-medium">Kind</th>
                      <th className="py-2.5 pr-4 text-right font-medium">Txs</th>
                      <th className="py-2.5 pr-4 text-right font-medium">In / Out Moves</th>
                      <th className="py-2.5 pr-4 text-right font-medium">ETH Volume</th>
                      <th className="py-2.5 text-right font-medium">Last Seen (UTC)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/[0.06]">
                    {counterparties.map((cp) => (
                      <tr key={cp.counterparty} className="hover:bg-[#00ff88]/[0.03]">
                        <td className="py-2.5 pr-4">
                          <AddressChip address={cp.counterparty} linkToWallet />
                        </td>
                        <td className="py-2.5 pr-4 text-sg-muted whitespace-nowrap">
                          {formatKindClass(cp.kind)}
                        </td>
                        <td className="py-2.5 pr-4 text-right font-mono text-white">
                          {cp.distinct_tx_count.toLocaleString()}
                        </td>
                        <td className="py-2.5 pr-4 text-right font-mono text-sg-muted whitespace-nowrap">
                          {cp.inbound_count.toLocaleString()} / {cp.outbound_count.toLocaleString()}
                        </td>
                        <td className="py-2.5 pr-4 text-right font-mono text-white whitespace-nowrap">
                          {Number(cp.total_value_native ?? 0).toFixed(4)} ETH
                        </td>
                        <td className="py-2.5 text-right text-sg-muted whitespace-nowrap">
                          {formatUtcDateTime(cp.last_seen)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {/* Observed Ego Graph Edges (reacts to 1-hop / 2-hop) */}
            <div className="glass-panel rounded-2xl p-5 space-y-3">
              <div className="flex items-center justify-between gap-2">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-sg-muted">
                  Observed Graph Edges ({depth}-hop · {rels?.edges?.length ?? 0})
                </h3>
                <EvidenceKindChip kind="OBSERVED" />
              </div>
              {!rels || (rels.edges || []).length === 0 ? (
                <div className="text-xs text-sg-muted">
                  No observed edges in this {windowDays}-day window.
                </div>
              ) : (
                <div
                  onWheel={handleSmartScrollWheel}
                  className="overflow-x-auto max-h-80 overflow-y-auto"
                >
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-white/[0.08] text-white/55 sticky top-0 bg-[#080d0a]">
                      <tr>
                        <th className="py-2 pr-3 font-medium">From</th>
                        <th className="py-2 pr-3 font-medium">To</th>
                        <th className="py-2 pr-3 text-right font-medium">Txs</th>
                        <th className="py-2 text-right font-medium">ETH</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-white/[0.06]">
                      {(rels.edges || []).slice(0, 40).map((e, idx) => (
                        <tr key={`${e.source}-${e.target}-${idx}`} className="hover:bg-white/[0.02]">
                          <td className="py-2 pr-3">
                            <AddressChip address={e.source} linkToWallet />
                          </td>
                          <td className="py-2 pr-3">
                            <AddressChip address={e.target} linkToWallet />
                          </td>
                          <td className="py-2 pr-3 text-right font-mono">
                            {e.distinct_tx_count ?? e.tx_count ?? e.movement_count ?? 0}
                          </td>
                          <td className="py-2 text-right font-mono text-sg-muted whitespace-nowrap">
                            {Number(e.value_native ?? 0).toFixed(3)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            <div className="glass-panel rounded-2xl p-5 space-y-3">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-sg-muted">
                Common Counterparties Comparison
              </h3>
              <form onSubmit={handleCompare} className="flex flex-col sm:flex-row gap-2">
                <input
                  type="text"
                  value={compareAddr}
                  onChange={(e) => setCompareAddr(e.target.value)}
                  placeholder="0x... second address"
                  className="flex-1 px-3 py-2 rounded-xl bg-white/[0.04] border border-white/[0.09] text-xs font-mono text-white"
                />
                <button
                  type="submit"
                  className="px-4 py-2 rounded-xl bg-[#00ff88] text-[#050505] text-xs font-semibold"
                >
                  Compare
                </button>
              </form>
              {compareErr && <div className="text-xs text-[#FF6B63]">{compareErr}</div>}
              {commonRes && (
                <div className="space-y-2 text-xs">
                  <div className="font-mono text-white">
                    Shared: {commonRes.shared_count} · Jaccard:{" "}
                    {Number(commonRes.jaccard_similarity ?? 0).toFixed(4)}
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {(commonRes.shared_counterparties || []).map((a) => (
                      <AddressChip key={a} address={a} linkToWallet />
                    ))}
                  </div>
                </div>
              )}

              {(rels?.connected_groups || []).length > 0 && (
                <div className="pt-3 border-t border-white/[0.08] space-y-2">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-semibold text-sg-muted uppercase">
                      Connected Groups
                    </span>
                    <EvidenceKindChip kind="INFERRED" />
                  </div>
                  {rels?.connected_groups?.map((g) => {
                    const groupAddrs = g.addresses || g.members || [];
                    const groupDesc =
                      g.description || g.reason || "Wallets connected by observed transfers";
                    return (
                      <div
                        key={String(g.group_id)}
                        className="p-3 rounded-xl bg-white/[0.03] border border-white/[0.08] text-xs space-y-1.5"
                      >
                        <div className="font-mono text-[#C49BFF]">{groupDesc}</div>
                        <div className="flex flex-wrap gap-1.5">
                          {groupAddrs.slice(0, 6).map((mAddr) => (
                            <AddressChip key={mAddr} address={mAddr} linkToWallet />
                          ))}
                        </div>
                      </div>
                    );
                  })}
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
                className={`px-3.5 py-1.5 rounded-full text-xs font-mono border ${
                  txDir === d
                    ? "bg-[#00ff88]/15 border-[#00ff88]/45 text-[#00ff88]"
                    : "glass-panel text-white/60"
                }`}
              >
                {d || "ALL"}
              </button>
            ))}
          </div>

          <div className="overflow-x-auto glass-panel rounded-2xl">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-white/[0.08] bg-white/[0.02] text-white/55">
                <tr>
                  <th className="px-4 py-3">Time (UTC)</th>
                  <th className="px-4 py-3">Tx Hash</th>
                  <th className="px-4 py-3">Dir</th>
                  <th className="px-4 py-3">From</th>
                  <th className="px-4 py-3">To</th>
                  <th className="px-4 py-3 text-right">Amount</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.06]">
                {txs.map((t, idx) => (
                  <tr key={`${t.tx_hash}-${idx}`} className="hover:bg-[#00ff88]/[0.03]">
                    <td className="px-4 py-3 text-sg-muted whitespace-nowrap">
                      {formatUtcDateTime(t.block_time)}
                    </td>
                    <td className="px-4 py-3">
                      <TxHashLink hash={t.tx_hash} />
                    </td>
                    <td className="px-4 py-3 font-mono">{t.direction}</td>
                    <td className="px-4 py-3">
                      <AddressChip address={t.from_address} linkToWallet />
                    </td>
                    <td className="px-4 py-3">
                      <AddressChip address={t.to_address} linkToWallet />
                    </td>
                    <td className="px-4 py-3 text-right font-mono whitespace-nowrap">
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
              className="px-4 py-2 rounded-xl glass-panel glass-panel-hover text-xs text-white"
            >
              {txLoading ? "Loading..." : "Load More"}
            </button>
          )}
        </div>
      )}

      {/* Tab 5: Method */}
      {tab === "method" && (
        <div className="glass-panel rounded-2xl p-5 space-y-4 text-xs">
          <div className="font-mono text-white break-all">
            Ruleset: {risk.ruleset_version} · Output Hash: {risk.output_hash}
          </div>
          {risk.disclaimer && <p className="text-sg-muted leading-relaxed">{risk.disclaimer}</p>}
          <Link href="/methodology" className="inline-block text-[#00ff88] hover:underline">
            View full Methodology &amp; Rule Catalogue →
          </Link>
        </div>
      )}
    </div>
  );
}

function BarSeriesCard({
  title,
  subtitle,
  items,
}: {
  title: string;
  subtitle?: string;
  items: { label: string; fullLabel?: string; value: number }[];
}) {
  const max = Math.max(1, ...items.map((i) => i.value));
  const dense = items.length >= 60;
  const tickIndices =
    items.length <= 8
      ? items.map((_, i) => i)
      : [
          0,
          Math.floor((items.length - 1) * 0.25),
          Math.floor((items.length - 1) * 0.5),
          Math.floor((items.length - 1) * 0.75),
          items.length - 1,
        ];
  return (
    <div className="glass-panel rounded-2xl p-5 space-y-3 min-w-0 overflow-hidden">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <div className="text-xs font-semibold uppercase tracking-wider text-sg-muted">{title}</div>
        {subtitle && <div className="text-[11px] font-mono text-white/60">{subtitle}</div>}
      </div>
      {items.length === 0 ? (
        <div className="text-xs text-sg-muted">No activity in this window.</div>
      ) : (
        <div className="w-full space-y-1.5">
          <div className={`flex items-end ${dense ? "gap-[1px]" : "gap-1"} h-28 pt-2 w-full border-b border-white/[0.08]`}>
            {items.map((item, idx) => (
              <div
                key={`${item.fullLabel || item.label}-${idx}`}
                className="flex-1 min-w-0 flex flex-col items-center justify-end h-full group"
                title={`${item.fullLabel || item.label}: ${item.value} txs`}
              >
                {item.value > 0 ? (
                  <div
                    className="w-full bg-[#00ff88]/75 group-hover:bg-[#00ff88] rounded-t transition-all"
                    style={{ height: `${Math.max(6, Math.round((item.value / max) * 100))}%` }}
                  />
                ) : (
                  <div className="w-full h-0" />
                )}
              </div>
            ))}
          </div>
          <div className="flex items-center justify-between text-[10px] font-mono text-sg-muted">
            {tickIndices.map((ti) => (
              <span key={ti}>{items[ti]?.label}</span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function FindingCard({ finding }: { finding: Finding }) {
  const [showLim, setShowLim] = useState(false);
  return (
    <div className="glass-panel glass-panel-hover rounded-2xl p-5 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-mono text-xs font-bold text-[#00ff88]">{finding.rule_id}</span>
          <EvidenceKindChip kind={finding.evidence_kind} />
          <span className="text-[11px] font-mono px-2.5 py-0.5 rounded-full bg-white/[0.04] border border-white/[0.08] text-sg-muted">
            {finding.severity} · {finding.confidence} conf
          </span>
        </div>
        <div className="font-mono text-xs text-white">
          +{Number(finding.score_contribution).toFixed(2)} pts ({finding.occurrences}x)
        </div>
      </div>

      <div className="text-sm text-white font-medium">{finding.headline}</div>
      <div className="text-xs text-sg-muted leading-relaxed">{finding.reasoning}</div>

      <button
        type="button"
        onClick={() => setShowLim((v) => !v)}
        className="inline-flex items-center gap-1 text-xs text-sg-muted hover:text-white"
      >
        {showLim ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
        Rule Limitations
      </button>
      {showLim && (
        <div className="text-xs text-sg-muted bg-white/[0.03] border border-white/[0.06] p-3 rounded-xl">
          {finding.limitations}
        </div>
      )}

      {(finding.evidence || []).length > 0 && (
        <div className="overflow-x-auto border-t border-white/[0.08] pt-3">
          <table className="w-full text-left text-xs">
            <thead className="text-white/55">
              <tr>
                <th className="py-1.5 pr-3">Tx Hash</th>
                <th className="py-1.5 pr-3">From</th>
                <th className="py-1.5 pr-3">To</th>
                <th className="py-1.5 pr-3">Amount</th>
                <th className="py-1.5">Kind</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/[0.06]">
              {finding.evidence.map((ev, idx) => (
                <tr key={idx}>
                  <td className="py-2 pr-3">
                    {ev.tx_hash ? <TxHashLink hash={ev.tx_hash} /> : "—"}
                  </td>
                  <td className="py-2 pr-3">
                    {ev.from_address ? <AddressChip address={ev.from_address} linkToWallet /> : "—"}
                  </td>
                  <td className="py-2 pr-3">
                    {ev.to_address ? <AddressChip address={ev.to_address} linkToWallet /> : "—"}
                  </td>
                  <td className="py-2 pr-3 font-mono whitespace-nowrap">
                    {ev.amount_display || "—"}
                  </td>
                  <td className="py-2 font-mono text-sg-muted">{ev.evidence_kind}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
