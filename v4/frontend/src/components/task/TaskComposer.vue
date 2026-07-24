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
        <span>Task type</span>
        <select v-model="form.task_type">
          <option value="support_agent">Structured Support Agent</option>
          <option value="web_research">Web Research Agent</option>
          <option value="volume_1_demo">Volume 1 Demo</option>
        </select>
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
          <option :value="false">Not required</option>
          <option :value="true">Required</option>
        </select>
      </label>
    </div>

    <label>
      <span>Acceptance criteria</span>
      <textarea v-model="criteriaInput" rows="4" placeholder="One criterion per line" />
    </label>

    <label>
      <span>Agent search query or notes</span>
      <textarea v-model="form.notes" rows="3" :placeholder="notesPlaceholder" />
    </label>

    <p class="text-muted">
      `Workspace search` in the header only searches saved task history. In `v4`, the board can also run a structured
      support agent with safe tools, validated outputs, and saved guardrail evidence.
    </p>

    <div class="button-row">
      <button class="btn btn-primary" :disabled="loading" type="submit">Start Agent</button>
      <button class="btn btn-secondary" :disabled="loading" type="button" @click="$emit('plan', payload)">Create Plan</button>
      <button class="btn btn-secondary" :disabled="loading" type="button">Save Draft</button>
    </div>
  </form>
</template>

<script setup lang="ts">
import { computed, reactive, watch } from 'vue'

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
  title: 'Support decision for ORD-1001',
  workspace_id: props.workspaces[0]?.id ?? 1,
  request:
    'A customer asks: Where is ORD-1001 and does it qualify for a refund?',
  model_name: 'openai/gpt-4o-mini',
  task_type: 'support_agent',
  max_attempts: 3,
  execution_mode: 'safe',
  requires_human_approval: false,
  notes: 'Use faq.md and orders.json only. Save the final structured decision to evidence.json.',
})

const criteriaInput = computed({
  get: () =>
    form.task_type === 'support_agent'
      ? [
          'Approved FAQ must be read before answering',
          'Order lookup is required when an order ID is mentioned',
          'Unknown orders must not be invented',
          'Structured order status must stay inside the approved enum',
          'Evidence is saved to evidence.json',
        ].join('\n')
      : form.task_type === 'web_research'
        ? [
            'Final answer contains at least 5 ranked findings',
            'Final answer contains source citations',
            'Live search returned results',
          ].join('\n')
        : [
            'summary.md contains ## Overview',
            'summary.md contains ## Key Concepts',
            'summary.md contains ## Risks',
            'summary.md contains ## Next Steps',
            'summary.md contains at least 120 words',
          ].join('\n'),
  set: () => undefined,
})

const notesPlaceholder = computed(() =>
  form.task_type === 'support_agent'
    ? 'Example: Use faq.md and orders.json only. Save evidence.json after validation.'
    : 'Example: Best 5 Bollywood songs 2026 with ranked sources and citations',
)

const payload = computed(() => ({
  ...form,
  acceptance_criteria: criteriaInput.value.split('\n').map((item) => item.trim()).filter(Boolean),
}))

function submit() {
  emit('create', payload.value)
}

watch(
  () => form.task_type,
  (taskType) => {
    if (taskType === 'support_agent') {
      form.title = 'Support decision for ORD-1001'
      form.request = 'A customer asks: Where is ORD-1001 and does it qualify for a refund?'
      form.model_name = 'openai/gpt-4o-mini'
      form.max_attempts = 3
      form.notes = 'Use faq.md and orders.json only. Save the final structured decision to evidence.json.'
      form.requires_human_approval = false
      return
    }
    if (taskType === 'web_research') {
      form.title = 'Best 5 Bollywood songs'
      form.request = 'Give me best 5 songs from bollywood this year with ranked sources and citations.'
      form.model_name = 'qwen3:8b'
      form.max_attempts = 4
      form.notes = 'Best 5 Bollywood songs 2026'
      form.requires_human_approval = false
      return
    }
    form.title = 'Improve volume 1 summary'
    form.request = 'Read source.md and create summary.md with the required headings and a minimum of 120 words.'
    form.model_name = 'qwen3:8b'
    form.max_attempts = 4
    form.notes = 'Use source.md only and write summary.md.'
    form.requires_human_approval = true
  },
)
</script>
