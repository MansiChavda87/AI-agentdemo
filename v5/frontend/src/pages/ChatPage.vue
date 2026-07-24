<template>
  <div class="chat-page">
    <!-- Header -->
    <div class="chat-header">
      <div class="chat-header__left">
        <h1 v-if="store.currentConv" class="chat-title">{{ store.currentConv.title }}</h1>
        <h1 v-else class="chat-title">Chat</h1>
        <span class="chat-status">Live Agent</span>
      </div>
      <div class="chat-header__right">
        <button class="btn-header" @click="store.createConversation()">+ New Chat</button>
      </div>
    </div>

    <!-- Messages -->
    <div class="chat-messages" ref="messagesRef">
      <div v-if="!store.currentConv" class="welcome">
        <div class="welcome-icon">🌙</div>
        <h2>NightMule v5</h2>
        <p>Live AI Agent with tools, Dark Factory loop, and web search.</p>
        <button class="btn-primary" @click="store.createConversation()">Start a conversation</button>
      </div>

      <template v-else>
        <div v-for="msg in store.messages" :key="msg.timestamp" :class="['msg-row', msg.role === 'user' ? 'msg-row--user' : 'msg-row--assistant']">
          <div class="msg-avatar" :class="msg.role === 'user' ? 'msg-avatar--user' : 'msg-avatar--ai'">
            {{ msg.role === 'user' ? 'U' : 'AI' }}
          </div>
          <div class="msg-content">
            <div class="msg-bubble">{{ msg.content }}</div>
            <div class="msg-time">{{ formatTime(msg.timestamp) }}</div>
          </div>
        </div>

        <div v-if="store.sending" class="msg-row msg-row--assistant">
          <div class="msg-avatar msg-avatar--ai">AI</div>
          <div class="msg-content">
            <div class="typing-indicator"><span></span><span></span><span></span></div>
          </div>
        </div>
      </template>

      <div ref="scrollAnchor" />
    </div>

    <!-- Input -->
    <div class="chat-input" v-if="store.currentConv">
      <div class="input-wrap">
        <textarea
          v-model="draft"
          rows="1"
          placeholder="Message the agent..."
          @keydown.enter.ctrl="send"
          @keydown.enter.exact="sendIfNotEmpty"
          @input="autoResize"
        />
        <button class="send-btn" :disabled="!draft.trim() || store.sending" @click="send">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, watch } from 'vue'
import { useChatStore } from '../stores/chatStore'

const store = useChatStore()
const draft = ref('')
const messagesRef = ref<HTMLElement | null>(null)
const scrollAnchor = ref<HTMLElement | null>(null)

function send() {
  const msg = draft.value.trim()
  if (!msg || store.sending) return
  store.sendMessage(msg)
  draft.value = ''
  nextTick(() => autoResize())
}

function sendIfNotEmpty(e: KeyboardEvent) {
  if (draft.value.trim()) { e.preventDefault(); send() }
}

