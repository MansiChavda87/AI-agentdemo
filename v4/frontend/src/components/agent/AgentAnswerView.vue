<template>
  <section class="response-section">
    <!-- Header -->
    <div class="response-header">
      <div class="response-header__left">
        <div class="response-icon">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/></svg>
        </div>
        <div>
          <div class="response-title">{{ task.title }}</div>
          <div class="response-meta">
            <StatusPill :status="task.status" />
            <span>{{ task.task_type === 'support_agent' ? 'Support' : task.task_type === 'web_research' ? 'Research' : 'Demo' }}</span>
            <span v-if="task.current_attempt">Attempt {{ task.current_attempt }}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- SUPPORT AGENT ANSWER (formatted) -->
    <div v-if="supportAnswer" class="answer-card answer-card--support">
      <div class="answer-card__head">
        <div class="answer-avatar answer-avatar--ai">AI</div>
        <div>
          <div class="answer-agent">Support Agent</div>
          <div class="answer-status">Response</div>
        </div>
      </div>
      <div class="answer-card__body">
        <p class="answer-text">{{ supportAnswer.answer }}</p>

        <div v-if="supportAnswer.order_status" class="answer-badge-row">
          <span class="order-badge" :class="'order-badge--' + supportAnswer.order_status">
            {{ supportAnswer.order_status }}
          </span>
        </div>

        <div v-if="supportAnswer.needs_human" class="answer-alert">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
          <span>This request needs human review</span>
        </div>

        <div v-if="supportAnswer.sources?.length" class="answer-sources">
          <div class="answer-sources__title">Sources</div>
          <div v-for="src in supportAnswer.sources" :key="src" class="answer-source">{{ src }}</div>
        </div>
      </div>
    </div>

    <!-- RESEARCH FINDINGS (ranked cards) -->
    <div v-else-if="parsed.findings.length" class="answer-card answer-card--research">
      <div class="answer-card__head">
        <div class="answer-avatar answer-avatar--ai">AI</div>
        <div>
          <div class="answer-agent">Research Agent</div>
          <div class="answer-status" v-if="parsed.query">"{{ parsed.query }}"</div>
        </div>
      </div>

      <div class="findings-list">
        <article v-for="finding in parsed.findings" :key="finding.rank" class="finding-card">
          <div class="finding-rank">{{ finding.rank }}</div>
          <div class="finding-body">
            <div class="finding-title">{{ finding.title }}</div>
            <div class="finding-meta">
              <span class="finding-source">{{ domainLabel(finding.source) }}</span>
              <a v-if="finding.source" :href="finding.source" target="_blank" class="finding-link">Open →</a>
            </div>
            <p class="finding-evidence">{{ finding.evidence }}</p>
          </div>
        </article>
      </div>

      <div v-if="parsed.sources.length" class="answer-sources">
        <div class="answer-sources__title">All Sources</div>
        <div v-for="src in parsed.sources" :key="src.url" class="answer-source">
          <a :href="src.url" target="_blank">{{ src.title }}</a>
        </div>
      </div>
    </div>

    <!-- LIVE PROGRESS -->
    <div v-if="liveSteps.length" class="progress-card">
      <div class="progress-card__head">
        <div class="progress-dot"></div>
        <span>Activity</span>
        <span class="progress-badge">{{ task.status === 'running' ? 'Live' : 'Latest' }}</span>
      </div>
      <div class="progress-steps">
        <div v-for="step in liveSteps" :key="step.id" class="progress-step">
          <div class="step-dot"></div>
          <div class="step-body">
            <div class="step-label">{{ step.label }}</div>
            <div class="step-msg">{{ step.message }}</div>
          </div>
        </div>
      </div>
    </div>

    <!-- FALLBACK: raw output displayed nicely -->
    <div v-if="!supportAnswer && !parsed.findings.length" class="answer-card">
      <div class="answer-card__head">
        <div class="answer-avatar answer-avatar--ai">AI</div>
        <div>
          <div class="answer-agent">Assistant</div>
          <div class="answer-status" v-if="task.status === 'running'">Thinking...</div>
        </div>
      </div>
      <div class="answer-card__body">
        <p v-if="finalOutput" class="answer-text">{{ formatOutput(finalOutput) }}</p>
        <p v-else class="answer-placeholder">Waiting for the agent to respond...</p>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { Task, TaskEvent } from '../../types'
import StatusPill from '../common/StatusPill.vue'

