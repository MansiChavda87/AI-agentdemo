<template>
  <div class="dev-details">
    <div class="dev-tabs">
      <button v-for="tab in tabs" :key="tab" class="dev-tab" :class="{ active: activeTab === tab }" @click="activeTab = tab">{{ tab }}</button>
    </div>

    <div v-if="activeTab === 'State'" class="dev-content">
      <pre class="code-block">{{ JSON.stringify(stateDetails, null, 2) || 'No state data.' }}</pre>
    </div>

    <div v-else-if="activeTab === 'Plan'" class="dev-content">
      <div class="dev-field"><span class="dev-label">Goal</span><p>{{ plan?.goal || 'n/a' }}</p></div>
      <div class="dev-field"><span class="dev-label">Scope</span><p>{{ plan?.scope || 'n/a' }}</p></div>
      <div class="dev-field"><span class="dev-label">Risks</span><p>{{ plan?.risks || 'n/a' }}</p></div>
      <div class="dev-field"><span class="dev-label">Verification</span><p>{{ plan?.verification || 'n/a' }}</p></div>
      <div class="dev-field"><span class="dev-label">Stop</span><p>{{ plan?.stop_condition || 'n/a' }}</p></div>
    </div>

    <div v-else-if="activeTab === 'Checks'" class="dev-content">
      <div v-for="failure in stateDetails?.failures || []" :key="failure.criterion" class="dev-check">
        <div class="dev-check__title">{{ failure.criterion }}</div>
        <p class="dev-check__evidence">{{ failure.evidence }}</p>
        <p class="dev-check__fix">{{ failure.required_change }}</p>
      </div>
      <p v-if="!(stateDetails?.failures?.length)" class="text-muted" style="margin:0">All checks passing.</p>
    </div>

    <div v-else-if="activeTab === 'Files'" class="dev-content">
      <div v-for="file in files" :key="file.id" class="dev-file">
        <div class="dev-file__head">
          <strong>{{ file.file_path }}</strong>
          <span class="dev-file__action">{{ file.action }} · try {{ file.attempt_number }}</span>
        </div>
        <pre class="code-block">{{ file.content_after || file.content_before || 'empty' }}</pre>
      </div>
      <p v-if="!files.length" class="text-muted" style="margin:0">No files.</p>
    </div>

    <div v-else-if="activeTab === 'Evidence'" class="dev-content">
      <div v-for="item in evidence" :key="item" class="dev-evidence-item">
        <pre class="code-block">{{ item }}</pre>
      </div>
      <p v-if="!evidence.length" class="text-muted" style="margin:0">No evidence.</p>
    </div>

    <div v-else class="dev-content">
      <pre class="code-block">{{ finalOutput || 'No output yet.' }}</pre>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import type { TaskEvent, TaskFile, TaskPlan, TaskState } from '../../types'
defineProps<{ stateDetails: TaskState | null; plan: TaskPlan | null; files: TaskFile[]; evidence: string[]; events: TaskEvent[]; finalOutput?: string | null }>()

const tabs = ['Output', 'State', 'Plan', 'Checks', 'Files', 'Evidence']
const activeTab = ref('Output')
</script>

<style scoped>
.dev-details {
  background: var(--bg-surface);
  border: 1px solid var(--border-dim);
  border-radius: var(--radius-md);
  padding: 0.85rem;
  min-height: 100%;
}

.dev-tabs { display: flex; flex-wrap: wrap; gap: 0.3rem; margin-bottom: 0.7rem; }

.dev-tab {
  padding: 0.4rem 0.65rem;
  border: none;
  border-radius: 6px;
  background: rgba(19, 34, 53, 0.5);
  color: var(--text-secondary);
  font-size: 0.75rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.1s;
}
.dev-tab:hover { background: rgba(27, 51, 80, 0.6); }
.dev-tab.active { background: rgba(255, 138, 76, 0.1); color: #ffb88a; }

.dev-content { display: grid; gap: 0.55rem; }

.dev-field { font-size: 0.82rem; }
.dev-label { font-size: 0.7rem; font-weight: 600; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.06em; display: block; margin-bottom: 0.15rem; }
.dev-field p { margin: 0; color: var(--text-secondary); line-height: 1.5; }

.dev-check { padding: 0.55rem; border-radius: var(--radius-sm); background: rgba(8, 15, 24, 0.5); border: 1px solid rgba(34, 52, 73, 0.2); }
.dev-check__title { font-size: 0.82rem; font-weight: 600; }
.dev-check__evidence { font-size: 0.78rem; color: var(--text-secondary); margin: 0.2rem 0; }
.dev-check__fix { font-size: 0.75rem; color: var(--accent); margin: 0; }

.dev-file { display: grid; gap: 0.3rem; padding-bottom: 0.5rem; border-bottom: 1px solid rgba(28, 45, 65, 0.2); }
.dev-file__head { display: flex; justify-content: space-between; align-items: center; font-size: 0.82rem; }
.dev-file__action { font-size: 0.7rem; color: var(--text-muted); }

.dev-evidence-item { padding-bottom: 0.4rem; }
</style>
