"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ArrowRight, CheckCircle2, FileText, Layers, SearchCheck, Sparkles } from "lucide-react";
import { BriefReadyLogo } from "@/components/BriefReadyLogo";
import { LandingBriefStack3D } from "@/components/LandingBriefStack3D";
import { useAuth } from "@/lib/auth-context";
import "./landing.css";

const FEATURE_CARDS = [
  {
    title: "Evidence Classification",
    description:
      "Confirmed, Missing, Unclear, and Conflicting requirements linked directly to source text.",
    Icon: SearchCheck,
    iconColor: "text-[#31372B]",
    revealDelay: "0ms",
  },
  {
    title: "Deterministic Validation",
    description:
      "Rule-based completeness scoring, duplicate checks, and human review workflows.",
    Icon: CheckCircle2,
    iconColor: "text-[#31372B]",
    revealDelay: "90ms",
  },
  {
    title: "Scope Generator",
    description:
      "Separates Included, Excluded, and AI-suggested Additional Requirements cleanly.",
    Icon: Layers,
    iconColor: "text-[#31372B]",
    revealDelay: "180ms",
  },
  {
    title: "Proposals & Exports",
    description:
      "Editable briefs, 15-section client proposals, version history, and PDF/DOCX downloads.",
    Icon: FileText,
    iconColor: "text-[#31372B]",
    revealDelay: "270ms",
  },
] as const;

