"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { Check, Copy, Link2, Loader2, ShieldCheck, ShieldOff, ThumbsDown, ThumbsUp } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ErrorBanner, SuccessBanner } from "@/components/FeedbackBanner";
import { DetailWorkspaceSkeleton } from "@/components/Skeletons";
import { api } from "@/lib/api";
import type { ClientActivityData, ProjectSummary } from "@/types/briefready";

export default function ProjectCollaborationPage() {
  const params = useParams<{ id: string }>();
  const projectId = params.id;

  const [project, setProject] = useState<ProjectSummary | null>(null);
  const [activity, setActivity] = useState<ClientActivityData | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [clientName, setClientName] = useState("");
  const [clientEmail, setClientEmail] = useState("");
  const [clientPhone, setClientPhone] = useState("");
  const [preferredLang, setPreferredLang] = useState("en");
  const [expiresHours, setExpiresHours] = useState(72);
  const [createdPortalUrl, setCreatedPortalUrl] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [proj, act] = await Promise.all([api.getProject(projectId), api.getClientActivity(projectId)]);
      setProject(proj);
      setActivity(act);
      if (proj.detected_language) setPreferredLang(proj.detected_language);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load collaboration data.");
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    let active = true;
    Promise.all([api.getProject(projectId), api.getClientActivity(projectId)])
      .then(([proj, act]) => {
        if (!active) return;
        setProject(proj);
        setActivity(act);
        if (proj.detected_language) setPreferredLang(proj.detected_language);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load collaboration data.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [projectId]);

  const handleCreateLink = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const created = await api.createShareLink(projectId, {
        client_name: clientName.trim(),
        client_email: clientEmail.trim() || undefined,
        client_phone: clientPhone.trim() || undefined,
        preferred_language: preferredLang,
        expires_in_hours: expiresHours,
      });
      const origin = typeof window !== "undefined" ? window.location.origin : "";
      const url = origin ? `${origin}/portal/${created.share_token}` : created.portal_url;
      setCreatedPortalUrl(url);
      setNotice("Secure time-limited client portal link generated. Copy it now — the raw token is never stored in plaintext.");
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create share link.");
    } finally {
      setBusy(false);
    }
  };

  const handleRevoke = async (linkId: string) => {
    setBusy(true);
    setError(null);
    try {
      await api.revokeShareLink(linkId);
      setNotice("Client portal link revoked.");
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to revoke link.");
    } finally {
      setBusy(false);
    }
  };

  const handleReviewResponse = async (responseId: string, review_status: "ACCEPTED" | "REJECTED") => {
    setBusy(true);
    setError(null);
    try {
      await api.reviewClientResponse(responseId, { review_status });
      setNotice(`Marked client response as ${review_status}.`);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to review response.");
    } finally {
      setBusy(false);
    }
  };

  const copyPortalUrl = async () => {
    if (!createdPortalUrl) return;
    await navigator.clipboard.writeText(createdPortalUrl);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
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
          <h1 className="text-2xl font-bold text-[#31372B]">Client Collaboration Portal</h1>
          <p className="text-sm text-[#5E6556]">
            Generate hashed, expiring share links so clients can review requirements, answer clarifications, and approve Scope or Proposals without creating an account.
          </p>
        </div>

        <ErrorBanner message={error} onDismiss={() => setError(null)} />
        <SuccessBanner message={notice} onDismiss={() => setNotice(null)} />

        <form onSubmit={handleCreateLink} className="rounded-3xl border border-[#E2DCCB] bg-[#FFFFFF] p-6 shadow-xs space-y-4">
          <div className="text-sm font-bold text-[#31372B] flex items-center gap-2">
            <Link2 className="w-4 h-4 text-[#31372B]" /> Create Secure Client Share Link
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <input
              value={clientName}
              onChange={(e) => setClientName(e.target.value)}
              placeholder="Client name (e.g. Aarav)"
              className="rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-2 text-xs text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
            />
            <input
              value={clientEmail}
              onChange={(e) => setClientEmail(e.target.value)}
              placeholder="Client email (optional)"
              className="rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-2 text-xs text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
            />
            <input
              value={clientPhone}
              onChange={(e) => setClientPhone(e.target.value)}
              placeholder="Client WhatsApp (optional, +91...)"
              className="rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-2 text-xs text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
            />
            <select
              value={preferredLang}
              onChange={(e) => setPreferredLang(e.target.value)}
              className="rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-2 text-xs text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
            >
              <option value="en">Preferred Language: English (en)</option>
              <option value="hi">Hindi (hi)</option>
              <option value="ta">Tamil (ta)</option>
              <option value="te">Telugu (te)</option>
            </select>
            <select
              value={expiresHours}
              onChange={(e) => setExpiresHours(Number(e.target.value))}
              className="rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-2 text-xs text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
            >
              <option value={24}>Expires in 24 hours</option>
              <option value={72}>Expires in 72 hours (3 days)</option>
              <option value={168}>Expires in 7 days</option>
            </select>
            <button
              type="submit"
              disabled={busy}
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#31372B] hover:bg-[#23281F] px-4 py-2 text-xs font-semibold text-[#FAF7EE] shadow-sm disabled:opacity-50"
            >
              {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Link2 className="w-4 h-4" />}
              Generate Share Link
            </button>
          </div>

          {createdPortalUrl && (
            <div className="rounded-2xl border border-[#D6CFBC] bg-[#F4EFE2] p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <code className="text-xs text-[#31372B] break-all">{createdPortalUrl}</code>
              <button
                type="button"
                onClick={copyPortalUrl}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#31372B] text-[#FAF7EE] px-3 py-1.5 text-xs font-semibold shrink-0 hover:bg-[#23281F]"
              >
                {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
                {copied ? "Copied" : "Copy Link"}
              </button>
            </div>
          )}
        </form>

        {/* Active & Historical Share Links */}
        <div className="rounded-3xl border border-[#E2DCCB] bg-[#FFFFFF] p-6 shadow-xs space-y-3">
          <h2 className="text-base font-bold text-[#31372B]">Issued Share Links ({activity?.share_links.length || 0})</h2>
          {!activity?.share_links.length ? (
            <p className="text-xs text-[#5E6556]">No client share links created yet.</p>
          ) : (
            <div className="space-y-2.5">
              {activity.share_links.map((lk) => (
                <div
                  key={lk.id}
                  className="rounded-2xl border border-[#E2DCCB] bg-[#FAF7EE] p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs"
                >
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="font-mono font-semibold text-[#31372B]">{lk.token_prefix}...</span>
                      <span className="font-semibold text-[#31372B]">{lk.client_name || "Client"}</span>
                      <span
                        className={`rounded-full px-2 py-0.5 font-semibold border ${
                          lk.is_active
                            ? "bg-[#EAEBE0] text-[#28301F] border-[#C1C6B0]"
                            : "bg-[#F3EAE6] text-[#693A32] border-[#DEC3BA]"
                        }`}
                      >
                        {lk.is_active ? "Active" : lk.revoked_at ? "Revoked" : "Expired"}
                      </span>
                    </div>
                    <div className="text-[#5E6556]">
                      Visits: {lk.access_count} · Expires: {new Date(lk.expires_at).toLocaleString()}
                    </div>
                  </div>
                  {lk.is_active && (
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => handleRevoke(lk.id)}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-[#DEC3BA] bg-[#F3EAE6] px-3 py-1.5 text-xs font-semibold text-[#693A32] hover:bg-[#EADAD3]"
                    >
                      <ShieldOff className="w-3.5 h-3.5" /> Revoke
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Client Submissions & Approvals */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="rounded-3xl border border-[#E2DCCB] bg-[#FFFFFF] p-6 space-y-3">
            <h2 className="text-base font-bold text-[#31372B] flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-[#31372B]" />
              Client Responses Requiring Owner Review ({activity?.responses.length || 0})
            </h2>
            {!activity?.responses.length ? (
              <p className="text-xs text-[#5E6556]">No client responses submitted yet.</p>
            ) : (
              <div className="space-y-3">
                {activity.responses.map((resp) => (
                  <div key={resp.id} className="rounded-2xl border border-[#E2DCCB] bg-[#FAF7EE] p-3.5 text-xs space-y-2">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-[#31372B]">{resp.client_name || "Client"}</span>
                      <span className="rounded-full bg-[#FFFFFF] border border-[#D6CFBC] px-2 py-0.5 font-semibold text-[#31372B]">
                        {resp.review_status}
                      </span>
                    </div>
                    <p className="text-[#31372B]">{resp.response_text}</p>
                    {resp.additional_notes && (
                      <p className="text-[#5E6556] italic">Extra: {resp.additional_notes}</p>
                    )}
                    {resp.review_status === "PENDING_OWNER_REVIEW" && (
                      <div className="flex gap-2 pt-1">
                        <button
                          type="button"
                          onClick={() => handleReviewResponse(resp.id, "ACCEPTED")}
                          className="inline-flex items-center gap-1 rounded-lg bg-[#31372B] hover:bg-[#23281F] px-3 py-1 text-[#FAF7EE] font-semibold"
                        >
                          <ThumbsUp className="w-3 h-3" /> Accept
                        </button>
                        <button
                          type="button"
                          onClick={() => handleReviewResponse(resp.id, "REJECTED")}
                          className="inline-flex items-center gap-1 rounded-lg bg-[#F3EAE6] border border-[#DEC3BA] px-3 py-1 text-[#693A32] font-semibold"
                        >
                          <ThumbsDown className="w-3 h-3" /> Reject
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-3xl border border-[#E2DCCB] bg-[#FFFFFF] p-6 space-y-3">
            <h2 className="text-base font-bold text-[#31372B]">
              Client Scope &amp; Proposal Decisions ({activity?.approvals.length || 0})
            </h2>
            {!activity?.approvals.length ? (
              <p className="text-xs text-[#5E6556]">No client scope or proposal approvals recorded yet.</p>
            ) : (
              <div className="space-y-3">
                {activity.approvals.map((appItem) => (
                  <div key={appItem.id} className="rounded-2xl border border-[#E2DCCB] bg-[#FAF7EE] p-3.5 text-xs space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-[#31372B]">
                        {appItem.artifact_type} v{appItem.version_number}
                      </span>
                      <span
                        className={`rounded-full px-2 py-0.5 font-semibold border ${
                          appItem.decision === "APPROVED"
                            ? "bg-[#31372B] text-[#FAF7EE] border-[#31372B]"
                            : "bg-[#F3EAE6] text-[#693A32] border-[#DEC3BA]"
                        }`}
                      >
                        {appItem.decision}
                      </span>
                    </div>
                    <div className="text-[#5E6556]">
                      By {appItem.client_name || "Client"} · {new Date(appItem.created_at).toLocaleString()}
                    </div>
                    {appItem.comment && <p className="text-[#31372B]">{appItem.comment}</p>}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </AppShell>
  );
}
