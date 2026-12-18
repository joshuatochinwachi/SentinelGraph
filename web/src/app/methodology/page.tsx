"use client";

import React, { useEffect, useState } from "react";
import { api, ApiClientError } from "@/lib/api";
import type { RuleEntry } from "@/lib/types";
import { BandChip, ErrorState, EvidenceKindChip } from "@/components/ui";
import { Reveal } from "@/components/MotionPrimitives";

const BANDS = [
  { band: "INSUFFICIENT_DATA", range: "N/A", meaning: "Fewer than 5 movements or incomplete coverage in the selected window — SentinelGraph never guesses a score." },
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
        setRules(rRes.data?.rules || []);
        setVersion(rsRes.data?.ruleset_version || "—");
        setSha(rsRes.data?.sha256 || "—");
      })
      .catch((err) => {
        setError(err instanceof ApiClientError ? err.message : "Failed to load ruleset");
      });
  }, []);

  return (
    <div className="space-y-8 max-w-5xl">
      <Reveal>
        <h1 className="text-2xl sm:text-3xl font-semibold tracking-tight text-white">
          Methodology &amp; Rule Catalogue
        </h1>
        <p className="mt-1.5 text-xs font-mono text-sg-muted break-all">
          Ruleset {version} · SHA-256: {sha}
        </p>
      </Reveal>

      {error && <ErrorState message={error} />}

      <Reveal delay={0.05} className="glass-panel rounded-2xl p-5 sm:p-6 space-y-3">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-white">
          Evidence &amp; Language Policy
        </h2>
        <div className="flex flex-wrap items-center gap-2.5">
          <EvidenceKindChip kind="OBSERVED" />
          <span className="text-xs text-sg-muted">
            Direct on-chain transactions, transfers, or active OFAC SDN label matches.
          </span>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <EvidenceKindChip kind="INFERRED" />
          <span className="text-xs text-sg-muted">
            Multi-hop graph relationships or connected-component groupings; always separated from observed facts.
          </span>
        </div>
        <p className="text-xs text-sg-muted leading-relaxed pt-1">
          SentinelGraph uses neutral, non-accusatory language (&ldquo;pattern consistent with&rdquo;,
          &ldquo;warrants review&rdquo;). Scores are deterministic, bounded 0–100, and capped per rule.
        </p>
      </Reveal>

      <Reveal delay={0.1} className="space-y-3">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-white/75">
          Review Priority Bands
        </h2>
        <div className="overflow-x-auto glass-panel rounded-2xl">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-white/[0.08] bg-white/[0.02] text-white/55">
              <tr>
                <th className="px-4 py-3">Band</th>
                <th className="px-4 py-3">Score Range</th>
                <th className="px-4 py-3">Interpretation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/[0.06]">
              {BANDS.map((b) => (
                <tr key={b.band} className="hover:bg-[#00ff88]/[0.03]">
                  <td className="px-4 py-3">
                    <BandChip band={b.band} />
                  </td>
                  <td className="px-4 py-3 font-mono text-white whitespace-nowrap">{b.range}</td>
                  <td className="px-4 py-3 text-sg-muted">{b.meaning}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Reveal>

      <div className="space-y-3">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-white/75">
          Deterministic Rules (R-01 – R-08)
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 sm:gap-4">
          {rules.map((r, i) => (
            <Reveal key={r.rule_id} delay={0.04 * i}>
              <div className="glass-panel glass-panel-hover rounded-2xl p-5 space-y-2.5 h-full">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-bold text-[#00ff88]">{r.rule_id}</span>
                    <span className="text-sm font-semibold text-white">{r.name}</span>
                  </div>
                  <span className="font-mono text-xs text-sg-muted">Max: {r.max_points} pts</span>
                </div>
                <div className="inline-block text-[10px] font-mono px-2 py-0.5 rounded-full bg-white/[0.04] border border-white/[0.08] text-sg-muted">
                  {r.category} · {r.severity}
                </div>
                <p className="text-xs text-white/85 leading-relaxed">{r.description}</p>
                {r.limitations && (
                  <p className="text-xs text-sg-muted leading-relaxed">
                    <span className="font-semibold text-white/70">Limitations:</span> {r.limitations}
                  </p>
                )}
              </div>
            </Reveal>
          ))}
        </div>
      </div>
    </div>
  );
}
