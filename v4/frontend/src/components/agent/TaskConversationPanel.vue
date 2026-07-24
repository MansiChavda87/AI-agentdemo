<template>
  <section class="chat-panel">
    <div class="chat-header">
      <div class="chat-header__left">
        <div class="chat-header__avatar">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
        </div>
        <div>
          <div class="chat-header__title">Conversation</div>
          <div class="chat-header__subtitle">Follow-up on this task</div>
        </div>
      </div>
      <div class="chat-header__right">
        <span class="chat-count">{{ messages.length }}</span>
      </div>
    </div>

    <div class="chat-messages" ref="messageList">
      <div v-for="message in messages" :key="`${message.role}-${message.id}`" :class="['msg-row', message.role === 'user' ? 'msg-row--user' : 'msg-row--assistant']">
        <div class="msg-avatar" :class="message.role === 'user' ? 'msg-avatar--user' : 'msg-avatar--ai'">
          {{ message.role === 'user' ? 'U' : 'AI' }}
        </div>
        <div class="msg-content">
          <div class="msg-bubble">{{ message.content }}</div>
          <div class="msg-time">{{ formatTimestamp(message.created_at) }}</div>
        </div>
      </div>

      <div v-if="!messages.length" class="chat-empty">
        <div class="chat-empty-icon">
          <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
        </div>
        <p>Ask a follow-up question or request changes to the answer.</p>
      </div>
      <div ref="scrollAnchor" />
    </div>

    <div class="chat-input-area">
      <div class="chat-input-wrap">
        <textarea
          v-model="draft"
          rows="1"
          :disabled="loading"
          placeholder="Type your message..."
          @keydown.enter.ctrl="submit"
          @keydown.enter.exact="submitIfNotEmpty"
          @input="autoResize"
        />
        <button class="chat-send" :disabled="loading || !draft.trim()" @click="submit">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>
        </button>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { ref, nextTick, watch } from 'vue'
import type { ConversationMessage } from '../../types'

const props = defineProps<{ messages: ConversationMessage[]; loading: boolean }>()
const emit = defineEmits<{ send: [message: string] }>()

const draft = ref('')
const messageList = ref<HTMLElement | null>(null)
const scrollAnchor = ref<HTMLElement | null>(null)

function submit() {
  const msg = draft.value.trim()
  if (!msg) return
  emit('send', msg)
  draft.value = ''
  nextTick(() => autoResize())
}

function submitIfNotEmpty(e: KeyboardEvent) {
  if (draft.value.trim()) { e.preventDefault(); submit() }
}

function autoResize() {
  const el = document.activeElement as HTMLTextAreaElement | null
  if (el?.tagName === 'TEXTAREA') { el.style.height = 'auto'; el.style.height = Math.min(el.scrollHeight, 140) + 'px' }
}

function formatTimestamp(value: string) {
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return ''
  const diff = Date.now() - d.getTime()
  if (diff < 60000) return 'just now'
  if (diff < 3600000) return `${Math.floor(diff / 60000)}m`
  if (diff < 86400000) return `${Math.floor(diff / 3600000)}h`
  return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
}

watch(() => props.messages.length, async () => { await nextTick(); scrollAnchor.value?.scrollIntoView({ behavior: 'smooth' }) })
</script>

<style scoped>
.chat-panel {
  display: flex;
  flex-direction: column;
  height: 540px;
  border-radius: var(--radius-lg);
  background: var(--bg-elevated);
  border: 1px solid var(--border-dim);
  overflow: hidden;
}

.chat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.85rem 1.1rem;
  border-bottom: 1px solid rgba(28, 45, 65, 0.4);
  flex-shrink: 0;
}

.chat-header__left { display: flex; align-items: center; gap: 0.7rem; }

.chat-header__avatar {
  width: 34px;
  height: 34px;
  border-radius: var(--radius-sm);
  background: rgba(255, 138, 76, 0.12);
  color: var(--accent);
  display: grid;
  place-items: center;
}

