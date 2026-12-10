import React from "react";
import { Quote } from "lucide-react";

interface EvidenceViewerProps {
  sourceEvidence: string | null;
  sourceSpan: { start: number; end: number } | null;
  rawRequest?: string;
  isInferred: boolean;
}

export function EvidenceViewer({
  sourceEvidence,
  sourceSpan,
  rawRequest,
  isInferred,
}: EvidenceViewerProps) {
  if (!sourceEvidence) {
    return (
      <div className="rounded-xl border border-[#DCD0B2] bg-[#F4EFE0] p-3 text-xs text-[#5C4E32]">
        {isInferred
          ? "No supporting quote in original request — flagged as inferred missing requirement."
          : "No supporting source evidence attached."}
      </div>
    );
  }

  let highlightedContext: React.ReactNode = null;
  if (rawRequest && sourceSpan && sourceSpan.end > sourceSpan.start) {
    const start = Math.max(0, sourceSpan.start - 40);
    const end = Math.min(rawRequest.length, sourceSpan.end + 40);
    const before = rawRequest.slice(start, sourceSpan.start);
    const match = rawRequest.slice(sourceSpan.start, sourceSpan.end);
    const after = rawRequest.slice(sourceSpan.end, end);
    highlightedContext = (
      <p className="mt-2 text-xs text-[#5E6556] font-mono bg-[#FFFFFF] rounded-lg p-2.5 border border-[#E2DCCB]">
        {start > 0 ? "..." : ""}
        {before}
        <mark className="bg-[#31372B] text-[#FAF7EE] font-semibold px-1 rounded">{match}</mark>
        {after}
        {end < rawRequest.length ? "..." : ""}
      </p>
    );
  }

  return (
    <div className="rounded-xl border border-[#E2DCCB] bg-[#FAF7EE] p-3 space-y-1.5">
      <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#31372B]">
        <Quote className="w-3.5 h-3.5 text-[#5E6556]" />
        Source Evidence
        {sourceSpan ? (
          <span className="text-[#5E6556] font-normal normal-case">
            (chars {sourceSpan.start}–{sourceSpan.end})
          </span>
        ) : null}
      </div>
      <p className="text-xs text-[#31372B] italic">&ldquo;{sourceEvidence}&rdquo;</p>
      {highlightedContext}
    </div>
  );
}
