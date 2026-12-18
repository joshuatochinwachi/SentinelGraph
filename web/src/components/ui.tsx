"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  BookOpen,
  Check,
  Copy,
  ExternalLink,
  FileText,
  Menu,
  MessageSquare,
  ShieldAlert,
  X,
} from "lucide-react";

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
    <span className="inline-flex items-center gap-1.5 font-mono text-xs bg-white/[0.04] border border-white/[0.09] rounded-md px-2 py-1 text-sg-text max-w-full">
      {linkToWallet ? (
        <Link
          href={`/wallet/${address}`}
          className="hover:text-[#00ff88] transition-colors truncate"
        >
          {full ? address : shortHex(address)}
        </Link>
      ) : (
        <span className={full ? "break-all" : "truncate"}>
          {full ? address : shortHex(address)}
        </span>
      )}
      <button
        type="button"
        onClick={onCopy}
        title="Copy address"
        className="text-sg-muted hover:text-white transition-colors shrink-0 p-0.5"
      >
        {copied ? <Check className="w-3 h-3 text-[#00ff88]" /> : <Copy className="w-3 h-3" />}
      </button>
      <a
        href={`https://etherscan.io/address/${address}`}
        target="_blank"
        rel="noreferrer"
        title="View on Etherscan"
        className="text-sg-muted hover:text-[#00ff88] transition-colors shrink-0 p-0.5"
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
    <span className="inline-flex items-center gap-1.5 font-mono text-xs text-[#00ff88]">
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
        className="text-sg-muted hover:text-white p-0.5"
      >
        {copied ? <Check className="w-3 h-3 text-[#00ff88]" /> : <Copy className="w-3 h-3" />}
      </button>
    </span>
  );
}

const BAND_META: Record<string, { label: string; color: string; bg: string }> = {
  HIGH: {
    label: "Priority: High",
    color: "text-[#FF6B63]",
    bg: "bg-[#E5534B]/15 border-[#E5534B]/40",
  },
  ELEVATED: {
    label: "Priority: Elevated",
    color: "text-[#FF9E57]",
    bg: "bg-[#F08A3C]/15 border-[#F08A3C]/40",
  },
  MODERATE: {
    label: "Priority: Moderate",
    color: "text-[#F2C94C]",
    bg: "bg-[#E3B341]/15 border-[#E3B341]/40",
  },
  LOW: {
    label: "Priority: Low",
    color: "text-[#00ff88]",
    bg: "bg-[#00ff88]/10 border-[#00ff88]/35",
  },
  INSUFFICIENT_DATA: {
    label: "Limited Activity",
    color: "text-white/70",
    bg: "bg-white/[0.04] border-white/[0.12]",
  },
};

export function BandChip({ band }: { band?: string | null }) {
  const key = (band || "INSUFFICIENT_DATA").toUpperCase();
  const meta = BAND_META[key] || BAND_META.INSUFFICIENT_DATA;
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full border text-[11px] font-medium whitespace-nowrap ${meta.color} ${meta.bg}`}
    >
      {meta.label}
    </span>
  );
}

export function EvidenceKindChip({ kind }: { kind: string }) {
  const isObserved = kind.toUpperCase() === "OBSERVED";
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded-full border text-[10px] font-mono uppercase tracking-wider ${
        isObserved
          ? "text-[#00ff88] bg-[#00ff88]/10 border-[#00ff88]/35"
          : "text-[#C49BFF] bg-[#B58CFF]/15 border-[#B58CFF]/40"
      }`}
    >
      {kind.toUpperCase()}
    </span>
  );
}

