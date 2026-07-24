import apiClient from './client'
import type { AnswerType, CheckResponse, Exercise } from '../types'

export async function fetchExercises(): Promise<Exercise[]> {
  const response = await apiClient.get<Exercise[]>('/exercises')
  return response.data
}

export async function checkExercise(exerciseId: number, selectedAnswer: AnswerType): Promise<CheckResponse> {
  const response = await apiClient.post<CheckResponse>('/exercises/check', {
    exercise_id: exerciseId,
    selected_answer: selectedAnswer,
  })
  return response.data
}
