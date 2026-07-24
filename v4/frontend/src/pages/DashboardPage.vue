<template>
  <section class="stack">
    <ErrorState v-if="store.errorMessage" :message="store.errorMessage" />
    <LoadingState v-else-if="store.loading" message="Loading NightMule workspace..." />

    <div v-else class="stack">
      <div class="hero-card">
        <div>
          <h1>Codex-style Agent Board</h1>
          <p>Track structured tool use, guardrail evidence, safe retries, human approval, and live research tasks in one place.</p>
        </div>
        <RouterLink class="btn btn-primary" to="/tasks/new">Create New Task</RouterLink>
      </div>

      <section class="panel-card stack">
        <strong>How `v4` works</strong>
        <p>`Workspace search` looks through saved board data only.</p>
        <p>To run a structured multi-tool agent, create a `Structured Support Agent` task. To run a live-searching agent, create a `Web Research Agent` task.</p>
      </section>

      <div class="stats-grid">
        <article class="panel-card"><strong>Running</strong><p>{{ store.runningTasks.length }}</p></article>
        <article class="panel-card"><strong>Waiting for approval</strong><p>{{ store.waitingForApproval.length }}</p></article>
        <article class="panel-card"><strong>Completed</strong><p>{{ store.completedTasks.length }}</p></article>
        <article class="panel-card"><strong>Blocked</strong><p>{{ store.blockedTasks.length }}</p></article>
      </div>

      <div class="split-layout">
        <section class="panel-card stack">
          <h2>Recent failures</h2>
          <p v-for="event in failureEvents" :key="event.id">{{ event.message }}</p>
          <p v-if="!failureEvents.length">No failures recorded yet.</p>
        </section>
        <section class="panel-card stack">
          <h2>Recent evidence</h2>
          <p v-for="event in evidenceEvents" :key="event.id">{{ event.evidence }}</p>
          <p v-if="!evidenceEvents.length">No evidence recorded yet.</p>
        </section>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed } from 'vue'

import ErrorState from '../components/common/ErrorState.vue'
import LoadingState from '../components/common/LoadingState.vue'
import { useTaskStore } from '../stores/taskStore'

const store = useTaskStore()

const failureEvents = computed(() => store.events.filter((event) => event.status === 'failed').slice(-5))
const evidenceEvents = computed(() => store.events.filter((event) => event.evidence).slice(-5))
</script>
