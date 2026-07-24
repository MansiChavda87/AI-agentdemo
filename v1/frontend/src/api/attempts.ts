import apiClient from './client'
import type { Attempt, SubmittedAnswer } from '../types'

export async function createAttempt(submittedAnswers: SubmittedAnswer[]): Promise<Attempt> {
  const response = await apiClient.post<Attempt>('/attempts', {
    submitted_answers: submittedAnswers,
  })
  return response.data
}

export async function fetchAttempts(): Promise<Attempt[]> {
  const response = await apiClient.get<Attempt[]>('/attempts')
  return response.data
}
