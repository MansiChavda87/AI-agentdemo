<template>
  <div class="chat-page">
    <div class="chat-header">
      <div class="chat-header__left">
        <h1 v-if="store.currentConv" class="chat-title">{{ store.currentConv.title }}</h1>
        <h1 v-else class="chat-title">Chat</h1>
        <span class="chat-badge" :class="badgeClass">{{ modeLabel }}</span>
        <span class="tools-badge" v-if="store.agentInfo">{{ store.agentInfo.tools?.length || 0 }} tools</span>
      </div>
      <div class="chat-header__right">
        <button class="btn-header" @click="newChat">+ New</button>
      </div>
    </div>

    <div class="chat-messages">
      <div v-if="!store.currentConv" class="welcome">
        <div class="welcome-icon">AI</div>
        <h2>AI-Agent Demo v5</h2>
        <p>{{ welcomeText }}</p>
        <button class="btn-action" @click="newChat">Start Conversation</button>
      </div>

      <template v-else>
        <div
          v-for="(msg, i) in store.messages"
          :key="msg.timestamp || i"
          :class="['msg-row', msg.role === 'user' ? 'msg-row--user' : 'msg-row--assistant']"
        >
          <div :class="['msg-avatar', msg.role === 'user' ? 'msg-avatar--user' : 'msg-avatar--ai']">
            {{ msg.role === 'user' ? 'U' : modeAvatar }}
          </div>
          <div class="msg-content">
            <div class="msg-bubble">
              <img
                v-if="msg.attachment?.type === 'image' && msg.attachment.data_url"
                :src="msg.attachment.data_url"
                :alt="msg.attachment.name"
                class="msg-image"
              />
              <div v-if="msg.attachment?.type === 'file'" class="msg-file">
                Attached file: {{ msg.attachment.name }}
              </div>
              <div>{{ msg.content }}</div>
            </div>
            <div class="msg-meta">
              <div class="msg-time">{{ formatTime(msg.timestamp) }}</div>
              <div v-if="msg.role === 'assistant' && msg.usage?.total_tokens" class="msg-usage">
                <span class="usage-total">{{ formatTokens(msg.usage.total_tokens) }} tok</span>
                <span class="usage-detail">in {{ formatTokens(msg.usage.prompt_tokens) }} / out {{ formatTokens(msg.usage.completion_tokens) }}</span>
              </div>
            </div>
            <div v-if="msg.role === 'assistant' && (msg.provider_status?.used_fallback || msg.diagnostic)" class="provider-card">
              <div class="provider-card__head">
                <span class="provider-pill" :class="providerPillClass(msg)">
                  {{ providerStatusLabel(msg) }}
                </span>
                <span v-if="msg.diagnostic?.status_code || msg.diagnostic?.error_type" class="provider-code">
                  {{ diagnosticCode(msg) }}
                </span>
              </div>
              <div v-if="msg.diagnostic" class="provider-title">{{ msg.diagnostic.title }}</div>
              <div class="provider-summary">
                {{ providerSummary(msg) }}
              </div>
              <ul v-if="msg.diagnostic?.suggestions?.length" class="provider-list">
                <li v-for="item in msg.diagnostic.suggestions.slice(0, 3)" :key="item">{{ item }}</li>
              </ul>
            </div>
          </div>
        </div>

        <div v-if="showTrace" class="dev-section">
          <span class="dev-toggle" @click="store.showTrace = !store.showTrace">
            {{ store.showTrace ? 'Hide' : 'Show' }} tool calls ({{ store.trace?.length || 0 }})
          </span>
          <div v-if="store.showTrace" class="dev-trace-list">
            <div v-for="(t, i) in store.trace" :key="i" class="dev-trace-item">
              <div class="dev-trace-head">#{{ t.round }} - {{ t.tool }}</div>
              <div class="dev-trace-args">{{ JSON.stringify(t.arguments) }}</div>
              <div class="dev-trace-result">
                {{ typeof t.result === 'string' ? t.result.slice(0, 200) : JSON.stringify(t.result).slice(0, 200) }}
              </div>
            </div>
          </div>
        </div>

        <div v-if="store.sending" class="msg-row msg-row--assistant">
          <div class="msg-avatar msg-avatar--ai">{{ modeAvatar }}</div>
          <div class="msg-content">
            <div class="typing"><span></span><span></span><span></span></div>
          </div>
        </div>
      </template>
      <div ref="scrollAnchor" />
    </div>

    <div class="chat-input" v-if="store.currentConv">
      <div class="input-wrap">
        <label class="file-btn" title="Attach image or file">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21.44 11.05l-9.19 9.19a6 6 0 01-8.49-8.49l9.19-9.19a4 4 0 015.66 5.66l-9.2 9.19a2 2 0 01-2.83-2.83l8.49-8.48"/></svg>
          <input type="file" accept="image/*,.pdf,.docx,.md,.txt" style="display:none" @change="onFileSelect" />
        </label>
        <textarea v-model="draft" rows="1" :placeholder="inputPlaceholder" @keydown.enter.exact="sendMsg" @input="autoResize" />
        <button class="send-btn" :disabled="(!draft.trim() && !selectedFile) || store.sending" @click="sendMsg">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>
        </button>
      </div>
      <div class="input-hint" v-if="selectedFile">
        {{ selectedFile.name }} ({{ (selectedFile.size / 1024).toFixed(0) }} KB)
        <span class="input-hint-clear" @click="selectedFile = null">x</span>
      </div>
      <div class="input-hint" v-else>
        {{ helperText }}
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { useChatStore } from '../stores/chatStore'
import type { Message } from '../types'

