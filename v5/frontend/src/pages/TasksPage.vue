<template>
  <div class="tasks-page">
    <div class="tasks-header">
      <h1>Dark Factory</h1>
      <p>Structured tasks with autonomous build → evaluate → refine loops.</p>
    </div>

    <div class="task-form">
      <label>
        <span>Task Goal</span>
        <textarea v-model="goal" rows="3" placeholder="e.g., Research the top 5 AI trends in 2026 and provide a ranked summary with sources" />
      </label>
      <label>
        <span>Criteria (one per line)</span>
        <textarea v-model="criteriaText" rows="3" placeholder="Answer is complete&#10;Answer includes sources&#10;Answer is ranked" />
      </label>
      <div class="task-form-row">
        <label class="task-form-small">
          <span>Max Attempts</span>
          <input v-model.number="maxAttempts" type="number" min="1" max="10" />
        </label>
        <button class="btn-primary" :disabled="running || !goal.trim()" @click="runTask">
          {{ running ? 'Running...' : 'Run Task' }}
        </button>
      </div>
    </div>

    <div v-if="result" class="result-card">
      <div class="result-header">
        <span :class="result.passed ? 'badge-pass' : 'badge-fail'">{{ result.passed ? 'Passed' : 'Failed' }}</span>
        <span>Attempts: {{ result.total_attempts }}</span>
      </div>
      <div class="result-body">
        <div class="result-label">Final Output</div>
        <pre class="result-text">{{ result.final_output }}</pre>
      </div>
      <details v-if="result.attempts?.length > 1">
        <summary class="result-summary">View all {{ result.attempts.length }} attempts</summary>
        <div v-for="att in result.attempts" :key="att.attempt" class="attempt-card">
          <div class="attempt-head">
            <strong>Attempt {{ att.attempt }}</strong>
            <span :class="att.passed ? 'badge-pass' : 'badge-fail'">{{ att.passed ? 'Passed' : 'Failed' }}</span>
          </div>
          <div v-for="f in att.failures" :key="f.criterion" class="failure-item">
            <div class="failure-criterion">{{ f.criterion }}</div>
            <p class="failure-evidence">{{ f.evidence }}</p>
          </div>
        </div>
      </details>
    </div>

    <div v-if="error" class="error-msg">{{ error }}</div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { api } from '../api/client'

const goal = ref('')
const criteriaText = ref('')
const maxAttempts = ref(4)
const result = ref<any>(null)
const running = ref(false)
const error = ref('')

async function runTask() {
  running.value = true
  error.value = ''
  result.value = null
  try {
    const criteria = criteriaText.value.split('\n').map(s => s.trim()).filter(Boolean)
    result.value = await api.runTask(goal.value, criteria, maxAttempts.value)
  } catch (e: any) {
    error.value = e.message || 'Task failed'
  } finally {
    running.value = false
  }
}
</script>

<style scoped>
.tasks-page { padding: 1.25rem; display: grid; gap: 1rem; max-width: 800px; }
.tasks-header h1 { margin: 0; font-size: 1.3rem; }
.tasks-header p { margin: 0.2rem 0 0; font-size: 0.85rem; color: #8ba5c2; }

.task-form { display: grid; gap: 0.75rem; background: rgba(14, 22, 34, 0.92); border: 1px solid rgba(34, 52, 73, 0.3); border-radius: 16px; padding: 1rem; }
.task-form label { display: grid; gap: 0.25rem; }
.task-form label span { font-size: 0.78rem; font-weight: 600; color: #8ba5c2; }
.task-form textarea, .task-form input { font-size: 0.88rem; }
.task-form-row { display: flex; justify-content: space-between; align-items: end; gap: 0.75rem; }
.task-form-small { max-width: 120px; }

.result-card { background: rgba(14, 22, 34, 0.92); border: 1px solid rgba(34, 52, 73, 0.3); border-radius: 16px; padding: 1rem; display: grid; gap: 0.75rem; }
.result-header { display: flex; gap: 0.5rem; align-items: center; font-size: 0.85rem; }
.result-label { font-size: 0.72rem; font-weight: 600; color: #6f8aa8; text-transform: uppercase; letter-spacing: 0.06em; }
.result-text { margin: 0; white-space: pre-wrap; font-size: 0.9rem; line-height: 1.6; font-family: inherit; }
.result-summary { cursor: pointer; font-size: 0.82rem; color: #8ba5c2; }

.attempt-card { padding: 0.65rem; border: 1px solid rgba(34, 52, 73, 0.2); border-radius: 10px; margin-top: 0.4rem; }
.attempt-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.3rem; font-size: 0.82rem; }

.failure-item { padding: 0.35rem 0; }
.failure-criterion { font-size: 0.8rem; font-weight: 600; color: #f87171; }
.failure-evidence { margin: 0.1rem 0 0; font-size: 0.78rem; color: #8ba5c2; }

.badge-pass { font-size: 0.68rem; padding: 0.15rem 0.45rem; border-radius: 6px; background: rgba(34, 197, 94, 0.12); color: #6ee7a0; font-weight: 600; }
.badge-fail { font-size: 0.68rem; padding: 0.15rem 0.45rem; border-radius: 6px; background: rgba(239, 68, 68, 0.12); color: #fca5a5; font-weight: 600; }

.error-msg { color: #f87171; font-size: 0.85rem; }
</style>
