<template>
  <section class="stack">
    <div class="panel stack">
      <h1>Results</h1>
      <p><strong>Score:</strong> {{ store.score }}/{{ store.total }}</p>
      <p><strong>Percentage:</strong> {{ store.percentage }}%</p>
      <p><strong>Correct answers:</strong> {{ store.score }}</p>
      <p><strong>Incorrect answers:</strong> {{ store.total - store.score }}</p>
      <div class="button-row">
        <button class="btn btn-primary" @click="restart">Restart Exercise</button>
      </div>
    </div>

    <article v-for="answer in store.answers" :key="answer.exercise_id" class="panel stack">
      <h2>Exercise {{ answer.exercise_id }}</h2>
      <p><strong>Your answer:</strong> {{ answer.selected_answer === 'single_call' ? 'Single Call' : 'Agent Loop' }}</p>
      <p><strong>Correct answer:</strong> {{ answer.correct_answer === 'single_call' ? 'Single Call' : 'Agent Loop' }}</p>
      <p>{{ answer.explanation }}</p>
    </article>
  </section>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'

import { useExerciseStore } from '../stores/exerciseStore'

const store = useExerciseStore()
const router = useRouter()

function restart() {
  store.resetExerciseFlow()
  router.push('/exercise')
}
</script>