const store = useChatStore()
const draft = ref('')
const scrollAnchor = ref<HTMLElement | null>(null)
const selectedFile = ref<File | null>(null)

const modeLabel = computed(() => {
  if (store.mode === 'developer') return 'Dev'
  if (store.mode === 'hermes') return 'Hermes'
  return 'User'
})

const badgeClass = computed(() => {
  if (store.mode === 'developer') return 'badge-dev'
  if (store.mode === 'hermes') return 'badge-hermes'
  return 'badge-user'
})

const modeAvatar = computed(() => {
  if (store.mode === 'developer') return 'D'
  if (store.mode === 'hermes') return 'H'
  return 'AI'
})

const welcomeText = computed(() => {
  if (store.mode === 'hermes') return 'Hermes agent is ready for higher-signal planning, verification, and tool-driven answers.'
  if (store.mode === 'developer') return 'Developer mode surfaces tool calls, files, vision, and knowledge lookups.'
  return 'Live AI Agent · MCP Tools · ArXiv · Vision · Files · Knowledge Base'
})

const inputPlaceholder = computed(() => {
  if (store.mode === 'user') return 'Type a message...'
  if (store.mode === 'hermes') return 'Ask Hermes to investigate, verify, or orchestrate...'
  return 'Ask with tools, vision, files...'
})

const helperText = computed(() => {
  if (store.mode === 'hermes') return 'Try: "Compare two approaches and verify with sources" or attach a file for Hermes to analyze.'
  if (store.mode === 'developer') return 'Try: "Search ArXiv for LLMs" or "Analyze this PDF" and inspect the tool trace.'
  return 'You can attach an image, PDF, DOCX, Markdown, or text file.'
})

const showTrace = computed(() => store.mode !== 'user' && !!store.trace)

function newChat() {
  store.createConversation()
  selectedFile.value = null
}

function sendMsg() {
  const msg = draft.value.trim()
  if (!msg && !selectedFile.value) return
  if (selectedFile.value) {
    store.sendFileMessage(msg, selectedFile.value)
    selectedFile.value = null
  } else {
    store.sendMessage(msg)
  }
  draft.value = ''
  nextTick(() => autoResize())
}

function onFileSelect(e: Event) {
  const el = e.target as HTMLInputElement
  if (el.files?.length) selectedFile.value = el.files[0]
}