function autoResize() {
  const el = document.activeElement as HTMLTextAreaElement
  if (el?.tagName === 'TEXTAREA') { el.style.height = 'auto'; el.style.height = Math.min(el.scrollHeight, 120) + 'px' }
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

watch(() => store.messages.length, async () => {
  await nextTick()
  scrollAnchor.value?.scrollIntoView({ behavior: 'smooth' })
})
</script>

<style scoped>
.chat-page { display: flex; flex-direction: column; height: 100%; }

.chat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.75rem 1.25rem;
  border-bottom: 1px solid rgba(34, 52, 73, 0.2);
  flex-shrink: 0;
}
.chat-header__left { display: flex; align-items: center; gap: 0.5rem; }
.chat-title { margin: 0; font-size: 1rem; font-weight: 600; }
.chat-status { font-size: 0.68rem; padding: 0.15rem 0.4rem; border-radius: 6px; background: rgba(34, 197, 94, 0.12); color: #6ee7a0; font-weight: 600; }
.btn-header { padding: 0.4rem 0.75rem; border-radius: 8px; border: 1px solid rgba(34, 52, 73, 0.3); background: transparent; color: #aec2d8; cursor: pointer; font-size: 0.82rem; }
.btn-header:hover { background: rgba(19, 34, 53, 0.5); }

.chat-messages { flex: 1; overflow-y: auto; padding: 1rem 1.25rem; display: flex; flex-direction: column; gap: 0.85rem; }

.welcome { text-align: center; padding: 4rem 1rem; }
.welcome-icon { font-size: 3rem; margin-bottom: 0.5rem; }
.welcome h2 { margin: 0 0 0.3rem; font-size: 1.5rem; }
.welcome p { margin: 0 0 1.5rem; color: #8ba5c2; font-size: 0.92rem; }

.msg-row { display: flex; gap: 0.6rem; align-items: flex-start; max-width: 88%; }
.msg-row--user { align-self: flex-end; flex-direction: row-reverse; }
.msg-row--assistant { align-self: flex-start; }

.msg-avatar {
  width: 28px; height: 28px; border-radius: 8px;
  display: grid; place-items: center;
  font-size: 0.6rem; font-weight: 700; flex-shrink: 0;
}
.msg-avatar--ai { background: linear-gradient(135deg, #ff8a4c, #ff6b4a); color: #fff; }
.msg-avatar--user { background: linear-gradient(135deg, #4a7bcf, #2563eb); color: #fff; }

.msg-content { min-width: 0; }

.msg-bubble {
  padding: 0.7rem 0.9rem;
  border-radius: 16px;
  font-size: 0.9rem;
  line-height: 1.6;
  white-space: pre-wrap;
  word-wrap: break-word;
}
.msg-row--assistant .msg-bubble { background: rgba(18, 30, 48, 0.9); border: 1px solid rgba(42, 65, 90, 0.2); border-top-left-radius: 4px; }
.msg-row--user .msg-bubble { background: rgba(37, 99, 235, 0.12); border: 1px solid rgba(37, 99, 235, 0.18); border-top-right-radius: 4px; }

.msg-time { margin-top: 0.2rem; font-size: 0.68rem; color: #6f8aa8; }
.msg-row--user .msg-time { text-align: right; }

.typing-indicator { display: flex; gap: 4px; padding: 0.5rem; }
.typing-indicator span { width: 6px; height: 6px; border-radius: 999px; background: #6f8aa8; animation: bounce 1.4s infinite; }
.typing-indicator span:nth-child(2) { animation-delay: 0.2s; }
.typing-indicator span:nth-child(3) { animation-delay: 0.4s; }
@keyframes bounce { 0%, 60%, 100% { transform: translateY(0); } 30% { transform: translateY(-4px); } }

.chat-input { padding: 0.65rem 1rem 0.75rem; border-top: 1px solid rgba(34, 52, 73, 0.2); flex-shrink: 0; }
.input-wrap { display: flex; gap: 0.5rem; align-items: flex-end; background: rgba(8, 15, 24, 0.7); border: 1px solid rgba(34, 52, 73, 0.3); border-radius: 14px; padding: 0.3rem 0.3rem 0.3rem 0.85rem; }
.input-wrap:focus-within { border-color: rgba(255, 138, 76, 0.3); }
.input-wrap textarea { flex: 1; border: none; background: transparent; color: #e8edf4; padding: 0.45rem 0; resize: none; font-size: 0.9rem; line-height: 1.5; min-height: 24px; max-height: 120px; }
.input-wrap textarea:focus { outline: none; box-shadow: none; }
.input-wrap textarea::placeholder { color: #6f8aa8; }

.send-btn { width: 34px; height: 34px; border-radius: 8px; border: none; background: linear-gradient(135deg, #ff8a4c, #ff6b4a); color: #fff; cursor: pointer; display: grid; place-items: center; flex-shrink: 0; }
.send-btn:disabled { opacity: 0.3; cursor: default; }
.send-btn:not(:disabled):hover { opacity: 0.85; }
</style>