type Finding = { rank: number; title: string; source: string; evidence: string }
type ParsedOutput = { query: string; findings: Finding[]; sources: Array<{ title: string; url: string }> }
type SupportAnswer = { answer: string; order_status?: string | null; needs_human?: boolean; reason?: string; sources?: string[] }

const props = defineProps<{ task: Task; events: TaskEvent[]; finalOutput?: string | null; currentAction: string }>()

function parseSupport(content?: string | null): SupportAnswer | null {
  if (!content) return null
  try {
    let parsed = JSON.parse(content)
    if (typeof parsed === 'string') parsed = JSON.parse(parsed)
    if (parsed && typeof parsed === 'object' && 'answer' in parsed) {
      return { answer: parsed.answer || '', order_status: parsed.order_status || null, needs_human: parsed.needs_human || false, reason: parsed.reason || '', sources: parsed.sources || [] }
    }
  } catch { /* not json */ }
  return null
}

const supportAnswer = computed(() => parseSupport(props.finalOutput))
const parsed = computed(() => parseResearch(props.finalOutput))
const liveSteps = computed(() => props.events.filter(e => ['task_started','stage_started','tool_started','tool_finished','evaluation_passed','evaluation_failed','review_passed','retry_started','task_completed','task_blocked'].includes(e.event_type)).slice(-5).map(e => ({ id: e.id, label: e.event_type.replaceAll('_', ' '), message: e.message })))

function domainLabel(url: string) { try { return new URL(url).hostname.replace(/^www\./, '') } catch { return url } }

function formatOutput(text: string): string {
  try {
    const parsed = JSON.parse(text)
    if (parsed && typeof parsed === 'object') { if (parsed.answer) return parsed.answer; return JSON.stringify(parsed, null, 2) }
  } catch {}
  return text
}

function parseResearch(content?: string | null): ParsedOutput {
  if (!content) return { query: '', findings: [], sources: [] }
  const lines = content.split(/\r?\n/)
  const findings: Finding[] = []; const sources: Array<{ title: string; url: string }> = []
  let query = ''; let current: Finding | null = null; let inSources = false
  for (const raw of lines) {
    const line = raw.trim()
    if (!line) continue
    if (line.startsWith('Query: ')) { query = line.replace('Query: ', '').trim(); continue }
    if (line === '## Sources') { inSources = true; if (current) { findings.push(current); current = null }; continue }
    if (inSources && line.startsWith('- ')) { const m = line.match(/^- (.+?) - (https?:\/\/.+)$/); if (m) sources.push({ title: m[1].trim(), url: m[2].trim() }); continue }
    const m = line.match(/^(\d+)\.\s+\*\*(.+)\*\*$/)
    if (m) { if (current) findings.push(current); current = { rank: Number(m[1]), title: m[2].trim(), source: '', evidence: '' }; continue }
    if (current && line.startsWith('- Source:')) { current.source = line.replace('- Source:', '').trim(); continue }
    if (current && line.startsWith('- Evidence:')) { current.evidence = line.replace('- Evidence:', '').trim() }
  }
  if (current) findings.push(current)
  return { query, findings, sources }
}
</script>

<style scoped>
.response-section { display: grid; gap: 0.85rem; }

.response-header { display: flex; justify-content: space-between; align-items: flex-start; }
.response-header__left { display: flex; align-items: center; gap: 0.7rem; }

.response-icon {
  width: 36px; height: 36px;
  border-radius: var(--radius-sm);
  background: rgba(255, 138, 76, 0.1);
  color: var(--accent);
  display: grid; place-items: center;
  flex-shrink: 0;
}

.response-title { font-size: 1.15rem; font-weight: 700; line-height: 1.2; letter-spacing: -0.01em; }
.response-meta { display: flex; gap: 0.5rem; align-items: center; margin-top: 0.25rem; font-size: 0.78rem; color: var(--text-secondary); }

/* Card styles */
.answer-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-dim);
  border-radius: var(--radius-lg);
  overflow: hidden;
}

.answer-card__head {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.85rem 1.1rem;
  border-bottom: 1px solid rgba(28, 45, 65, 0.3);
  background: rgba(10, 18, 28, 0.5);
}