.chat-header__title { font-size: 0.92rem; font-weight: 600; color: var(--text-primary); }
.chat-header__subtitle { font-size: 0.75rem; color: var(--text-muted); margin-top: 1px; }

.chat-header__right { display: flex; align-items: center; gap: 0.5rem; }

.chat-count {
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--text-muted);
  background: rgba(15, 27, 42, 0.7);
  padding: 0.2rem 0.55rem;
  border-radius: 999px;
}

/* Messages */
.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 0.85rem 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.msg-row {
  display: flex;
  gap: 0.6rem;
  align-items: flex-start;
  max-width: 92%;
}

.msg-row--user { align-self: flex-end; flex-direction: row-reverse; }
.msg-row--assistant { align-self: flex-start; }

.msg-avatar {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  display: grid;
  place-items: center;
  font-size: 0.6rem;
  font-weight: 700;
  flex-shrink: 0;
}

.msg-avatar--ai { background: var(--accent-gradient); color: #fff; }
.msg-avatar--user { background: linear-gradient(135deg, #4a7bcf, #2563eb); color: #fff; }

.msg-content { min-width: 0; }

.msg-bubble {
  padding: 0.75rem 0.95rem;
  border-radius: 16px;
  font-size: 0.9rem;
  line-height: 1.6;
  white-space: pre-wrap;
  word-wrap: break-word;
}

.msg-row--assistant .msg-bubble {
  background: rgba(18, 30, 48, 0.9);
  border: 1px solid rgba(42, 65, 90, 0.25);
  border-top-left-radius: 4px;
}

.msg-row--user .msg-bubble {
  background: rgba(37, 99, 235, 0.12);
  border: 1px solid rgba(37, 99, 235, 0.18);
  border-top-right-radius: 4px;
}

.msg-time { margin-top: 0.25rem; font-size: 0.68rem; color: var(--text-muted); padding-left: 0.15rem; }
.msg-row--user .msg-time { text-align: right; }

.chat-empty {
  text-align: center;
  padding: 3rem 1rem;
  color: var(--text-muted);
}
.chat-empty-icon { margin-bottom: 0.6rem; opacity: 0.4; display: grid; place-items: center; }
.chat-empty p { margin: 0; font-size: 0.85rem; line-height: 1.5; }

/* Input */
.chat-input-area {
  padding: 0.65rem 0.85rem 0.75rem;
  border-top: 1px solid rgba(28, 45, 65, 0.35);
  flex-shrink: 0;
}

.chat-input-wrap {
  display: flex;
  gap: 0.5rem;
  align-items: flex-end;
  background: rgba(8, 15, 24, 0.7);
  border: 1px solid rgba(34, 52, 73, 0.4);
  border-radius: 14px;
  padding: 0.3rem 0.3rem 0.3rem 0.85rem;
  transition: border-color 0.15s;
}

.chat-input-wrap:focus-within { border-color: rgba(255, 138, 76, 0.4); }

.chat-input-wrap textarea {
  flex: 1;
  border: none;
  background: transparent;
  color: var(--text-primary);
  padding: 0.45rem 0;
  resize: none;
  font-size: 0.9rem;
  line-height: 1.5;
  min-height: 24px;
  max-height: 140px;
}
.chat-input-wrap textarea:focus { box-shadow: none; }
.chat-input-wrap textarea::placeholder { color: var(--text-muted); }

.chat-send {
  width: 36px;
  height: 36px;
  border-radius: var(--radius-sm);
  border: none;
  background: var(--accent-gradient);
  color: #fff;
  cursor: pointer;
  display: grid;
  place-items: center;
  flex-shrink: 0;
  transition: opacity 0.12s;
}
.chat-send:disabled { opacity: 0.3; cursor: default; }
.chat-send:not(:disabled):hover { opacity: 0.85; }
</style>
