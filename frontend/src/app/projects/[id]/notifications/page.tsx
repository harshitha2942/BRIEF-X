"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { Bell, Loader2, Mail, MessageCircle, Save, Send } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ErrorBanner, SuccessBanner } from "@/components/FeedbackBanner";
import { DetailWorkspaceSkeleton } from "@/components/Skeletons";
import { api } from "@/lib/api";
import type { CommunicationLogItem, NotificationPreference, ProjectSummary } from "@/types/briefready";

export default function ProjectNotificationsPage() {
  const params = useParams<{ id: string }>();
  const projectId = params.id;

  const [project, setProject] = useState<ProjectSummary | null>(null);
  const [prefs, setPrefs] = useState<NotificationPreference | null>(null);
  const [logs, setLogs] = useState<CommunicationLogItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [clientEmail, setClientEmail] = useState("");
  const [clientWhatsapp, setClientWhatsapp] = useState("");
  const [emailEnabled, setEmailEnabled] = useState(true);
  const [whatsappEnabled, setWhatsappEnabled] = useState(false);
  const [whatsappConsent, setWhatsappConsent] = useState(false);
  const [reminderHours, setReminderHours] = useState(24);
  const [eventType, setEventType] = useState("CLARIFICATION_REQUEST");
  const [customMessage, setCustomMessage] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all([
      api.getProject(projectId),
      api.getNotificationPrefs(projectId),
      api.listNotificationLogs(projectId),
    ])
      .then(([proj, pref, logSummary]) => {
        if (!active) return;
        setProject(proj);
        setPrefs(pref);
        setClientEmail(pref.client_email || "");
        setClientWhatsapp(pref.client_whatsapp || "");
        setEmailEnabled(pref.email_enabled);
        setWhatsappEnabled(pref.whatsapp_enabled);
        setWhatsappConsent(pref.whatsapp_consent);
        setReminderHours(pref.reminder_hours);
        setLogs(logSummary.logs);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load notification settings.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [projectId]);

  const handleSavePrefs = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      const saved = await api.updateNotificationPrefs(projectId, {
        client_email: clientEmail.trim() || undefined,
        client_whatsapp: clientWhatsapp.trim() || undefined,
        email_enabled: emailEnabled,
        whatsapp_enabled: whatsappEnabled,
        whatsapp_consent: whatsappConsent,
        reminder_hours: reminderHours,
      });
      setPrefs(saved);
      setNotice("Saved notification preferences and client consent settings.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save preferences.");
    } finally {
      setSaving(false);
    }
  };

  const handleDispatch = async (channels: string[]) => {
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      const res = await api.sendNotifications(projectId, {
        event_type: eventType,
        channels,
        custom_message: customMessage.trim() || undefined,
      });
      setLogs((prev) => [...res.logs, ...prev]);
      setNotice("Processed notification dispatch. Review real provider status in the Communication Log below.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to send notifications.");
    } finally {
      setSaving(false);
    }
  };

  const handleRemind = async () => {
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      const res = await api.sendPendingReminder(projectId);
      setLogs((prev) => [...res.logs, ...prev]);
      setNotice("Processed pending approval reminder check.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to trigger reminder.");
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <AppShell projectId={projectId}>
        <DetailWorkspaceSkeleton />
      </AppShell>
    );
  }

  return (
    <AppShell projectId={projectId} projectTitle={project?.title}>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-[#31372B]">Email, WhatsApp &amp; Notification Center</h1>
          <p className="text-sm text-[#5E6556]">
            Manage client communication channels, explicit WhatsApp consent, deduplication, and automated approval reminders. Delivery never fakes success when credentials are absent.
          </p>
        </div>

        <ErrorBanner message={error} onDismiss={() => setError(null)} />
        <SuccessBanner message={notice} onDismiss={() => setNotice(null)} />

        {/* Honest Provider Status Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
          <div className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-4 flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <Mail className="w-4 h-4 text-[#31372B]" />
              <span className="font-semibold text-[#31372B]">Email Provider (Resend / SMTP)</span>
            </div>
            <span
              className={`rounded-full px-2.5 py-0.5 font-semibold border ${
                prefs?.email_provider_configured
                  ? "bg-[#EAEBE0] text-[#28301F] border-[#C1C6B0]"
                  : "bg-[#F4EFE0] text-[#5C4E32] border-[#DCD0B2]"
              }`}
            >
              {prefs?.email_provider_configured ? "Configured" : "Credentials Needed"}
            </span>
          </div>
          <div className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-4 flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <MessageCircle className="w-4 h-4 text-[#31372B]" />
              <span className="font-semibold text-[#31372B]">WhatsApp Business Cloud API</span>
            </div>
            <span
              className={`rounded-full px-2.5 py-0.5 font-semibold border ${
                prefs?.whatsapp_provider_configured
                  ? "bg-[#EAEBE0] text-[#28301F] border-[#C1C6B0]"
                  : "bg-[#F4EFE0] text-[#5C4E32] border-[#DCD0B2]"
              }`}
            >
              {prefs?.whatsapp_provider_configured ? "Configured" : "Credentials Needed"}
            </span>
          </div>
        </div>

        {/* Preferences Form */}
        <form onSubmit={handleSavePrefs} className="rounded-3xl border border-[#E2DCCB] bg-[#FFFFFF] p-6 space-y-4">
          <h2 className="text-base font-bold text-[#31372B]">Notification &amp; Consent Settings</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
            <input
              value={clientEmail}
              onChange={(e) => setClientEmail(e.target.value)}
              placeholder="Client Email"
              className="rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-2 text-[#31372B]"
            />
            <input
              value={clientWhatsapp}
              onChange={(e) => setClientWhatsapp(e.target.value)}
              placeholder="Client WhatsApp (e.g. +919876543210)"
              className="rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-2 text-[#31372B]"
            />
            <input
              type="number"
              min={1}
              max={720}
              value={reminderHours}
              onChange={(e) => setReminderHours(Number(e.target.value))}
              placeholder="Reminder interval (hours)"
              className="rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-2 text-[#31372B]"
            />
          </div>
          <div className="flex flex-wrap gap-5 text-xs text-[#31372B]">
            <label className="inline-flex items-center gap-2 cursor-pointer">
              <input type="checkbox" checked={emailEnabled} onChange={(e) => setEmailEnabled(e.target.checked)} />
              Enable Email Notifications
            </label>
            <label className="inline-flex items-center gap-2 cursor-pointer">
              <input type="checkbox" checked={whatsappEnabled} onChange={(e) => setWhatsappEnabled(e.target.checked)} />
              Enable WhatsApp Notifications
            </label>
            <label className="inline-flex items-center gap-2 cursor-pointer font-semibold text-[#31372B]">
              <input type="checkbox" checked={whatsappConsent} onChange={(e) => setWhatsappConsent(e.target.checked)} />
              Explicit Client WhatsApp Consent Verified
            </label>
          </div>
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-xl border border-[#D6CFBC] bg-[#FAF7EE] px-4 py-2 text-xs font-semibold text-[#31372B] hover:border-[#31372B]"
          >
            {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4 text-[#31372B]" />}
            Save Preferences
          </button>
        </form>

        {/* Send & Reminder Triggers */}
        <div className="rounded-3xl border border-[#E2DCCB] bg-[#FFFFFF] p-6 space-y-4">
          <h2 className="text-base font-bold text-[#31372B]">Send Client Notification / Reminder</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
            <select
              value={eventType}
              onChange={(e) => setEventType(e.target.value)}
              className="rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-2 text-[#31372B]"
            >
              <option value="CLARIFICATION_REQUEST">Clarification Request</option>
              <option value="SCOPE_APPROVAL_REQUEST">Scope Approval Request</option>
              <option value="PROPOSAL_APPROVAL_REQUEST">Proposal Approval Request</option>
              <option value="PROJECT_UPDATE">Project Update</option>
              <option value="LINK_EXPIRY_NOTICE">Link Expiry Notice</option>
            </select>
            <input
              value={customMessage}
              onChange={(e) => setCustomMessage(e.target.value)}
              placeholder="Optional custom note..."
              className="rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-2 text-[#31372B]"
            />
          </div>
          <div className="flex flex-wrap gap-2.5">
            <button
              type="button"
              disabled={saving}
              onClick={() => handleDispatch(["EMAIL"])}
              className="inline-flex items-center gap-2 rounded-xl bg-[#31372B] hover:bg-[#23281F] px-4 py-2 text-xs font-semibold text-[#FAF7EE] shadow-sm"
            >
              <Send className="w-3.5 h-3.5" /> Send Email
            </button>
            <button
              type="button"
              disabled={saving}
              onClick={() => handleDispatch(["WHATSAPP"])}
              className="inline-flex items-center gap-2 rounded-xl border border-[#D6CFBC] bg-[#FFFFFF] px-4 py-2 text-xs font-semibold text-[#31372B] hover:border-[#31372B]"
            >
              <MessageCircle className="w-3.5 h-3.5 text-[#31372B]" /> Send WhatsApp Template
            </button>
            <button
              type="button"
              disabled={saving}
              onClick={handleRemind}
              className="inline-flex items-center gap-2 rounded-xl border border-[#DCD0B2] bg-[#F4EFE0] px-4 py-2 text-xs font-semibold text-[#5C4E32] hover:bg-[#EAE3CE]"
            >
              <Bell className="w-3.5 h-3.5" /> Run Pending Approval Reminder
            </button>
          </div>
        </div>

        {/* Communication History */}
        <div className="rounded-3xl border border-[#E2DCCB] bg-[#FFFFFF] p-6 space-y-3">
          <h2 className="text-base font-bold text-[#31372B]">Communication History ({logs.length})</h2>
          {logs.length === 0 ? (
            <p className="text-xs text-[#5E6556]">No email or WhatsApp notifications logged yet.</p>
          ) : (
            <div className="space-y-2.5">
              {logs.map((log) => (
                <div key={log.id} className="rounded-2xl border border-[#E2DCCB] bg-[#FAF7EE] p-3.5 text-xs space-y-1">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="font-mono font-semibold text-[#31372B]">{log.channel}</span>
                      <span className="font-semibold text-[#31372B]">{log.event_type}</span>
                      <span
                        className={`rounded-full px-2 py-0.5 font-semibold border ${
                          log.status === "SENT"
                            ? "bg-[#EAEBE0] text-[#28301F] border-[#C1C6B0]"
                            : log.status === "FAILED"
                              ? "bg-[#F3EAE6] text-[#693A32] border-[#DEC3BA]"
                              : "bg-[#F4EFE0] text-[#5C4E32] border-[#DCD0B2]"
                        }`}
                      >
                        {log.status}
                      </span>
                    </div>
                    <span className="text-[#5E6556]">{new Date(log.created_at).toLocaleString()}</span>
                  </div>
                  <div className="text-[#5E6556]">Recipient: {log.recipient || "None"}</div>
                  <div className="text-[#31372B]">{log.message_body}</div>
                  {log.error_message && <div className="text-[#5C4E32]">{log.error_message}</div>}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
