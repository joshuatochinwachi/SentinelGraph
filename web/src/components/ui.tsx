"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Check, Copy, ExternalLink, ShieldAlert, Activity, MessageSquare, BookOpen } from "lucide-react";

export function shortHex(val: string, head = 6, tail = 4): string {
  if (!val || val.length <= head + tail + 2) return val;
  return `${val.slice(0, head + 2)}…${val.slice(-tail)}`;
}

export function AddressChip({
  address,
  full = false,
  linkToWallet = false,
}: {
  address: string;
  full?: boolean;
  linkToWallet?: boolean;
}) {
  const [copied, setCopied] = useState(false);

  const onCopy = (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    navigator.clipboard.writeText(address);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <span className="inline-flex items-center gap-1.5 font-mono text-xs bg-sg-surface2 border border-sg-border rounded px-2 py-0.5 text-sg-text">
      {linkToWallet ? (
        <Link href={`/wallet/${address}`} className="hover:text-sg-accent transition-colors">
          {full ? address : shortHex(address)}
        </Link>
      ) : (
        <span>{full ? address : shortHex(address)}</span>
      )}
      <button
        type="button"
        onClick={onCopy}
        title="Copy address"
        className="text-sg-muted hover:text-sg-text transition-colors"
      >
        {copied ? <Check className="w-3 h-3 text-sg-pass" /> : <Copy className="w-3 h-3" />}
      </button>
      <a
        href={`https://etherscan.io/address/${address}`}
        target="_blank"
        rel="noreferrer"
        title="View on Etherscan"
        className="text-sg-muted hover:text-sg-accent transition-colors"
      >
        <ExternalLink className="w-3 h-3" />
      </a>
    </span>
  );
}

export function TxHashLink({ hash }: { hash: string }) {
  const [copied, setCopied] = useState(false);

  const onCopy = () => {
    navigator.clipboard.writeText(hash);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <span className="inline-flex items-center gap-1.5 font-mono text-xs text-sg-accent">
      <a
        href={`https://etherscan.io/tx/${hash}`}
        target="_blank"
        rel="noreferrer"
        className="hover:underline inline-flex items-center gap-1"
      >
        {shortHex(hash, 8, 6)}
        <ExternalLink className="w-3 h-3" />
      </a>
      <button
        type="button"
        onClick={onCopy}
        title="Copy tx hash"
        className="text-sg-muted hover:text-sg-text"
      >
        {copied ? <Check className="w-3 h-3 text-sg-pass" /> : <Copy className="w-3 h-3" />}
      </button>
    </span>
  );
}

const BAND_META: Record<string, { label: string; color: string; bg: string }> = {
  HIGH: {
    label: "Review priority: High",
    color: "text-[#E5534B]",
    bg: "bg-[#E5534B]/15 border-[#E5534B]/40",
  },
  ELEVATED: {
    label: "Review priority: Elevated",
    color: "text-[#F08A3C]",
    bg: "bg-[#F08A3C]/15 border-[#F08A3C]/40",
  },
  MODERATE: {
    label: "Review priority: Moderate",
    color: "text-[#E3B341]",
    bg: "bg-[#E3B341]/15 border-[#E3B341]/40",
  },
  LOW: {
    label: "Review priority: Low",
    color: "text-[#3DBB8A]",
    bg: "bg-[#3DBB8A]/15 border-[#3DBB8A]/40",
  },
  INSUFFICIENT_DATA: {
    label: "Insufficient data",
    color: "text-[#9AA7B8]",
    bg: "bg-[#7B8794]/15 border-[#7B8794]/40",
  },
};

export function BandChip({ band }: { band?: string | null }) {
  const key = (band || "INSUFFICIENT_DATA").toUpperCase();
  const meta = BAND_META[key] || BAND_META.INSUFFICIENT_DATA;
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded border text-xs font-medium ${meta.color} ${meta.bg}`}
    >
      {meta.label}
    </span>
  );
}

export function EvidenceKindChip({ kind }: { kind: string }) {
  const isObserved = kind.toUpperCase() === "OBSERVED";
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded border text-[11px] font-mono uppercase tracking-wide ${
        isObserved
          ? "text-sg-observed bg-sg-observed/15 border-sg-observed/40"
          : "text-sg-inferred bg-sg-inferred/15 border-sg-inferred/40"
      }`}
    >
      {kind.toUpperCase()}
    </span>
  );
}

