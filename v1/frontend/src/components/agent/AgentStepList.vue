<template>
  <section class="panel stack">
    <div>
      <h2>Agent Loop Demo</h2>
      <p class="muted">Action → Observation → Decision → Next Action</p>
    </div>

    <div class="button-row">
      <button class="btn btn-primary" :disabled="isRunning" @click="$emit('start')">
        {{ isRunning ? 'Running Demo...' : 'Start Demo' }}
      </button>
    </div>

    <div class="stack">
      <article v-for="item in steps" :key="item.step" class="card stack">
        <div class="status" :class="`status-${item.state}`">
          <span class="status-dot"></span>
          <strong>{{ item.step }}</strong>
          <span>{{ item.state }}</span>
        </div>
        <p class="muted">{{ item.message }}</p>
      </article>
    </div>
  </section>
</template>

<script setup lang="ts">
import type { AgentEvent } from '../../types'

defineProps<{
  steps: AgentEvent[]
  isRunning: boolean
}>()

defineEmits<{
  start: []
}>()
</script>
