<template>
  <section class="answer-shell stack">
    <div class="answer-topbar">
      <div class="answer-heading">
        <p class="eyebrow">Live agent result</p>
        <h2>{{ task.title }}</h2>
        <p class="answer-intro">{{ intro }}</p>
      </div>
      <StatusPill :status="task.status" />
    </div>

    <div v-if="sourceCards.length" class="source-strip">
      <article v-for="card in sourceCards" :key="`${card.title}-${card.source}`" class="source-card">
        <div class="source-card__glow"></div>
        <p class="source-card__domain">{{ domainLabel(card.source) }}</p>
        <strong>{{ card.title }}</strong>
        <span>{{ shortEvidence(card.evidence) }}</span>
      </article>
    </div>

    <div class="assistant-bubble">
      <div class="assistant-bubble__meta">
        <span>{{ bubbleLabel }}</span>
        <span>Attempt {{ task.current_attempt }} of {{ task.max_attempts }}</span>
      </div>
      <p class="assistant-bubble__text">{{ currentAction }}</p>
    </div>

    <div v-if="liveSteps.length" class="progress-panel">
      <div class="progress-panel__header">
        <strong>What the agent is doing</strong>
        <span>{{ task.status === 'running' ? 'Live' : 'Latest steps' }}</span>
      </div>
      <div class="progress-list">
        <article v-for="step in liveSteps" :key="step.id" class="progress-item">
          <div class="progress-item__dot"></div>
          <div>
            <strong>{{ step.label }}</strong>
            <p>{{ step.message }}</p>
          </div>
        </article>
      </div>
    </div>

    <div v-if="parsed.findings.length" class="result-stack">
      <article v-for="finding in parsed.findings" :key="finding.rank" class="result-card">
        <div class="result-rank">{{ finding.rank }}</div>
        <div class="result-body">
          <h3>{{ finding.title }}</h3>
          <div class="result-meta">
            <span>{{ domainLabel(finding.source) }}</span>
            <a :href="finding.source" target="_blank" rel="noreferrer">Open source</a>
          </div>
          <p>{{ finding.evidence }}</p>
        </div>
      </article>
    </div>

    <article v-else class="assistant-response">
      <pre class="answer-fallback">{{ finalOutput || 'The final answer will appear here when the run finishes.' }}</pre>
    </article>

    <article v-if="parsed.sources.length" class="sources-panel">
      <h3>Sources</h3>
      <ul>
        <li v-for="source in parsed.sources" :key="source.url">
          <a :href="source.url" target="_blank" rel="noreferrer">{{ source.title }}</a>
          <span>{{ domainLabel(source.url) }}</span>
        </li>
      </ul>
    </article>
  </section>
</template>

<script setup lang="ts">
import { computed } from 'vue'

import type { Task, TaskEvent } from '../../types'
import StatusPill from '../common/StatusPill.vue'

type Finding = {
  rank: number
  title: string
  source: string
  evidence: string
}

type ParsedOutput = {
  query: string
  findings: Finding[]
  sources: Array<{ title: string; url: string }>
}

const props = defineProps<{
  task: Task
  events: TaskEvent[]
  finalOutput?: string | null
  currentAction: string
}>()

const parsed = computed(() => parseResearchOutput(props.finalOutput))
const sourceCards = computed(() => parsed.value.findings.slice(0, 3))

const intro = computed(() => {
  if (parsed.value.findings.length) {
    return `I searched live sources and organized the strongest matches for "${parsed.value.query || props.task.request}".`
  }
  if (props.task.status === 'running') {
    return 'The agent is gathering sources, reading pages, and shaping the final answer.'
  }
  return 'The final answer will appear here in a cleaner user-facing format.'
})

const bubbleLabel = computed(() => {
  if (props.task.status === 'completed') return 'Final answer ready'
  if (props.task.status === 'blocked') return 'Run blocked'
  if (props.task.status === 'waiting_for_human') return 'Waiting for approval'
  return 'Agent update'
})

const liveSteps = computed(() =>
  props.events
    .filter((event) =>
      [
        'task_started',
        'stage_started',
        'tool_started',
        'tool_finished',
        'evaluation_passed',
        'evaluation_failed',
        'review_passed',
        'retry_started',
        'task_completed',
        'task_blocked',
      ].includes(event.event_type),
    )
    .slice(-6)
    .map((event) => ({
      id: event.id,
      label: event.event_type.replaceAll('_', ' '),
      message: event.message,
    })),
)

function shortEvidence(value: string) {
  return value.length > 88 ? `${value.slice(0, 88)}...` : value
}

function domainLabel(url: string) {
  try {
    return new URL(url).hostname.replace(/^www\./, '')
  } catch {
    return url
  }
}

function parseResearchOutput(content?: string | null): ParsedOutput {
  if (!content) return { query: '', findings: [], sources: [] }

  const lines = content.split(/\r?\n/)
  const findings: Finding[] = []
  const sources: Array<{ title: string; url: string }> = []
  let query = ''
  let current: Finding | null = null
  let inSources = false

  for (const rawLine of lines) {
    const line = rawLine.trim()
    if (!line) continue

    if (line.startsWith('Query: ')) {
      query = line.replace('Query: ', '').trim()
      continue
    }

    if (line === '## Sources') {
      inSources = true
      if (current) {
        findings.push(current)
        current = null
      }
      continue
    }

    if (inSources && line.startsWith('- ')) {
      const sourceMatch = line.match(/^- (.+?) - (https?:\/\/.+)$/)
      if (sourceMatch) {
        sources.push({ title: sourceMatch[1].trim(), url: sourceMatch[2].trim() })
      }
      continue
    }

    const findingMatch = line.match(/^(\d+)\.\s+\*\*(.+)\*\*$/)
    if (findingMatch) {
      if (current) findings.push(current)
      current = {
        rank: Number(findingMatch[1]),
        title: findingMatch[2].trim(),
        source: '',
        evidence: '',
      }
      continue
    }

    if (current && line.startsWith('- Source:')) {
      current.source = line.replace('- Source:', '').trim()
      continue
    }

    if (current && line.startsWith('- Evidence:')) {
      current.evidence = line.replace('- Evidence:', '').trim()
    }
  }

  if (current) findings.push(current)

  return { query, findings, sources }
}
</script>

