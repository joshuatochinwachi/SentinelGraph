"use client";

import React, { useEffect, useState } from "react";
import { api, ApiClientError } from "@/lib/api";
import type { DqCheck, SystemStatus } from "@/lib/types";
import { DataAsOf, ErrorState, formatUtcDateTime, MetricCard } from "@/components/ui";
import { Reveal } from "@/components/MotionPrimitives";

export default function StatusPage() {
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [dataAsOf, setDataAsOf] = useState<string | null>(null);
  const [dqChecks, setDqChecks] = useState<DqCheck[]>([]);
  const [rulesetVer, setRulesetVer] = useState<string>("—");
  const [rulesetHash, setRulesetHash] = useState<string>("—");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const [sRes, dqRes, rsRes] = await Promise.all([
          api.getSystemStatus(),
          api.getDqLatest(),
          api.getRuleset(),
        ]);
        setStatus(sRes.data || null);
        setDataAsOf(sRes.meta?.data_as_of || sRes.data?.latest_coverage_at || null);
        setDqChecks(dqRes.data?.checks || []);
        setRulesetVer(rsRes.data?.ruleset_version || "—");
        setRulesetHash(rsRes.data?.sha256 || "—");
      } catch (err) {
        setError(err instanceof ApiClientError ? err.message : "Failed to load system status");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const dqBadge = (st: string) => {
    const u = st.toUpperCase();
    const cls =
      u === "PASS"
        ? "text-[#00ff88] bg-[#00ff88]/10 border-[#00ff88]/35"
        : u === "WARN"
        ? "text-[#F2C94C] bg-[#E3B341]/10 border-[#E3B341]/35"
        : "text-[#FF6B63] bg-[#E5534B]/15 border-[#E5534B]/40";
    return <span className={`px-2.5 py-0.5 rounded-full border text-[11px] font-mono ${cls}`}>{u}</span>;
  };

  return (
    <div className="space-y-6 sm:space-y-8">
      <Reveal>
        <h1 className="text-2xl sm:text-3xl font-semibold tracking-tight text-white">
          Pipeline &amp; Data Quality Status
        </h1>
        <DataAsOf value={dataAsOf} />
        <p className="text-[11px] text-sg-muted">
          SentinelGraph checks U.S. Treasury&apos;s live{" "}
          <code className="text-[#00ff88]">SDN_ADVANCED.XML</code>, refreshes the 12-address
          curated benchmark baseline, runs DQ checks, and re-scores automatically every{" "}
          <span className="text-white font-medium">1 hour</span>.{" "}
          <span className="text-white/80">Published At</span> reflects Treasury&apos;s official
          publication date.
        </p>
      </Reveal>

      {error && <ErrorState message={error} />}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
        <Reveal delay={0.05}>
          <MetricCard label="Covered Wallets" value={status?.watched_or_covered_wallets ?? "—"} />
        </Reveal>
        <Reveal delay={0.1}>
          <MetricCard
            label="Core Transactions"
            value={(status?.core_transactions ?? 0).toLocaleString()}
          />
        </Reveal>
        <Reveal delay={0.15}>
          <MetricCard
            label="Ruleset Version"
            value={rulesetVer}
            sub={`sha256: ${rulesetHash.slice(0, 14)}…`}
          />
        </Reveal>
        <Reveal delay={0.2}>
          <MetricCard
            label="DQ Checks Tracked"
            value={dqChecks.length}
            sub={`Pass: ${dqChecks.filter((c) => c.status === "PASS").length}`}
          />
        </Reveal>
      </div>

      <Reveal delay={0.22} className="space-y-3">
        <h2 className="text-xs font-semibold text-white/75 uppercase tracking-wider">
          Label Snapshots
        </h2>
        <div className="overflow-x-auto glass-panel rounded-2xl">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-white/[0.08] bg-white/[0.02] text-white/55">
              <tr>
                <th className="px-4 py-3">Source</th>
                <th className="px-4 py-3">Published At</th>
                <th className="px-4 py-3 text-right">Records</th>
                <th className="px-4 py-3">SHA-256</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/[0.06]">
              {(status?.label_snapshots || []).map((ls, i) => (
                <tr key={i} className="hover:bg-[#00ff88]/[0.03]">
                  <td className="px-4 py-3 font-medium text-white">{ls.source}</td>
                  <td className="px-4 py-3 font-mono text-sg-muted">
                    {ls.published_at ? new Date(ls.published_at).toISOString().slice(0, 10) : "—"}
                  </td>
                  <td className="px-4 py-3 text-right font-mono">{ls.record_count ?? "—"}</td>
                  <td className="px-4 py-3 font-mono text-sg-muted">
                    {ls.sha256 ? `${ls.sha256.slice(0, 16)}…` : "—"}
                  </td>
                </tr>
              ))}
              {!loading && (status?.label_snapshots || []).length === 0 && (
                <tr>
                  <td colSpan={4} className="px-4 py-6 text-center text-sg-muted">
                    No active label snapshots found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Reveal>

      <Reveal delay={0.26} className="space-y-3">
        <h2 className="text-xs font-semibold text-white/75 uppercase tracking-wider">
          Latest Data Quality Checks
        </h2>
        <div className="overflow-x-auto glass-panel rounded-2xl">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-white/[0.08] bg-white/[0.02] text-white/55">
              <tr>
                <th className="px-4 py-3">Check</th>
                <th className="px-4 py-3">Scope</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Observed</th>
                <th className="px-4 py-3">Checked At</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/[0.06]">
              {dqChecks.map((c) => (
                <tr key={c.check_name} className="hover:bg-[#00ff88]/[0.03]">
                  <td className="px-4 py-3 font-mono text-white">{c.check_name}</td>
                  <td className="px-4 py-3 font-mono text-sg-muted">{c.scope}</td>
                  <td className="px-4 py-3">{dqBadge(c.status)}</td>
                  <td className="px-4 py-3 font-mono text-sg-muted">
                    {typeof c.observed === "object" ? JSON.stringify(c.observed) : String(c.observed)}
                  </td>
                  <td className="px-4 py-3 text-sg-muted whitespace-nowrap">
                    {formatUtcDateTime(c.checked_at)}
                  </td>
                </tr>
              ))}
              {!loading && dqChecks.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-6 text-center text-sg-muted">
                    No DQ results recorded yet. Run `sg dq` to populate.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Reveal>
    </div>
  );
}
