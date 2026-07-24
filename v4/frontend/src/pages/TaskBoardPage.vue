<template>
  <section class="stack">
    <ErrorState v-if="store.errorMessage" :message="store.errorMessage" />
    <LoadingState v-else-if="store.loading" message="Loading task board..." />

    <div v-else-if="store.selectedTask" class="task-shell">
      <!-- Slim task bar -->
      <div class="task-bar">
        <div class="task-bar__left">
          <div class="task-bar__type" :class="'task-bar__type--' + (store.selectedTask.task_type || 'demo')">
            {{ store.selectedTask.task_type === 'support_agent' ? 'Support' : store.selectedTask.task_type === 'web_research' ? 'Research' : 'Demo' }}
          </div>
          <span class="task-bar__status">
            <StatusPill :status="store.selectedTask.status" />
          </span>
          <span class="task-bar__meta">{{ store.selectedTask.current_stage }} · Attempt {{ store.selectedTask.current_attempt }}/{{ store.selectedTask.max_attempts }}</span>
          <span class="task-bar__stream">{{ store.streamStatus }}</span>
        </div>
        <div class="task-bar__right">
          <button v-if="store.selectedTask.status === 'draft'" class="btn btn-primary" @click="startCurrentTask">Start</button>
          <button v-if="['blocked', 'failed', 'waiting_for_human'].includes(store.selectedTask.status)" class="btn btn-secondary" @click="retryCurrentTask">Retry</button>
          <button v-if="store.selectedTask.status === 'waiting_for_human'" class="btn btn-primary" @click="approveCurrentTask">Approve</button>
          <button v-if="store.selectedTask.status === 'waiting_for_human'" class="btn btn-secondary" @click="rejectCurrentTask">Reject</button>
          <button v-if="store.selectedTask.status === 'waiting_for_human'" class="btn btn-secondary" @click="requestChanges">Request Changes</button>
          <button class="btn btn-secondary" @click="developerOpen = !developerOpen">
            {{ developerOpen ? 'Hide' : 'Dev' }}
          </button>
        </div>
      </div>

      <!-- Main layout: answer + conversation side by side -->
      <div class="board-layout">
        <div class="board-main">
          <AgentAnswerView
            :task="store.selectedTask"
            :events="store.events"
            :final-output="store.selectedTask.final_output || store.selectedTask.blocker_report"
            :current-action="latestEventMessage"
          />
        </div>
        <div v-if="canContinueTask" class="board-side">
          <TaskConversationPanel
            :messages="store.conversationMessages"
            :loading="store.actionLoading"
            @send="sendFollowUp"
          />
        </div>
      </div>

      <!-- Developer panel -->
      <section v-if="developerOpen" class="dev-panel">
        <div class="dev-header">
          <div class="dev-header__left">
            <span class="dev-icon">⚙</span>
            <span>Developer</span>
          </div>
        </div>
        <StagePipeline :current-stage="store.selectedTask.current_stage" :task-status="store.selectedTask.status" />
        <div class="dev-grid">
          <div class="dev-col">
            <div class="dev-section-label">Activity Timeline</div>
            <ActivityTimeline :events="store.events" />
          </div>
          <div class="dev-col">
            <DetailsPanel
              :state-details="store.stateDetails"
              :plan="store.plan"
              :files="store.files"
              :evidence="store.evidence"
              :events="store.events"
              :final-output="store.selectedTask.final_output || store.selectedTask.blocker_report"
            />
          </div>
        </div>
        <details class="dev-raw">
          <summary class="dev-raw-summary">Raw Task Data</summary>
          <pre class="code-block">{{ JSON.stringify(store.selectedTask, null, 2) }}</pre>
        </details>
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
import StatusPill from '../components/common/StatusPill.vue'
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

onUnmounted(() => { source?.close(); if (refreshTimer) window.clearInterval(refreshTimer) })

async function startCurrentTask() { if (!store.selectedTask) return; await store.generatePlan(store.selectedTask.id); await store.launchTask(store.selectedTask.id) }
async function approveCurrentTask() { if (!store.selectedTask) return; await store.approve(store.selectedTask.id, 'Approved.') }
async function retryCurrentTask() { if (!store.selectedTask) return; await store.retry(store.selectedTask.id) }
async function rejectCurrentTask() { if (!store.selectedTask) return; await store.reject(store.selectedTask.id, 'Rejected.') }
async function requestChanges() { if (!store.selectedTask) return; await store.requestChanges(store.selectedTask.id, 'Please revise.') }
async function sendFollowUp(message: string) { if (!store.selectedTask) return; await store.sendFollowUp(store.selectedTask.id, message) }
</script>

<style scoped>
.task-shell { max-width: 1240px; margin: 0 auto; }

/* Task bar */
.task-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.75rem;
  padding: 0.65rem 0.9rem;
  background: var(--bg-surface);
  border: 1px solid var(--border-dim);
  border-radius: var(--radius-md);
  position: sticky;
  top: 84px;
  z-index: 5;
}

.task-bar__left { display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap; }
.task-bar__right { display: flex; align-items: center; gap: 0.4rem; flex-wrap: wrap; }

.task-bar__type {
  font-size: 0.7rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em;
  padding: 0.2rem 0.5rem; border-radius: 6px;
}
.task-bar__type--support_agent { background: rgba(37, 99, 235, 0.12); color: #7fbbff; }
.task-bar__type--web_research { background: rgba(255, 138, 76, 0.12); color: #ffb88a; }
.task-bar__type--demo { background: rgba(34, 197, 94, 0.12); color: #6ee7a0; }

.task-bar__meta { font-size: 0.78rem; color: var(--text-secondary); }
.task-bar__stream { font-size: 0.72rem; color: var(--text-muted); }

/* Main layout */
.board-layout {
  display: grid;
  grid-template-columns: 1fr 400px;
  gap: 1rem;
  align-items: start;
}

.board-main { min-width: 0; }
.board-side { position: sticky; top: 140px; }

/* Developer panel */
.dev-panel { display: grid; gap: 0.85rem; }

.dev-header { display: flex; align-items: center; color: var(--text-primary); font-size: 0.92rem; font-weight: 600; gap: 0.5rem; }
.dev-header__left { display: flex; align-items: center; gap: 0.4rem; }
.dev-icon { font-size: 1rem; }

.dev-grid { display: grid; grid-template-columns: minmax(0, 1.05fr) minmax(280px, 0.95fr); gap: 0.85rem; }
.dev-col { display: grid; gap: 0.4rem; }
.dev-section-label { font-size: 0.72rem; font-weight: 600; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.08em; padding: 0 0.15rem; }

.dev-raw { margin-top: 0.5rem; }
.dev-raw-summary { cursor: pointer; font-size: 0.82rem; color: var(--text-secondary); padding: 0.35rem 0; }

@media (max-width: 1100px) {
  .board-layout { grid-template-columns: 1fr; }
  .board-side { position: static; }
  .dev-grid { grid-template-columns: 1fr; }
}
</style>
