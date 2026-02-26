import type {
  AuditLogItem,
  Branding,
  CommentItem,
  DDItem,
  Deal,
  DealMonitoring,
  DemoUser,
  DocumentItem,
  ICDecision,
  MonitoringAlert,
  PortfolioMonitoring,
  Task,
} from "./types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";
const API_ORIGIN = new URL(API_BASE).origin;

const actorContext: { xUser: string; role: string } = {
  xUser: "analyst.demo@firm.local",
  role: "Analyst",
};

function withDefaultActor(headers: Headers): Headers {
  if (!headers.has("X-User")) {
    headers.set("X-User", actorContext.xUser);
  }
  if (actorContext.role && !headers.has("X-User-Role")) {
    headers.set("X-User-Role", actorContext.role);
  }
  return headers;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = withDefaultActor(new Headers(init?.headers ?? {}));
  const isFormData = init?.body instanceof FormData;
  if (!isFormData && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE}${path}`, {
    headers,
    ...init,
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed with ${response.status}`);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

export const api = {
  setActor: (xUser: string, role: string) => {
    actorContext.xUser = xUser;
    actorContext.role = role;
  },
  getActor: () => ({ ...actorContext }),

  listDemoUsers: () => request<DemoUser[]>("/demo/users"),
  getBranding: async () => {
    const payload = await request<Branding>("/branding");
    if (payload.firm_logo_url?.startsWith("/")) {
      return { ...payload, firm_logo_url: `${API_ORIGIN}${payload.firm_logo_url}` };
    }
    return payload;
  },
  uploadBrandingLogo: (file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    return request<Branding>("/branding/logo", { method: "POST", body: formData }).then((payload) =>
      payload.firm_logo_url?.startsWith("/") ? { ...payload, firm_logo_url: `${API_ORIGIN}${payload.firm_logo_url}` } : payload,
    );
  },

  listDeals: () => request<Deal[]>("/deals"),
  createDeal: (payload: Partial<Deal>) =>
    request<Deal>("/deals", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  transitionDeal: (dealId: number, targetStatus: string, reason?: string) =>
    request<Deal>(`/workflows/deals/${dealId}/transition`, {
      method: "POST",
      body: JSON.stringify({ target_status: targetStatus, reason }),
    }),
  bootstrapDdItems: (dealId: number) =>
    request<{ deal_id: number; created_items: number; total_items: number }>(`/workflows/deals/${dealId}/bootstrap-dd`, {
      method: "POST",
    }),
  runPackageMonitoringFlow: (dealId: number) =>
    request<{ metrics: Record<string, unknown>; recommended_stage: string }>(
      `/workflows/deals/${dealId}/package-monitoring`,
    ),

  listTasks: (dealId?: number) => request<Task[]>(dealId ? `/tasks?deal_id=${dealId}` : "/tasks"),
  updateTask: (taskId: number, payload: Partial<Task>) =>
    request<Task>(`/tasks/${taskId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  listDdItems: (dealId: number) => request<DDItem[]>(`/dd-items?deal_id=${dealId}`),
  createDdItem: (
    payload: Partial<DDItem> & {
      deal_id: number;
      category: string;
      item_name: string;
      description?: string;
    },
  ) =>
    request<DDItem>("/dd-items", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateDdItem: (itemId: number, payload: Partial<DDItem>) =>
    request<DDItem>(`/dd-items/${itemId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  listDocuments: (dealId: number) => request<DocumentItem[]>(`/documents?deal_id=${dealId}`),
  uploadDocument: (dealId: number, file: File, documentType?: string) => {
    const formData = new FormData();
    formData.append("deal_id", String(dealId));
    if (documentType) {
      formData.append("document_type", documentType);
    }
    formData.append("file", file);
    return request<DocumentItem>("/documents/upload", {
      method: "POST",
      body: formData,
    });
  },
  processDocument: (documentId: number, useAsyncWorker = false) =>
    request<DocumentItem>(`/documents/${documentId}/process?use_async_worker=${useAsyncWorker}`, {
      method: "POST",
    }),

  listDecisions: (dealId?: number) => request<ICDecision[]>(dealId ? `/ic-decisions?deal_id=${dealId}` : "/ic-decisions"),
  createDecision: (payload: {
    deal_id: number;
    meeting_date: string;
    meeting_attendees: string[];
    decision: string;
    vote_results: Record<string, string>;
    voter_roles?: Record<string, string>;
    decision_rationale?: string;
    recorded_by?: string;
  }) =>
    request<ICDecision>("/ic-decisions", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listComments: (dealId: number) => request<CommentItem[]>(`/comments?deal_id=${dealId}`),
  createComment: (payload: { deal_id: number; user: string; comment_text: string; tagged_section?: string }) =>
    request<CommentItem>("/comments", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listAuditLogs: (dealId?: number) =>
    request<AuditLogItem[]>(
      dealId !== undefined ? `/audit?entity_type=deal&entity_id=${dealId}&limit=200` : "/audit?limit=200",
    ),

  getDealMonitoring: (dealId: number) => request<DealMonitoring>(`/monitoring/deals/${dealId}`),
  getPortfolioMonitoring: () => request<PortfolioMonitoring>("/monitoring/portfolio"),
  listMonitoringAlerts: (dealId?: number) =>
    request<MonitoringAlert[]>(dealId ? `/monitoring/alerts?deal_id=${dealId}` : "/monitoring/alerts"),
  runMonitoringAlerts: (useAsyncWorker = false) =>
    request<{ queued: boolean; task_id?: string; summary?: Record<string, unknown> }>(
      `/monitoring/alerts/run?use_async_worker=${useAsyncWorker}`,
      {
        method: "POST",
      },
    ),
};
