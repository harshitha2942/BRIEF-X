"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Bell,
  Briefcase,
  ChevronDown,
  FilePlus2,
  FileText,
  FolderKanban,
  GitCompare,
  History,
  Layers,
  LayoutDashboard,
  Lightbulb,
  LogOut,
  Menu,
  MessageSquareMore,
  Plus,
  SearchCheck,
  Settings,
  Share2,
  Sparkles,
  User as UserIcon,
  X,
} from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { BriefReadyLogo } from "@/components/BriefReadyLogo";
import { LoadingCard } from "@/components/FeedbackBanner";
import type { User } from "@/types/briefready";

interface NavItem {
  href: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}

interface SidebarNavProps {
  mainNav: NavItem[];
  projectNav: NavItem[];
  projectTitle?: string;
  pathname: string;
  user: User;
  onNavigate: () => void;
  onLogout: () => void;
}

const SidebarNav = React.memo(function SidebarNav({
  mainNav,
  projectNav,
  projectTitle,
  pathname,
  user,
  onNavigate,
  onLogout,
}: SidebarNavProps) {
  const [profileOpen, setProfileOpen] = useState(false);

  const initials = (user.full_name || user.email || "U")
    .split(/[\s@]+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase())
    .join("");

  return (
    <div className="flex h-full flex-col justify-between p-4 text-white overflow-y-auto">
      <div className="space-y-6">
        <Link href="/dashboard" onClick={onNavigate} className="block px-1.5 py-1">
          <BriefReadyLogo variant="dark-bg" />
        </Link>

        <nav className="space-y-1">
          <div className="px-3 pb-1 text-[11px] font-semibold uppercase tracking-wider text-cyan-200/60">
            Menu
          </div>
          {mainNav.map((item) => {
            const Icon = item.icon;
            const active =
              pathname === item.href ||
              (item.href === "/projects" && pathname === "/projects");
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={onNavigate}
                onMouseEnter={() => api.prefetchForHref(item.href)}
                onFocus={() => api.prefetchForHref(item.href)}
                className={`flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${
                  active
                    ? "bg-gradient-to-r from-[#06C8D8]/25 to-[#22D3EE]/15 text-[#22D3EE] border border-[#06C8D8]/40 shadow-sm"
                    : "text-slate-200/85 hover:bg-white/10 hover:text-white"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        {projectNav.length > 0 && (
          <nav className="space-y-1 pt-3 border-t border-white/15">
            <div className="px-3 pb-1 text-[11px] font-semibold uppercase tracking-wider text-cyan-200/60 truncate">
              {projectTitle || "Project Workspace"}
            </div>
            {projectNav.map((item) => {
              const Icon = item.icon;
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={onNavigate}
                  onMouseEnter={() => api.prefetchForHref(item.href)}
                  onFocus={() => api.prefetchForHref(item.href)}
                  className={`flex items-center gap-3 rounded-xl px-3.5 py-2 text-xs sm:text-sm font-medium transition ${
                    active
                      ? "bg-[#06C8D8]/20 text-[#22D3EE] border border-[#06C8D8]/40"
                      : "text-slate-200/80 hover:bg-white/10 hover:text-white"
                  }`}
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  <span className="truncate">{item.label}</span>
                </Link>
              );
            })}
          </nav>
        )}
      </div>

      <div className="space-y-3 pt-4">
        {/* Small AI Tip Card */}
        <div className="rounded-2xl border border-cyan-300/20 bg-white/10 backdrop-blur-sm p-3.5 space-y-1.5">
          <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#22D3EE]">
            <Lightbulb className="h-3.5 w-3.5" />
            AI Tip
          </div>
          <p className="text-xs text-slate-100/90 leading-relaxed">
            Turn ideas into clear project briefs with AI.
          </p>
        </div>

        {/* User Profile Dropdown */}
        <div className="relative pt-2 border-t border-white/15">
          {profileOpen && (
            <div className="mb-2 rounded-xl border border-white/15 bg-[#071B35] p-1.5 shadow-xl space-y-1">
              <Link
                href="/settings"
                onClick={() => {
                  setProfileOpen(false);
                  onNavigate();
                }}
                className="flex items-center gap-2 rounded-lg px-3 py-2 text-xs font-medium text-slate-200 hover:bg-white/10 hover:text-white transition"
              >
                <UserIcon className="h-3.5 w-3.5 text-[#22D3EE]" />
                Profile &amp; Settings
              </Link>
              <button
                type="button"
                onClick={() => {
                  setProfileOpen(false);
                  onLogout();
                }}
                className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-xs font-medium text-rose-200 hover:bg-rose-500/20 hover:text-white transition"
              >
                <LogOut className="h-3.5 w-3.5" />
                Sign Out
              </button>
            </div>
          )}

          <button
            type="button"
            onClick={() => setProfileOpen((v) => !v)}
            className="flex w-full items-center justify-between gap-2.5 rounded-xl bg-white/10 hover:bg-white/15 border border-white/10 px-3 py-2.5 text-left transition"
            aria-expanded={profileOpen}
          >
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-[#06C8D8] to-[#22D3EE] text-xs font-bold text-[#071B35]">
                {initials || "U"}
              </div>
              <div className="min-w-0">
                <div className="text-xs font-semibold text-white truncate">
                  {user.full_name || "Account"}
                </div>
                <div className="text-[11px] text-cyan-100/75 truncate">{user.email}</div>
              </div>
            </div>
            <ChevronDown
              className={`h-4 w-4 shrink-0 text-cyan-100/80 transition-transform ${
                profileOpen ? "rotate-180" : ""
              }`}
            />
          </button>
        </div>
      </div>
    </div>
  );
});

interface AppShellProps {
  children: React.ReactNode;
  projectId?: string;
  projectTitle?: string;
}

export function AppShell({ children, projectId, projectTitle }: AppShellProps) {
  const { user, loading, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);

  const closeMobile = useCallback(() => setMobileOpen(false), []);

  const mainNav: NavItem[] = useMemo(
    () => [
      { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
      { href: "/projects/new", label: "New Request", icon: FilePlus2 },
      { href: "/projects", label: "My Requests", icon: FolderKanban },
      { href: "/settings", label: "Settings", icon: Settings },
    ],
    []
  );

  const projectNav: NavItem[] = useMemo(
    () =>
      projectId
        ? [
            { href: `/projects/${projectId}`, label: "Overview", icon: Sparkles },
            { href: `/projects/${projectId}/analysis`, label: "Analysis & Review", icon: SearchCheck },
            { href: `/projects/${projectId}/clarifications`, label: "Clarifications", icon: MessageSquareMore },
            { href: `/projects/${projectId}/brief`, label: "Project Brief", icon: FileText },
            { href: `/projects/${projectId}/scope`, label: "Scope Generator", icon: Layers },
            { href: `/projects/${projectId}/proposal`, label: "Proposal Generator", icon: Briefcase },
            { href: `/projects/${projectId}/collaboration`, label: "Client Portal", icon: Share2 },
            { href: `/projects/${projectId}/compare`, label: "Compare & Impact", icon: GitCompare },
            { href: `/projects/${projectId}/notifications`, label: "Notifications", icon: Bell },
            { href: `/projects/${projectId}/history`, label: "Version History", icon: History },
          ]
        : [],
    [projectId]
  );

  useEffect(() => {
    if (!loading && !user) {
      router.push("/login");
    }
  }, [loading, user, router]);

  useEffect(() => {
    if (!user) return;
    for (const item of mainNav) {
      router.prefetch(item.href);
    }
    for (const item of projectNav) {
      router.prefetch(item.href);
    }
    if (!projectId) return;
    const timer = window.setTimeout(() => {
      api.warmProjectWorkspace(projectId);
    }, 350);
    return () => window.clearTimeout(timer);
  }, [user, projectId, mainNav, projectNav, router]);

  if (loading || !user) {
    return (
      <div className="min-h-screen bg-[#F1F7FF] flex items-center justify-center p-6">
        <div className="w-full max-w-md">
          <LoadingCard label="Loading your BriefReady workspace..." />
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#F1F7FF] text-[#102449] flex">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-68 shrink-0 bg-gradient-to-b from-[#071B35] via-[#07314E] to-[#064B63] shadow-xl">
        <div className="sticky top-0 h-screen">
          <SidebarNav
            mainNav={mainNav}
            projectNav={projectNav}
            projectTitle={projectTitle}
            pathname={pathname}
            user={user}
            onNavigate={closeMobile}
            onLogout={logout}
          />
        </div>
      </aside>

      {/* Mobile & Tablet Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-[#071B35]/50 backdrop-blur-xs"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 w-72 bg-gradient-to-b from-[#071B35] via-[#07314E] to-[#064B63] h-full shadow-2xl">
            <button
              type="button"
              onClick={() => setMobileOpen(false)}
              className="absolute right-3 top-4 rounded-lg p-1 text-cyan-100/80 hover:bg-white/10 hover:text-white"
              aria-label="Close navigation"
            >
              <X className="h-5 w-5" />
            </button>
            <SidebarNav
              mainNav={mainNav}
              projectNav={projectNav}
              projectTitle={projectTitle}
              pathname={pathname}
              user={user}
              onNavigate={closeMobile}
              onLogout={logout}
            />
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-[#DCEAF5] bg-white/85 backdrop-blur-md px-4 sm:px-8 py-3.5">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="lg:hidden rounded-xl border border-[#DCEAF5] bg-white p-2 text-[#102449] hover:bg-[#F1F7FF]"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="lg:hidden">
              <BriefReadyLogo variant="light-bg" compact />
            </div>
            <div className="hidden lg:flex items-center gap-2 text-xs text-[#60738F] truncate">
              <span className="font-semibold text-[#087E98]">BriefReady</span>
              <span>•</span>
              <span className="truncate">
                {projectTitle ? projectTitle : "Requirement Intelligence & Proposal Platform"}
              </span>
            </div>
          </div>

          <Link
            href="/projects/new"
            className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-[#06C8D8] to-[#087E98] px-4 py-2 text-xs sm:text-sm font-semibold text-white shadow-sm hover:opacity-95 transition shrink-0"
          >
            <Plus className="h-4 w-4" />
            <span>New Request</span>
          </Link>
        </header>

        <main className="flex-1 p-4 sm:p-8 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
