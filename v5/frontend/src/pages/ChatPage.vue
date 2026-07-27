<template>
  <div class="chat-page">
    <!-- Header -->
    <div class="chat-header">
      <div class="chat-header__left">
        <h1 v-if="store.currentConv" class="chat-title">{{ store.currentConv.title }}</h1>
        <h1 v-else class="chat-title">Chat</h1>
        <span class="chat-badge" :class="store.mode === 'developer' ? 'badge-dev' : 'badge-user'">
          {{ store.mode === 'developer' ? 'Dev' : 'User' }}
        </span>
        <span class="tools-badge" v-if="store.agentInfo"> {{ store.agentInfo.tools?.length || 0 }} tools</span>
      </div>
      <div class="chat-header__right">
        <button class="btn-header" @click="newChat">+ New</button>
      </div>
    </div>

    <!-- Messages -->
    <div class="chat-messages" ref="messagesRef">
      <!-- Welcome -->
      <div v-if="!store.currentConv" class="welcome">
        <div class="welcome-icon">🌙</div>
        <h2>NightMule v5</h2>
        <p>Live AI Agent · MCP Tools · ArXiv · Vision · Files · Knowledge Base</p>
        <button class="btn-action" @click="newChat">Start Conversation</button>
      </div>

      <template v-else>
        <div v-for="(msg, i) in store.messages" :key="msg.timestamp || i" :class="['msg-row', msg.role === 'user' ? 'msg-row--user' : 'msg-row--assistant']">
          <div class="msg-avatar" :class="msg.role === 'user' ? 'msg-avatar--user' : 'msg-avatar--ai'">{{ msg.role === 'user' ? 'U' : 'AI' }}</div>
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
            <div class="msg-time">{{ formatTime(msg.timestamp) }}</div>
          </div>
        </div>

        <!-- Dev Mode: tool trace for latest response -->
        <div v-if="store.mode === 'developer' && store.trace" class="dev-section">
          <span class="dev-toggle" @click="store.showTrace = !store.showTrace">
            🔧 {{ store.showTrace ? 'Hide' : 'Show' }} tool calls ({{ store.trace.length }})
          </span>
          <div v-if="store.showTrace" class="dev-trace-list">
            <div v-for="(t, i) in store.trace" :key="i" class="dev-trace-item">
              <div class="dev-trace-head">#{{ t.round }} — {{ t.tool }}</div>
              <div class="dev-trace-args">{{ JSON.stringify(t.arguments) }}</div>
              <div class="dev-trace-result">{{ typeof t.result === 'string' ? t.result.slice(0, 200) : JSON.stringify(t.result).slice(0, 200) }}</div>
            </div>
          </div>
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
        <label class="file-btn" title="Attach image or file">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21.44 11.05l-9.19 9.19a6 6 0 01-8.49-8.49l9.19-9.19a4 4 0 015.66 5.66l-9.2 9.19a2 2 0 01-2.83-2.83l8.49-8.48"/></svg>
          <input type="file" accept="image/*,.pdf,.docx,.md,.txt" style="display:none" @change="onFileSelect" />
        </label>
        <textarea v-model="draft" rows="1" :placeholder="store.mode === 'developer' ? 'Ask with tools, vision, files...' : 'Type a message...'" @keydown.enter.exact="sendMsg" @input="autoResize" />
        <button class="send-btn" :disabled="!draft.trim() || store.sending" @click="sendMsg">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>
        </button>
      </div>
      <div class="input-hint" v-if="selectedFile">
        📎 {{ selectedFile.name }} ({{ (selectedFile.size / 1024).toFixed(0) }} KB)
        <span class="input-hint-clear" @click="selectedFile = null">✕</span>
      </div>
      <div class="input-hint" v-else-if="store.mode === 'developer'">
        Try: "Search ArXiv for LLMs" or "Analyze this PDF" — attach files with 📎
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
const selectedFile = ref<File | null>(null)

function newChat() { store.createConversation(); selectedFile.value = null }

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

