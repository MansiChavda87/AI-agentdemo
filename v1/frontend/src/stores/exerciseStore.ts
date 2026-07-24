import { defineStore } from 'pinia'

import { createAttempt, fetchAttempts } from '../api/attempts'
import { checkExercise, fetchExercises } from '../api/exercises'
import type { AnswerType, Attempt, Exercise } from '../types'

interface AnswerRecord {
  exercise_id: number
  selected_answer: AnswerType
  correct: boolean
  explanation: string
  correct_answer: AnswerType
}

export const useExerciseStore = defineStore('exercise', {
  state: () => ({
    exercises: [] as Exercise[],
    currentIndex: 0,
    answers: [] as AnswerRecord[],
    attempts: [] as Attempt[],
    isLoading: false,
    isSubmitting: false,
    errorMessage: '',
  }),
  getters: {
    currentExercise(state): Exercise | undefined {
      return state.exercises[state.currentIndex]
    },
    progressLabel(state): string {
      return `Exercise ${Math.min(state.currentIndex + 1, state.exercises.length || 1)} of ${state.exercises.length || 4}`
    },
    score(state): number {
      return state.answers.filter((answer) => answer.correct).length
    },
    total(state): number {
      return state.exercises.length
    },
    percentage(): number {
      return this.total ? Math.round((this.score / this.total) * 100) : 0
    },
    completed(state): boolean {
      return state.answers.length === state.exercises.length && state.exercises.length > 0
    },
  },
  actions: {
    async loadExercises() {
      this.isLoading = true
      this.errorMessage = ''
      try {
        this.exercises = await fetchExercises()
      } catch {
        this.errorMessage = 'We could not load the exercises right now.'
      } finally {
        this.isLoading = false
      }
    },
    async submitAnswer(selectedAnswer: AnswerType) {
      const exercise = this.currentExercise
      if (!exercise || this.isSubmitting) {
        return
      }

      this.isSubmitting = true
      this.errorMessage = ''
      try {
        const result = await checkExercise(exercise.id, selectedAnswer)
        const existing = this.answers.find((answer) => answer.exercise_id === exercise.id)
        const record: AnswerRecord = {
          exercise_id: exercise.id,
          selected_answer: selectedAnswer,
          correct: result.correct,
          explanation: result.explanation,
          correct_answer: result.correct_answer,
        }
        if (existing) {
          Object.assign(existing, record)
        } else {
          this.answers.push(record)
        }
      } catch {
        this.errorMessage = 'We could not check that answer. Please try again.'
      } finally {
        this.isSubmitting = false
      }
    },
    nextExercise() {
      if (this.currentIndex < this.exercises.length - 1) {
        this.currentIndex += 1
      }
    },
    async saveAttempt() {
      const submittedAnswers = this.answers.map((answer) => ({
        exercise_id: answer.exercise_id,
        selected_answer: answer.selected_answer,
      }))
      try {
        const attempt = await createAttempt(submittedAnswers)
        this.attempts = [attempt, ...this.attempts]
        return attempt
      } catch {
        this.errorMessage = 'We could not save this attempt right now.'
        return null
      }
    },
    async loadAttempts() {
      try {
        this.attempts = await fetchAttempts()
      } catch {
        this.errorMessage = 'We could not load previous attempts.'
      }
    },
    resetExerciseFlow() {
      this.currentIndex = 0
      this.answers = []
      this.errorMessage = ''
    },
  },
})
