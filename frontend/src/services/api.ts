/** Dedicated FastAPI service client with bearer token persistence, cold-start resilience, and SSE streaming. */

import type {
  ChatMessageOut,
  ChatTurnResponse,
  JobMatchReport,
  ParsedResumeResponse,
  PaymentTransactionOut,
  ResumeData,
  ResumeListItem,
  ResumeOut,
  ResumeVersionOut,
  SubscriptionOut,
  TemplateCatalogItem,
  TemplateId,
  UserPublic,
} from "@/types/resume";

const RAW_API_BASE = (
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000/api/v1"
).replace(/\/+$/, "");

const API_BASE = RAW_API_BASE.endsWith("/api/v1")
  ? RAW_API_BASE
  : `${RAW_API_BASE}/api/v1`;

const TOKEN_STORAGE_KEY = "resumedxai_access_token";

export class ApiError extends Error {
  status: number;
  code?: string;
  detail: unknown;

  constructor(message: string, status: number, detail?: unknown, code?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
    this.code = code;
  }
}

export function getAuthToken(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

export function setAuthToken(token: string | null): void {
  if (typeof window === "undefined") return;
  try {
    if (token) {
      window.localStorage.setItem(TOKEN_STORAGE_KEY, token);
    } else {
      window.localStorage.removeItem(TOKEN_STORAGE_KEY);
    }
  } catch {
    // ignore storage errors
  }
}

async function apiFetch<T>(
  path: string,
  options: RequestInit & { signal?: AbortSignal } = {}
): Promise<T> {
  const token = getAuthToken();
  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const resp = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    credentials: "include",
  });

  if (!resp.ok) {
    let payload: Record<string, unknown> = {};
    try {
      payload = await resp.json();
    } catch {
      payload = { detail: resp.statusText };
    }
    const detail = payload.detail;
    const message =
      typeof detail === "string"
        ? detail
        : typeof detail === "object" && detail !== null && "message" in detail
          ? String((detail as { message: unknown }).message)
          : "Request failed";
    const code =
      typeof detail === "object" && detail !== null && "code" in detail
        ? String((detail as { code: unknown }).code)
        : undefined;
    throw new ApiError(message, resp.status, detail, code);
  }

  if (resp.status === 204) {
    return undefined as T;
  }
  return (await resp.json()) as T;
}

export const authApi = {
  async register(input: { full_name: string; email: string; password: string }) {
    const res = await apiFetch<{ user: UserPublic; access_token: string }>("/auth/register", {
      method: "POST",
      body: JSON.stringify(input),
    });
    setAuthToken(res.access_token);
    return res;
  },
  async login(input: { email: string; password: string }) {
    const res = await apiFetch<{ user: UserPublic; access_token: string }>("/auth/login", {
      method: "POST",
      body: JSON.stringify(input),
    });
    setAuthToken(res.access_token);
    return res;
  },
  async logout() {
    try {
      await apiFetch("/auth/logout", { method: "POST" });
    } finally {
      setAuthToken(null);
    }
  },
  me() {
    return apiFetch<UserPublic>("/auth/me");
  },
};

export const templatesApi = {
  list() {
    return apiFetch<TemplateCatalogItem[]>("/templates");
  },
};

