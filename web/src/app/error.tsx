"use client";

import React from "react";
import Link from "next/link";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="glass-panel rounded-2xl p-6 max-w-2xl mx-auto my-8 space-y-4">
      <div className="text-sm font-semibold text-[#FF6B63]">Something went wrong rendering this view</div>
      <div className="p-3 rounded-xl bg-white/[0.04] border border-white/[0.08] font-mono text-xs text-white/80 break-all">
        {error?.message || "Unknown client error"}
      </div>
      <div className="flex flex-wrap gap-3">
        <button
          type="button"
          onClick={() => reset()}
          className="px-4 py-2 rounded-xl bg-[#00ff88] text-[#050505] text-xs font-semibold"
        >
          Try Again
        </button>
        <Link
          href="/watchlist"
          className="px-4 py-2 rounded-xl glass-panel text-xs text-white"
        >
          Back to Watchlist
        </Link>
      </div>
    </div>
  );
}
