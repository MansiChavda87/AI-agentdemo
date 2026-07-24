<template>
  <section class="stack">
    <div class="panel-card stack">
      <h1>Volume 1 Demo</h1>
      <p>Watch the Markdown Improvement Loop fail on attempt 1, apply exact findings, pass on attempt 2, and stop at the human gate.</p>
      <div class="button-row">
        <button class="btn btn-primary" @click="startDemo">Start Demo</button>
        <button class="btn btn-secondary" @click="resetVolumeOne">Reset Demo</button>
      </div>
    </div>

    <div class="split-layout">
      <section class="panel-card stack">
        <h2>Loop</h2>
        <p>Task -> Plan -> Build -> Test -> Review -> Browser QA -> Human Gate</p>
        <p><strong>Current status:</strong> {{ store.demo?.status || 'draft' }}</p>
      </section>
      <section class="panel-card stack">
        <h2>Live checks</h2>
        <p>Attempt 1 should fail with a missing Risks heading and low word count.</p>
        <p>Attempt 2 should pass and wait for human approval.</p>
      </section>
    </div>

    <PanelCard>
      <ActivityTimeline :events="store.events" />
    </PanelCard>
  </section>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'

import ActivityTimeline from '../components/agent/ActivityTimeline.vue'
import PanelCard from '../components/common/PanelCard.vue'
import { useTaskStore } from '../stores/taskStore'

const store = useTaskStore()
const router = useRouter()

async function startDemo() {
  const demo = store.demo
  if (!demo) return
  await store.generatePlan(demo.task_id)
  await store.launchTask(demo.task_id)
  router.push(`/tasks/${demo.task_id}`)
}

async function resetVolumeOne() {
  await store.resetVolumeDemo()
}
</script>
