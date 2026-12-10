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
          <h1 className="text-2xl font-bold text-[#31372B]">Account &amp; Profile Settings</h1>
          <p className="text-sm text-[#5E6556]">
            Manage your BriefReady workspace account details and session.
          </p>
        </div>

        <div className="rounded-3xl border border-[#E2DCCB] bg-[#FFFFFF] p-6 shadow-xs space-y-5">
          <div className="flex items-center gap-2 text-sm font-semibold text-[#31372B]">
            <UserIcon className="w-4 h-4 text-[#31372B]" /> Account Profile
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
            <div className="rounded-2xl bg-[#FAF7EE] p-4 border border-[#E2DCCB]">
              <div className="text-xs font-medium text-[#5E6556]">Full Name</div>
              <div className="font-semibold text-[#31372B] mt-1">
                {user?.full_name || "Workspace Member"}
              </div>
            </div>
            <div className="rounded-2xl bg-[#FAF7EE] p-4 border border-[#E2DCCB]">
              <div className="flex items-center gap-1.5 text-xs font-medium text-[#5E6556]">
                <Mail className="w-3.5 h-3.5 text-[#31372B]" /> Email Address
              </div>
              <div className="font-semibold text-[#31372B] mt-1">{user?.email}</div>
            </div>
          </div>

          <div className="rounded-2xl bg-[#31372B] text-[#FAF7EE] border border-[#252A20] p-4 flex items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#FAF7EE]/15 text-[#FAF7EE]">
                <ShieldCheck className="h-5 w-5" />
              </div>
              <div>
                <div className="text-sm font-semibold text-[#FAF7EE]">Workspace Security</div>
                <p className="text-xs text-[#D5D0BE]">
                  Your projects, briefs, scopes, and proposals are isolated to your authenticated account.
                </p>
              </div>
            </div>
          </div>

          <div className="pt-2 border-t border-[#E2DCCB] flex justify-end">
            <button
              type="button"
              onClick={logout}
              className="inline-flex items-center gap-2 rounded-xl border border-[#DEC3BA] bg-[#F3EAE6] px-4 py-2 text-sm font-semibold text-[#693A32] hover:bg-[#EADAD3] transition"
            >
              <LogOut className="w-4 h-4" /> Sign Out
            </button>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
