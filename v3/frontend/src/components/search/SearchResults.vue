<template>
  <div class="stack">
    <div class="filters-row">
      <input :value="query" class="search-input" placeholder="Workspace search only: tasks, files, failures, evidence..." @input="$emit('update:query', ($event.target as HTMLInputElement).value)" />
      <select :value="statusFilter" @change="$emit('update:statusFilter', ($event.target as HTMLSelectElement).value)">
        <option value="">All statuses</option>
        <option value="running">Running</option>
        <option value="waiting_for_human">Waiting for approval</option>
        <option value="completed">Completed</option>
        <option value="blocked">Blocked</option>
      </select>
    </div>

    <section v-for="(items, category) in filteredGroups" :key="category" class="panel-card stack">
      <h2>{{ category }}</h2>
      <button v-for="item in items" :key="`${item.task_id}-${item.title}-${item.match_field}`" class="search-result" @click="$emit('open', item.task_id)">
        <strong>{{ item.title }}</strong>
        <p v-html="highlight(item.snippet)"></p>
      </button>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

import type { SearchResult } from '../../types'

const props = defineProps<{
  groups: Record<string, SearchResult[]>
  query: string
  statusFilter: string
}>()

defineEmits<{
  open: [taskId: number]
  'update:query': [value: string]
  'update:statusFilter': [value: string]
}>()

const filteredGroups = computed(() => props.groups)

function highlight(value: string) {
  if (!props.query) return value
  const escaped = props.query.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  return value.replace(new RegExp(escaped, 'gi'), (match) => `<mark>${match}</mark>`)
}
</script>
