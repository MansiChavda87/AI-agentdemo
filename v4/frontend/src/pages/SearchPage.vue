<template>
  <section class="stack">
    <div class="panel-card stack">
      <h1>Workspace Search</h1>
      <p>Search saved tasks, files, failures, evidence, and agent activity without reloading the page. This page does not run the live agent.</p>
    </div>

    <ErrorState v-if="store.errorMessage" :message="store.errorMessage" />
    <SearchResults :groups="store.groupedSearchResults" :query="query" :status-filter="statusFilter" @open="openTask" @update:query="updateQuery" @update:statusFilter="updateStatusFilter" />
  </section>
</template>

<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'

import ErrorState from '../components/common/ErrorState.vue'
import SearchResults from '../components/search/SearchResults.vue'
import { useTaskStore } from '../stores/taskStore'

const store = useTaskStore()
const router = useRouter()
const route = useRoute()
const query = ref((route.query.q as string) || '')
const statusFilter = ref((route.query.status as string) || '')
let debounceHandle: number | undefined

onMounted(() => {
  if (query.value) {
    store.runSearch(query.value)
  }
})

watch(query, (value) => {
  window.clearTimeout(debounceHandle)
  debounceHandle = window.setTimeout(() => {
    router.replace({ query: { ...route.query, q: value, status: statusFilter.value || undefined } })
    store.runSearch(value)
  }, 250)
})

function updateQuery(value: string) {
  query.value = value
}

function updateStatusFilter(value: string) {
  statusFilter.value = value
  router.replace({ query: { ...route.query, q: query.value || undefined, status: value || undefined } })
}

function openTask(taskId: number) {
  router.push(`/tasks/${taskId}`)
}
</script>