export function CoverageBadge({ status }: { status?: string | null }) {
  const s = (status || "NONE").toUpperCase();
  const cls =
    s === "COMPLETE"
      ? "text-sg-pass bg-sg-pass/10 border-sg-pass/40"
      : s === "PARTIAL" || s === "TRUNCATED"
      ? "text-sg-warn bg-sg-warn/10 border-sg-warn/40"
      : "text-sg-muted bg-sg-surface2 border-sg-border";
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded border text-[11px] font-mono ${cls}`}>
      Coverage: {s}
    </span>
  );
}

export function DataAsOf({ value, windowDays }: { value?: string | null; windowDays?: number | null }) {
  return (
    <span className="text-xs font-mono text-sg-muted">
      {windowDays ? `Window: ${windowDays}d · ` : ""}
      data_as_of: {value ? new Date(value).toISOString().replace(".000Z", "Z") : "unavailable"}
    </span>
  );
}

export function MetricCard({
  label,
  value,
  sub,
}: {
  label: string;
  value: string | number;
  sub?: string;
}) {
  return (
    <div className="bg-sg-surface1 border border-sg-border rounded-lg p-4">
      <div className="text-xs text-sg-muted uppercase tracking-wider">{label}</div>
      <div className="mt-1.5 text-2xl font-semibold font-mono text-sg-text">{value}</div>
      {sub && <div className="mt-1 text-xs text-sg-muted">{sub}</div>}
    </div>
  );
}

export function DisclaimerBar() {
  return (
    <div className="border-t border-sg-border bg-sg-surface1/60 px-6 py-3 text-xs text-sg-muted">
      SentinelGraph reports deterministic behavioural indicators and cited on-chain evidence for
      analyst review. Findings do not constitute legal determinations or accusations of misconduct.
    </div>
  );
}

export function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <div className="bg-sg-surface1 border border-sg-border rounded-lg p-8 text-center">
      <div className="text-sm font-medium text-sg-text">{title}</div>
      <div className="mt-1 text-xs text-sg-muted max-w-md mx-auto">{description}</div>
    </div>
  );
}

export function ErrorState({
  title = "Unable to load data",
  message,
  hint,
}: {
  title?: string;
  message: string;
  hint?: string;
}) {
  return (
    <div className="bg-sg-fail/10 border border-sg-fail/40 rounded-lg p-4 text-sm">
      <div className="font-medium text-sg-fail">{title}</div>
      <div className="mt-1 text-xs text-sg-text">{message}</div>
      {hint && <div className="mt-1 text-xs text-sg-muted">{hint}</div>}
    </div>
  );
}

export function NavHeader() {
  const pathname = usePathname();
  const links = [
    { href: "/", label: "Watchlist", icon: ShieldAlert },
    { href: "/investigate", label: "Investigate AI", icon: MessageSquare },
    { href: "/methodology", label: "Methodology", icon: BookOpen },
    { href: "/status", label: "System Status", icon: Activity },
  ];

  return (
    <header className="sticky top-0 z-30 border-b border-sg-border bg-sg-bg/95 backdrop-blur">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 h-14 flex items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Link href="/" className="flex items-center gap-2 font-semibold text-sg-text">
            <span className="w-2.5 h-2.5 rounded-full bg-sg-accent inline-block" />
            <span>SentinelGraph</span>
          </Link>
          <span className="hidden sm:inline-block text-[11px] font-mono px-2 py-0.5 rounded bg-sg-surface2 border border-sg-border text-sg-muted">
            ETH MAINNET
          </span>
        </div>

        <nav className="flex items-center gap-1 sm:gap-2">
          {links.map((item) => {
            const Icon = item.icon;
            const active =
              item.href === "/" ? pathname === "/" : pathname?.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
                  active
                    ? "bg-sg-surface2 text-sg-accent border border-sg-border"
                    : "text-sg-muted hover:text-sg-text hover:bg-sg-surface1"
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>
      </div>
    </header>
  );
}
