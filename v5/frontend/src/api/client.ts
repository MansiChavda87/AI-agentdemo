const BASE = 'http://localhost:8000/api'

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) throw new Error(`API error: ${res.status}`)
  return res.json()
}

export const api = {
  health: () => request<{ status: string }>('/health'),

  // Chat
  listConversations: () => request<any[]>('/chat/conversations'),
  createConversation: (title?: string) => request<any>('/chat/conversations', { method: 'POST', body: JSON.stringify({ title: title || 'New Chat' }) }),
  getConversation: (id: string) => request<any>(`/chat/conversations/${id}`),
  sendMessage: (convId: string, message: string) => request<any>(`/chat/conversations/${convId}/messages`, { method: 'POST', body: JSON.stringify({ message }) }),

  // Tasks
  runTask: (goal: string, criteria?: string[], maxAttempts?: number) => request<any>('/chat/tasks', { method: 'POST', body: JSON.stringify({ goal, criteria: criteria || [], max_attempts: maxAttempts || 4 }) }),
}
