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
      className="flex items-start justify-between gap-3 rounded-2xl border border-[#DEC3BA] bg-[#F3EAE6] px-4 py-3 text-sm text-[#693A32] shadow-xs"
    >
      <div className="flex items-start gap-2.5">
        <AlertCircle className="w-4 h-4 text-[#693A32] shrink-0 mt-0.5" />
        <span>{message}</span>
      </div>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          className="text-xs font-medium text-[#693A32] hover:underline shrink-0"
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
    <div className="flex items-start justify-between gap-3 rounded-2xl border border-[#C1C6B0] bg-[#EAEBE0] px-4 py-3 text-sm text-[#28301F] shadow-xs">
      <div className="flex items-start gap-2.5">
        <CheckCircle2 className="w-4 h-4 text-[#31372B] shrink-0 mt-0.5" />
        <span>{message}</span>
      </div>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          className="text-xs font-medium text-[#31372B] hover:underline shrink-0"
        >
          Dismiss
        </button>
      )}
    </div>
  );
}

export function InfoBanner({ message }: { message: string }) {
  return (
    <div className="flex items-start gap-2.5 rounded-2xl border border-[#D6CFBC] bg-[#F4EFE2] px-4 py-3 text-sm text-[#31372B]">
      <Info className="w-4 h-4 text-[#31372B] shrink-0 mt-0.5" />
      <span>{message}</span>
    </div>
  );
}

export function LoadingCard({ label = "Loading..." }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-3 rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-10 text-[#5E6556] shadow-sm">
      <Loader2 className="w-5 h-5 animate-spin text-[#31372B]" />
      <span className="text-sm font-medium text-[#31372B]">{label}</span>
    </div>
  );
}
