<template>
  <section class="chat-panel">
    <div class="chat-header">
      <div class="chat-header__info">
        <div class="chat-avatar chat-avatar--system">AI</div>
        <div>
          <h3>Continue This Task</h3>
          <p>Ask a follow-up, request a rewrite, or refine the answer</p>
        </div>
      </div>
      <span class="chat-count">{{ messages.length }} msgs</span>
    </div>

    <div class="chat-messages" ref="messageList">
      <div
        v-for="message in messages"
        :key="`${message.role}-${message.id}-${message.created_at}`"
        :class="['chat-row', message.role === 'user' ? 'chat-row--user' : 'chat-row--assistant']"
      >
        <div class="chat-avatar" :class="message.role === 'user' ? 'chat-avatar--user' : 'chat-avatar--system'">
          {{ message.role === 'user' ? 'You' : 'AI' }}
        </div>
        <div class="chat-bubble">
          <div class="chat-bubble__content">{{ message.content }}</div>
          <div class="chat-bubble__time">{{ formatTimestamp(message.created_at) }}</div>
        </div>
      </div>

      <div v-if="!messages.length" class="chat-empty">
        <div class="chat-empty-icon">💬</div>
        <p>The assistant's answer will appear here. You can then continue the conversation.</p>
      </div>

      <div ref="scrollAnchor" />
    </div>

    <form class="chat-input-area" @submit.prevent="submit">
      <textarea
        v-model="draft"
        rows="2"
        :disabled="loading"
        placeholder="Ask a follow-up, request changes, or search workspace files..."
        @keydown.enter.exact="submitIfNotEmpty"
      />
      <button class="chat-send-btn" type="submit" :disabled="loading || !draft.trim()">
        <span v-if="loading">...</span>
        <span v-else>➤</span>
      </button>
    </form>
  </section>
</template>

<script setup lang="ts">
import { ref, nextTick, watch } from 'vue'

import type { ConversationMessage } from '../../types'

const props = defineProps<{
  messages: ConversationMessage[]
  loading: boolean
}>()

const emit = defineEmits<{
  send: [message: string]
}>()

const draft = ref('')
const messageList = ref<HTMLElement | null>(null)
const scrollAnchor = ref<HTMLElement | null>(null)

function submit() {
  const message = draft.value.trim()
  if (!message) return
  emit('send', message)
  draft.value = ''
}

function submitIfNotEmpty(e: KeyboardEvent) {
  if (draft.value.trim()) {
    e.preventDefault()
    submit()
  }
}

function formatTimestamp(value: string) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  const now = new Date()
  const diff = now.getTime() - date.getTime()
  if (diff < 60000) return 'just now'
  if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`
  if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`
  return date.toLocaleDateString()
}

watch(
  () => props.messages.length,
  async () => {
    await nextTick()
    scrollAnchor.value?.scrollIntoView({ behavior: 'smooth' })
  },
)
</script>

<style scoped>
.chat-panel {
  display: flex;
  flex-direction: column;
  height: 520px;
  border-radius: 24px;
  background: rgba(12, 20, 32, 0.95);
  border: 1px solid rgba(28, 45, 65, 0.6);
  overflow: hidden;
}

.chat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem 1.25rem;
  border-bottom: 1px solid rgba(28, 45, 65, 0.5);
  flex-shrink: 0;
}

.chat-header__info {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.chat-header h3 {
  margin: 0;
  font-size: 1rem;
}

.chat-header p {
  margin: 0.15rem 0 0;
  font-size: 0.82rem;
  color: #8ba5c2;
}

.chat-count {
  font-size: 0.8rem;
  color: #6f8aa8;
  background: rgba(15, 27, 42, 0.8);
  padding: 0.3rem 0.7rem;
  border-radius: 999px;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 1rem 1.25rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
  scroll-behavior: smooth;
}

.chat-row {
  display: flex;
  gap: 0.75rem;
  align-items: flex-start;
  max-width: 88%;
}

.chat-row--user {
  align-self: flex-end;
  flex-direction: row-reverse;
}

.chat-avatar {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  display: grid;
  place-items: center;
  font-size: 0.7rem;
  font-weight: 700;
  flex-shrink: 0;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.chat-avatar--system {
  background: linear-gradient(135deg, #ff8a4c, #ff6b4a);
  color: #fff;
}

.chat-avatar--user {
  background: linear-gradient(135deg, #4a7bcf, #2563eb);
  color: #fff;
}

.chat-bubble {
  padding: 0.85rem 1rem;
  border-radius: 18px;
  min-width: 60px;
}

.chat-row--assistant .chat-bubble {
  background: rgba(20, 34, 52, 0.9);
  border: 1px solid rgba(42, 65, 90, 0.4);
  border-top-left-radius: 4px;
}

.chat-row--user .chat-bubble {
  background: rgba(37, 99, 235, 0.15);
  border: 1px solid rgba(37, 99, 235, 0.25);
  border-top-right-radius: 4px;
  text-align: right;
}

.chat-bubble__content {
  white-space: pre-wrap;
  line-height: 1.65;
  font-size: 0.95rem;
}

.chat-bubble__time {
  margin-top: 0.4rem;
  font-size: 0.72rem;
  color: #6f8aa8;
}

.chat-empty {
  text-align: center;
  padding: 3rem 1rem;
  color: #6f8aa8;
}

.chat-empty-icon {
  font-size: 2.5rem;
  margin-bottom: 0.5rem;
}

.chat-empty p {
  margin: 0;
  font-size: 0.92rem;
  line-height: 1.6;
}

.chat-input-area {
  display: flex;
  gap: 0.5rem;
  padding: 0.75rem 1rem;
  border-top: 1px solid rgba(28, 45, 65, 0.5);
  background: rgba(8, 15, 24, 0.6);
  flex-shrink: 0;
}

.chat-input-area textarea {
  flex: 1;
  border: 1px solid rgba(34, 52, 73, 0.6);
  background: rgba(10, 18, 28, 0.8);
  color: #eef5ff;
  border-radius: 14px;
  padding: 0.7rem 0.9rem;
  resize: none;
  font-size: 0.92rem;
  line-height: 1.5;
  min-height: 44px;
  max-height: 120px;
}

.chat-input-area textarea:focus {
  outline: none;
  border-color: rgba(255, 138, 76, 0.5);
}

.chat-send-btn {
  width: 44px;
  height: 44px;
  border-radius: 14px;
  border: none;
  background: linear-gradient(135deg, #ff8a4c, #ff6b4a);
  color: #fff;
  font-size: 1.2rem;
  cursor: pointer;
  display: grid;
  place-items: center;
  flex-shrink: 0;
  transition: opacity 0.15s;
}

.chat-send-btn:disabled {
  opacity: 0.35;
  cursor: default;
}

.chat-send-btn:not(:disabled):hover {
  opacity: 0.9;
}
</style>
