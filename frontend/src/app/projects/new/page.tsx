"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { FileUp, Loader2, Sparkles, UploadCloud } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ErrorBanner, SuccessBanner } from "@/components/FeedbackBanner";
import { api } from "@/lib/api";
import type { DocumentPreview } from "@/types/briefready";

const SAMPLE_REQUESTS = [
  {
    label: "E-Commerce MVP",
    title: "E-Commerce Web Platform",
    text: "Build an e-commerce website with login, payment, products and delivery. I need it quickly.",
  },
  {
    label: "Access Control Tension",
    title: "Enterprise Portal Access",
    text: "The application must be public, but only registered users can access any page.",
  },
  {
    label: "Hospital Appointments",
    title: "Hospital Appointment App",
    text: "Build a mobile-friendly hospital appointment application.",
  },
];

export default function NewProjectPage() {
  const router = useRouter();
  const [title, setTitle] = useState("");
  const [rawRequest, setRawRequest] = useState("");
  const [docPreview, setDocPreview] = useState<DocumentPreview | null>(null);
  const [extracting, setExtracting] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    setNotice(null);

    const ext = file.name.toLowerCase().split(".").pop();
    if (!ext || !["txt", "pdf", "docx"].includes(ext)) {
      setError("Unsupported file type. Please upload a .txt, .pdf, or .docx file.");
      e.target.value = "";
      return;
    }

    setExtracting(true);
    try {
      const preview = await api.extractDocument(file);
      setDocPreview(preview);
      setRawRequest(preview.extracted_text);
      if (!title.trim()) {
        setTitle(preview.filename.replace(/\.[^.]+$/, ""));
      }
      setNotice(
        `Extracted ${preview.extracted_text.length} characters from ${preview.filename}. Review the source text below before submitting.`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to extract document text.");
    } finally {
      setExtracting(false);
    }
  };

  const handleSubmit = async (runAnalysisNow: boolean) => {
    setError(null);
    setNotice(null);

    if (title.trim().length < 2) {
      setError("Please enter a project title (at least 2 characters).");
      return;
    }
    if (rawRequest.trim().length < 10) {
      setError("Please enter or upload a client request (at least 10 characters).");
      return;
    }

    setSubmitting(true);
    let createdId: string | null = null;
    try {
      const created = await api.createProject({
        title: title.trim(),
        raw_request: rawRequest.trim(),
        document: docPreview,
      });
      createdId = created.id;

      if (runAnalysisNow) {
        await api.analyzeProject(created.id);
        router.push(`/projects/${created.id}/analysis`);
      } else {
        router.push(`/projects/${created.id}`);
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to submit project.";
      if (createdId) {
        setError(
          `${msg} Your project was saved safely—opening project overview so you can retry analysis.`
        );
        setTimeout(() => router.push(`/projects/${createdId}`), 1600);
      } else {
        setError(msg);
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AppShell>
      <div className="max-w-4xl mx-auto space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-[#31372B]">New Request</h1>
          <p className="text-sm text-[#5E6556]">
            Paste an unstructured client request or upload a TXT, PDF, or DOCX brief for AI requirement extraction and validation.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-medium text-[#5E6556]">Quick templates:</span>
          {SAMPLE_REQUESTS.map((s) => (
            <button
              key={s.label}
              type="button"
              onClick={() => {
                setTitle(s.title);
                setRawRequest(s.text);
                setDocPreview(null);
              }}
              className="rounded-xl border border-[#D6CFBC] bg-[#FFFFFF] px-3 py-1.5 text-xs font-medium text-[#5E6556] hover:border-[#31372B] hover:text-[#31372B] transition shadow-2xs"
            >
              {s.label}
            </button>
          ))}
        </div>

        <ErrorBanner message={error} onDismiss={() => setError(null)} />
        <SuccessBanner message={notice} onDismiss={() => setNotice(null)} />

        <div className="rounded-3xl border border-[#E2DCCB] bg-[#FFFFFF] p-6 sm:p-8 shadow-[0_12px_32px_-16px_rgba(49,55,43,0.12)] space-y-5">
          <div className="space-y-1.5">
            <label className="text-xs font-semibold uppercase tracking-wider text-[#5E6556]">
              Project Title
            </label>
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., E-Commerce Platform MVP"
              className="w-full rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-4 py-2.5 text-sm text-[#31372B] placeholder-[#5E6556]/60 focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
            />
          </div>

          <div className="space-y-2">
            <label className="text-xs font-semibold uppercase tracking-wider text-[#5E6556]">
              Upload Supporting Document (Optional: TXT, PDF, DOCX up to 5 MB)
            </label>
            <label className="flex cursor-pointer flex-col items-center justify-center gap-2 rounded-2xl border border-dashed border-[#B7AF97] bg-[#FAF7EE] p-5 hover:bg-[#F4EFE2] hover:border-[#31372B] transition">
              {extracting ? (
                <Loader2 className="w-6 h-6 animate-spin text-[#31372B]" />
              ) : (
                <UploadCloud className="w-6 h-6 text-[#31372B]" />
              )}
              <span className="text-xs font-semibold text-[#31372B]">
                {extracting
                  ? "Extracting document text..."
                  : docPreview
                    ? `Loaded: ${docPreview.filename} (${docPreview.file_type.toUpperCase()})`
                    : "Click to upload TXT, PDF, or DOCX"}
              </span>
              <input
                type="file"
                accept=".txt,.pdf,.docx"
                onChange={handleFileChange}
                className="hidden"
              />
            </label>
          </div>

          <div className="space-y-1.5">
            <div className="flex items-center justify-between">
              <label className="text-xs font-semibold uppercase tracking-wider text-[#5E6556]">
                Client Request / Extracted Source Text
              </label>
              <span className="text-[11px] text-[#5E6556]">
                {rawRequest.length.toLocaleString()} / 50,000 chars
              </span>
            </div>
            <textarea
              value={rawRequest}
              onChange={(e) => setRawRequest(e.target.value)}
              rows={9}
              placeholder="Paste raw client emails, meeting notes, or problem statements here..."
              className="w-full rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 p-4 text-sm text-[#31372B] placeholder-[#5E6556]/60 focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none leading-relaxed"
            />
          </div>

          <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-end gap-3 pt-2">
            <button
              type="button"
              disabled={submitting || extracting}
              onClick={() => handleSubmit(false)}
              className="inline-flex items-center justify-center gap-2 rounded-xl border border-[#D6CFBC] bg-[#FFFFFF] px-4 py-2.5 text-sm font-semibold text-[#31372B] hover:bg-[#FAF7EE] transition disabled:opacity-50"
            >
              <FileUp className="w-4 h-4 text-[#31372B]" /> Save Draft Only
            </button>
            <button
              type="button"
              disabled={submitting || extracting}
              onClick={() => handleSubmit(true)}
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#31372B] hover:bg-[#23281F] px-5 py-2.5 text-sm font-semibold text-[#FAF7EE] shadow-sm transition disabled:opacity-50"
            >
              {submitting ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Sparkles className="w-4 h-4" />
              )}
              {submitting ? "Running AI Analysis..." : "Submit & Analyze Request"}
            </button>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
