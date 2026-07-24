export type AnswerType = 'single_call' | 'agent_loop'

export interface Exercise {
  id: number
  scenario: string
}

export interface CheckResponse {
  correct: boolean
  correct_answer: AnswerType
  explanation: string
}

export interface SubmittedAnswer {
  exercise_id: number
  selected_answer: AnswerType
}

export interface Attempt {
  id: number
  score: number
  total_exercises: number
  percentage: number
  submitted_answers: SubmittedAnswer[]
  created_at: string
}

export type StepState = 'pending' | 'running' | 'completed' | 'failed' | 'retrying'

export interface AgentEvent {
  step: string
  state: StepState
  message: string
}
