<template>
  <section class="panel stack">
    <div class="stack">
      <div class="status">Progress: {{ progressLabel }}</div>
      <div class="progress-bar" aria-hidden="true">
        <span :style="{ width: `${progressPercent}%` }"></span>
      </div>
    </div>

    <div class="card stack">
      <div>
        <h2>Exercise {{ exercise.id }}</h2>
        <p>{{ exercise.scenario }}</p>
      </div>

      <div class="button-row" role="group" aria-label="Answer choices">
        <button
          class="btn btn-option"
          :class="{ active: selectedAnswer === 'single_call' }"
          :disabled="disabled"
          @click="$emit('select', 'single_call')"
        >
          Single Call
        </button>
        <button
          class="btn btn-option"
          :class="{ active: selectedAnswer === 'agent_loop' }"
          :disabled="disabled"
          @click="$emit('select', 'agent_loop')"
        >
          Agent Loop
        </button>
      </div>

      <div class="button-row">
        <button class="btn btn-primary" :disabled="disabled || !selectedAnswer" @click="$emit('submit')">
          {{ isSubmitting ? 'Checking...' : 'Check Answer' }}
        </button>
        <button v-if="showNext" class="btn btn-secondary" @click="$emit('next')">
          {{ isLastExercise ? 'View Results' : 'Next Exercise' }}
        </button>
      </div>

      <div v-if="feedback" class="card stack">
        <p :class="feedback.correct ? 'success-text' : 'error-text'">
          {{ feedback.correct ? 'Correct.' : 'Not quite.' }}
        </p>
        <p><strong>Correct answer:</strong> {{ feedback.correct_answer === 'single_call' ? 'Single Call' : 'Agent Loop' }}</p>
        <p>{{ feedback.explanation }}</p>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import type { AnswerType, CheckResponse, Exercise } from '../../types'

defineProps<{
  exercise: Exercise
  progressLabel: string
  progressPercent: number
  selectedAnswer: AnswerType | ''
  feedback: CheckResponse | null
  disabled: boolean
  isSubmitting: boolean
  showNext: boolean
  isLastExercise: boolean
}>()

defineEmits<{
  select: [answer: AnswerType]
  submit: []
  next: []
}>()
</script>