function autoResize() {
  const el = document.activeElement as HTMLTextAreaElement
  if (el?.tagName === 'TEXTAREA') {
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 120)}px`
  }
}

function formatTime(ts: string) {
  const d = new Date(ts)
  if (isNaN(d.getTime())) return ''
  const diff = Date.now() - d.getTime()
  if (diff < 60000) return 'just now'
  if (diff < 3600000) return `${Math.floor(diff / 60000)}m`
  if (diff < 86400000) return `${Math.floor(diff / 3600000)}h`
  return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
}

function formatTokens(value: number) {
  return new Intl.NumberFormat().format(value)
}

function providerStatusLabel(msg: Message) {
  if (msg.provider_status?.active_provider === 'ollama') return 'Ollama fallback'
  if (msg.provider_status?.active_provider === 'unavailable') return 'Provider unavailable'
  if (msg.provider_status?.active_provider === 'cloud') return 'Cloud provider'
  return 'Provider info'
}

function providerPillClass(msg: Message) {
  if (msg.provider_status?.active_provider === 'ollama') return 'provider-pill--warn'
  if (msg.provider_status?.active_provider === 'unavailable') return 'provider-pill--error'
  return 'provider-pill--ok'
}

function diagnosticCode(msg: Message) {
  const parts = []
  if (msg.diagnostic?.status_code) parts.push(String(msg.diagnostic.status_code))
  if (msg.diagnostic?.error_type) parts.push(msg.diagnostic.error_type)
  return parts.join(' · ')
}

function providerSummary(msg: Message) {
  if (msg.diagnostic?.summary) return msg.diagnostic.summary
  if (msg.provider_status?.used_fallback) {
    return `The cloud request failed, so v5 continued with ${msg.provider_status.fallback_model || 'the local fallback model'}.`
  }
  return 'Provider status available.'
}

watch(
  () => store.messages.length,
  async () => {
    await nextTick()
    scrollAnchor.value?.scrollIntoView({ behavior: 'smooth' })
  },
)
</script>

<style scoped>
.chat-page { display: flex; flex-direction: column; height: 100%; }

.chat-header { display: flex; justify-content: space-between; align-items: center; padding: 0.65rem 1.25rem; border-bottom: 1px solid rgba(34, 52, 73, 0.15); flex-shrink: 0; }
.chat-header__left { display: flex; align-items: center; gap: 0.4rem; }
.chat-title { margin: 0; font-size: 0.95rem; font-weight: 600; }
.chat-badge { font-size: 0.65rem; padding: 0.12rem 0.36rem; border-radius: 999px; font-weight: 700; }
.badge-user { background: rgba(34, 197, 94, 0.1); color: #6ee7a0; }
.badge-dev { background: rgba(255, 138, 76, 0.1); color: #ffb88a; }
.badge-hermes { background: rgba(14, 165, 233, 0.12); color: #8dd8ff; }
.tools-badge { font-size: 0.58rem; padding: 0.1rem 0.25rem; border-radius: 3px; background: rgba(37, 99, 235, 0.08); color: #7fbbff; }
.btn-header { padding: 0.35rem 0.65rem; border-radius: 6px; border: 1px solid rgba(34, 52, 73, 0.2); background: transparent; color: #aec2d8; cursor: pointer; font-size: 0.78rem; }
.btn-header:hover { background: rgba(19, 34, 53, 0.3); }

.chat-messages { flex: 1; overflow-y: auto; padding: 0.85rem 1.25rem; display: flex; flex-direction: column; gap: 0.65rem; }

.welcome { text-align: center; padding: 4rem 1rem; }
.welcome-icon {
  width: 3.2rem;
  height: 3.2rem;
  margin: 0 auto 0.5rem;
  display: grid;
  place-items: center;
  border-radius: 1rem;
  background: linear-gradient(135deg, #ff8a4c, #ff6b4a);
  color: #fff;
  font-weight: 700;
}
.welcome h2 { margin: 0 0 0.2rem; font-size: 1.3rem; }
.welcome p { margin: 0 0 1.2rem; color: #8ba5c2; font-size: 0.82rem; }
.btn-action { padding: 0.5rem 1rem; border: none; border-radius: 8px; background: linear-gradient(135deg, #ff8a4c, #ff6b4a); color: #fff; font-weight: 600; font-size: 0.85rem; cursor: pointer; }

.msg-row { display: flex; gap: 0.5rem; align-items: flex-start; max-width: 88%; }
.msg-row--user { align-self: flex-end; flex-direction: row-reverse; }
.msg-row--assistant { align-self: flex-start; }

.msg-avatar { width: 24px; height: 24px; border-radius: 6px; display: grid; place-items: center; font-size: 0.56rem; font-weight: 700; flex-shrink: 0; }
.msg-avatar--ai { background: linear-gradient(135deg, #ff8a4c, #ff6b4a); color: #fff; }
.msg-avatar--user { background: linear-gradient(135deg, #4a7bcf, #2563eb); color: #fff; }

.msg-content { min-width: 0; }
.msg-bubble { padding: 0.6rem 0.8rem; border-radius: 14px; font-size: 0.86rem; line-height: 1.6; white-space: pre-wrap; word-wrap: break-word; }
.msg-image { display: block; max-width: min(320px, 100%); max-height: 260px; border-radius: 10px; margin: 0 0 0.55rem; border: 1px solid rgba(255,255,255,0.08); object-fit: contain; background: rgba(6, 10, 18, 0.7); }
.msg-file { margin: 0 0 0.45rem; font-size: 0.72rem; color: #8ba5c2; padding: 0.35rem 0.55rem; border-radius: 8px; background: rgba(255,255,255,0.04); }
.msg-row--assistant .msg-bubble { background: rgba(18, 30, 48, 0.9); border: 1px solid rgba(42, 65, 90, 0.12); border-top-left-radius: 3px; }
.msg-row--user .msg-bubble { background: rgba(37, 99, 235, 0.08); border: 1px solid rgba(37, 99, 235, 0.12); border-top-right-radius: 3px; }
.msg-meta { margin-top: 0.12rem; display: flex; gap: 0.45rem; align-items: center; flex-wrap: wrap; }
.msg-time { font-size: 0.62rem; color: #6f8aa8; }
.msg-usage { display: flex; gap: 0.35rem; align-items: center; font-size: 0.62rem; color: #6f8aa8; }
.usage-total { padding: 0.1rem 0.35rem; border-radius: 999px; background: rgba(14, 165, 233, 0.08); color: #8dd8ff; font-weight: 700; }
.usage-detail { color: #7f93aa; }

.provider-card { margin-top: 0.45rem; padding: 0.65rem 0.75rem; border-radius: 12px; background: rgba(9, 16, 27, 0.82); border: 1px solid rgba(53, 79, 108, 0.35); }
.provider-card__head { display: flex; gap: 0.45rem; align-items: center; flex-wrap: wrap; margin-bottom: 0.28rem; }
.provider-pill { display: inline-flex; align-items: center; padding: 0.15rem 0.45rem; border-radius: 999px; font-size: 0.64rem; font-weight: 700; letter-spacing: 0.01em; }
.provider-pill--ok { background: rgba(34, 197, 94, 0.08); color: #8ee3aa; }
.provider-pill--warn { background: rgba(245, 158, 11, 0.12); color: #f9c56b; }
.provider-pill--error { background: rgba(239, 68, 68, 0.12); color: #f79c9c; }
.provider-code { font-size: 0.63rem; color: #7f93aa; }
.provider-title { font-size: 0.76rem; font-weight: 600; color: #e8edf4; }
.provider-summary { margin-top: 0.15rem; font-size: 0.72rem; line-height: 1.45; color: #9ab1c9; }
.provider-list { margin: 0.45rem 0 0; padding-left: 1rem; font-size: 0.7rem; color: #c0d0e1; }
.provider-list li + li { margin-top: 0.2rem; }

.dev-section { align-self: stretch; }
.dev-toggle { font-size: 0.7rem; color: #6f8aa8; cursor: pointer; padding: 0.2rem 0.4rem; border-radius: 4px; background: rgba(255, 138, 76, 0.03); }
.dev-toggle:hover { color: #aec2d8; }
.dev-trace-list { margin-top: 0.3rem; display: grid; gap: 0.3rem; }
.dev-trace-item { padding: 0.4rem; background: rgba(8, 15, 24, 0.6); border-radius: 6px; border: 1px solid rgba(34, 52, 73, 0.15); }
.dev-trace-head { font-size: 0.7rem; font-weight: 600; color: #ffb88a; }
.dev-trace-args { font-size: 0.65rem; color: #7fbbff; font-family: monospace; margin-top: 0.1rem; }
.dev-trace-result { font-size: 0.62rem; color: #6f8aa8; margin-top: 0.05rem; overflow: hidden; text-overflow: ellipsis; max-height: 3em; }

.typing { display: flex; gap: 3px; padding: 0.4rem; }
.typing span { width: 5px; height: 5px; border-radius: 999px; background: #6f8aa8; animation: bounce 1.4s infinite; }
.typing span:nth-child(2) { animation-delay: 0.2s; }
.typing span:nth-child(3) { animation-delay: 0.4s; }
@keyframes bounce { 0%,60%,100% { transform: translateY(0); } 30% { transform: translateY(-3px); } }

.chat-input { padding: 0.5rem 1rem 0.6rem; border-top: 1px solid rgba(34, 52, 73, 0.12); flex-shrink: 0; }
.input-wrap { display: flex; gap: 0.35rem; align-items: flex-end; background: rgba(8, 15, 24, 0.6); border: 1px solid rgba(34, 52, 73, 0.2); border-radius: 12px; padding: 0.2rem 0.2rem 0.2rem 0.65rem; }
.input-wrap:focus-within { border-color: rgba(255, 138, 76, 0.2); }
.input-wrap textarea { flex: 1; border: none; background: transparent; color: #e8edf4; padding: 0.35rem 0; resize: none; font-size: 0.86rem; line-height: 1.5; min-height: 20px; max-height: 100px; }
.input-wrap textarea:focus { outline: none; box-shadow: none; }
.input-wrap textarea::placeholder { color: #6f8aa8; }
.file-btn { width: 28px; height: 28px; border-radius: 6px; display: grid; place-items: center; color: #6f8aa8; cursor: pointer; flex-shrink: 0; transition: color 0.1s; }
.file-btn:hover { color: #aec2d8; background: rgba(255,255,255,0.04); }
.send-btn { width: 30px; height: 30px; border-radius: 6px; border: none; background: linear-gradient(135deg, #ff8a4c, #ff6b4a); color: #fff; cursor: pointer; display: grid; place-items: center; flex-shrink: 0; }
.send-btn:disabled { opacity: 0.2; cursor: default; }
.send-btn:not(:disabled):hover { opacity: 0.85; }
.input-hint { font-size: 0.62rem; color: #6f8aa8; padding: 0.15rem 0.1rem 0; display: flex; gap: 0.3rem; align-items: center; }
.input-hint-clear { cursor: pointer; color: #f87171; font-weight: 700; }
</style>
