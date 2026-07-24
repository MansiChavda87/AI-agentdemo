<template>
  <div class="timeline">
    <div v-for="event in events" :key="event.id" class="tl-item">
      <div class="tl-line">
        <div class="tl-dot" :class="'tl-dot--' + event.status"></div>
        <div class="tl-bar"></div>
      </div>
      <div class="tl-body">
        <div class="tl-top">
          <div class="tl-label">{{ eventLabel(event.event_type) }}</div>
          <StatusPill :status="event.status" />
        </div>
        <p class="tl-msg">{{ event.message }}</p>
        <details v-if="event.tool_name || event.evidence" class="tl-details">
          <summary class="tl-summary">details</summary>
          <div class="tl-detail-grid">
            <div v-if="event.stage"><span class="tl-detail-label">Stage</span><p>{{ event.stage }}</p></div>
            <div v-if="event.tool_name"><span class="tl-detail-label">Tool</span><p>{{ event.tool_name }}</p></div>
            <div v-if="event.tool_input"><span class="tl-detail-label">Input</span><p class="tl-truncate">{{ event.tool_input }}</p></div>
            <div v-if="event.observation"><span class="tl-detail-label">Obs</span><p class="tl-truncate">{{ event.observation }}</p></div>
            <div v-if="event.evidence"><span class="tl-detail-label">Evidence</span><p class="tl-truncate">{{ event.evidence }}</p></div>
          </div>
        </details>
      </div>
    </div>
    <p v-if="!events.length" class="tl-empty">No events recorded yet.</p>
  </div>
</template>

<script setup lang="ts">
import StatusPill from '../common/StatusPill.vue'
import type { TaskEvent } from '../../types'
defineProps<{ events: TaskEvent[] }>()
function eventLabel(value: string) { return value.replaceAll('_', ' ') }
</script>

<style scoped>
.timeline { display: grid; gap: 0; font-size: 0.82rem; }

.tl-item { display: grid; grid-template-columns: 20px 1fr; gap: 0.5rem; }

.tl-line { display: flex; flex-direction: column; align-items: center; }

.tl-dot {
  width: 8px; height: 8px;
  border-radius: 999px;
  margin-top: 0.4rem;
  flex-shrink: 0;
}
.tl-dot--passed, .tl-dot--completed { background: #4ade80; }
.tl-dot--running { background: #66d0ff; animation: pulse 1.5s infinite; }
.tl-dot--failed, .tl-dot--blocked { background: #f87171; }
.tl-dot--skipped { background: rgba(65, 80, 100, 0.5); }
.tl-dot--retrying { background: #fbbf24; }

@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.4; } }

.tl-bar {
  width: 1px;
  flex: 1;
  background: rgba(34, 52, 73, 0.25);
  min-height: 8px;
}

.tl-item:last-child .tl-bar { display: none; }

.tl-body {
  padding: 0.35rem 0 0.65rem;
  border-bottom: 1px solid rgba(28, 45, 65, 0.1);
}

.tl-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 0.5rem; }
.tl-label { font-weight: 600; font-size: 0.8rem; text-transform: capitalize; }
.tl-msg { margin: 0.15rem 0 0; font-size: 0.75rem; color: var(--text-secondary); line-height: 1.5; }

.tl-details { margin-top: 0.3rem; }
.tl-summary { cursor: pointer; font-size: 0.7rem; color: var(--text-muted); }
.tl-detail-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.35rem; margin-top: 0.35rem; padding: 0.4rem; background: rgba(8, 15, 24, 0.4); border-radius: 6px; }
.tl-detail-label { font-size: 0.65rem; font-weight: 600; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.06em; display: block; }
.tl-detail-grid p { margin: 0.1rem 0 0; font-size: 0.72rem; color: var(--text-secondary); }
.tl-truncate { max-height: 2.8em; overflow: hidden; text-overflow: ellipsis; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; }

.tl-empty { margin: 0.5rem 0; font-size: 0.78rem; color: var(--text-muted); }
</style>
