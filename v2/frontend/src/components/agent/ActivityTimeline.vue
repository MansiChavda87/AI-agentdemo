<template>
  <div class="stack">
    <article v-for="event in events" :key="event.id" class="timeline-card">
      <div class="timeline-top">
        <div>
          <strong>{{ eventLabel(event.event_type) }}</strong>
          <p class="timeline-message">{{ event.message }}</p>
        </div>
        <StatusPill :status="event.status" />
      </div>
      <details class="timeline-details">
        <summary>View details</summary>
        <div class="details-grid">
          <div><strong>Stage</strong><p>{{ event.stage }}</p></div>
          <div><strong>Tool</strong><p>{{ event.tool_name || 'n/a' }}</p></div>
          <div><strong>Input</strong><p>{{ event.tool_input || 'n/a' }}</p></div>
          <div><strong>Observation</strong><p>{{ event.observation || 'n/a' }}</p></div>
          <div><strong>Evidence</strong><p>{{ event.evidence || 'n/a' }}</p></div>
          <div><strong>Attempt</strong><p>{{ event.attempt_id || 'n/a' }}</p></div>
        </div>
      </details>
    </article>
  </div>
</template>

<script setup lang="ts">
import StatusPill from '../common/StatusPill.vue'
import type { TaskEvent } from '../../types'

defineProps<{ events: TaskEvent[] }>()

function eventLabel(value: string) {
  return value.replaceAll('_', ' ')
}
</script>
