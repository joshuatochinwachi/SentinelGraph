"use client";

import React, { useEffect, useState } from "react";
import { api, ApiClientError } from "@/lib/api";
import type { RuleEntry } from "@/lib/types";
import { BandChip, ErrorState, EvidenceKindChip } from "@/components/ui";

const BANDS = [
  { band: "INSUFFICIENT_DATA", range: "N/A", meaning: "Too few movements or incomplete coverage for reliable scoring." },
  { band: "LOW", range: "0 – 19", meaning: "Low review priority; no elevated behavioural or sanctions indicators." },
  { band: "MODERATE", range: "20 – 44", meaning: "Moderate review priority; minor structural or volume patterns observed." },
  { band: "ELEVATED", range: "45 – 69", meaning: "Elevated review priority; multiple risk indicators warrant analyst review." },
  { band: "HIGH", range: "70 – 100", meaning: "High review priority; direct sanctioned touch or strong compounding patterns." },
];

export default function MethodologyPage() {
  const [rules, setRules] = useState<RuleEntry[]>([]);
  const [version, setVersion] = useState<string>("—");
  const [sha, setSha] = useState<string>("—");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.getRules(), api.getRuleset()])
      .then(([rRes, rsRes]) => {
        setRules(rRes.data.rules);
        setVersion(rsRes.data.ruleset_version);
        setSha(rsRes.data.sha256);
      })
      .catch((err) => {
        setError(err instanceof ApiClientError ? err.message : "Failed to load ruleset");
      });
  }, []);

  return (
    <div className="space-y-8 max-w-5xl">
      <div>
        <h1 className="text-xl font-semibold text-sg-text">Methodology &amp; Rule Catalogue</h1>
        <p className="mt-1 text-xs font-mono text-sg-muted">
          Ruleset {version} · SHA-256: {sha}
        </p>
      </div>

      {error && <ErrorState message={error} />}

      <section className="bg-sg-surface1 border border-sg-border rounded-lg p-5 space-y-3">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-sg-text">
          Evidence &amp; Language Policy
        </h2>
        <div className="flex flex-wrap gap-2">
          <EvidenceKindChip kind="OBSERVED" />
          <span className="text-xs text-sg-muted">
            Direct on-chain transactions, transfers, or active OFAC SDN label matches.
          </span>
        </div>
        <div className="flex flex-wrap gap-2">
          <EvidenceKindChip kind="INFERRED" />
          <span className="text-xs text-sg-muted">
            Multi-hop graph relationships or connected-component groupings; always separated from observed facts.
          </span>
        </div>
        <p className="text-xs text-sg-muted">
          SentinelGraph uses neutral, non-accusatory language (&ldquo;pattern consistent with&rdquo;,
          &ldquo;warrants review&rdquo;). Scores are deterministic, bounded 0–100, and capped per rule.
        </p>
      </section>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-sg-text">
          Review Priority Bands
        </h2>
        <div className="overflow-x-auto bg-sg-surface1 border border-sg-border rounded-lg">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-sg-border bg-sg-surface2/60 text-sg-muted">
              <tr>
                <th className="px-4 py-2.5">Band</th>
                <th className="px-4 py-2.5">Score Range</th>
                <th className="px-4 py-2.5">Interpretation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-sg-border">
              {BANDS.map((b) => (
                <tr key={b.band}>
                  <td className="px-4 py-2.5">
                    <BandChip band={b.band} />
                  </td>
                  <td className="px-4 py-2.5 font-mono text-sg-text">{b.range}</td>
                  <td className="px-4 py-2.5 text-sg-muted">{b.meaning}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-sg-text">
          Deterministic Rules (R-01 – R-08)
        </h2>
        <div className="space-y-3">
          {rules.map((r) => (
            <div key={r.rule_id} className="bg-sg-surface1 border border-sg-border rounded-lg p-4 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs font-bold text-sg-accent">{r.rule_id}</span>
                  <span className="text-sm font-semibold text-sg-text">{r.name}</span>
                  <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-sg-surface2 border border-sg-border text-sg-muted">
                    {r.category} · {r.severity}
                  </span>
                </div>
                <span className="font-mono text-xs text-sg-muted">Max pts: {r.max_points}</span>
              </div>
              <p className="text-xs text-sg-text">{r.description}</p>
              {r.limitations && (
                <p className="text-xs text-sg-muted">
                  <span className="font-semibold">Limitations:</span> {r.limitations}
                </p>
              )}
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
