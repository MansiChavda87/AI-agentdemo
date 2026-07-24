<template>
  <section class="stack">
    <ErrorState v-if="store.errorMessage" :message="store.errorMessage" />
    <LoadingState v-else-if="store.loading" message="Loading task board..." />

    <div v-else-if="store.selectedTask" class="board-grid">
      <section class="stack">
        <div class="panel-card stack">
          <div class="session-row">
            <div>
              <h1>{{ store.selectedTask.title }}</h1>
              <p>{{ store.selectedTask.request }}</p>
            </div>
            <StatusPill :status="store.selectedTask.status" />
          </div>
          <div class="meta-row">
            <span>Stage: {{ store.selectedTask.current_stage }}</span>
            <span>Attempt {{ store.selectedTask.current_attempt }} of {{ store.selectedTask.max_attempts }}</span>
            <span>Stream: {{ store.streamStatus }}</span>
          </div>
          <div class="button-row">
            <button v-if="store.selectedTask.status === 'draft'" class="btn btn-primary" @click="startCurrentTask">Start</button>
            <button v-if="store.selectedTask.status === 'waiting_for_human'" class="btn btn-primary" @click="approveCurrentTask">Approve</button>
            <button v-if="store.selectedTask.status === 'waiting_for_human'" class="btn btn-secondary" @click="rejectCurrentTask">Reject</button>
            <button v-if="store.selectedTask.status === 'waiting_for_human'" class="btn btn-secondary" @click="requestChanges">Request Changes</button>
          </div>
        </div>

        <StagePipeline :current-stage="store.selectedTask.current_stage" :task-status="store.selectedTask.status" />
        <PanelCard>
          <ActivityTimeline :events="store.events" />
        </PanelCard>
      </section>

      <DetailsPanel :state-details="store.stateDetails" :plan="store.plan" :files="store.files" :evidence="store.evidence" :events="store.events" />
    </div>
  </section>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'

import ActivityTimeline from '../components/agent/ActivityTimeline.vue'
import DetailsPanel from '../components/agent/DetailsPanel.vue'
import StagePipeline from '../components/agent/StagePipeline.vue'
import ErrorState from '../components/common/ErrorState.vue'
import LoadingState from '../components/common/LoadingState.vue'
import PanelCard from '../components/common/PanelCard.vue'
import StatusPill from '../components/common/StatusPill.vue'
import { useTaskStore } from '../stores/taskStore'

const route = useRoute()
const store = useTaskStore()
let source: EventSource | null = null

onMounted(async () => {
  const taskId = Number(route.params.id)
  await store.loadTask(taskId)
  source = store.openTaskStream(taskId)
})

onUnmounted(() => {
  source?.close()
})

async function startCurrentTask() {
  if (!store.selectedTask) return
  await store.generatePlan(store.selectedTask.id)
  await store.launchTask(store.selectedTask.id)
}

async function approveCurrentTask() {
  if (!store.selectedTask) return
  await store.approve(store.selectedTask.id, 'Approved from the task board.')
}

async function rejectCurrentTask() {
  if (!store.selectedTask) return
  await store.reject(store.selectedTask.id, 'Rejected from the task board for follow-up work.')
}

async function requestChanges() {
  if (!store.selectedTask) return
  await store.requestChanges(store.selectedTask.id, 'Please revise the summary wording.')
}
</script>
