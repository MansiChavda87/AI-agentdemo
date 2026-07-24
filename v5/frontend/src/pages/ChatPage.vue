<template>
  <div class="chat-page">
    <!-- Header -->
    <div class="chat-header">
      <div class="chat-header__left">
        <h1 v-if="store.currentConv" class="chat-title">{{ store.currentConv.title }}</h1>
        <h1 v-else class="chat-title">Chat</h1>
        <span class="chat-badge" :class="store.mode === 'developer' ? 'badge-dev' : 'badge-user'">
          {{ store.mode === 'developer' ? 'Dev Mode' : 'User Mode' }}
        </span>
        <span class="tools-badge">{{ toolCount }} tools</span>
      </div>
      <div class="chat-header__right">
        <button class="btn-header" @click="newChat">+ New</button>
      </div>
    </div>

    <!-- Messages -->
    <div class="chat-messages" ref="messagesRef">
      <div v-if="!store.currentConv" class="welcome">
        <div class="welcome-icon">🌙</div>
        <h2>NightMule v5</h2>
        <p>Live AI Agent · MCP Tools · ArXiv Research · Knowledge Base</p>
        <button class="btn-action" @click="newChat">Start a conversation</button>
      </div>

      <template v-else>
        <div v-for="(msg, idx) in store.messages" :key="msg.timestamp" :class="['msg-row', msg.role === 'user' ? 'msg-row--user' : 'msg-row--assistant']">
          <div class="msg-avatar" :class="msg.role === 'user' ? 'msg-avatar--user' : 'msg-avatar--ai'">
            {{ msg.role === 'user' ? 'U' : 'AI' }}
          </div>
          <div class="msg-content">
            <div class="msg-bubble">{{ msg.content }}</div>
            <div class="msg-time">{{ formatTime(msg.timestamp) }}</div>
          </div>
        </div>

        <!-- Developer-only: tool trace toggle -->
        <div v-if="store.mode === 'developer' && store.lastToolTrace" class="dev-trace-toggle" @click="showTrace = !showTrace">
          🔧 {{ showTrace ? 'Hide' : 'Show' }} tool trace
        </div>
        <div v-if="store.mode === 'developer' && showTrace && store.lastToolTrace" class="dev-trace">
          <pre>{{ store.lastToolTrace }}</pre>
        </div>

        <div v-if="store.sending" class="msg-row msg-row--assistant">
          <div class="msg-avatar msg-avatar--ai">AI</div>
          <div class="msg-content">
            <div class="typing"><span></span><span></span><span></span></div>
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
          :placeholder="store.mode === 'developer' ? 'Ask with MCP tools, ArXiv, web search...' : 'Message the agent...'"
          @keydown.enter.exact="sendMsg"
          @input="autoResize"
        />
        <button class="send-btn" :disabled="!draft.trim() || store.sending" @click="sendMsg">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>
        </button>
      </div>
      <div class="input-hint" v-if="store.mode === 'developer'">
        Try: "Search ArXiv for LLM papers" or "What's the latest in AI research?"
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, nextTick, watch } from 'vue'
import { useChatStore } from '../stores/chatStore'

const store = useChatStore()
const draft = ref('')
const scrollAnchor = ref<HTMLElement | null>(null)
const showTrace = ref(false)

const toolCount = computed(() => store.agentInfo?.tools?.length || 0)

function newChat() {
  store.createConversation()
  showTrace.value = false
}

function sendMsg() {
  const msg = draft.value.trim()
  if (!msg || store.sending) return
  store.sendMessage(msg)
  draft.value = ''
  showTrace.value = false
  nextTick(() => autoResize())
}

