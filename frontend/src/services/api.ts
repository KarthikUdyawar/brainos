const API_BASE = import.meta.env.VITE_API_URL || "";

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || err.error || "Request failed");
  }
  return res.json();
}

export const api = {
  health: () => request<{ status: string; version: string }>("/health"),
  dependencies: () =>
    request<{ status: string; dependencies: Array<{ name: string; status: string }> }>(
      "/health/dependencies"
    ),

  vaultStatus: () => request<{ connected: boolean; path: string; markdown_files: number }>("/api/v1/vault/status"),
  indexVault: () => request<{ status: string; indexed: number; skipped: number }>("/api/v1/vault/index", { method: "POST" }),

  documents: (params?: { skip?: number; limit?: number }) =>
    request<any[]>(`/api/v1/documents?skip=${params?.skip || 0}&limit=${params?.limit || 50}`),
  documentStats: () => request<{ total: number; by_type: Record<string, number> }>("/api/v1/documents/stats"),

  search: (query: string, topK = 5) =>
    request<{ query: string; results: any[]; total: number }>("/api/v1/search", {
      method: "POST",
      body: JSON.stringify({ query, top_k: topK, mode: "hybrid" }),
    }),

  conversations: () => request<any[]>("/api/v1/conversations"),
  createConversation: (title = "New Conversation", mode = "general") =>
    request<any>("/api/v1/conversations", {
      method: "POST",
      body: JSON.stringify({ title, mode }),
    }),
  getConversation: (id: string) => request<any>(`/api/v1/conversations/${id}`),
  deleteConversation: (id: string) =>
    request(`/api/v1/conversations/${id}`, { method: "DELETE" }),

  sendMessage: async (
    conversationId: string,
    content: string,
    onToken: (token: string) => void,
    onSources: (sources: any[]) => void,
    onDone: () => void
  ) => {
    const res = await fetch(`${API_BASE}/api/v1/conversations/${conversationId}/messages`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ content, stream: true, use_rag: true, use_memory: true }),
    });
    if (!res.ok || !res.body) throw new Error("Chat failed");

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop() || "";
      for (const line of lines) {
        if (line.startsWith("data: ")) {
          try {
            const data = JSON.parse(line.slice(6));
            if (data.type === "token") onToken(data.content);
            if (data.type === "sources") onSources(data.sources || []);
            if (data.type === "done") onDone();
          } catch {}
        }
      }
    }
  },

  memories: () => request<any[]>("/api/v1/memories"),
  createMemory: (data: { category: string; content: string }) =>
    request("/api/v1/memories", { method: "POST", body: JSON.stringify(data) }),
  deleteMemory: (id: string) => request(`/api/v1/memories/${id}`, { method: "DELETE" }),
  candidates: () => request<any[]>("/api/v1/memories/candidates"),
  approveCandidate: (id: string) =>
    request(`/api/v1/memories/candidates/${id}/approve`, { method: "POST" }),
  rejectCandidate: (id: string) =>
    request(`/api/v1/memories/candidates/${id}/reject`, { method: "POST" }),

  agents: () => request<any[]>("/api/v1/agents"),
  executeAgent: (id: string, query: string) =>
    request(`/api/v1/agents/${id}/execute`, {
      method: "POST",
      body: JSON.stringify({ query }),
    }),
  agentTasks: () => request<any[]>("/api/v1/agents/tasks"),

  graph: () => request<{ nodes: any[]; edges: any[] }>("/api/v1/graph"),
};