export const resumesApi = {
  list(limit = 30, offset = 0) {
    return apiFetch<ResumeListItem[]>(`/resumes?limit=${limit}&offset=${offset}`);
  },
  create(payload: { title?: string; template_id?: TemplateId; data?: ResumeData }) {
    return apiFetch<ResumeOut>("/resumes", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  get(id: string) {
    return apiFetch<ResumeOut>(`/resumes/${id}`);
  },
  update(
    id: string,
    payload: {
      title?: string;
      template_id?: TemplateId;
      data?: ResumeData;
      layout_patch?: Record<string, unknown>;
      section_patch?: Record<string, unknown>;
      checkpoint_label?: string;
      change_summary?: string;
    },
    signal?: AbortSignal
  ) {
    return apiFetch<ResumeOut>(`/resumes/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
      signal,
    });
  },
  remove(id: string) {
    return apiFetch<{ message: string }>(`/resumes/${id}`, { method: "DELETE" });
  },
  versions(id: string) {
    return apiFetch<ResumeVersionOut[]>(`/resumes/${id}/versions`);
  },
  checkpoint(id: string, label: string, change_summary?: string) {
    return apiFetch<ResumeVersionOut>(`/resumes/${id}/checkpoints`, {
      method: "POST",
      body: JSON.stringify({ label, change_summary: change_summary || `Saved checkpoint: ${label}` }),
    });
  },
  undo(id: string) {
    return apiFetch<ResumeOut>(`/resumes/${id}/undo`, { method: "POST" });
  },
  redo(id: string) {
    return apiFetch<ResumeOut>(`/resumes/${id}/redo`, { method: "POST" });
  },
  restoreVersion(id: string, versionNumber: number) {
    return apiFetch<ResumeOut>(`/resumes/${id}/versions/${versionNumber}/restore`, {
      method: "POST",
    });
  },
  revertOperation(id: string, operationId: string) {
    return apiFetch<ResumeOut>(`/resumes/${id}/operations/${operationId}/revert`, {
      method: "POST",
    });
  },
  jobMatch(
    id: string,
    payload: { job_description: string; target_role?: string; apply_truthful_tailoring?: boolean }
  ) {
    return apiFetch<JobMatchReport>(`/resumes/${id}/job-match`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  async exportPdf(id: string): Promise<Blob> {
    const token = getAuthToken();
    const headers = new Headers();
    if (token) headers.set("Authorization", `Bearer ${token}`);
    const resp = await fetch(`${API_BASE}/resumes/${id}/export/pdf`, {
      method: "POST",
      headers,
      credentials: "include",
    });
    if (!resp.ok) {
      let errPayload: Record<string, unknown> = {};
      try {
        errPayload = await resp.json();
      } catch {
        errPayload = { detail: resp.statusText };
      }
      const detail = errPayload.detail;
      const msg =
        typeof detail === "object" && detail !== null && "message" in detail
          ? String((detail as { message: unknown }).message)
          : typeof detail === "string"
            ? detail
            : "PDF export failed";
      const code =
        typeof detail === "object" && detail !== null && "code" in detail
          ? String((detail as { code: unknown }).code)
          : undefined;
      throw new ApiError(msg, resp.status, detail, code);
    }
    return resp.blob();
  },
};

export const chatApi = {
  history(resumeId: string) {
    return apiFetch<ChatMessageOut[]>(`/resumes/${resumeId}/chat`);
  },
  send(
    resumeId: string,
    payload: { message: string; selected_section?: string | null; confirm_destructive?: boolean }
  ) {
    return apiFetch<ChatTurnResponse>(`/resumes/${resumeId}/chat`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  async stream(
    resumeId: string,
    payload: { message: string; selected_section?: string | null; confirm_destructive?: boolean },
    onToken: (token: string) => void,
    signal?: AbortSignal
  ): Promise<ChatTurnResponse> {
    const token = getAuthToken();
    const headers = new Headers({ "Content-Type": "application/json" });
    if (token) headers.set("Authorization", `Bearer ${token}`);

    const resp = await fetch(`${API_BASE}/resumes/${resumeId}/chat/stream`, {
      method: "POST",
      headers,
      credentials: "include",
      body: JSON.stringify(payload),
      signal,
    });

    if (!resp.ok) {
      let errPayload: Record<string, unknown> = {};
      try {
        errPayload = await resp.json();
      } catch {
        errPayload = { detail: resp.statusText };
      }
      const detail = errPayload.detail;
      const msg =
        typeof detail === "object" && detail !== null && "message" in detail
          ? String((detail as { message: unknown }).message)
          : typeof detail === "string"
            ? detail
            : "AI stream failed";
      const code =
        typeof detail === "object" && detail !== null && "code" in detail
          ? String((detail as { code: unknown }).code)
          : undefined;
      throw new ApiError(msg, resp.status, detail, code);
    }

    const reader = resp.body?.getReader();
    if (!reader) {
      throw new ApiError("Streaming unsupported by browser", 500);
    }

    const decoder = new TextDecoder();
    let buffer = "";
    let finalResult: ChatTurnResponse | null = null;

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const events = buffer.split("\n\n");
      buffer = events.pop() || "";
      for (const evt of events) {
        const line = evt.trim();
        if (!line.startsWith("data: ")) continue;
        const jsonStr = line.slice(6);
        const parsed = JSON.parse(jsonStr);
        if (parsed.type === "token") {
          onToken(parsed.content);
        } else if (parsed.type === "complete") {
          finalResult = parsed as ChatTurnResponse;
        }
      }
    }

    if (!finalResult) {
      throw new ApiError("Incomplete AI stream response", 500);
    }
    return finalResult;
  },
};

export const uploadsApi = {
  uploadResume(file: File, resumeId?: string) {
    const form = new FormData();
    form.append("file", file);
    if (resumeId) form.append("resume_id", resumeId);
    return apiFetch<ParsedResumeResponse>("/uploads/resume", {
      method: "POST",
      body: form,
    });
  },
  deleteDocument(documentId: string) {
    return apiFetch<{ message: string }>(`/uploads/${documentId}`, { method: "DELETE" });
  },
};

export const billingApi = {
  status() {
    return apiFetch<SubscriptionOut>("/billing/subscription");
  },
  activateTrial(payload: {
    consent_to_terms_and_renewal: boolean;
    preferred_payment_method: "upi" | "card" | "manual_after_trial";
  }) {
    return apiFetch<SubscriptionOut>("/billing/trial/activate", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  createCheckout(payload: { payment_method: "upi" | "card"; mandate_consent: boolean }) {
    return apiFetch<{
      subscription: SubscriptionOut;
      checkout: {
        provider: string;
        mode: string;
        key_id: string;
        order_id: string | null;
        subscription_id: string | null;
        amount_paise: number;
        currency: string;
        supports_mandate: boolean;
        transaction_id: string;
      };
    }>("/billing/checkout", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  retryCheckout(payload: { payment_method: "upi" | "card"; mandate_consent: boolean }) {
    return apiFetch<{
      subscription: SubscriptionOut;
      checkout: {
        provider: string;
        mode: string;
        key_id: string;
        order_id: string | null;
        subscription_id: string | null;
        amount_paise: number;
        currency: string;
        supports_mandate: boolean;
        transaction_id: string;
      };
    }>("/billing/retry", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  verifyPayment(payload: {
    razorpay_payment_id: string;
    razorpay_order_id?: string | null;
    razorpay_subscription_id?: string | null;
    razorpay_signature: string;
    payment_method: string;
  }) {
    return apiFetch<SubscriptionOut>("/billing/verify", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  cancel() {
    return apiFetch<SubscriptionOut>("/billing/cancel", { method: "POST" });
  },
  history() {
    return apiFetch<PaymentTransactionOut[]>("/billing/history");
  },
};
