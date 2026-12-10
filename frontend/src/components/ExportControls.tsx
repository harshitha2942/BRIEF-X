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
        className="inline-flex items-center gap-2 rounded-xl border border-[#D6CFBC] bg-[#FFFFFF] px-4 py-2 text-xs sm:text-sm font-semibold text-[#31372B] hover:border-[#31372B] hover:bg-[#FAF7EE] transition disabled:opacity-50 shadow-xs"
      >
        {downloading === "pdf" ? (
          <Loader2 className="w-4 h-4 animate-spin text-[#31372B]" />
        ) : (
          <Download className="w-4 h-4 text-[#31372B]" />
        )}
        Download PDF
      </button>

      <button
        type="button"
        disabled={disabled || downloading !== null}
        onClick={() => handleDownload("docx")}
        className="inline-flex items-center gap-2 rounded-xl border border-[#D6CFBC] bg-[#FFFFFF] px-4 py-2 text-xs sm:text-sm font-semibold text-[#31372B] hover:border-[#31372B] hover:bg-[#FAF7EE] transition disabled:opacity-50 shadow-xs"
      >
        {downloading === "docx" ? (
          <Loader2 className="w-4 h-4 animate-spin text-[#31372B]" />
        ) : (
          <FileText className="w-4 h-4 text-[#31372B]" />
        )}
        Download DOCX
      </button>
    </div>
  );
}