export function CoverageBadge({ status }: { status?: string | null }) {
  const s = (status || "NONE").toUpperCase();
  const label =
    s === "COMPLETE"
      ? "Complete"
      : s === "TRUNCATED"
      ? "Capped"
      : s === "PARTIAL"
      ? "Partial"
      : "Pending";
  const cls =
    s === "COMPLETE"
      ? "text-[#00ff88] bg-[#00ff88]/10 border-[#00ff88]/30"
      : s === "PARTIAL" || s === "TRUNCATED"
      ? "text-[#F2C94C] bg-[#E3B341]/10 border-[#E3B341]/35"
      : "text-white/60 bg-white/[0.04] border-white/[0.1]";
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full border text-[11px] font-medium whitespace-nowrap ${cls}`}
    >
      {label}
    </span>
  );
}

export function formatUtcDateTime(value?: string | null): string {
  if (!value) return "Unavailable";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return String(value);
  const formatted = d.toLocaleString("en-US", {
    month: "short",
    day: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
    timeZone: "UTC",
  });
  return `${formatted} UTC`;
}

export function formatKindClass(kind?: string | null, entityClass?: string | null): string {
  const kMap: Record<string, string> = {
    EOA: "User Wallet",
    CONTRACT: "Smart Contract",
    UNKNOWN: "Unclassified",
  };
  const cMap: Record<string, string> = {
    HIGH_VOLUME_ENTITY: "High-Volume Router",
    KNOWN_INFRASTRUCTURE: "Infrastructure",
  };
  const kLabel = kMap[(kind || "UNKNOWN").toUpperCase()] || "Unclassified";
  const cLabel = entityClass && entityClass !== "NONE" ? cMap[entityClass.toUpperCase()] : "";
  return cLabel ? `${kLabel} · ${cLabel}` : kLabel;
}

export function formatWarningLabel(code: string): string {
  const map: Record<string, string> = {
    HIGH_VOLUME_ENTITY: "High-Volume Router",
    KNOWN_INFRASTRUCTURE: "Infrastructure",
    LOW_ACTIVITY: "Low Activity",
    TRUNCATED: "Capped Feed",
    PARTIAL_COVERAGE: "Partial Coverage",
    DATA_STALE: "Stale Data",
    DECIMALS_UNKNOWN: "Unknown Decimals",
  };
  return map[code.toUpperCase()] || code.replace(/_/g, " ");
}

export function DataAsOf({ value, windowDays }: { value?: string | null; windowDays?: number | null }) {
  return (
    <span className="text-xs font-mono text-sg-muted">
      {windowDays ? `Window: ${windowDays} days · ` : ""}
      Last updated: {formatUtcDateTime(value)}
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
    <div className="glass-panel glass-panel-hover rounded-2xl p-4 sm:p-5">
      <div className="text-[11px] text-sg-muted uppercase tracking-wider font-medium">{label}</div>
      <div className="mt-2 text-2xl sm:text-3xl font-semibold font-mono text-white tracking-tight">
        {value}
      </div>
      {sub && <div className="mt-1.5 text-xs text-sg-muted truncate">{sub}</div>}
    </div>
  );
}

export function SentinelLogo({ className = "w-7 h-7" }: { className?: string }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 64 64"
      fill="none"
      aria-label="SentinelGraph"
      className={`${className} rounded-lg border border-[#00ff88]/30 shadow-[0_0_12px_rgba(0,255,136,0.25)] shrink-0`}
    >
      <rect width="64" height="64" rx="14" fill="#050505" />
      <path
        d="M44 12 L18 18 L46 46 L20 52"
        stroke="#22c55e"
        strokeWidth="5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <circle cx="44" cy="12" r="5" fill="#22c55e" />
      <circle cx="18" cy="18" r="5" fill="#22c55e" />
      <circle cx="46" cy="46" r="5" fill="#22c55e" />
      <circle cx="20" cy="52" r="5" fill="#22c55e" />
      <circle cx="32" cy="32" r="10" fill="#050505" stroke="#86efac" strokeWidth="4" />
      <circle cx="32" cy="32" r="4" fill="#86efac" />
    </svg>
  );
}

