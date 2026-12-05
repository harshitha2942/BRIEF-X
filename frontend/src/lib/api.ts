import type {
  AnalysisData,
  AuthResponse,
  BriefContent,
  BriefVersion,
  DocumentPreview,
  HealthInfo,
  ProjectHistory,
  ProjectSummary,
  ProposalContent,
  ProposalVersion,
  Question,
  Requirement,
  ScopeContent,
  ScopeVersion,
  User,
  ValidationResult,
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
};
