<template>
  <section class="stack">
    <LearningSection />

    <LoadingState v-if="store.isLoading" message="Loading exercises..." />
    <ErrorState v-else-if="store.errorMessage" :message="store.errorMessage" />

    <ExerciseCard
      v-else-if="store.currentExercise"
      :exercise="store.currentExercise"
      :progress-label="store.progressLabel"
      :progress-percent="progressPercent"
      :selected-answer="selectedAnswer"
      :feedback="feedback"
      :disabled="submitted || store.isSubmitting"
      :is-submitting="store.isSubmitting"
      :show-next="submitted"
      :is-last-exercise="isLastExercise"
      @select="selectedAnswer = $event"
      @submit="handleSubmit"
      @next="handleNext"
    />
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import ErrorState from '../components/common/ErrorState.vue'
import LoadingState from '../components/common/LoadingState.vue'
import ExerciseCard from '../components/exercises/ExerciseCard.vue'
import LearningSection from '../components/exercises/LearningSection.vue'
import { useExerciseStore } from '../stores/exerciseStore'
import type { AnswerType, CheckResponse } from '../types'

const store = useExerciseStore()
const router = useRouter()
const selectedAnswer = ref<AnswerType | ''>('')
const feedback = ref<CheckResponse | null>(null)
const submitted = ref(false)

const progressPercent = computed(() => {
  if (!store.total) {
    return 0
  }
  return ((store.currentIndex + 1) / store.total) * 100
})

const isLastExercise = computed(() => store.currentIndex === store.total - 1)

onMounted(async () => {
  if (!store.exercises.length) {
    await store.loadExercises()
  }
})

async function handleSubmit() {
  if (!selectedAnswer.value) {
    return
  }
  await store.submitAnswer(selectedAnswer.value)
  const answer = store.answers.find((item) => item.exercise_id === store.currentExercise?.id)
  if (answer) {
    feedback.value = {
      correct: answer.correct,
      correct_answer: answer.correct_answer,
      explanation: answer.explanation,
    }
    submitted.value = true
  }
}

async function handleNext() {
  selectedAnswer.value = ''
  feedback.value = null
  submitted.value = false

  if (isLastExercise.value) {
    await store.saveAttempt()
    await router.push('/results')
    return
  }

  store.nextExercise()
}
</script>
