"use client";

import React, { useEffect, useState } from "react";
import { api, ApiClientError } from "@/lib/api";
import type { DqCheck, SystemStatus } from "@/lib/types";
import { DataAsOf, ErrorState, MetricCard } from "@/components/ui";

export default function StatusPage() {
  const [status, setStatus] = useState<SystemStatus | null>(null);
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
        setStatus(sRes.data);
        setDqChecks(dqRes.data.checks);
        setRulesetVer(rsRes.data.ruleset_version);
        setRulesetHash(rsRes.data.sha256);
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
        ? "text-sg-pass bg-sg-pass/10 border-sg-pass/40"
        : u === "WARN"
        ? "text-sg-warn bg-sg-warn/10 border-sg-warn/40"
        : "text-sg-fail bg-sg-fail/10 border-sg-fail/40";
    return (
      <span className={`px-2 py-0.5 rounded border text-[11px] font-mono ${cls}`}>{u}</span>
    );
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-sg-text">Pipeline &amp; Data Quality Status</h1>
        <DataAsOf value={status?.data_as_of} />
      </div>

      {error && <ErrorState message={error} />}

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <MetricCard
          label="Covered Wallets"
          value={status?.watched_or_covered_wallets ?? "—"}
        />
        <MetricCard label="Ruleset Version" value={rulesetVer} sub={`sha256: ${rulesetHash.slice(0, 14)}…`} />
        <MetricCard
          label="DQ Checks Tracked"
          value={dqChecks.length}
          sub={`Pass: ${dqChecks.filter((c) => c.status === "PASS").length}`}
        />
      </div>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold text-sg-text uppercase tracking-wider">
          Label Snapshots
        </h2>
        <div className="overflow-x-auto bg-sg-surface1 border border-sg-border rounded-lg">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-sg-border bg-sg-surface2/60 text-sg-muted">
              <tr>
                <th className="px-4 py-2.5">Source</th>
                <th className="px-4 py-2.5">Snapshot Date</th>
                <th className="px-4 py-2.5 text-right">Records</th>
                <th className="px-4 py-2.5">SHA-256</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-sg-border">
              {(status?.label_snapshots || []).map((ls, i) => (
                <tr key={i}>
                  <td className="px-4 py-2.5 font-medium text-sg-text">{ls.name}</td>
                  <td className="px-4 py-2.5 font-mono text-sg-muted">{ls.snapshot_date || "—"}</td>
                  <td className="px-4 py-2.5 text-right font-mono">{ls.record_count ?? "—"}</td>
                  <td className="px-4 py-2.5 font-mono text-sg-muted">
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
      </section>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold text-sg-text uppercase tracking-wider">
          Latest Data Quality Checks
        </h2>
        <div className="overflow-x-auto bg-sg-surface1 border border-sg-border rounded-lg">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-sg-border bg-sg-surface2/60 text-sg-muted">
              <tr>
                <th className="px-4 py-2.5">Check</th>
                <th className="px-4 py-2.5">Scope</th>
                <th className="px-4 py-2.5">Status</th>
                <th className="px-4 py-2.5">Observed</th>
                <th className="px-4 py-2.5">Checked At</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-sg-border">
              {dqChecks.map((c) => (
                <tr key={c.check_name}>
                  <td className="px-4 py-2.5 font-mono text-sg-text">{c.check_name}</td>
                  <td className="px-4 py-2.5 font-mono text-sg-muted">{c.scope}</td>
                  <td className="px-4 py-2.5">{dqBadge(c.status)}</td>
                  <td className="px-4 py-2.5 font-mono text-sg-muted">
                    {typeof c.observed === "object" ? JSON.stringify(c.observed) : String(c.observed)}
                  </td>
                  <td className="px-4 py-2.5 font-mono text-sg-muted">
                    {new Date(c.checked_at).toLocaleString()}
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
      </section>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold text-sg-text uppercase tracking-wider">
          Recent Pipeline Runs
        </h2>
        <div className="overflow-x-auto bg-sg-surface1 border border-sg-border rounded-lg">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-sg-border bg-sg-surface2/60 text-sg-muted">
              <tr>
                <th className="px-4 py-2.5">Run Type</th>
                <th className="px-4 py-2.5">Status</th>
                <th className="px-4 py-2.5">Started</th>
                <th className="px-4 py-2.5">Finished</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-sg-border">
              {(status?.last_pipeline_runs || []).map((r) => (
                <tr key={r.run_id}>
                  <td className="px-4 py-2.5 font-mono text-sg-text">{r.run_type}</td>
                  <td className="px-4 py-2.5 font-mono">{dqBadge(r.status === "SUCCEEDED" ? "PASS" : r.status)}</td>
                  <td className="px-4 py-2.5 font-mono text-sg-muted">
                    {new Date(r.started_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-2.5 font-mono text-sg-muted">
                    {r.finished_at ? new Date(r.finished_at).toLocaleString() : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
