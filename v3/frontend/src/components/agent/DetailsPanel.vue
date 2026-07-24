<template>
  <div class="panel-card details-panel">
    <div class="details-tabs">
      <button v-for="tab in tabs" :key="tab" class="tab-button" :class="{ active: activeTab === tab }" @click="activeTab = tab">
        {{ tab }}
      </button>
    </div>

    <div v-if="activeTab === 'State'" class="stack">
      <pre class="code-block">{{ JSON.stringify(stateDetails, null, 2) }}</pre>
    </div>

    <div v-else-if="activeTab === 'Plan'" class="stack">
      <p><strong>Goal</strong><br />{{ plan?.goal || 'No plan generated yet.' }}</p>
      <p><strong>Scope</strong><br />{{ plan?.scope || 'n/a' }}</p>
      <p><strong>Risks</strong><br />{{ plan?.risks || 'n/a' }}</p>
      <p><strong>Verification</strong><br />{{ plan?.verification || 'n/a' }}</p>
      <p><strong>Stop condition</strong><br />{{ plan?.stop_condition || 'n/a' }}</p>
    </div>

    <div v-else-if="activeTab === 'Checks'" class="stack">
      <article v-for="failure in stateDetails?.failures || []" :key="failure.criterion" class="subtle-card">
        <strong>{{ failure.criterion }}</strong>
        <p>{{ failure.evidence }}</p>
        <p class="text-muted">{{ failure.required_change }}</p>
      </article>
      <p v-if="!(stateDetails?.failures.length)">All visible checks are currently passing.</p>
    </div>

    <div v-else-if="activeTab === 'Files'" class="stack">
      <article v-for="file in files" :key="file.id" class="subtle-card">
        <strong>{{ file.file_path }}</strong>
        <p>{{ file.action }} · attempt {{ file.attempt_number }}</p>
        <pre class="code-block">{{ file.content_after || file.content_before }}</pre>
      </article>
    </div>

    <div v-else-if="activeTab === 'Evidence'" class="stack">
      <article v-for="item in evidence" :key="item" class="subtle-card">
        <pre class="code-block">{{ item }}</pre>
      </article>
    </div>

    <div v-else class="stack">
      <pre class="code-block">{{ finalOutput || 'Final generated content and blocker report appear here when available.' }}</pre>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'

import type { TaskEvent, TaskFile, TaskPlan, TaskState } from '../../types'

defineProps<{
  stateDetails: TaskState | null
  plan: TaskPlan | null
  files: TaskFile[]
  evidence: string[]
  events: TaskEvent[]
  finalOutput?: string | null
}>()

const tabs = ['State', 'Plan', 'Checks', 'Files', 'Evidence', 'Output']
const activeTab = ref('Output')
</script>
