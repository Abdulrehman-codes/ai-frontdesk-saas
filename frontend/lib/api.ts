const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

async function fetchWithAuth(path: string, token: string, options: RequestInit = {}) {
  const res = await fetch(`${BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
      ...(options.headers || {}),
    },
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "API error");
  }
  return res.json();
}

export const api = {
  getTenant: (token: string) => fetchWithAuth("/tenants/me", token),

  getDocuments: (token: string) => fetchWithAuth("/ingest/documents", token),

  deleteDocument: (token: string, id: string) =>
    fetchWithAuth(`/ingest/documents/${id}`, token, { method: "DELETE" }),

  ingestText: (token: string, title: string, content: string) =>
    fetchWithAuth("/ingest/text", token, {
      method: "POST",
      body: JSON.stringify({ title, content }),
    }),

  startConversation: (token: string, channel = "chat") =>
    fetchWithAuth("/chat/start", token, { method: "POST" }),

  getMessages: (token: string, conversationId: string) =>
    fetchWithAuth(`/chat/${conversationId}/messages`, token),

  getAnalytics: (token: string) => fetchWithAuth("/analytics/summary", token),

  getRecentConversations: (token: string) =>
    fetchWithAuth("/analytics/conversations/recent", token),

  getRecentLeads: (token: string) =>
    fetchWithAuth("/analytics/leads/recent", token),

  getAppointments: (token: string) =>
    fetchWithAuth("/bookings/appointments", token),

  getAvailability: (token: string) =>
    fetchWithAuth("/bookings/availability", token),

  sendChatMessage: (
    token: string,
    message: string,
    conversationId?: string | null,
    channel = "chat"
  ) =>
    fetch(`${BASE}/chat/message`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({ message, conversation_id: conversationId, channel }),
    }),
};
