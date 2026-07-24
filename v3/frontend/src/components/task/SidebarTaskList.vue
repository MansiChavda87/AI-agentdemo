<template>
  <div class="nav-task-list">
    <RouterLink v-for="task in tasks" :key="task.id" :to="`/tasks/${task.id}`" class="session-card">
      <div class="session-row">
        <strong>{{ task.title }}</strong>
        <StatusPill :status="task.status" />
      </div>
      <div class="meta-line">{{ task.current_stage }} · Attempt {{ task.current_attempt }} of {{ task.max_attempts }}</div>
      <div class="meta-line">{{ formatTime(task.updated_at) }}</div>
    </RouterLink>
  </div>
</template>

<script setup lang="ts">
import StatusPill from '../common/StatusPill.vue'
import type { Task } from '../../types'

defineProps<{ tasks: Task[] }>()

function formatTime(value: string) {
  return new Date(value).toLocaleString()
}
</script>
