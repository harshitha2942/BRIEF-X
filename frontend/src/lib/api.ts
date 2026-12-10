import type {
  AnalysisData,
  AuthResponse,
  BriefContent,
  BriefVersion,
  ChangeImpactRecord,
  ClientActivityData,
  ClientResponseItem,
  DocumentPreview,
  HealthInfo,
  NotificationDispatchSummary,
  NotificationPreference,
  PortalSubmitResult,
  ProjectHistory,
  ProjectSummary,
  ProposalContent,
  ProposalVersion,
  PublicPortalView,
  Question,
  Requirement,
  ReviewerCommentItem,
  ScopeContent,
  ScopeVersion,
  ShareLink,
  ShareLinkCreated,
  User,
  ValidationResult,
  VersionCompareData,
} from "@/types/briefready";

const RAW_API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL || process.env.NEXT_PUBLIC_API_URL || "";

const API_BASE =
  RAW_API_BASE.replace(/\/$/, "") ||
  (process.env.NODE_ENV === "development" ? "http://localhost:8000" : "");

function buildApiUrl(path: string): string {
  if (!API_BASE) {
    throw new ApiError(
      "NEXT_PUBLIC_API_BASE_URL is not configured for this deployment.",
      500,
      "CONFIG_ERROR"
    );
  }
  return `${API_BASE}${path}`;
}

const TOKEN_KEY = "briefready_token";
const CACHE_TTL_MS = 20_000;

interface CacheEntry {
  expiresAt: number;
  data: unknown;
}

const responseCache = new Map<string, CacheEntry>();
const inflightGets = new Map<string, Promise<unknown>>();

export function clearApiCache(prefix?: string): void {
  if (!prefix) {
    responseCache.clear();
    inflightGets.clear();
    return;
  }
  for (const key of Array.from(responseCache.keys())) {
    if (key.startsWith(prefix)) {
      responseCache.delete(key);
    }
  }
  for (const key of Array.from(inflightGets.keys())) {
    if (key.startsWith(prefix)) {
      inflightGets.delete(key);
    }
  }
}

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (typeof window === "undefined") return;
  clearApiCache();
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(message: string, status = 500, code = "API_ERROR") {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function rawRequest<T>(
  path: string,
  options: RequestInit = {},
  isFormData = false
): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {};
  if (!isFormData) {
    headers["Content-Type"] = "application/json";
  }
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const url = buildApiUrl(path);
  let res: Response;
  try {
    res = await fetch(url, {
      ...options,
      headers: {
        ...headers,
        ...(options.headers as Record<string, string> | undefined),
      },
    });
  } catch {
    throw new ApiError(
      `Cannot connect to BRIEFREADY backend (${API_BASE}). Ensure the API server is running.`,
      0,
      "NETWORK_ERROR"
    );
  }

  if (res.status === 204) {
    return undefined as T;
  }

  const text = await res.text();
  let json: Record<string, unknown> | null = null;
  try {
    json = text ? (JSON.parse(text) as Record<string, unknown>) : null;
  } catch {
    json = null;
  }

  if (!res.ok) {
    const errObj = json?.error as { message?: string; code?: string } | undefined;
    const detail = json?.detail;
    const message =
      errObj?.message ||
      (typeof detail === "string"
        ? detail
        : Array.isArray(detail) && detail[0]?.msg
          ? String(detail[0].msg)
          : `Request failed with status ${res.status}`);
    throw new ApiError(message, res.status, errObj?.code || "HTTP_ERROR");
  }

  return json as T;
}

async function cachedGet<T>(path: string, ttlMs = CACHE_TTL_MS): Promise<T> {
  const now = Date.now();
  const cached = responseCache.get(path);
  if (cached && now < cached.expiresAt) {
    return cached.data as T;
  }

  const inflight = inflightGets.get(path);
  if (inflight) {
    return inflight as Promise<T>;
  }

  const promise = rawRequest<T>(path, { method: "GET" })
    .then((data) => {
      responseCache.set(path, { expiresAt: Date.now() + ttlMs, data });
      return data;
    })
    .finally(() => {
      inflightGets.delete(path);
    });

  inflightGets.set(path, promise);
  return promise;
}

