"use client";

import React, { useState } from "react";
import { CheckCircle2, Plus, RefreshCw, Save, Trash2 } from "lucide-react";
import type { BriefContent } from "@/types/briefready";

interface BriefEditorProps {
  initialContent: BriefContent;
  versionNumber: number;
  saving: boolean;
  onSaveDraft: (content: BriefContent, note: string) => Promise<void>;
  onApprove: (content: BriefContent, note: string) => Promise<void>;
  onRegenerate: () => Promise<void>;
}

const ARRAY_SECTIONS: Array<{ key: keyof BriefContent; label: string; hint: string }> = [
  { key: "project_objectives", label: "2. Project Objectives", hint: "High-level business goals" },
  { key: "confirmed_scope", label: "3. Confirmed Scope", hint: "Explicitly verified deliverables & features" },
  { key: "functional_requirements", label: "4. Functional Requirements", hint: "Confirmed system behaviors" },
  { key: "non_functional_requirements", label: "5. Non-Functional Requirements", hint: "Performance, security, mobile compatibility" },
  { key: "user_roles", label: "6. User Roles", hint: "Confirmed personas & permissions" },
  { key: "deliverables", label: "7. Deliverables", hint: "Tangible outputs" },
  { key: "constraints", label: "8. Constraints", hint: "Budgets, deadlines, compliance" },
  { key: "dependencies", label: "9. Dependencies", hint: "External APIs, gateways, teams" },
  { key: "unresolved_questions", label: "10. Unresolved Questions", hint: "Open items NOT yet converted into scope" },
  { key: "assumptions_requiring_approval", label: "11. Assumptions Requiring Approval", hint: "Inferred or ambiguous items awaiting sign-off" },
  { key: "acceptance_criteria", label: "12. Acceptance Criteria", hint: "Testable verification conditions" },
];

