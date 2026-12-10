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
  const titleColor = isDarkBg ? "text-[#FAF7EE]" : "text-[#31372B]";
  const taglineColor = isDarkBg ? "text-[#D5D0BE]" : "text-[#5E6556]";
  const tileBg = isDarkBg ? "#FAF7EE" : "#31372B";
  const docFill = isDarkBg ? "#31372B" : "#FAF7EE";
  const cornerFill = isDarkBg ? "#4B5242" : "#DDD6C1";
  const checkStroke = isDarkBg ? "#FAF7EE" : "#31372B";

  return (
    <div className="inline-flex items-center gap-3 select-none">
      <svg
        viewBox="0 0 48 48"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className={compact ? "h-8 w-8 shrink-0" : "h-10 w-10 shrink-0"}
        aria-hidden="true"
      >
        <rect x="2" y="2" width="44" height="44" rx="12" fill={tileBg} />
        <path
          d="M16 11.5H27.2L33.5 17.8V34.5C33.5 35.88 32.38 37 31 37H16C14.62 37 13.5 35.88 13.5 34.5V14C13.5 12.62 14.62 11.5 16 11.5Z"
          fill={docFill}
        />
        <path d="M27 11.5V16.5C27 17.33 27.67 18 28.5 18H33.5" fill={cornerFill} />
        <path
          d="M18.2 25.5L22 29.3L29.5 21.5"
          stroke={checkStroke}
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
