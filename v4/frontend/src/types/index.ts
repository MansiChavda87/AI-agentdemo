export interface Workspace {
  id: number
  name: string
  path: string
  created_at: string
}

export interface Task {
  id: number
  workspace_id: number
  title: string
  request: string
  status: string
  current_stage: string
  max_attempts: number
  current_attempt: number
  model_name: string
  requires_human_approval: boolean
  task_type: string
  final_output: string | null
  final_report: string | null
  blocker_report: string | null
  created_at: string
  updated_at: string
  completed_at: string | null
}

export interface TaskPlan {
  goal: string
  scope: string
  risks: string
  verification: string
  stop_condition: string
}

export interface TaskEvent {
  id: number
  task_id: number
  attempt_id: number | null
  event_type: string
  stage: string
  status: string
  message: string
  tool_name: string | null
  tool_input: string | null
  tool_output: string | null
  observation: string | null
  evidence: string | null
  duration_ms: number | null
  created_at: string
}

export interface TaskState {
  goal: string
  status: string
  current_stage: string
  attempt: number
  max_attempts: number
  files_inspected: string[]
  files_changed: string[]
  failures: Array<{ criterion: string; evidence: string; required_change: string }>
  evidence: string[]
}

export interface TaskFile {
  id: number
  file_path: string
  action: string
  content_before: string | null
  content_after: string | null
  attempt_number: number
  created_at: string
}

export interface ConversationMessage {
  id: number
  role: string
  content: string
  created_at: string
}

export interface SearchResult {
  category: string
  task_id: number
  title: string
  snippet: string
  match_field: string
}

export interface SearchResponse {
  query: string
  results: SearchResult[]
}

export interface ModelInfo {
  model: string
  provider: string
  ollama_available: boolean
}

export interface DemoSummary {
  task_id: number
  title: string
  status: string
  current_stage: string
  request: string
}
