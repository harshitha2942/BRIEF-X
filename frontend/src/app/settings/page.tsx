"use client";

import React from "react";
import { LogOut, Mail, ShieldCheck, User as UserIcon } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/lib/auth-context";

export default function SettingsPage() {
  const { user, logout } = useAuth();

  return (
    <AppShell>
      <div className="max-w-3xl space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-[#102449]">Account &amp; Profile Settings</h1>
          <p className="text-sm text-[#60738F]">
            Manage your BriefReady workspace account details and session.
          </p>
        </div>

        <div className="rounded-3xl border border-[#DCEAF5] bg-white p-6 shadow-xs space-y-5">
          <div className="flex items-center gap-2 text-sm font-semibold text-[#087E98]">
            <UserIcon className="w-4 h-4 text-[#06C8D8]" /> Account Profile
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
            <div className="rounded-2xl bg-[#F8FBFF] p-4 border border-[#DCEAF5]">
              <div className="text-xs font-medium text-[#60738F]">Full Name</div>
              <div className="font-semibold text-[#102449] mt-1">
                {user?.full_name || "Workspace Member"}
              </div>
            </div>
            <div className="rounded-2xl bg-[#F8FBFF] p-4 border border-[#DCEAF5]">
              <div className="flex items-center gap-1.5 text-xs font-medium text-[#60738F]">
                <Mail className="w-3.5 h-3.5 text-[#087E98]" /> Email Address
              </div>
              <div className="font-semibold text-[#102449] mt-1">{user?.email}</div>
            </div>
          </div>

          <div className="rounded-2xl bg-[#F4FBFF] border border-[#DCEAF5] p-4 flex items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#E6FAFC] text-[#087E98]">
                <ShieldCheck className="h-5 w-5" />
              </div>
              <div>
                <div className="text-sm font-semibold text-[#102449]">Workspace Security</div>
                <p className="text-xs text-[#60738F]">
                  Your projects, briefs, scopes, and proposals are isolated to your authenticated account.
                </p>
              </div>
            </div>
          </div>

          <div className="pt-2 border-t border-[#DCEAF5] flex justify-end">
            <button
              type="button"
              onClick={logout}
              className="inline-flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 px-4 py-2 text-sm font-semibold text-red-700 hover:bg-red-100 transition"
            >
              <LogOut className="w-4 h-4" /> Sign Out
            </button>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
