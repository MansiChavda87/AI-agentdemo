<template>
  <section class="stack">
    <div class="panel stack">
      <h1>Previous Attempts</h1>
      <p class="muted">Saved exercise results from earlier runs of the demo.</p>
    </div>

    <LoadingState v-if="loading" message="Loading previous attempts..." />
    <ErrorState v-else-if="store.errorMessage" :message="store.errorMessage" />
    <div v-else-if="!store.attempts.length" class="card">
      <p>No attempts have been saved yet. Complete the exercise flow to create one.</p>
    </div>

    <article v-for="attempt in store.attempts" :key="attempt.id" class="panel stack">
      <h2>Attempt {{ attempt.id }}</h2>
      <p><strong>Score:</strong> {{ attempt.score }}/{{ attempt.total_exercises }}</p>
      <p><strong>Percentage:</strong> {{ attempt.percentage }}%</p>
      <p><strong>Created:</strong> {{ new Date(attempt.created_at).toLocaleString() }}</p>
    </article>
  </section>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'

import ErrorState from '../components/common/ErrorState.vue'
import LoadingState from '../components/common/LoadingState.vue'
import { useExerciseStore } from '../stores/exerciseStore'

const store = useExerciseStore()
const loading = ref(true)

onMounted(async () => {
  await store.loadAttempts()
  loading.value = false
})
</script>