function autoResize() {
  const el = document.activeElement as HTMLTextAreaElement
  if (el?.tagName === 'TEXTAREA') {
    el.style.height = 'auto'
    el.style.height = Math.min(el.scrollHeight, 120) + 'px'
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
  padding: 0.65rem 1.25rem;
  border-bottom: 1px solid rgba(34, 52, 73, 0.15);
  flex-shrink: 0;
}
.chat-header__left { display: flex; align-items: center; gap: 0.4rem; }
.chat-title { margin: 0; font-size: 0.95rem; font-weight: 600; }

.chat-badge { font-size: 0.62rem; padding: 0.12rem 0.35rem; border-radius: 5px; font-weight: 600; letter-spacing: 0.02em; }
.badge-user { background: rgba(34, 197, 94, 0.1); color: #6ee7a0; }
.badge-dev { background: rgba(255, 138, 76, 0.1); color: #ffb88a; }

.tools-badge { font-size: 0.6rem; padding: 0.1rem 0.3rem; border-radius: 4px; background: rgba(37, 99, 235, 0.1); color: #7fbbff; }

.btn-header { padding: 0.35rem 0.65rem; border-radius: 7px; border: 1px solid rgba(34, 52, 73, 0.25); background: transparent; color: #aec2d8; cursor: pointer; font-size: 0.8rem; }
.btn-header:hover { background: rgba(19, 34, 53, 0.4); }

.chat-messages { flex: 1; overflow-y: auto; padding: 0.85rem 1.25rem; display: flex; flex-direction: column; gap: 0.75rem; }

.welcome { text-align: center; padding: 4rem 1rem; }
.welcome-icon { font-size: 2.8rem; margin-bottom: 0.4rem; }
.welcome h2 { margin: 0 0 0.2rem; font-size: 1.4rem; }
.welcome p { margin: 0 0 1.2rem; color: #8ba5c2; font-size: 0.85rem; }
.btn-action { padding: 0.5rem 1rem; border: none; border-radius: 10px; background: linear-gradient(135deg, #ff8a4c, #ff6b4a); color: #fff; font-weight: 600; font-size: 0.85rem; cursor: pointer; }

.msg-row { display: flex; gap: 0.55rem; align-items: flex-start; max-width: 88%; }
.msg-row--user { align-self: flex-end; flex-direction: row-reverse; }
.msg-row--assistant { align-self: flex-start; }

.msg-avatar { width: 26px; height: 26px; border-radius: 7px; display: grid; place-items: center; font-size: 0.55rem; font-weight: 700; flex-shrink: 0; }
.msg-avatar--ai { background: linear-gradient(135deg, #ff8a4c, #ff6b4a); color: #fff; }
.msg-avatar--user { background: linear-gradient(135deg, #4a7bcf, #2563eb); color: #fff; }

.msg-content { min-width: 0; }
.msg-bubble { padding: 0.65rem 0.85rem; border-radius: 14px; font-size: 0.88rem; line-height: 1.6; white-space: pre-wrap; word-wrap: break-word; }
.msg-row--assistant .msg-bubble { background: rgba(18, 30, 48, 0.9); border: 1px solid rgba(42, 65, 90, 0.15); border-top-left-radius: 3px; }
.msg-row--user .msg-bubble { background: rgba(37, 99, 235, 0.1); border: 1px solid rgba(37, 99, 235, 0.15); border-top-right-radius: 3px; }
.msg-time { margin-top: 0.15rem; font-size: 0.65rem; color: #6f8aa8; }

.dev-trace-toggle { font-size: 0.72rem; color: #6f8aa8; cursor: pointer; padding: 0.2rem 0.5rem; align-self: flex-start; border-radius: 4px; background: rgba(255, 138, 76, 0.04); }
.dev-trace-toggle:hover { color: #aec2d8; }
.dev-trace { margin: 0 0 0.5rem; padding: 0.5rem; background: rgba(8, 15, 24, 0.7); border-radius: 8px; max-height: 200px; overflow: auto; align-self: stretch; }
.dev-trace pre { margin: 0; font-size: 0.7rem; color: #8ba5c2; white-space: pre-wrap; }

.typing { display: flex; gap: 3px; padding: 0.4rem; }
.typing span { width: 5px; height: 5px; border-radius: 999px; background: #6f8aa8; animation: bounce 1.4s infinite; }
.typing span:nth-child(2) { animation-delay: 0.2s; }
.typing span:nth-child(3) { animation-delay: 0.4s; }
@keyframes bounce { 0%, 60%, 100% { transform: translateY(0); } 30% { transform: translateY(-3px); } }

.chat-input { padding: 0.55rem 1rem 0.65rem; border-top: 1px solid rgba(34, 52, 73, 0.15); flex-shrink: 0; }
.input-wrap { display: flex; gap: 0.4rem; align-items: flex-end; background: rgba(8, 15, 24, 0.6); border: 1px solid rgba(34, 52, 73, 0.25); border-radius: 12px; padding: 0.25rem 0.25rem 0.25rem 0.75rem; }
.input-wrap:focus-within { border-color: rgba(255, 138, 76, 0.25); }
.input-wrap textarea { flex: 1; border: none; background: transparent; color: #e8edf4; padding: 0.4rem 0; resize: none; font-size: 0.88rem; line-height: 1.5; min-height: 22px; max-height: 120px; }
.input-wrap textarea:focus { outline: none; box-shadow: none; }
.input-wrap textarea::placeholder { color: #6f8aa8; }

.send-btn { width: 32px; height: 32px; border-radius: 7px; border: none; background: linear-gradient(135deg, #ff8a4c, #ff6b4a); color: #fff; cursor: pointer; display: grid; place-items: center; flex-shrink: 0; }
.send-btn:disabled { opacity: 0.25; cursor: default; }
.send-btn:not(:disabled):hover { opacity: 0.85; }

.input-hint { font-size: 0.65rem; color: #6f8aa8; padding: 0.2rem 0.15rem 0; }
</style>
