import React from "react";

interface BriefReadyLogoProps {
  variant?: "dark-bg" | "light-bg";
  compact?: boolean;
}

export function BriefReadyLogo({
  variant = "light-bg",
  compact = false,
}: BriefReadyLogoProps) {
  const isDarkBg = variant === "dark-bg";
  const titleColor = isDarkBg ? "text-white" : "text-[#102449]";
  const taglineColor = isDarkBg ? "text-[#A5E8F2]" : "text-[#087E98]";

  return (
    <div className="inline-flex items-center gap-3 select-none">
      <svg
        viewBox="0 0 48 48"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className={compact ? "h-8 w-8 shrink-0" : "h-10 w-10 shrink-0"}
        aria-hidden="true"
      >
        <defs>
          <linearGradient id="briefready-logo-grad" x1="4" y1="4" x2="44" y2="44" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#06C8D8" />
            <stop offset="100%" stopColor="#22D3EE" />
          </linearGradient>
        </defs>
        <rect x="2" y="2" width="44" height="44" rx="12" fill="url(#briefready-logo-grad)" />
        <path
          d="M16 11.5H27.2L33.5 17.8V34.5C33.5 35.88 32.38 37 31 37H16C14.62 37 13.5 35.88 13.5 34.5V14C13.5 12.62 14.62 11.5 16 11.5Z"
          fill="#FFFFFF"
        />
        <path d="M27 11.5V16.5C27 17.33 27.67 18 28.5 18H33.5" fill="#CFFAFE" />
        <path
          d="M18.2 25.5L22 29.3L29.5 21.5"
          stroke="#087E98"
          strokeWidth="3"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>

      <div className="min-w-0 leading-tight">
        <div className={`text-base sm:text-lg font-bold tracking-tight ${titleColor}`}>
          BriefReady
        </div>
        {!compact && (
          <div className={`text-[10px] sm:text-[11px] font-medium tracking-wide ${taglineColor}`}>
            Plan • Analyze • Deliver
          </div>
        )}
      </div>
    </div>
  );
}
