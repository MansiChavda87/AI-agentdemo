<template>
  <section class="answer-shell stack">
    <div class="answer-topbar">
      <div class="answer-heading">
        <p class="eyebrow">Agent Result</p>
        <h2>{{ task.title }}</h2>
        <p class="answer-intro">{{ intro }}</p>
      </div>
      <StatusPill :status="task.status" />
    </div>

    <!-- Support Agent Output -->
    <div v-if="supportAnswer" class="support-answer">
      <div class="chat-avatar chat-avatar--system">AI</div>
      <div class="support-answer__bubble">
        <p class="support-answer__text">{{ supportAnswer.answer }}</p>
        <div v-if="supportAnswer.order_status" class="support-badge" :class="'support-badge--' + supportAnswer.order_status">
          {{ supportAnswer.order_status }}
        </div>
        <div v-if="supportAnswer.needs_human" class="support-escalation">
          ⚠ This request needs human review
        </div>
        <div v-if="supportAnswer.sources && supportAnswer.sources.length" class="support-sources">
          <strong>Sources:</strong>
          <div v-for="src in supportAnswer.sources" :key="src" class="support-source-item">{{ src }}</div>
        </div>
      </div>
    </div>

    <!-- Research Source Cards -->
    <div v-else-if="sourceCards.length" class="source-strip">
      <article v-for="card in sourceCards" :key="`${card.title}-${card.source}`" class="source-card">
        <div class="source-card__glow"></div>
        <p class="source-card__domain">{{ domainLabel(card.source) }}</p>
        <strong>{{ card.title }}</strong>
        <span>{{ shortEvidence(card.evidence) }}</span>
      </article>
    </div>

    <!-- Agent live step -->
    <div class="assistant-bubble">
      <div class="assistant-bubble__meta">
        <span>{{ bubbleLabel }}</span>
        <span v-if="task.current_attempt">Attempt {{ task.current_attempt }} of {{ task.max_attempts }}</span>
      </div>
      <p class="assistant-bubble__text">{{ currentAction }}</p>
    </div>

    <!-- Live progress steps -->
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

    <!-- Research findings (ranked) -->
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

    <!-- Fallback: raw output shown nicely -->
    <article v-if="!supportAnswer && !parsed.findings.length && finalOutput" class="assistant-response">
      <div class="fallback-header">
        <div class="chat-avatar chat-avatar--system">AI</div>
        <span>Assistant</span>
      </div>
      <pre class="fallback-text">{{ formatFinalOutput(finalOutput) }}</pre>
    </article>
    <article v-else-if="!supportAnswer && !parsed.findings.length && !finalOutput" class="assistant-response">
      <div class="fallback-header">
        <div class="chat-avatar chat-avatar--system">AI</div>
        <span>Assistant</span>
      </div>
      <p class="fallback-placeholder">The final answer will appear here when the run finishes.</p>
    </article>

    <!-- Sources -->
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

type SupportAnswer = {
  answer: string
  order_status?: string | null
  needs_human?: boolean
  reason?: string
  sources?: string[]
}

const props = defineProps<{
  task: Task
  events: TaskEvent[]
  finalOutput?: string | null
  currentAction: string
}>()

const parsed = computed(() => parseResearchOutput(props.finalOutput))
const supportAnswer = computed(() => parseSupportOutput(props.finalOutput))
const sourceCards = computed(() => parsed.value.findings.slice(0, 3))

const intro = computed(() => {
  if (supportAnswer.value) {
    return 'The support agent analyzed the request and provided an answer below.'
  }
  if (parsed.value.findings.length) {
    return `Searched live sources and organized the strongest matches for "${parsed.value.query || props.task.request}".`
  }
  if (props.task.status === 'running') {
    return 'The agent is gathering sources, reading pages, and shaping the final answer.'
  }
  return 'The final answer will appear here in a cleaner format.'
})