<style scoped>
.answer-shell {
  gap: 1.25rem;
}

.answer-topbar {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  align-items: flex-start;
}

.answer-heading h2 {
  margin: 0.15rem 0 0.6rem;
  font-size: clamp(2rem, 4vw, 3.5rem);
  line-height: 1.06;
}

.eyebrow {
  margin: 0;
  color: #8fb4d8;
  font-size: 0.82rem;
  text-transform: uppercase;
  letter-spacing: 0.12em;
}

.answer-intro {
  margin: 0;
  max-width: 72ch;
  color: #b5c8db;
  font-size: 1.03rem;
  line-height: 1.75;
}

.source-strip {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.9rem;
}

.source-card {
  position: relative;
  overflow: hidden;
  min-height: 180px;
  padding: 1rem;
  border-radius: 24px;
  background:
    linear-gradient(160deg, rgba(255, 173, 96, 0.18), rgba(60, 132, 206, 0.12)),
    linear-gradient(180deg, rgba(17, 29, 42, 0.96), rgba(11, 22, 34, 0.96));
  border: 1px solid #203246;
  display: grid;
  align-content: end;
  gap: 0.55rem;
}

.source-card__glow {
  position: absolute;
  inset: -20% auto auto 50%;
  width: 160px;
  height: 160px;
  transform: translateX(-50%);
  border-radius: 999px;
  background: radial-gradient(circle, rgba(255, 166, 87, 0.34), transparent 70%);
  pointer-events: none;
}

.source-card__domain {
  margin: 0;
  color: #92c6ff;
  font-size: 0.82rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

.source-card strong,
.source-card span {
  position: relative;
  z-index: 1;
}

.source-card span {
  color: #c8d8e8;
  line-height: 1.55;
}

.assistant-bubble,
.progress-panel,
.result-card,
.sources-panel,
.assistant-response {
  background: rgba(14, 24, 36, 0.92);
  border: 1px solid #1c2d41;
  border-radius: 24px;
}

.assistant-bubble,
.progress-panel,
.sources-panel,
.assistant-response {
  padding: 1rem 1.1rem;
}

.assistant-bubble__meta {
  display: flex;
  justify-content: space-between;
  gap: 0.75rem;
  color: #8fb4d8;
  font-size: 0.88rem;
}

.assistant-bubble__text {
  margin: 0.75rem 0 0;
  font-size: 1.05rem;
  line-height: 1.7;
}

.progress-panel__header {
  display: flex;
  justify-content: space-between;
  gap: 0.75rem;
  margin-bottom: 1rem;
}

.progress-panel__header span {
  color: #8fb4d8;
  font-size: 0.88rem;
}

.progress-list {
  display: grid;
  gap: 0.8rem;
}

.progress-item {
  display: grid;
  grid-template-columns: 14px 1fr;
  gap: 0.85rem;
  align-items: start;
}

.progress-item__dot {
  width: 10px;
  height: 10px;
  margin-top: 0.35rem;
  border-radius: 999px;
  background: linear-gradient(180deg, #66d0ff, #1f7fff);
  box-shadow: 0 0 0 4px rgba(55, 129, 213, 0.14);
}

.progress-item p {
  margin: 0.2rem 0 0;
  color: #afc4d8;
  line-height: 1.6;
}

.result-stack {
  display: grid;
  gap: 1rem;
}

.result-card {
  padding: 1.25rem;
  display: grid;
  grid-template-columns: 58px 1fr;
  gap: 1rem;
}

.result-rank {
  width: 58px;
  height: 58px;
  border-radius: 18px;
  background: linear-gradient(180deg, rgba(255, 145, 84, 0.28), rgba(37, 88, 155, 0.28));
  display: grid;
  place-items: center;
  font-size: 1.35rem;
  font-weight: 700;
}

.result-body h3 {
  margin: 0 0 0.6rem;
  font-size: 1.32rem;
  line-height: 1.35;
}

.result-meta {
  display: flex;
  gap: 0.9rem;
  flex-wrap: wrap;
  margin-bottom: 0.75rem;
  color: #8fb4d8;
  font-size: 0.92rem;
}

.result-meta a {
  color: #ffd4a0;
}

.result-body p {
  margin: 0;
  color: #d7e3ef;
  line-height: 1.8;
}

.sources-panel h3 {
  margin-top: 0;
}

.sources-panel ul {
  display: grid;
  gap: 0.8rem;
  padding: 0;
  margin: 0;
  list-style: none;
}

.sources-panel li {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  align-items: center;
  padding: 0.8rem 0.9rem;
  border-radius: 16px;
  background: rgba(9, 17, 26, 0.82);
}

.sources-panel span {
  color: #8fb4d8;
  font-size: 0.9rem;
}

.answer-fallback {
  margin: 0;
  white-space: pre-wrap;
  line-height: 1.7;
  font-family: inherit;
}

@media (max-width: 960px) {
  .source-strip {
    grid-template-columns: 1fr;
  }

  .answer-topbar,
  .assistant-bubble__meta,
  .progress-panel__header,
  .sources-panel li {
    display: grid;
    grid-template-columns: 1fr;
  }

  .result-card {
    grid-template-columns: 1fr;
  }
}
</style>
