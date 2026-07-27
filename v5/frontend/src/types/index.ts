export interface Message {
  role: 'user' | 'assistant'
  content: string
  timestamp: string
  has_file?: boolean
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
  created_at: string
  updated_at: string
}

export interface ConversationSummary {
  id: string
  title: string
  message_count: number
  mode: string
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