export const api = {
  health: () => cachedGet<HealthInfo>("/api/health", 30_000),

  signup: (email: string, password: string, full_name: string) =>
    rawRequest<AuthResponse>("/api/auth/signup", {
      method: "POST",
      body: JSON.stringify({ email, password, full_name }),
    }),

  login: (email: string, password: string) =>
    rawRequest<AuthResponse>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  me: () => cachedGet<User>("/api/auth/me", 30_000),

  listProjects: (limit = 50, offset = 0) =>
    cachedGet<ProjectSummary[]>(`/api/projects?limit=${limit}&offset=${offset}`),

  getProject: (projectId: string) =>
    cachedGet<ProjectSummary>(`/api/projects/${projectId}`),

  createProject: async (payload: {
    title: string;
    raw_request: string;
    document?: DocumentPreview | null;
  }) => {
    const res = await rawRequest<ProjectSummary>("/api/projects", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    clearApiCache("/api/projects");
    return res;
  },

  deleteProject: async (projectId: string) => {
    await rawRequest<void>(`/api/projects/${projectId}`, { method: "DELETE" });
    clearApiCache("/api/projects");
  },

  extractDocument: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return rawRequest<DocumentPreview>(
      "/api/projects/extract-document",
      {
        method: "POST",
        body: form,
      },
      true
    );
  },

  analyzeProject: async (projectId: string, force = false) => {
    const qs = force ? "?force=true" : "";
    const res = await rawRequest<AnalysisData>(`/api/projects/${projectId}/analyze${qs}`, {
      method: "POST",
    });
    clearApiCache(`/api/projects`);
    return res;
  },

  getAnalysis: (projectId: string) =>
    cachedGet<AnalysisData>(`/api/projects/${projectId}/analysis`),

  listRequirements: (projectId: string, status?: string, search?: string) => {
    const params = new URLSearchParams();
    if (status) params.set("status", status);
    if (search) params.set("search", search);
    const qs = params.toString();
    return cachedGet<Requirement[]>(
      `/api/projects/${projectId}/requirements${qs ? `?${qs}` : ""}`
    );
  },

  updateRequirement: async (
    requirementId: string,
    payload: Partial<{
      title: string;
      description: string;
      status: string;
      human_review_status: string;
      decision_note: string;
    }>
  ) => {
    const res = await rawRequest<Requirement>(`/api/requirements/${requirementId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
    clearApiCache("/api/projects");
    return res;
  },

  listQuestions: (projectId: string) =>
    cachedGet<Question[]>(`/api/projects/${projectId}/questions`),

  answerQuestion: async (questionId: string, answer: string, skip = false) => {
    const res = await rawRequest<Question>(`/api/questions/${questionId}/answer`, {
      method: "POST",
      body: JSON.stringify({ answer, skip }),
    });
    clearApiCache("/api/projects");
    return res;
  },

  validateProject: async (projectId: string) => {
    const res = await rawRequest<ValidationResult>(`/api/projects/${projectId}/validate`, {
      method: "POST",
    });
    clearApiCache("/api/projects");
    return res;
  },

  getBrief: (projectId: string) =>
    cachedGet<BriefVersion>(`/api/projects/${projectId}/brief`),

  saveBrief: async (
    projectId: string,
    payload: {
      content?: BriefContent;
      approve?: boolean;
      regenerate?: boolean;
      decision_note?: string;
    }
  ) => {
    const res = await rawRequest<BriefVersion>(`/api/projects/${projectId}/brief`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    clearApiCache("/api/projects");
    return res;
  },

  getHistory: (projectId: string) =>
    cachedGet<ProjectHistory>(`/api/projects/${projectId}/history`),

  downloadExport: async (
    projectId: string,
    format: "pdf" | "docx",
    version?: number
  ) => {
    const token = getStoredToken();
    const qs = version ? `?version=${version}` : "";
    const res = await fetch(
      buildApiUrl(`/api/projects/${projectId}/export/${format}${qs}`),
      {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      }
    );
    if (!res.ok) {
      throw new ApiError(`Failed to export ${format.toUpperCase()}.`, res.status);
    }
    const blob = await res.blob();
    const disposition = res.headers.get("Content-Disposition") || "";
    const match = disposition.match(/filename="([^"]+)"/);
    const filename = match?.[1] || `briefready-brief.${format}`;
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  },

  getScope: (projectId: string) =>
    cachedGet<ScopeVersion>(`/api/projects/${projectId}/scope`),

  listScopes: (projectId: string) =>
    cachedGet<ScopeVersion[]>(`/api/projects/${projectId}/scopes`),

  saveScope: async (
    projectId: string,
    payload: {
      content?: ScopeContent;
      approve?: boolean;
      regenerate?: boolean;
      decision_note?: string;
    }
  ) => {
    const res = await rawRequest<ScopeVersion>(`/api/projects/${projectId}/scope`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    clearApiCache("/api/projects");
    return res;
  },

  getProposal: (projectId: string) =>
    cachedGet<ProposalVersion>(`/api/projects/${projectId}/proposal`),

  listProposals: (projectId: string) =>
    cachedGet<ProposalVersion[]>(`/api/projects/${projectId}/proposals`),

  saveProposal: async (
    projectId: string,
    payload: {
      content?: ProposalContent;
      client_name?: string;
      estimated_cost?: string;
      timeline_input?: string;
      approve?: boolean;
      regenerate?: boolean;
      decision_note?: string;
    }
  ) => {
    const res = await rawRequest<ProposalVersion>(`/api/projects/${projectId}/proposal`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    clearApiCache("/api/projects");
    return res;
  },

  downloadProposalPdf: async (projectId: string, version?: number) => {
    const token = getStoredToken();
    const qs = version ? `?version=${version}` : "";
    const res = await fetch(
      buildApiUrl(`/api/projects/${projectId}/proposal/export/pdf${qs}`),
      {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      }
    );
    if (!res.ok) {
      throw new ApiError("Failed to export proposal PDF.", res.status);
    }
    const blob = await res.blob();
    const disposition = res.headers.get("Content-Disposition") || "";
    const match = disposition.match(/filename="([^"]+)"/);
    const filename = match?.[1] || "briefready-proposal.pdf";
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  },

  downloadProposalDocx: async (projectId: string, version?: number) => {
    const token = getStoredToken();
    const qs = version ? `?version=${version}` : "";
    const res = await fetch(
      buildApiUrl(`/api/projects/${projectId}/proposal/export/docx${qs}`),
      {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      }
    );
    if (!res.ok) {
      throw new ApiError("Failed to export proposal DOCX.", res.status);
    }
    const blob = await res.blob();
    const disposition = res.headers.get("Content-Disposition") || "";
    const match = disposition.match(/filename="([^"]+)"/);
    const filename = match?.[1] || "briefready-proposal.docx";
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  },

  // --- Client Collaboration Portal (Owner & Public) ---
  createShareLink: async (
    projectId: string,
    payload: {
      client_name?: string;
      client_email?: string;
      client_phone?: string;
      preferred_language?: string;
      expires_in_hours?: number;
    }
  ) => {
    const res = await rawRequest<ShareLinkCreated>(`/api/projects/${projectId}/share-links`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    clearApiCache("/api/projects");
    return res;
  },

  getClientActivity: (projectId: string) =>
    cachedGet<ClientActivityData>(`/api/projects/${projectId}/client-activity`),

  revokeShareLink: async (linkId: string) => {
    const res = await rawRequest<ShareLink>(`/api/share-links/${linkId}/revoke`, {
      method: "POST",
    });
    clearApiCache("/api/projects");
    return res;
  },

  reviewClientResponse: async (
    responseId: string,
    payload: { review_status: "ACCEPTED" | "REJECTED"; decision_note?: string }
  ) => {
    const res = await rawRequest<ClientResponseItem>(`/api/client-responses/${responseId}/review`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    clearApiCache("/api/projects");
    return res;
  },

  getPublicPortal: async (token: string): Promise<PublicPortalView> => {
    const res = await fetch(buildApiUrl(`/api/portal/${encodeURIComponent(token)}`), {
      method: "GET",
    });
    const text = await res.text();
    const json = text ? JSON.parse(text) : null;
    if (!res.ok) {
      const msg = json?.error?.message || json?.detail || "Unable to open shared client portal.";
      throw new ApiError(msg, res.status, json?.error?.code || "PORTAL_ERROR");
    }
    return json as PublicPortalView;
  },

  submitPortalClarifications: async (
    token: string,
    payload: {
      client_name?: string;
      answers: Array<{ question_id: string; answer: string }>;
      additional_information?: string;
      response_language?: string;
    }
  ): Promise<PortalSubmitResult> => {
    const res = await fetch(buildApiUrl(`/api/portal/${encodeURIComponent(token)}/clarifications`), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const text = await res.text();
    const json = text ? JSON.parse(text) : null;
    if (!res.ok) {
      const msg = json?.error?.message || json?.detail || "Failed to submit client clarifications.";
      throw new ApiError(msg, res.status, json?.error?.code || "PORTAL_ERROR");
    }
    return json as PortalSubmitResult;
  },

  submitPortalApproval: async (
    token: string,
    payload: {
      artifact_type: "SCOPE" | "PROPOSAL";
      decision: "APPROVED" | "REJECTED";
      client_name?: string;
      comment?: string;
    }
  ): Promise<PublicPortalView> => {
    const res = await fetch(buildApiUrl(`/api/portal/${encodeURIComponent(token)}/approvals`), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const text = await res.text();
    const json = text ? JSON.parse(text) : null;
    if (!res.ok) {
      const msg = json?.error?.message || json?.detail || "Failed to submit client approval decision.";
      throw new ApiError(msg, res.status, json?.error?.code || "PORTAL_ERROR");
    }
    return json as PublicPortalView;
  },

  // --- Version Comparison, Reviewer Comments & Impact Analysis ---
  compareVersions: (projectId: string, fromVer?: number, toVer?: number) => {
    const params = new URLSearchParams();
    if (fromVer) params.set("from_req_version", String(fromVer));
    if (toVer) params.set("to_req_version", String(toVer));
    const qs = params.toString() ? `?${params.toString()}` : "";
    return cachedGet<VersionCompareData>(`/api/projects/${projectId}/compare${qs}`);
  },

  listComments: (projectId: string) =>
    cachedGet<ReviewerCommentItem[]>(`/api/projects/${projectId}/comments`),

  createComment: async (
    projectId: string,
    payload: { requirement_id: string; comment_text: string; source_quote?: string }
  ) => {
    const res = await rawRequest<ReviewerCommentItem>(`/api/projects/${projectId}/comments`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    clearApiCache("/api/projects");
    return res;
  },

  updateComment: async (commentId: string, status: "OPEN" | "RESOLVED") => {
    const res = await rawRequest<ReviewerCommentItem>(`/api/comments/${commentId}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
    clearApiCache("/api/projects");
    return res;
  },

  runImpactAnalysis: async (
    projectId: string,
    payload: { updated_request: string; apply_to_project?: boolean }
  ) => {
    const res = await rawRequest<ChangeImpactRecord>(`/api/projects/${projectId}/impact-analysis`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    clearApiCache("/api/projects");
    return res;
  },

  listImpactRecords: (projectId: string) =>
    cachedGet<ChangeImpactRecord[]>(`/api/projects/${projectId}/impact-analysis`),

  // --- Email, WhatsApp & Notifications ---
  getNotificationPrefs: (projectId: string) =>
    cachedGet<NotificationPreference>(`/api/projects/${projectId}/notifications/preferences`),

  updateNotificationPrefs: async (
    projectId: string,
    payload: {
      client_email?: string;
      client_whatsapp?: string;
      email_enabled: boolean;
      whatsapp_enabled: boolean;
      whatsapp_consent: boolean;
      reminder_hours: number;
    }
  ) => {
    const res = await rawRequest<NotificationPreference>(
      `/api/projects/${projectId}/notifications/preferences`,
      {
        method: "PUT",
        body: JSON.stringify(payload),
      }
    );
    clearApiCache("/api/projects");
    return res;
  },

  listNotificationLogs: (projectId: string) =>
    cachedGet<NotificationDispatchSummary>(`/api/projects/${projectId}/notifications/logs`),

  sendNotifications: async (
    projectId: string,
    payload: { event_type: string; channels: string[]; custom_message?: string }
  ) => {
    const res = await rawRequest<NotificationDispatchSummary>(
      `/api/projects/${projectId}/notifications/send`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    );
    clearApiCache("/api/projects");
    return res;
  },

  sendPendingReminder: async (projectId: string) => {
    const res = await rawRequest<NotificationDispatchSummary>(
      `/api/projects/${projectId}/notifications/remind`,
      { method: "POST" }
    );
    clearApiCache("/api/projects");
    return res;
  },
};
