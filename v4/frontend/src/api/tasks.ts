import api from './client'
import type { ConversationMessage, DemoSummary, ModelInfo, SearchResponse, Task, TaskEvent, TaskFile, TaskPlan, TaskState, Workspace } from '../types'

export async function fetchModels(): Promise<ModelInfo> {
  return (await api.get<ModelInfo>('/models')).data
}

export async function fetchWorkspaces(): Promise<Workspace[]> {
  return (await api.get<Workspace[]>('/workspaces')).data
}

export async function fetchTasks(): Promise<Task[]> {
  return (await api.get<Task[]>('/tasks')).data
}

export async function createTask(payload: Record<string, unknown>): Promise<Task> {
  return (await api.post<Task>('/tasks', payload)).data
}

export async function fetchTask(taskId: number): Promise<Task> {
  return (await api.get<Task>(`/tasks/${taskId}`)).data
}

export async function createPlan(taskId: number): Promise<TaskPlan> {
  return (await api.post<TaskPlan>(`/tasks/${taskId}/plan`)).data
}

export async function startTask(taskId: number): Promise<Task> {
  return (await api.post<Task>(`/tasks/${taskId}/start`)).data
}

export async function retryTask(taskId: number): Promise<Task> {
  return (await api.post<Task>(`/tasks/${taskId}/retry`)).data
}

export async function approveTask(taskId: number, reason?: string): Promise<Task> {
  return (await api.post<Task>(`/tasks/${taskId}/approve`, { reason })).data
}

export async function rejectTask(taskId: number, reason: string): Promise<Task> {
  return (await api.post<Task>(`/tasks/${taskId}/reject`, { reason })).data
}

export async function requestTaskChanges(taskId: number, reason: string): Promise<Task> {
  return (await api.post<Task>(`/tasks/${taskId}/request-changes`, { reason })).data
}

export async function fetchTaskEvents(taskId: number): Promise<TaskEvent[]> {
  return (await api.get<TaskEvent[]>(`/tasks/${taskId}/events`)).data
}

export async function fetchTaskState(taskId: number): Promise<TaskState> {
  return (await api.get<TaskState>(`/tasks/${taskId}/state`)).data
}

export async function fetchTaskFiles(taskId: number): Promise<TaskFile[]> {
  return (await api.get<TaskFile[]>(`/tasks/${taskId}/files`)).data
}

export async function fetchTaskEvidence(taskId: number): Promise<{ items: string[] }> {
  return (await api.get<{ items: string[] }>(`/tasks/${taskId}/evidence`)).data
}

export async function fetchTaskConversation(taskId: number): Promise<ConversationMessage[]> {
  return (await api.get<ConversationMessage[]>(`/tasks/${taskId}/conversation`)).data
}

export async function sendTaskConversationMessage(taskId: number, message: string): Promise<ConversationMessage[]> {
  return (await api.post<ConversationMessage[]>(`/tasks/${taskId}/conversation`, { message })).data
}

export async function searchAll(query: string): Promise<SearchResponse> {
  return (await api.get<SearchResponse>('/search', { params: { query } })).data
}

export async function fetchDemo(): Promise<DemoSummary> {
  return (await api.get<DemoSummary>('/demo/volume-1')).data
}

export async function resetDemo(): Promise<DemoSummary> {
  return (await api.post<DemoSummary>('/demo/volume-1/reset')).data
}
