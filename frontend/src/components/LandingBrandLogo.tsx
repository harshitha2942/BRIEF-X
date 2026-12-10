"use client";

import React from "react";

interface LandingBrandLogoProps {
  size?: "sm" | "lg";
  showTagline?: boolean;
}

export function LandingBrandLogo({
  size = "sm",
  showTagline = true,
}: LandingBrandLogoProps) {
  const isLarge = size === "lg";

  return (
    <div className="inline-flex items-center gap-3.5 select-none">
      <div className="br-landing-logo-wrap shrink-0">
        <span className="br-landing-logo-glow" aria-hidden="true" />
        <svg
          viewBox="0 0 48 48"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          className={`br-landing-doc-icon relative ${isLarge ? "h-12 w-12 sm:h-14 sm:w-14" : "h-10 w-10"}`}
          aria-hidden="true"
        >
          <defs>
            <linearGradient id="br-landing-grad" x1="4" y1="4" x2="44" y2="44" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#00AFC0" />
              <stop offset="55%" stopColor="#06C8D8" />
              <stop offset="100%" stopColor="#007C91" />
            </linearGradient>
          </defs>
          <rect x="2" y="2" width="44" height="44" rx="12" fill="url(#br-landing-grad)" />
          <path
            d="M16 11.5H27.2L33.5 17.8V34.5C33.5 35.88 32.38 37 31 37H16C14.62 37 13.5 35.88 13.5 34.5V14C13.5 12.62 14.62 11.5 16 11.5Z"
            fill="#FFFFFF"
          />
          <path d="M27 11.5V16.5C27 17.33 27.67 18 28.5 18H33.5" fill="#CFFAFE" />
          <path
            d="M18.2 25.5L22 29.3L29.5 21.5"
            stroke="#008C9E"
            strokeWidth="3.1"
            strokeLinecap="round"
            strokeLinejoin="round"
            className="br-landing-check-path"
          />
        </svg>
      </div>

      <div className="min-w-0 leading-tight">
        <div className="inline-block">
          <div
            className={`br-landing-wordmark font-extrabold text-[#102746] ${
              isLarge ? "text-xl sm:text-2xl" : "text-lg"
            }`}
          >
            Brief<span className="text-[#008C9E]">Ready</span>
          </div>
          <div className="br-landing-underline h-[2.5px] w-full rounded-full mt-0.5" />
        </div>
        {showTagline && (
          <div className="text-[10px] sm:text-[11px] font-semibold tracking-wider uppercase text-[#008C9E] mt-1">
            Plan • Analyze • Deliver
          </div>
        )}
      </div>
    </div>
  );
}