export function DisclaimerBar() {
  return (
    <footer className="border-t border-white/[0.08] bg-[#050505]/80 backdrop-blur-xl px-4 sm:px-6 py-4 text-xs text-sg-muted">
      <div className="max-w-7xl mx-auto flex flex-col sm:flex-row sm:items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <SentinelLogo className="w-5 h-5" />
          <span>
            SentinelGraph reports deterministic behavioural indicators and cited on-chain evidence
            for analyst review. Not legal determinations or accusations.
          </span>
        </div>
        <span className="font-mono text-[11px] text-white/40 shrink-0">
          ETH MAINNET · MCP Streamable HTTP
        </span>
      </div>
    </footer>
  );
}

export function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <div className="glass-panel rounded-2xl p-8 text-center">
      <div className="text-sm font-medium text-white">{title}</div>
      <div className="mt-1.5 text-xs text-sg-muted max-w-md mx-auto">{description}</div>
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
    <div className="bg-[#E5534B]/10 border border-[#E5534B]/40 backdrop-blur-xl rounded-2xl p-4 text-sm">
      <div className="font-medium text-[#FF6B63]">{title}</div>
      <div className="mt-1 text-xs text-white/90">{message}</div>
      {hint && <div className="mt-1 text-xs text-sg-muted">{hint}</div>}
    </div>
  );
}

export function NavHeader() {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);

  const links = [
    { href: "/watchlist", label: "Watchlist", icon: ShieldAlert },
    { href: "/investigate", label: "Investigate AI", icon: MessageSquare },
    { href: "/methodology", label: "Methodology", icon: BookOpen },
    { href: "/docs", label: "Docs", icon: FileText },
    { href: "/status", label: "System Status", icon: Activity },
  ];

  return (
    <header className="sticky top-0 z-30 border-b border-white/[0.08] bg-[#050505]/75 backdrop-blur-xl">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Link
            href="/"
            onClick={() => setMobileOpen(false)}
            className="flex items-center gap-2.5 font-semibold text-white tracking-tight"
          >
            <SentinelLogo className="w-7 h-7" />
            <span className="text-base">SentinelGraph</span>
          </Link>
          <span className="hidden sm:inline-flex items-center text-[10px] font-mono px-2 py-0.5 rounded-full bg-[#00ff88]/10 border border-[#00ff88]/25 text-[#00ff88]">
            ETH MAINNET
          </span>
        </div>

        {/* Desktop Nav */}
        <nav className="hidden md:flex items-center gap-1.5">
          {links.map((item) => {
            const Icon = item.icon;
            const active =
              item.href === "/" ? pathname === "/" : pathname?.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-medium transition-all ${
                  active
                    ? "bg-[#00ff88]/10 text-[#00ff88] border border-[#00ff88]/30 shadow-[0_0_16px_rgba(0,255,136,0.12)]"
                    : "text-white/65 hover:text-white hover:bg-white/[0.05] border border-transparent"
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        {/* Mobile Menu Button */}
        <button
          type="button"
          onClick={() => setMobileOpen((v) => !v)}
          aria-label="Toggle navigation menu"
          className="md:hidden inline-flex items-center justify-center w-10 h-10 rounded-xl bg-white/[0.04] border border-white/[0.08] text-white/80 hover:text-white"
        >
          {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </div>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <nav className="md:hidden border-t border-white/[0.08] bg-[#050505]/95 backdrop-blur-2xl px-4 py-3 space-y-1.5">
          {links.map((item) => {
            const Icon = item.icon;
            const active =
              item.href === "/" ? pathname === "/" : pathname?.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className={`flex items-center gap-3 px-3.5 py-3 rounded-xl text-sm font-medium transition-all ${
                  active
                    ? "bg-[#00ff88]/10 text-[#00ff88] border border-[#00ff88]/30"
                    : "text-white/70 hover:text-white hover:bg-white/[0.04]"
                }`}
              >
                <Icon className="w-4 h-4" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>
      )}
    </header>
  );
}
