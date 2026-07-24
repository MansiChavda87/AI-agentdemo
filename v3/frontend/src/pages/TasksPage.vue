<template>
  <section class="stack">
    <div class="panel-card stack">
      <h1>All Tasks</h1>
      <p>Recent NightMule sessions across running, approval, completed, and blocked work.</p>
    </div>

    <article v-for="task in store.tasks" :key="task.id" class="panel-card session-row">
      <div>
        <strong>{{ task.title }}</strong>
        <p class="meta-line">{{ task.current_stage }} · Attempt {{ task.current_attempt }} of {{ task.max_attempts }}</p>
      </div>
      <div class="button-row">
        <StatusPill :status="task.status" />
        <RouterLink class="btn btn-secondary" :to="`/tasks/${task.id}`">Open</RouterLink>
      </div>
    </article>
  </section>
</template>

<script setup lang="ts">
import StatusPill from '../components/common/StatusPill.vue'
import { useTaskStore } from '../stores/taskStore'

const store = useTaskStore()
</script>
