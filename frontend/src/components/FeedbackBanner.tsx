import React from "react";
import { AlertCircle, CheckCircle2, Info, Loader2 } from "lucide-react";

export function ErrorBanner({
  message,
  onDismiss,
}: {
  message: string | null;
  onDismiss?: () => void;
}) {
  if (!message) return null;
  return (
    <div
      role="alert"
      className="flex items-start justify-between gap-3 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800 shadow-xs"
    >
      <div className="flex items-start gap-2.5">
        <AlertCircle className="w-4 h-4 text-red-600 shrink-0 mt-0.5" />
        <span>{message}</span>
      </div>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          className="text-xs font-medium text-red-700 hover:text-red-900 underline shrink-0"
        >
          Dismiss
        </button>
      )}
    </div>
  );
}

export function SuccessBanner({
  message,
  onDismiss,
}: {
  message: string | null;
  onDismiss?: () => void;
}) {
  if (!message) return null;
  return (
    <div className="flex items-start justify-between gap-3 rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900 shadow-xs">
      <div className="flex items-start gap-2.5">
        <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
        <span>{message}</span>
      </div>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          className="text-xs font-medium text-emerald-700 hover:text-emerald-900 underline shrink-0"
        >
          Dismiss
        </button>
      )}
    </div>
  );
}

export function InfoBanner({ message }: { message: string }) {
  return (
    <div className="flex items-start gap-2.5 rounded-2xl border border-[#BCEAF0] bg-[#EBFBFD] px-4 py-3 text-sm text-[#087E98]">
      <Info className="w-4 h-4 text-[#06C8D8] shrink-0 mt-0.5" />
      <span>{message}</span>
    </div>
  );
}

export function LoadingCard({ label = "Loading..." }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-3 rounded-2xl border border-[#DCEAF5] bg-white p-10 text-[#60738F] shadow-sm">
      <Loader2 className="w-5 h-5 animate-spin text-[#06C8D8]" />
      <span className="text-sm font-medium text-[#102449]">{label}</span>
    </div>
  );
}