watch(() => store.messages.length, async () => { await nextTick(); scrollAnchor.value?.scrollIntoView({ behavior: 'smooth' }) })
</script>

<style scoped>
.chat-page { display: flex; flex-direction: column; height: 100%; }

.chat-header { display: flex; justify-content: space-between; align-items: center; padding: 0.65rem 1.25rem; border-bottom: 1px solid rgba(34, 52, 73, 0.15); flex-shrink: 0; }
.chat-header__left { display: flex; align-items: center; gap: 0.4rem; }
.chat-title { margin: 0; font-size: 0.95rem; font-weight: 600; }
.chat-badge { font-size: 0.6rem; padding: 0.1rem 0.3rem; border-radius: 4px; font-weight: 600; }
.badge-user { background: rgba(34, 197, 94, 0.1); color: #6ee7a0; }
.badge-dev { background: rgba(255, 138, 76, 0.1); color: #ffb88a; }
.tools-badge { font-size: 0.58rem; padding: 0.1rem 0.25rem; border-radius: 3px; background: rgba(37, 99, 235, 0.08); color: #7fbbff; }
.btn-header { padding: 0.35rem 0.65rem; border-radius: 6px; border: 1px solid rgba(34, 52, 73, 0.2); background: transparent; color: #aec2d8; cursor: pointer; font-size: 0.78rem; }
.btn-header:hover { background: rgba(19, 34, 53, 0.3); }

.chat-messages { flex: 1; overflow-y: auto; padding: 0.85rem 1.25rem; display: flex; flex-direction: column; gap: 0.65rem; }

.welcome { text-align: center; padding: 4rem 1rem; }
.welcome-icon { font-size: 2.8rem; margin-bottom: 0.4rem; }
.welcome h2 { margin: 0 0 0.2rem; font-size: 1.3rem; }
.welcome p { margin: 0 0 1.2rem; color: #8ba5c2; font-size: 0.82rem; }
.btn-action { padding: 0.5rem 1rem; border: none; border-radius: 8px; background: linear-gradient(135deg, #ff8a4c, #ff6b4a); color: #fff; font-weight: 600; font-size: 0.85rem; cursor: pointer; }

.msg-row { display: flex; gap: 0.5rem; align-items: flex-start; max-width: 88%; }
.msg-row--user { align-self: flex-end; flex-direction: row-reverse; }
.msg-row--assistant { align-self: flex-start; }

.msg-avatar { width: 24px; height: 24px; border-radius: 6px; display: grid; place-items: center; font-size: 0.5rem; font-weight: 700; flex-shrink: 0; }
.msg-avatar--ai { background: linear-gradient(135deg, #ff8a4c, #ff6b4a); color: #fff; }
.msg-avatar--user { background: linear-gradient(135deg, #4a7bcf, #2563eb); color: #fff; }

.msg-content { min-width: 0; }
.msg-bubble { padding: 0.6rem 0.8rem; border-radius: 14px; font-size: 0.86rem; line-height: 1.6; white-space: pre-wrap; word-wrap: break-word; }
.msg-image { display: block; max-width: min(320px, 100%); max-height: 260px; border-radius: 10px; margin: 0 0 0.55rem; border: 1px solid rgba(255,255,255,0.08); object-fit: contain; background: rgba(6, 10, 18, 0.7); }
.msg-file { margin: 0 0 0.45rem; font-size: 0.72rem; color: #8ba5c2; padding: 0.35rem 0.55rem; border-radius: 8px; background: rgba(255,255,255,0.04); }
.msg-row--assistant .msg-bubble { background: rgba(18, 30, 48, 0.9); border: 1px solid rgba(42, 65, 90, 0.12); border-top-left-radius: 3px; }
.msg-row--user .msg-bubble { background: rgba(37, 99, 235, 0.08); border: 1px solid rgba(37, 99, 235, 0.12); border-top-right-radius: 3px; }
.msg-time { margin-top: 0.1rem; font-size: 0.62rem; color: #6f8aa8; }

/* Dev trace */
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
