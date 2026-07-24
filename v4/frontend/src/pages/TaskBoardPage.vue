<template>
  <section class="stack">
    <ErrorState v-if="store.errorMessage" :message="store.errorMessage" />
    <LoadingState v-else-if="store.loading" message="Loading task board..." />

    <div v-else-if="store.selectedTask" class="task-shell stack">
      <!-- Task header -->
      <div class="task-header panel-card stack">
        <div class="meta-row">
          <span>Stage: {{ store.selectedTask.current_stage }}</span>
          <span>Attempt {{ store.selectedTask.current_attempt }} of {{ store.selectedTask.max_attempts }}</span>
          <span v-if="store.selectedTask.task_type === 'support_agent'">Support Agent</span>
          <span v-else-if="store.selectedTask.task_type === 'web_research'">Web Research</span>
          <span v-else>Demo</span>
          <span>Stream: {{ store.streamStatus }}</span>
        </div>
        <div class="button-row">
          <button v-if="store.selectedTask.status === 'draft'" class="btn btn-primary" @click="startCurrentTask">Start</button>
          <button
            v-if="['blocked', 'failed', 'waiting_for_human'].includes(store.selectedTask.status)"
            class="btn btn-secondary"
            @click="retryCurrentTask"
          >Retry</button>
          <button v-if="store.selectedTask.status === 'waiting_for_human'" class="btn btn-primary" @click="approveCurrentTask">Approve</button>
          <button v-if="store.selectedTask.status === 'waiting_for_human'" class="btn btn-secondary" @click="rejectCurrentTask">Reject</button>
          <button v-if="store.selectedTask.status === 'waiting_for_human'" class="btn btn-secondary" @click="requestChanges">Request Changes</button>
          <button class="btn btn-secondary" @click="developerOpen = !developerOpen">
            {{ developerOpen ? 'Hide Developer' : 'Developer' }}
          </button>
        </div>
      </div>

      <!-- Main chat area -->
      <div class="chat-layout">
        <div class="chat-main">
          <AgentAnswerView
            :task="store.selectedTask"
            :events="store.events"
            :final-output="store.selectedTask.final_output || store.selectedTask.blocker_report"
            :current-action="latestEventMessage"
          />
        </div>

        <!-- Conversation sidebar -->
        <div v-if="canContinueTask" class="chat-sidebar">
          <TaskConversationPanel
            :messages="store.conversationMessages"
            :loading="store.actionLoading"
            @send="sendFollowUp"
          />
        </div>
      </div>

      <!-- Developer section -->
      <section v-if="developerOpen" class="developer-section">
        <div class="developer-header panel-card">
          <div>
            <h3>Developer</h3>
            <p>Internal stages, traces, checks, files, and raw data.</p>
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
        <div class="developer-raw">
          <details>
            <summary>Raw Task Data</summary>
            <pre class="code-block">{{ JSON.stringify(store.selectedTask, null, 2) }}</pre>
          </details>
        </div>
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
  max-width: 1200px;
  margin: 0 auto;
}

.task-header {
  position: sticky;
  top: 90px;
  z-index: 2;
}

.chat-layout {
  display: grid;
  grid-template-columns: 1fr 420px;
  gap: 1.25rem;
  align-items: start;
}

.chat-main {
  min-width: 0;
}

.chat-sidebar {
  position: sticky;
  top: 180px;
}

.developer-section {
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

.developer-raw details {
  cursor: pointer;
  color: #8ba5c2;
}

.developer-raw summary {
  padding: 0.5rem 0;
}

@media (max-width: 1100px) {
  .chat-layout {
    grid-template-columns: 1fr;
  }
  .chat-sidebar {
    position: static;
  }
  .developer-grid {
    grid-template-columns: 1fr;
  }
}
</style>