.answer-avatar {
  width: 32px; height: 32px;
  border-radius: 8px;
  display: grid; place-items: center;
  font-size: 0.65rem; font-weight: 700;
  flex-shrink: 0;
}
.answer-avatar--ai { background: var(--accent-gradient); color: #fff; }

.answer-agent { font-size: 0.88rem; font-weight: 600; }
.answer-status { font-size: 0.74rem; color: var(--text-muted); margin-top: 1px; }

.answer-card__body { padding: 0.9rem 1.1rem 1.1rem; }

.answer-text {
  margin: 0;
  font-size: 0.95rem;
  line-height: 1.7;
  white-space: pre-wrap;
  color: var(--text-primary);
}

.answer-placeholder { margin: 0; color: var(--text-muted); font-size: 0.9rem; }

/* Badge row */
.answer-badge-row { margin-top: 0.7rem; }

.order-badge {
  display: inline-flex;
  padding: 0.2rem 0.65rem;
  border-radius: 999px;
  font-size: 0.72rem;
  font-weight: 600;
  text-transform: capitalize;
  letter-spacing: 0.02em;
}
.order-badge--shipped { background: rgba(37, 99, 235, 0.15); color: #7fbbff; }
.order-badge--delivered { background: rgba(34, 197, 94, 0.15); color: #6ee7a0; }
.order-badge--processing { background: rgba(234, 179, 8, 0.15); color: #facc15; }
.order-badge--refunded { background: rgba(239, 68, 68, 0.15); color: #fca5a5; }
.order-badge--delayed { background: rgba(249, 115, 22, 0.15); color: #fdba74; }

/* Alert */
.answer-alert {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  margin-top: 0.6rem;
  padding: 0.5rem 0.7rem;
  border-radius: var(--radius-sm);
  background: rgba(251, 191, 36, 0.08);
  color: #fbbf24;
  font-size: 0.82rem;
}
.answer-alert svg { flex-shrink: 0; }

/* Sources */
.answer-sources { margin-top: 0.75rem; }
.answer-sources__title { font-size: 0.78rem; font-weight: 600; color: var(--text-secondary); margin-bottom: 0.35rem; text-transform: uppercase; letter-spacing: 0.06em; }
.answer-source { font-size: 0.82rem; padding: 0.25rem 0; word-break: break-all; }
.answer-source a { color: #7fbbff; }
.answer-source a:hover { text-decoration: underline; }

/* Research findings */
.findings-list { display: grid; gap: 0.65rem; padding: 0.85rem 1.1rem; }

.finding-card {
  display: grid;
  grid-template-columns: 40px 1fr;
  gap: 0.75rem;
  padding: 0.85rem;
  border-radius: var(--radius-md);
  background: rgba(8, 15, 24, 0.6);
  border: 1px solid rgba(34, 52, 73, 0.25);
}

.finding-rank {
  width: 40px; height: 40px;
  border-radius: var(--radius-sm);
  background: linear-gradient(135deg, rgba(255, 145, 84, 0.2), rgba(37, 88, 155, 0.2));
  display: grid; place-items: center;
  font-size: 1rem; font-weight: 700;
}

.finding-title { font-size: 0.95rem; font-weight: 600; line-height: 1.3; margin-bottom: 0.25rem; }
.finding-meta { display: flex; gap: 0.6rem; align-items: center; margin-bottom: 0.35rem; }
.finding-source { font-size: 0.75rem; color: var(--text-muted); }
.finding-link { font-size: 0.75rem; color: var(--accent); }
.finding-evidence { margin: 0; font-size: 0.85rem; color: var(--text-secondary); line-height: 1.6; }

/* Progress */
.progress-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-dim);
  border-radius: var(--radius-md);
  padding: 0.85rem 1rem;
}

.progress-card__head {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  margin-bottom: 0.65rem;
  font-size: 0.82rem;
  font-weight: 600;
}

.progress-dot {
  width: 8px; height: 8px;
  border-radius: 999px;
  background: #66d0ff;
  box-shadow: 0 0 0 3px rgba(55, 129, 213, 0.15);
}

.progress-badge {
  margin-left: auto;
  font-size: 0.7rem;
  font-weight: 500;
  color: var(--text-muted);
  background: rgba(15, 27, 42, 0.6);
  padding: 0.15rem 0.5rem;
  border-radius: 999px;
}

.progress-steps { display: grid; gap: 0.5rem; }
.progress-step { display: grid; grid-template-columns: 6px 1fr; gap: 0.6rem; align-items: start; }
.step-dot { width: 6px; height: 6px; margin-top: 0.4rem; border-radius: 999px; background: rgba(102, 208, 255, 0.5); }
.step-label { font-size: 0.8rem; font-weight: 600; color: var(--text-primary); text-transform: capitalize; }
.step-msg { font-size: 0.78rem; color: var(--text-secondary); margin-top: 1px; line-height: 1.5; }
</style>
