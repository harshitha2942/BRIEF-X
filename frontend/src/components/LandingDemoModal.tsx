"use client";

import React, { useCallback, useEffect, useState } from "react";
import { ArrowRight, Check, Copy, KeyRound, Mail, Sparkles, X } from "lucide-react";

const DEMO_EMAIL = "harshu@gmail.com";
const DEMO_PASSWORD = "harshitha";

interface LandingDemoModalProps {
  open: boolean;
  onClose: () => void;
  onContinue: () => void;
}

export function LandingDemoModal({ open, onClose, onContinue }: LandingDemoModalProps) {
  const [closing, setClosing] = useState(false);
  const [copiedField, setCopiedField] = useState<"email" | "password" | null>(null);

  const handleClose = useCallback(() => {
    setClosing(true);
    window.setTimeout(() => {
      setClosing(false);
      onClose();
    }, 180);
  }, [onClose]);

  useEffect(() => {
    if (!open) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        handleClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, handleClose]);

  const handleCopy = async (field: "email" | "password", value: string) => {
    try {
      await navigator.clipboard.writeText(value);
      setCopiedField(field);
      window.setTimeout(() => {
        setCopiedField((prev) => (prev === field ? null : prev));
      }, 1800);
    } catch {
      setCopiedField(null);
    }
  };

  if (!open) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="demo-access-title"
      aria-describedby="demo-access-subtitle"
      onClick={(e) => {
        if (e.target === e.currentTarget) handleClose();
      }}
      className={`br-modal-backdrop fixed inset-0 z-50 flex items-center justify-center p-4 bg-[#102746]/45 backdrop-blur-xs ${
        closing ? "is-closing" : "is-open"
      }`}
    >
      <div
        className={`br-modal-panel relative w-full max-w-md overflow-hidden rounded-3xl border border-[#C5DCE8] bg-[#FFFFFF] shadow-[0_28px_64px_-18px_rgba(16,39,70,0.34)] ${
          closing ? "is-closing" : "is-open"
        }`}
      >
        <div className="relative bg-gradient-to-br from-[#E0F1F7] via-[#D9EEF5] to-[#CBEAF0] px-6 pt-6 pb-5 border-b border-[#C5DCE8]">
          <button
            type="button"
            onClick={handleClose}
            aria-label="Close demo modal"
            className="absolute right-4 top-4 rounded-xl border border-[#C5DCE8] bg-[#FFFFFF]/90 p-1.5 text-[#40566F] hover:text-[#102746] hover:border-[#008C9E] transition"
          >
            <X className="w-4 h-4" />
          </button>

          <span className="inline-flex items-center gap-1.5 rounded-full border border-[#C5DCE8] bg-[#FFFFFF]/90 px-3 py-1 text-[11px] font-semibold text-[#008C9E]">
            <Sparkles className="w-3.5 h-3.5 text-[#008C9E]" />
            Instant Workspace Tour
          </span>

          <h2 id="demo-access-title" className="mt-3 text-xl font-bold text-[#102746]">
            BriefReady Demo Access
          </h2>
          <p id="demo-access-subtitle" className="mt-1 text-xs sm:text-sm text-[#40566F]">
            Explore BriefReady using our demo account.
          </p>
        </div>

        <div className="p-6 space-y-4">
          <div className="space-y-3">
            <div className="rounded-2xl border border-[#C5DCE8] bg-[#F1F7FF]/75 px-4 py-3 flex items-center justify-between gap-3">
              <div className="min-w-0">
                <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#40566F]">
                  <Mail className="w-3.5 h-3.5 text-[#008C9E]" />
                  Email
                </div>
                <div className="mt-0.5 text-sm font-semibold text-[#102746] break-all">
                  {DEMO_EMAIL}
                </div>
              </div>
              <button
                type="button"
                onClick={() => handleCopy("email", DEMO_EMAIL)}
                aria-label="Copy demo email"
                className="shrink-0 inline-flex items-center gap-1.5 rounded-xl border border-[#C5DCE8] bg-[#FFFFFF] px-3 py-1.5 text-xs font-semibold text-[#008C9E] hover:border-[#008C9E] hover:bg-[#E0F1F7]/50 transition"
              >
                {copiedField === "email" ? (
                  <>
                    <Check className="w-3.5 h-3.5 text-emerald-600" />
                    <span className="text-emerald-700">Copied</span>
                  </>
                ) : (
                  <>
                    <Copy className="w-3.5 h-3.5" />
                    <span>Copy</span>
                  </>
                )}
              </button>
            </div>

            <div className="rounded-2xl border border-[#C5DCE8] bg-[#F1F7FF]/75 px-4 py-3 flex items-center justify-between gap-3">
              <div className="min-w-0">
                <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#40566F]">
                  <KeyRound className="w-3.5 h-3.5 text-[#008C9E]" />
                  Password
                </div>
                <div className="mt-0.5 font-mono text-sm font-semibold text-[#102746]">
                  {DEMO_PASSWORD}
                </div>
              </div>
              <button
                type="button"
                onClick={() => handleCopy("password", DEMO_PASSWORD)}
                aria-label="Copy demo password"
                className="shrink-0 inline-flex items-center gap-1.5 rounded-xl border border-[#C5DCE8] bg-[#FFFFFF] px-3 py-1.5 text-xs font-semibold text-[#008C9E] hover:border-[#008C9E] hover:bg-[#E0F1F7]/50 transition"
              >
                {copiedField === "password" ? (
                  <>
                    <Check className="w-3.5 h-3.5 text-emerald-600" />
                    <span className="text-emerald-700">Copied</span>
                  </>
                ) : (
                  <>
                    <Copy className="w-3.5 h-3.5" />
                    <span>Copy</span>
                  </>
                )}
              </button>
            </div>
          </div>

          <button
            type="button"
            onClick={onContinue}
            className="group br-btn-3d-primary w-full inline-flex items-center justify-center gap-2 rounded-2xl bg-gradient-to-b from-[#00AFC0] to-[#008C9E] px-5 py-3 text-sm font-semibold text-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#008C9E]"
          >
            Continue to Demo Login
            <ArrowRight className="w-4 h-4 transition-transform duration-200 group-hover:translate-x-0.5" />
          </button>

          <p className="text-center text-[11px] text-[#40566F]">
            Prefills the Sign In form so you can inspect sample briefs, requirements, and exports.
          </p>
        </div>
      </div>
    </div>
  );
}
