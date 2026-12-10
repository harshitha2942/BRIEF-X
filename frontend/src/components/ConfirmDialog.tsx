"use client";

import React from "react";
import { AlertTriangle, X } from "lucide-react";

interface ConfirmDialogProps {
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  danger?: boolean;
  loading?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel = "Confirm",
  danger = false,
  loading = false,
  onConfirm,
  onCancel,
}: ConfirmDialogProps) {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#31372B]/55 backdrop-blur-xs p-4">
      <div className="w-full max-w-md rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <div
              className={`flex h-10 w-10 items-center justify-center rounded-xl ${
                danger ? "bg-[#F3EAE6] text-[#693A32]" : "bg-[#F4EFE2] text-[#31372B]"
              }`}
            >
              <AlertTriangle className="h-5 w-5" />
            </div>
            <h3 className="text-lg font-semibold text-[#31372B]">{title}</h3>
          </div>
          <button
            type="button"
            onClick={onCancel}
            className="text-[#5E6556] hover:text-[#31372B] transition"
            aria-label="Close dialog"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <p className="mt-3 text-sm text-[#5E6556] leading-relaxed">{description}</p>

        <div className="mt-6 flex items-center justify-end gap-3">
          <button
            type="button"
            onClick={onCancel}
            disabled={loading}
            className="rounded-xl border border-[#D6CFBC] bg-[#FFFFFF] px-4 py-2 text-sm font-medium text-[#5E6556] hover:bg-[#FAF7EE] hover:text-[#31372B] transition"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={onConfirm}
            disabled={loading}
            className={`rounded-xl px-4 py-2 text-sm font-semibold text-[#FAF7EE] transition disabled:opacity-50 ${
              danger
                ? "bg-[#693A32] hover:bg-[#532D27]"
                : "bg-[#31372B] hover:bg-[#23281F]"
            }`}
          >
            {loading ? "Working..." : confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
