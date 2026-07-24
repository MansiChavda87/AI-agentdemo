<template>
  <form class="composer stack" @submit.prevent="submit">
    <div class="split-two">
      <label>
        <span>Task title</span>
        <input v-model="form.title" aria-label="Task title" required />
      </label>
      <label>
        <span>Workspace</span>
        <select v-model.number="form.workspace_id" aria-label="Workspace">
          <option v-for="workspace in workspaces" :key="workspace.id" :value="workspace.id">{{ workspace.name }}</option>
        </select>
      </label>
    </div>

    <label>
      <span>Task request</span>
      <textarea v-model="form.request" rows="7" aria-label="Task request" required />
    </label>

    <div class="split-four">
      <label>
        <span>Model</span>
        <input v-model="form.model_name" />
      </label>
      <label>
        <span>Maximum attempts</span>
        <input v-model.number="form.max_attempts" type="number" min="1" max="10" />
      </label>
      <label>
        <span>Execution mode</span>
        <select v-model="form.execution_mode">
          <option value="safe">Safe</option>
          <option value="bounded">Bounded</option>
        </select>
      </label>
      <label>
        <span>Human approval</span>
        <select v-model="form.requires_human_approval">
          <option :value="true">Required</option>
          <option :value="false">Not required</option>
        </select>
      </label>
    </div>

    <label>
      <span>Acceptance criteria</span>
      <textarea v-model="criteriaInput" rows="4" placeholder="One criterion per line" />
    </label>

    <div class="button-row">
      <button class="btn btn-primary" :disabled="loading" type="submit">Start Agent</button>
      <button class="btn btn-secondary" :disabled="loading" type="button" @click="$emit('plan', payload)">Create Plan</button>
      <button class="btn btn-secondary" :disabled="loading" type="button">Save Draft</button>
    </div>
  </form>
</template>

<script setup lang="ts">
import { computed, reactive } from 'vue'

import type { Workspace } from '../../types'

const props = defineProps<{
  workspaces: Workspace[]
  loading: boolean
}>()

const emit = defineEmits<{
  create: [payload: Record<string, unknown>]
  plan: [payload: Record<string, unknown>]
}>()

const form = reactive({
  title: 'Improve volume 1 summary',
  workspace_id: props.workspaces[0]?.id ?? 1,
  request:
    'Read source.md and create summary.md.\n\nThe summary must contain:\n- Overview\n- Key Concepts\n- Risks\n- Next Steps\n\nIt must contain at least 120 words.\nDo not modify source.md.\nStop after four attempts.',
  model_name: 'qwen3:8b',
  max_attempts: 4,
  execution_mode: 'safe',
  requires_human_approval: true,
})

const criteriaInput = computed({
  get: () =>
    [
      'summary.md contains ## Overview',
      'summary.md contains ## Key Concepts',
      'summary.md contains ## Risks',
      'summary.md contains ## Next Steps',
      'summary.md contains at least 120 words',
    ].join('\n'),
  set: () => undefined,
})

const payload = computed(() => ({
  ...form,
  acceptance_criteria: criteriaInput.value.split('\n').map((item) => item.trim()).filter(Boolean),
  task_type: 'volume_1_demo',
}))

function submit() {
  emit('create', payload.value)
}
</script>
