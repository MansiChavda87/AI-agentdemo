<template>
  <section class="stack">
    <div class="panel-card stack">
      <h1>New Task Composer</h1>
      <p>Create either a deterministic demo task or a real live web-research agent task with acceptance criteria, safe limits, and optional human approval.</p>
    </div>

    <ErrorState v-if="store.errorMessage" :message="store.errorMessage" />
    <PanelCard>
      <TaskComposer :workspaces="store.workspaces" :loading="store.actionLoading" @create="handleCreate" @plan="handlePlan" />
    </PanelCard>
  </section>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'

import ErrorState from '../components/common/ErrorState.vue'
import PanelCard from '../components/common/PanelCard.vue'
import TaskComposer from '../components/task/TaskComposer.vue'
import { useTaskStore } from '../stores/taskStore'

const store = useTaskStore()
const router = useRouter()

async function handleCreate(payload: Record<string, unknown>) {
  const task = await store.createNewTask(payload)
  if (!task) return
  await store.generatePlan(task.id)
  await store.launchTask(task.id)
  router.push(`/tasks/${task.id}`)
}

async function handlePlan(payload: Record<string, unknown>) {
  const task = await store.createNewTask(payload)
  if (!task) return
  await store.generatePlan(task.id)
  router.push(`/tasks/${task.id}`)
}
</script>
