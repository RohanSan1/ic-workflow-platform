import type { DDItem, Deal, DocumentItem, ICDecision, Task } from "./types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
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
  listDeals: () => request<Deal[]>("/deals"),
  createDeal: (payload: Partial<Deal>) =>
    request<Deal>("/deals", {
      method: "POST",
      body: JSON.stringify(payload),
      headers: { "X-User": "frontend@ic-platform.local" },
    }),
  transitionDeal: (dealId: number, targetStatus: string, reason?: string) =>
    request<Deal>(`/workflows/deals/${dealId}/transition`, {
      method: "POST",
      body: JSON.stringify({ target_status: targetStatus, reason }),
      headers: { "X-User": "frontend@ic-platform.local" },
    }),
  listTasks: (dealId?: number) => request<Task[]>(dealId ? `/tasks?deal_id=${dealId}` : "/tasks"),
  listDdItems: (dealId: number) => request<DDItem[]>(`/dd-items?deal_id=${dealId}`),
  listDocuments: (dealId: number) => request<DocumentItem[]>(`/documents?deal_id=${dealId}`),
  listDecisions: (dealId?: number) =>
    request<ICDecision[]>(dealId ? `/ic-decisions?deal_id=${dealId}` : "/ic-decisions"),
};
