export type AgentMode = 'user' | 'developer' | 'hermes'

export interface TokenUsage {
  prompt_tokens: number
  completion_tokens: number
  total_tokens: number
}

export interface ProviderDiagnostic {
  category: string
  title: string
  summary: string
  status_code?: number | null
  error_type?: string | null
  provider_code?: string | null
  model?: string | null
  provider?: string | null
  message?: string
  suggestions?: string[]
}

export interface ProviderStatus {
  active_provider: string
  cloud_model?: string
  fallback_model?: string
  used_fallback?: boolean
  cloud_available?: boolean
  ollama_error?: string
  diagnostic?: ProviderDiagnostic | null
}

export interface Message {
  role: 'user' | 'assistant'
  content: string
  timestamp: string
  has_file?: boolean
  usage?: TokenUsage
  provider_status?: ProviderStatus | null
  diagnostic?: ProviderDiagnostic | null
  attachment?: {
    type: 'image' | 'file'
    name: string
    mime?: string
    data_url?: string
  } | null
}

export interface Conversation {
  id: string
  title: string
  messages: Message[]
  mode?: AgentMode
  created_at: string
  updated_at: string
}

export interface ConversationSummary {
  id: string
  title: string
  message_count: number
  mode: AgentMode
  updated_at: string
}

export interface TaskResult {
  passed: boolean
  final_output: string
  total_attempts: number
  attempts: TaskAttempt[]
}

export interface TaskAttempt {
  attempt: number
  output: string
  passed: boolean
  failures: Array<{ criterion: string; evidence: string; required_change: string }>
}
