"use client";

import React, { useEffect, useState } from "react";
import { HelpCircle, Sparkles, X } from "lucide-react";

export interface GuideStep {
  title: string;
  detail: string;
}

export function OnboardingGuide({
  storageKey,
  heading,
  steps,
}: {
  storageKey: string;
  heading: string;
  steps: GuideStep[];
}) {
  const [open, setOpen] = useState(true);

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem(storageKey);
      if (saved === "dismissed") setOpen(false);
    } catch {
      // ignore storage errors
    }
  }, [storageKey]);

  const dismiss = () => {
    setOpen(false);
    try {
      window.localStorage.setItem(storageKey, "dismissed");
    } catch {
      // ignore
    }
  };

  if (!open) {
    return (
      <div className="flex justify-end">
        <button
          type="button"
          onClick={() => setOpen(true)}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full glass-panel glass-panel-hover text-[11px] font-mono text-[#00ff88]"
        >
          <HelpCircle className="w-3.5 h-3.5" />
          How this page works
        </button>
      </div>
    );
  }

  return (
    <div className="glass-panel rounded-2xl p-4 sm:p-5 border-[#00ff88]/20 space-y-3 relative">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2 text-xs font-semibold text-[#00ff88]">
          <Sparkles className="w-3.5 h-3.5 shrink-0" />
          <span>{heading}</span>
        </div>
        <button
          type="button"
          onClick={dismiss}
          aria-label="Dismiss guide"
          className="text-sg-muted hover:text-white p-1 rounded-lg hover:bg-white/[0.06]"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      <div
        className={`grid grid-cols-1 md:grid-cols-2 ${
          steps.length === 4 ? "lg:grid-cols-4" : "lg:grid-cols-3"
        } gap-3`}
      >
        {steps.map((s, idx) => (
          <div
            key={idx}
            className="p-3.5 rounded-xl bg-white/[0.03] border border-white/[0.07] space-y-1.5"
          >
            <div className="text-xs font-medium text-white">
              <span className="font-mono text-[#00ff88] mr-1.5">
                {String(idx + 1).padStart(2, "0")}.
              </span>
              {s.title}
            </div>
            <p className="text-[11px] text-sg-muted leading-relaxed">{s.detail}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
