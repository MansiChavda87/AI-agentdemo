const BASE = 'http://localhost:8000/api'

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: options?.body instanceof FormData ? {} : { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) throw new Error(`API error: ${res.status}`)
  return res.json()
}

export const api = {
  health: () => request<{ status: string }>('/health'),

  // Conversations
  listConversations: () => request<any[]>('/chat/conversations'),
  createConversation: (title?: string, mode?: string) =>
    request<any>('/chat/conversations', { method: 'POST', body: JSON.stringify({ title: title || 'New Chat', mode: mode || 'user' }) }),
  getConversation: (id: string) => request<any>(`/chat/conversations/${id}`),
  sendMessage: (convId: string, message: string) =>
    request<any>(`/chat/conversations/${convId}/messages`, { method: 'POST', body: JSON.stringify({ message }) }),

  sendFileMessage: (convId: string, message: string, file: File) => {
    const form = new FormData()
    form.append('message', message)
    form.append('file', file)
    return request<any>(`/chat/conversations/${convId}/messages/with-file`, { method: 'POST', body: form })
  },

  setMode: (convId: string, mode: string) =>
    request<any>(`/chat/conversations/${convId}/mode`, { method: 'POST', body: JSON.stringify({ mode }) }),

  // Tasks
  runTask: (goal: string, criteria?: string[], maxAttempts?: number) =>
    request<any>('/chat/tasks', { method: 'POST', body: JSON.stringify({ goal, criteria: criteria || [], max_attempts: maxAttempts || 4 }) }),

  // Knowledge
  getKnowledge: (query?: string, limit?: number) =>
    request<any[]>(`/chat/knowledge?query=${encodeURIComponent(query || '')}&limit=${limit || 10}`),

  // Agent Info
  getAgentInfo: () => request<any>('/chat/agent'),

  // Settings
  getModelSettings: () => request<any>('/chat/settings/models'),
  setActiveModel: (model: string) =>
    request<any>('/chat/settings/models', { method: 'POST', body: JSON.stringify({ model }) }),
}
