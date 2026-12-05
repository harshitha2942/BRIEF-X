"use client";

import React, { useState } from "react";
import { Download, FileText, Loader2 } from "lucide-react";
import { api } from "@/lib/api";

interface ExportControlsProps {
  projectId: string;
  version?: number;
  disabled?: boolean;
  onError?: (msg: string) => void;
}

export function ExportControls({
  projectId,
  version,
  disabled = false,
  onError,
}: ExportControlsProps) {
  const [downloading, setDownloading] = useState<"pdf" | "docx" | null>(null);

  const handleDownload = async (fmt: "pdf" | "docx") => {
    setDownloading(fmt);
    try {
      await api.downloadExport(projectId, fmt, version);
    } catch (err) {
      onError?.(err instanceof Error ? err.message : "Export failed.");
    } finally {
      setDownloading(null);
    }
  };

  return (
    <div className="flex flex-wrap items-center gap-2.5">
      <button
        type="button"
        disabled={disabled || downloading !== null}
        onClick={() => handleDownload("pdf")}
        className="inline-flex items-center gap-2 rounded-xl border border-[#DCEAF5] bg-white px-4 py-2 text-xs sm:text-sm font-semibold text-[#102449] hover:border-[#06C8D8] hover:text-[#087E98] transition disabled:opacity-50 shadow-xs"
      >
        {downloading === "pdf" ? (
          <Loader2 className="w-4 h-4 animate-spin text-[#06C8D8]" />
        ) : (
          <Download className="w-4 h-4 text-[#087E98]" />
        )}
        Download PDF
      </button>

      <button
        type="button"
        disabled={disabled || downloading !== null}
        onClick={() => handleDownload("docx")}
        className="inline-flex items-center gap-2 rounded-xl border border-[#DCEAF5] bg-white px-4 py-2 text-xs sm:text-sm font-semibold text-[#102449] hover:border-[#06C8D8] hover:text-[#087E98] transition disabled:opacity-50 shadow-xs"
      >
        {downloading === "docx" ? (
          <Loader2 className="w-4 h-4 animate-spin text-[#06C8D8]" />
        ) : (
          <FileText className="w-4 h-4 text-[#7138E8]" />
        )}
        Download DOCX
      </button>
    </div>
  );
}
