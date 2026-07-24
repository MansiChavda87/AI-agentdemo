<template>
  <section class="stack">
    <ErrorState v-if="store.errorMessage" :message="store.errorMessage" />
    <LoadingState v-else-if="store.loading" message="Loading task board..." />

    <div v-else-if="store.selectedTask" class="task-shell stack">
      <section class="stack">
        <div class="task-header panel-card stack">
          <div class="meta-row">
            <span>Stage: {{ store.selectedTask.current_stage }}</span>
            <span>Attempt {{ store.selectedTask.current_attempt }} of {{ store.selectedTask.max_attempts }}</span>
            <span>Stream: {{ store.streamStatus }}</span>
          </div>
          <div class="button-row">
            <button v-if="store.selectedTask.status === 'draft'" class="btn btn-primary" @click="startCurrentTask">Start</button>
            <button
              v-if="['blocked', 'failed', 'waiting_for_human'].includes(store.selectedTask.status)"
              class="btn btn-secondary"
              @click="retryCurrentTask"
            >
              Retry
            </button>
            <button v-if="store.selectedTask.status === 'waiting_for_human'" class="btn btn-primary" @click="approveCurrentTask">Approve</button>
            <button v-if="store.selectedTask.status === 'waiting_for_human'" class="btn btn-secondary" @click="rejectCurrentTask">Reject</button>
            <button v-if="store.selectedTask.status === 'waiting_for_human'" class="btn btn-secondary" @click="requestChanges">Request Changes</button>
            <button class="btn btn-secondary" @click="developerOpen = !developerOpen">
              {{ developerOpen ? 'Hide Developer' : 'Developer' }}
            </button>
          </div>
        </div>

        <AgentAnswerView
          :task="store.selectedTask"
          :events="store.events"
          :final-output="store.selectedTask.final_output || store.selectedTask.blocker_report"
          :current-action="latestEventMessage"
        />

        <TaskConversationPanel
          v-if="canContinueTask"
          :messages="store.conversationMessages"
          :loading="store.actionLoading"
          @send="sendFollowUp"
        />

        <section v-if="developerOpen" class="developer-stack">
          <div class="panel-card developer-header">
            <div>
              <h3>Developer</h3>
              <p>Internal stages, traces, checks, files, and raw output are hidden until you open this section.</p>
            </div>
          </div>
          <StagePipeline :current-stage="store.selectedTask.current_stage" :task-status="store.selectedTask.status" />
          <div class="developer-grid">
            <PanelCard>
              <ActivityTimeline :events="store.events" />
            </PanelCard>
            <DetailsPanel
              :state-details="store.stateDetails"
              :plan="store.plan"
              :files="store.files"
              :evidence="store.evidence"
              :events="store.events"
              :final-output="store.selectedTask.final_output || store.selectedTask.blocker_report"
            />
          </div>
        </section>
      </section>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute } from 'vue-router'

import ActivityTimeline from '../components/agent/ActivityTimeline.vue'
import AgentAnswerView from '../components/agent/AgentAnswerView.vue'
import DetailsPanel from '../components/agent/DetailsPanel.vue'
import StagePipeline from '../components/agent/StagePipeline.vue'
import TaskConversationPanel from '../components/agent/TaskConversationPanel.vue'
import ErrorState from '../components/common/ErrorState.vue'
import LoadingState from '../components/common/LoadingState.vue'
import PanelCard from '../components/common/PanelCard.vue'
import { useTaskStore } from '../stores/taskStore'

const route = useRoute()
const store = useTaskStore()
let source: EventSource | null = null
let refreshTimer: number | null = null
const developerOpen = ref(false)
const latestEventMessage = computed(() => store.events.at(-1)?.message || 'The agent is waiting to start.')
const canContinueTask = computed(() => Boolean(store.selectedTask?.final_output || store.selectedTask?.blocker_report))

onMounted(async () => {
  const taskId = Number(route.params.id)
  await store.loadTask(taskId)
  source = store.openTaskStream(taskId)
  refreshTimer = window.setInterval(async () => {
    if (store.selectedTask?.id !== taskId) return
    if (['running', 'waiting_for_human'].includes(store.selectedTask.status) || store.streamStatus === 'reconnecting') {
      await store.refreshTask(taskId)
    }
  }, 2000)
})

onUnmounted(() => {
  source?.close()
  if (refreshTimer) {
    window.clearInterval(refreshTimer)
  }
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

async function retryCurrentTask() {
  if (!store.selectedTask) return
  await store.retry(store.selectedTask.id)
}

async function rejectCurrentTask() {
  if (!store.selectedTask) return
  await store.reject(store.selectedTask.id, 'Rejected from the task board for follow-up work.')
}

async function requestChanges() {
  if (!store.selectedTask) return
  await store.requestChanges(store.selectedTask.id, 'Please revise the summary wording.')
}

async function sendFollowUp(message: string) {
  if (!store.selectedTask) return
  await store.sendFollowUp(store.selectedTask.id, message)
}
</script>

<style scoped>
.task-shell {
  max-width: 1120px;
  margin: 0 auto;
}

.task-header {
  position: sticky;
  top: 90px;
  z-index: 2;
}

.developer-stack {
  display: grid;
  gap: 1rem;
}

.developer-header h3,
.developer-header p {
  margin: 0;
}

.developer-header p {
  color: #90a8c2;
  margin-top: 0.35rem;
}

.developer-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.05fr) minmax(320px, 0.95fr);
  gap: 1rem;
}

@media (max-width: 1100px) {
  .developer-grid {
    grid-template-columns: 1fr;
  }
}
</style>
