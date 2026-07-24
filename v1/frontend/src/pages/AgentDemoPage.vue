<template>
  <section class="stack">
    <div class="panel stack">
      <h1>Agent Loop Demo</h1>
      <p>
        This safe simulation shows an agent reading a task, acting, observing the result, and choosing the next action until the
        acceptance check passes.
      </p>
    </div>

    <ErrorState v-if="errorMessage" :message="errorMessage" />
    <AgentStepList :steps="steps" :is-running="isRunning" @start="startDemo" />
  </section>
</template>

<script setup lang="ts">
import { ref } from 'vue'

import AgentStepList from '../components/agent/AgentStepList.vue'
import ErrorState from '../components/common/ErrorState.vue'
import type { AgentEvent } from '../types'

const steps = ref<AgentEvent[]>([
  { step: 'Read task', state: 'pending', message: 'Waiting to start the simulated workflow.' },
  { step: 'Inspect repository', state: 'pending', message: 'Pending' },
  { step: 'Run tests', state: 'pending', message: 'Pending' },
  { step: 'Observe failure', state: 'pending', message: 'Pending' },
  { step: 'Analyse error', state: 'pending', message: 'Pending' },
  { step: 'Apply simulated repair', state: 'pending', message: 'Pending' },
  { step: 'Rerun tests', state: 'pending', message: 'Pending' },
  { step: 'Acceptance check', state: 'pending', message: 'Pending' },
])
const isRunning = ref(false)
const errorMessage = ref('')

function startDemo() {
  if (isRunning.value) {
    return
  }

  errorMessage.value = ''
  isRunning.value = true
  steps.value = steps.value.map((step) => ({ ...step, state: 'pending', message: 'Pending' }))

  const baseUrl = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api'
  const source = new EventSource(`${baseUrl}/agent-demo/stream`)

  source.onmessage = (event) => {
    const payload: AgentEvent = JSON.parse(event.data)
    const index = steps.value.findIndex((step) => step.step === payload.step)
    if (index >= 0) {
      steps.value[index] = payload
    } else {
      steps.value.push(payload)
    }
    if (payload.step === 'Acceptance check' && payload.state === 'completed') {
      isRunning.value = false
      source.close()
    }
  }

  source.onerror = () => {
    errorMessage.value = 'We could not start the demo stream right now.'
    isRunning.value = false
    source.close()
  }
}
</script>