export default function HomePage() {
  const { user } = useAuth();
  const heroStackRef = useRef<HTMLDivElement | null>(null);
  const featuresRef = useRef<HTMLDivElement | null>(null);
  const [cardsVisible, setCardsVisible] = useState(false);

  useEffect(() => {
    const target = featuresRef.current;
    if (!target || typeof IntersectionObserver === "undefined") {
      setCardsVisible(true);
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          setCardsVisible(true);
          observer.disconnect();
        }
      },
      { threshold: 0.12, rootMargin: "0px 0px -20px 0px" },
    );

    observer.observe(target);
    return () => observer.disconnect();
  }, []);

  const handleHeroPointerMove = (e: React.PointerEvent<HTMLElement>) => {
    if (e.pointerType !== "mouse" || !heroStackRef.current) return;
    const rect = e.currentTarget.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const nx = (e.clientX - rect.left) / rect.width - 0.5;
    const ny = (e.clientY - rect.top) / rect.height - 0.5;
    const rx = (4 - ny * 12).toFixed(2);
    const ry = (-8 + nx * 16).toFixed(2);
    heroStackRef.current.style.setProperty("--stack-rx", `${rx}deg`);
    heroStackRef.current.style.setProperty("--stack-ry", `${ry}deg`);
  };

  const handleHeroPointerLeave = () => {
    if (!heroStackRef.current) return;
    heroStackRef.current.style.setProperty("--stack-rx", "4deg");
    heroStackRef.current.style.setProperty("--stack-ry", "-8deg");
  };

  const handleCardPointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (e.pointerType !== "mouse") return;
    const card = e.currentTarget.querySelector<HTMLElement>(".br-card-3d");
    if (!card) return;
    const rect = e.currentTarget.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const nx = (e.clientX - rect.left) / rect.width - 0.5;
    const ny = (e.clientY - rect.top) / rect.height - 0.5;
    const rx = (-ny * 12).toFixed(2);
    const ry = (nx * 12).toFixed(2);
    card.style.setProperty("--card-rx", `${rx}deg`);
    card.style.setProperty("--card-ry", `${ry}deg`);
  };

  const handleCardPointerLeave = (e: React.PointerEvent<HTMLDivElement>) => {
    const card = e.currentTarget.querySelector<HTMLElement>(".br-card-3d");
    if (!card) return;
    card.style.setProperty("--card-rx", "0deg");
    card.style.setProperty("--card-ry", "0deg");
  };

  return (
    <div className="min-h-screen bg-[#FAF7EE] text-[#31372B] flex flex-col overflow-x-hidden">
      <header className="border-b border-[#E2DCCB] bg-[#FAF7EE]/92 backdrop-blur-md">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-4 flex items-center justify-between gap-3">
          <BriefReadyLogo variant="light-bg" />
          <div className="flex items-center gap-2.5 sm:gap-3">
            {user ? (
              <Link
                href="/dashboard"
                className="group br-btn-3d-primary inline-flex items-center gap-2 rounded-xl bg-[#31372B] hover:bg-[#23281F] px-4 py-2 text-sm font-semibold text-[#FAF7EE] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#31372B]"
              >
                Open Workspace{" "}
                <ArrowRight className="w-4 h-4 transition-transform duration-200 group-hover:translate-x-0.5" />
              </Link>
            ) : (
              <>
                <Link
                  href="/login"
                  className="br-btn-3d-secondary rounded-xl border border-[#D6CFBC] bg-[#FFFFFF] px-3.5 sm:px-4 py-2 text-sm font-medium text-[#31372B] hover:text-[#23281F] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#31372B]"
                >
                  Sign In
                </Link>
                <Link
                  href="/signup"
                  className="br-btn-3d-primary rounded-xl bg-[#31372B] hover:bg-[#23281F] px-3.5 sm:px-4 py-2 text-sm font-semibold text-[#FAF7EE] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#31372B]"
                >
                  Sign Up
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-6xl w-full mx-auto px-4 sm:px-6 py-8 sm:py-14 flex flex-col justify-center gap-10 sm:gap-14">
        <section
          onPointerMove={handleHeroPointerMove}
          onPointerLeave={handleHeroPointerLeave}
          className="br-hero-enter relative overflow-hidden rounded-3xl border border-[#DFD9C7] bg-gradient-to-br from-[#FFFFFF] via-[#FAF7EE] to-[#EFE9D8] p-6 sm:p-10 md:p-12 backdrop-blur-md shadow-[0_24px_60px_-22px_rgba(49,55,43,0.16),0_10px_24px_-12px_rgba(49,55,43,0.08),inset_0_1px_0_rgba(255,255,255,0.9)]"
        >
          <div
            className="pointer-events-none absolute inset-0 rounded-3xl bg-[#FFFFFF]/25"
            aria-hidden="true"
          />
          <div
            className="br-hero-light-a pointer-events-none absolute -top-24 -left-16 h-72 w-72 rounded-full opacity-80 blur-2xl"
            aria-hidden="true"
          />
          <div
            className="br-hero-light-b pointer-events-none absolute -bottom-24 -right-12 h-80 w-80 rounded-full opacity-75 blur-2xl"
            aria-hidden="true"
          />

          <div className="relative z-10 grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-6 items-center">
            {/* Left Column: Text + Tactile 3D Buttons */}
            <div className="lg:col-span-7 space-y-5">
              <span
                className="br-block-reveal inline-flex items-center gap-2 rounded-full border border-[#31372B]/15 bg-[#31372B] px-3.5 py-1 text-xs font-semibold text-[#FAF7EE] shadow-[0_4px_12px_-6px_rgba(49,55,43,0.28)]"
                style={{ animationDelay: "60ms" }}
              >
                <Sparkles className="w-3.5 h-3.5 text-[#FAF7EE]" />
                AI-Powered Project Brief Generator
              </span>

              <h1
                className="br-block-reveal text-3xl sm:text-4xl lg:text-[3.1rem] font-bold tracking-tight leading-[1.1] text-[#31372B]"
                style={{ animationDelay: "140ms" }}
              >
                Turn vague ideas into{" "}
                <span className="br-teal-gradient-text">clear, complete and actionable</span>{" "}
                project briefs.
              </h1>

              <p
                className="br-block-reveal text-sm sm:text-base lg:text-lg text-[#5E6556] leading-relaxed max-w-2xl"
                style={{ animationDelay: "220ms" }}
              >
                BriefReady extracts requirements with verbatim source evidence, identifies gaps and
                contradictions, clarifies open decisions, defines project scope, and generates
                client-ready proposals and PDF/DOCX deliverables.
              </p>

              <div
                className="br-block-reveal flex flex-wrap gap-3.5 pt-2"
                style={{ animationDelay: "300ms" }}
              >
                <Link
                  href={user ? "/projects/new" : "/signup"}
                  className="group br-btn-3d-primary inline-flex items-center gap-2 rounded-2xl bg-[#31372B] hover:bg-[#23281F] px-5 sm:px-6 py-3 text-sm font-semibold text-[#FAF7EE] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#31372B]"
                >
                  Start Creating Project Briefs
                  <ArrowRight className="w-4 h-4 transition-transform duration-200 group-hover:translate-x-1" />
                </Link>
                <Link
                  href={user ? "/dashboard" : "/login"}
                  className="br-btn-3d-secondary inline-flex items-center gap-2 rounded-2xl border border-[#D6CFBC] bg-[#FFFFFF] px-5 sm:px-6 py-3 text-sm font-semibold text-[#31372B] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#31372B]"
                >
                  Open Workspace
                </Link>
              </div>
            </div>

            {/* Right Column: 3D Floating Brief Document Stack */}
            <div className="lg:col-span-5">
              <LandingBriefStack3D stackRef={heroStackRef} />
            </div>
          </div>
        </section>

        {/* Feature Cards with Layered Depth Edge, 3D Hover Tilt & Scroll Reveal */}
        <div ref={featuresRef} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
          {FEATURE_CARDS.map(({ title, description, Icon, iconColor, revealDelay }) => (
            <div
              key={title}
              className={`br-reveal-slot ${cardsVisible ? "is-visible" : ""}`}
              style={{ transitionDelay: revealDelay }}
            >
              <div
                className="br-card-3d-wrap"
                onPointerMove={handleCardPointerMove}
                onPointerLeave={handleCardPointerLeave}
              >
                <div className="br-card-depth-edge" aria-hidden="true" />
                <div className="br-card-3d rounded-2xl border border-[#DFD9C7] bg-[#FFFFFF] p-6 shadow-[0_12px_28px_-16px_rgba(49,55,43,0.14)] space-y-2.5">
                  <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-[#FAF7EE] border border-[#E2DCCB]">
                    <Icon className={`w-5 h-5 ${iconColor}`} />
                  </div>
                  <h2 className="font-semibold text-base text-[#31372B]">{title}</h2>
                  <p className="text-xs text-[#5E6556] leading-relaxed">{description}</p>
                </div>
              </div>
            </div>
          ))}
        </div>
      </main>

      <footer className="bg-[#31372B] text-[#FAF7EE] border-t border-[#252A20]">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-5 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs">
          <div className="flex items-center gap-2 text-[#D5D0BE]">
            <span className="font-semibold text-[#FAF7EE]">BriefReady</span>
            <span>•</span>
            <span>Plan • Analyze • Deliver</span>
          </div>
          <div className="flex items-center gap-4 text-[#D5D0BE]">
            <Link href="/login" className="hover:text-[#FAF7EE] transition">
              Sign In
            </Link>
            <Link href="/signup" className="hover:text-[#FAF7EE] transition">
              Sign Up
            </Link>
            <Link
              href={user ? "/dashboard" : "/login"}
              className="font-semibold text-[#FAF7EE] hover:underline"
            >
              Open Workspace
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