export function BriefEditor({
  initialContent,
  versionNumber,
  saving,
  onSaveDraft,
  onApprove,
  onRegenerate,
}: BriefEditorProps) {
  const [content, setContent] = useState<BriefContent>(initialContent);
  const [decisionNote, setDecisionNote] = useState("");
  const [newItemText, setNewItemText] = useState<Record<string, string>>({});

  const updateListItem = (key: keyof BriefContent, idx: number, value: string) => {
    const arr = [...(content[key] as string[])];
    arr[idx] = value;
    setContent({ ...content, [key]: arr });
  };

  const removeListItem = (key: keyof BriefContent, idx: number) => {
    const arr = (content[key] as string[]).filter((_, i) => i !== idx);
    setContent({ ...content, [key]: arr });
  };

  const addListItem = (key: keyof BriefContent) => {
    const text = (newItemText[key] || "").trim();
    if (!text) return;
    const arr = [...(content[key] as string[]), text];
    setContent({ ...content, [key]: arr });
    setNewItemText({ ...newItemText, [key]: "" });
  };

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 shadow-[0_6px_20px_-10px_rgba(49,55,43,0.1)] space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold text-[#31372B]">
              Editable Project Brief (Current: v{versionNumber})
            </h2>
            <p className="text-xs text-[#5E6556]">
              Saving or approving creates a new immutable version in project history.
            </p>
          </div>
          <button
            type="button"
            disabled={saving}
            onClick={onRegenerate}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#D6CFBC] bg-[#FAF7EE] px-3.5 py-2 text-xs font-medium text-[#31372B] hover:border-[#31372B] transition disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 text-[#31372B] ${saving ? "animate-spin" : ""}`} />
            Regenerate from Latest Validation
          </button>
        </div>

        <div className="space-y-1.5">
          <label className="text-sm font-semibold text-[#31372B]">1. Project Overview</label>
          <textarea
            value={content.project_overview}
            onChange={(e) => setContent({ ...content, project_overview: e.target.value })}
            rows={3}
            className="w-full rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 p-3 text-sm text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
          />
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {ARRAY_SECTIONS.map((sec) => {
          const items = (content[sec.key] as string[]) || [];
          return (
            <div
              key={sec.key}
              className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 shadow-[0_6px_20px_-10px_rgba(49,55,43,0.08)] space-y-3"
            >
              <div>
                <h3 className="text-sm font-semibold text-[#31372B]">{sec.label}</h3>
                <p className="text-[11px] text-[#5E6556]">{sec.hint}</p>
              </div>

              <div className="space-y-2">
                {items.length === 0 ? (
                  <p className="text-xs italic text-[#5E6556]/80">No items in this section yet.</p>
                ) : (
                  items.map((item, idx) => (
                    <div key={`${sec.key}-${idx}`} className="flex items-start gap-2">
                      <input
                        value={item}
                        onChange={(e) => updateListItem(sec.key, idx, e.target.value)}
                        className="flex-1 rounded-lg border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-1.5 text-xs text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
                      />
                      <button
                        type="button"
                        onClick={() => removeListItem(sec.key, idx)}
                        className="rounded-lg p-1.5 text-[#5E6556] hover:bg-[#F3EAE6] hover:text-[#693A32]"
                        title="Remove item"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  ))
                )}
              </div>

              <div className="flex items-center gap-2 pt-1">
                <input
                  value={newItemText[sec.key] || ""}
                  onChange={(e) => setNewItemText({ ...newItemText, [sec.key]: e.target.value })}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") {
                      e.preventDefault();
                      addListItem(sec.key);
                    }
                  }}
                  placeholder="Add item..."
                  className="flex-1 rounded-lg border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-1.5 text-xs text-[#31372B] placeholder-[#5E6556]/60 focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
                />
                <button
                  type="button"
                  onClick={() => addListItem(sec.key)}
                  className="inline-flex items-center gap-1 rounded-lg border border-[#D6CFBC] bg-[#F4EFE2] px-2.5 py-1.5 text-xs font-semibold text-[#31372B] hover:bg-[#EAE3CE]"
                >
                  <Plus className="w-3.5 h-3.5" /> Add
                </button>
              </div>
            </div>
          );
        })}
      </div>

      <div className="rounded-2xl border border-[#D6CFBC] bg-[#FFFFFF] p-5 shadow-sm space-y-4">
        <div className="space-y-1">
          <h3 className="text-sm font-semibold text-[#31372B]">
            13. Approval Status:{" "}
            <span className="underline decoration-[#D6CFBC] underline-offset-4">{content.approval_status}</span>
          </h3>
          <p className="text-xs text-[#5E6556]">
            Approving creates a permanent approved brief version while preserving all prior drafts and versions.
          </p>
        </div>

        <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
          <input
            value={decisionNote}
            onChange={(e) => setDecisionNote(e.target.value)}
            placeholder="Optional approval or revision note (recorded in decision log)..."
            className="flex-1 rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3.5 py-2 text-sm text-[#31372B] placeholder-[#5E6556]/60 focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
          />
          <button
            type="button"
            disabled={saving}
            onClick={() => onSaveDraft(content, decisionNote || "Saved draft revision")}
            className="inline-flex items-center justify-center gap-2 rounded-xl border border-[#D6CFBC] bg-[#FFFFFF] px-4 py-2.5 text-sm font-semibold text-[#31372B] hover:bg-[#FAF7EE] transition disabled:opacity-50"
          >
            <Save className="w-4 h-4 text-[#31372B]" /> Save Draft Version
          </button>
          <button
            type="button"
            disabled={saving}
            onClick={() => onApprove(content, decisionNote || "Approved project brief")}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#31372B] hover:bg-[#23281F] px-5 py-2.5 text-sm font-semibold text-[#FAF7EE] transition disabled:opacity-50"
          >
            <CheckCircle2 className="w-4 h-4" /> Approve &amp; Create New Version
          </button>
        </div>
      </div>
    </div>
  );
}
