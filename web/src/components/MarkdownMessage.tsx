"use client";

import React from "react";

function renderInline(text: string): React.ReactNode[] {
  // Tokenize inline code, bold (**...**), italic (*...*), and URLs
  const tokenRegex = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*\n]+\*|https?:\/\/[^\s)]+)/g;
  const parts = text.split(tokenRegex);

  return parts.map((part, idx) => {
    if (!part) return null;

    if (part.startsWith("`") && part.endsWith("`") && part.length >= 2) {
      return (
        <code
          key={idx}
          className="px-1.5 py-0.5 mx-0.5 rounded bg-white/[0.07] border border-white/[0.12] font-mono text-[11px] text-[#00ff88] break-all"
        >
          {part.slice(1, -1)}
        </code>
      );
    }

    if (part.startsWith("**") && part.endsWith("**") && part.length >= 4) {
      return (
        <strong key={idx} className="font-semibold text-white">
          {part.slice(2, -2)}
        </strong>
      );
    }

    if (part.startsWith("*") && part.endsWith("*") && part.length >= 2) {
      return (
        <em key={idx} className="italic text-white/70">
          {part.slice(1, -1)}
        </em>
      );
    }

    if (/^https?:\/\//.test(part)) {
      return (
        <a
          key={idx}
          href={part}
          target="_blank"
          rel="noopener noreferrer"
          className="text-[#00ff88] underline hover:opacity-80 break-all"
        >
          {part}
        </a>
      );
    }

    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
}

export function MarkdownMessage({ content }: { content: string }) {
  const lines = content.replace(/\r\n/g, "\n").split("\n");
  const blocks: React.ReactNode[] = [];
  let listItems: { indent: number; text: string }[] = [];

  const flushList = (keyPrefix: string) => {
    if (listItems.length === 0) return;
    blocks.push(
      <ul key={`${keyPrefix}-list`} className="space-y-1.5 my-1.5">
        {listItems.map((item, i) => (
          <li
            key={i}
            className="flex items-start gap-2 text-xs leading-relaxed text-white/90"
            style={{ paddingLeft: item.indent > 0 ? "1rem" : "0" }}
          >
            <span className="text-[#00ff88] mt-1 text-[10px] shrink-0">•</span>
            <span className="min-w-0 break-words">{renderInline(item.text)}</span>
          </li>
        ))}
      </ul>
    );
    listItems = [];
  };

  lines.forEach((rawLine, idx) => {
    const line = rawLine.trimEnd();
    const trimmed = line.trim();

    if (!trimmed) {
      flushList(`b-${idx}`);
      return;
    }

    const headingMatch = trimmed.match(/^(#{1,4})\s+(.+)$/);
    if (headingMatch) {
      flushList(`h-${idx}`);
      blocks.push(
        <h4 key={`h-${idx}`} className="text-xs sm:text-sm font-semibold text-white pt-2 pb-0.5">
          {renderInline(headingMatch[2])}
        </h4>
      );
      return;
    }

    const bulletMatch = line.match(/^(\s*)[*-]\s+(.+)$/);
    if (bulletMatch) {
      listItems.push({ indent: bulletMatch[1].length, text: bulletMatch[2] });
      return;
    }

    const numMatch = line.match(/^(\s*)\d+\.\s+(.+)$/);
    if (numMatch) {
      listItems.push({ indent: numMatch[1].length, text: numMatch[2] });
      return;
    }

    flushList(`p-${idx}`);
    blocks.push(
      <p key={`p-${idx}`} className="text-xs leading-relaxed text-white/90 break-words">
        {renderInline(trimmed)}
      </p>
    );
  });

  flushList("end");

  return <div className="space-y-1.5">{blocks}</div>;
}