const bubbleLabel = computed(() => {
  if (props.task.status === 'completed') return 'Completed'
  if (props.task.status === 'blocked') return 'Blocked'
  if (props.task.status === 'waiting_for_human') return 'Awaiting review'
  return 'In progress'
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

function parseSupportOutput(content?: string | null): SupportAnswer | null {
  if (!content) return null
  try {
    const parsed = JSON.parse(content)
    if (parsed && typeof parsed === 'object' && 'answer' in parsed) {
      return {
        answer: parsed.answer || '',
        order_status: parsed.order_status || null,
        needs_human: parsed.needs_human || false,
        reason: parsed.reason || '',
        sources: parsed.sources || [],
      }
    }
    // Handle nested JSON (support decision inside final_output)
    const nested = JSON.parse(parsed)
    if (nested && typeof nested === 'object' && 'answer' in nested) {
      return {
        answer: nested.answer || '',
        order_status: nested.order_status || null,
        needs_human: nested.needs_human || false,
        reason: nested.reason || '',
        sources: nested.sources || [],
      }
    }
  } catch {
    // Not JSON — show as text
  }
  return null
}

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

function formatFinalOutput(output: string): string {
  try {
    const parsed = JSON.parse(output)
    if (parsed && typeof parsed === 'object') {
      // If it looks like a support decision, show the answer field
      if (parsed.answer) return parsed.answer
      // Otherwise pretty-print
      return JSON.stringify(parsed, null, 2)
    }
  } catch {
    // Not JSON, show as-is
  }
  return output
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
  gap: 1.1rem;
}

.answer-topbar {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  align-items: flex-start;
}

.answer-heading h2 {
  margin: 0.15rem 0 0.6rem;
  font-size: clamp(1.6rem, 3vw, 2.6rem);
  line-height: 1.08;
}

.eyebrow {
  margin: 0;
  color: #8fb4d8;
  font-size: 0.78rem;
  text-transform: uppercase;
  letter-spacing: 0.12em;
}

.answer-intro {
  margin: 0;
  max-width: 72ch;
  color: #b5c8db;
  font-size: 0.96rem;
  line-height: 1.7;
}

/* Support Agent Answer */
.support-answer {
  display: flex;
  gap: 0.85rem;
  align-items: flex-start;
  background: rgba(14, 24, 36, 0.92);
  border: 1px solid #1c2d41;
  border-radius: 24px;
  padding: 1.2rem 1.3rem;
}

.chat-avatar {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  display: grid;
  place-items: center;
  font-size: 0.72rem;
  font-weight: 700;
  flex-shrink: 0;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.chat-avatar--system {
  background: linear-gradient(135deg, #ff8a4c, #ff6b4a);
  color: #fff;
}

.support-answer__bubble {
  flex: 1;
  min-width: 0;
}

.support-answer__text {
  margin: 0 0 0.6rem;
  font-size: 1.05rem;
  line-height: 1.7;
  white-space: pre-wrap;
}

.support-badge {
  display: inline-flex;
  padding: 0.25rem 0.7rem;
  border-radius: 999px;
  font-size: 0.78rem;
  font-weight: 600;
  text-transform: capitalize;
  margin-bottom: 0.6rem;
}

.support-badge--shipped { background: rgba(37, 99, 235, 0.2); color: #7fbbff; }
.support-badge--delivered { background: rgba(34, 197, 94, 0.2); color: #6ee7a0; }
.support-badge--processing { background: rgba(234, 179, 8, 0.2); color: #facc15; }
.support-badge--refunded { background: rgba(239, 68, 68, 0.2); color: #fca5a5; }
.support-badge--delayed { background: rgba(249, 115, 22, 0.2); color: #fdba74; }

.support-escalation {
  margin-bottom: 0.5rem;
  color: #fbbf24;
  font-size: 0.88rem;
}

.support-sources {
  margin-top: 0.5rem;
  font-size: 0.85rem;
  color: #8ba5c2;
}

.support-source-item {
  padding: 0.2rem 0;
  word-break: break-all;
}

/* Source cards */
.source-strip {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.85rem;
}

.source-card {
  position: relative;
  overflow: hidden;
  min-height: 160px;
  padding: 1rem;
  border-radius: 24px;
  background:
    linear-gradient(160deg, rgba(255, 173, 96, 0.18), rgba(60, 132, 206, 0.12)),
    linear-gradient(180deg, rgba(17, 29, 42, 0.96), rgba(11, 22, 34, 0.96));
  border: 1px solid #203246;
  display: grid;
  align-content: end;
  gap: 0.5rem;
}

.source-card__glow {
  position: absolute;
  inset: -20% auto auto 50%;
  width: 140px;
  height: 140px;
  transform: translateX(-50%);
  border-radius: 999px;
  background: radial-gradient(circle, rgba(255, 166, 87, 0.3), transparent 70%);
  pointer-events: none;
}

.source-card__domain {
  margin: 0;
  color: #92c6ff;
  font-size: 0.78rem;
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
  line-height: 1.5;
  font-size: 0.92rem;
}

/* Agent bubble */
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
  font-size: 0.85rem;
}

.assistant-bubble__text {
  margin: 0.6rem 0 0;
  font-size: 1rem;
  line-height: 1.65;
}

/* Progress panel */
.progress-panel__header {
  display: flex;
  justify-content: space-between;
  gap: 0.75rem;
  margin-bottom: 0.8rem;
}

.progress-panel__header span {
  color: #8fb4d8;
  font-size: 0.85rem;
}

.progress-list {
  display: grid;
  gap: 0.7rem;
}

.progress-item {
  display: grid;
  grid-template-columns: 12px 1fr;
  gap: 0.75rem;
  align-items: start;
}

.progress-item__dot {
  width: 8px;
  height: 8px;
  margin-top: 0.35rem;
  border-radius: 999px;
  background: linear-gradient(180deg, #66d0ff, #1f7fff);
  box-shadow: 0 0 0 3px rgba(55, 129, 213, 0.14);
}

.progress-item p {
  margin: 0.15rem 0 0;
  color: #afc4d8;
  line-height: 1.55;
  font-size: 0.92rem;
}

/* Research results */
.result-stack {
  display: grid;
  gap: 0.9rem;
}

.result-card {
  padding: 1.1rem;
  display: grid;
  grid-template-columns: 50px 1fr;
  gap: 0.9rem;
}

.result-rank {
  width: 50px;
  height: 50px;
  border-radius: 16px;
  background: linear-gradient(180deg, rgba(255, 145, 84, 0.28), rgba(37, 88, 155, 0.28));
  display: grid;
  place-items: center;
  font-size: 1.2rem;
  font-weight: 700;
}

.result-body h3 {
  margin: 0 0 0.4rem;
  font-size: 1.2rem;
  line-height: 1.3;
}

.result-meta {
  display: flex;
  gap: 0.75rem;
  flex-wrap: wrap;
  margin-bottom: 0.5rem;
  color: #8fb4d8;
  font-size: 0.88rem;
}

.result-meta a {
  color: #ffd4a0;
}

.result-body p {
  margin: 0;
  color: #d7e3ef;
  line-height: 1.7;
  font-size: 0.95rem;
}

/* Fallback raw output */
.fallback-header {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  margin-bottom: 0.6rem;
}

.fallback-header span {
  font-weight: 600;
  font-size: 0.92rem;
}

.fallback-text {
  margin: 0;
  white-space: pre-wrap;
  line-height: 1.7;
  font-family: inherit;
  font-size: 0.95rem;
}

.fallback-placeholder {
  margin: 0.5rem 0 0;
  color: #8ba5c2;
}

/* Sources */
.sources-panel {
  margin-top: 0.5rem;
}

.sources-panel h3 {
  margin: 0 0 0.6rem;
  font-size: 1.05rem;
}

.sources-panel ul {
  display: grid;
  gap: 0.6rem;
  padding: 0;
  margin: 0;
  list-style: none;
}

.sources-panel li {
  display: flex;
  justify-content: space-between;
  gap: 0.75rem;
  align-items: center;
  padding: 0.7rem 0.85rem;
  border-radius: 14px;
  background: rgba(9, 17, 26, 0.82);
  font-size: 0.92rem;
}

.sources-panel span {
  color: #8fb4d8;
  font-size: 0.85rem;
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
