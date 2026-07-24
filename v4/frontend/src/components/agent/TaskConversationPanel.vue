<template>
  <section class="conversation-panel stack">
    <div class="conversation-header">
      <div>
        <h3>Continue This Task</h3>
        <p>Ask a follow-up, request a rewrite, or refine the answer without creating a new task.</p>
      </div>
      <span>{{ messages.length }} messages</span>
    </div>

    <div class="conversation-list">
      <article v-for="message in messages" :key="`${message.role}-${message.id}-${message.created_at}`" :class="['conversation-item', `conversation-item--${message.role}`]">
        <div class="conversation-item__meta">
          <strong>{{ message.role === 'user' ? 'You' : 'Assistant' }}</strong>
          <span>{{ formatTimestamp(message.created_at) }}</span>
        </div>
        <pre class="conversation-item__content">{{ message.content }}</pre>
      </article>
      <p v-if="!messages.length" class="conversation-empty">The first assistant answer will appear here, and then you can continue the same task.</p>
    </div>

    <form class="conversation-form" @submit.prevent="submit">
      <textarea
        v-model="draft"
        rows="4"
        :disabled="loading"
        placeholder="Example: create hello.txt with HTML for 'hello world!', read faq.md, rewrite this, or answer a follow-up..."
      />
      <div class="conversation-actions">
        <span class="conversation-hint">This stays inside the current task and can also create, read, or update workspace files.</span>
        <button class="btn btn-primary" type="submit" :disabled="loading || !draft.trim()">
          {{ loading ? 'Sending...' : 'Send' }}
        </button>
      </div>
    </form>
  </section>
</template>

<script setup lang="ts">
import { ref } from 'vue'

import type { ConversationMessage } from '../../types'

const props = defineProps<{
  messages: ConversationMessage[]
  loading: boolean
}>()

const emit = defineEmits<{
  send: [message: string]
}>()

const draft = ref('')

function submit() {
  const message = draft.value.trim()
  if (!message) return
  emit('send', message)
  draft.value = ''
}

function formatTimestamp(value: string) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return date.toLocaleString()
}
</script>

<style scoped>
.conversation-panel {
  padding: 1.1rem;
  border-radius: 24px;
  background: rgba(14, 24, 36, 0.92);
  border: 1px solid #1c2d41;
}

.conversation-header {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  align-items: start;
}

.conversation-header h3,
.conversation-header p {
  margin: 0;
}

.conversation-header p {
  margin-top: 0.35rem;
  color: #9db4ca;
}

.conversation-header span,
.conversation-hint {
  color: #8fb4d8;
  font-size: 0.9rem;
}

.conversation-list {
  display: grid;
  gap: 0.85rem;
}

.conversation-item {
  padding: 0.95rem 1rem;
  border-radius: 18px;
  border: 1px solid #22364b;
  background: rgba(9, 17, 26, 0.82);
}

.conversation-item--user {
  border-color: #31517a;
  background: rgba(18, 34, 54, 0.9);
}

.conversation-item__meta {
  display: flex;
  justify-content: space-between;
  gap: 0.75rem;
  margin-bottom: 0.55rem;
}

.conversation-item__meta span {
  color: #8fb4d8;
  font-size: 0.86rem;
}

.conversation-item__content {
  margin: 0;
  white-space: pre-wrap;
  line-height: 1.65;
  font-family: inherit;
}

.conversation-empty {
  margin: 0;
  color: #9db4ca;
}

.conversation-form {
  display: grid;
  gap: 0.8rem;
}

.conversation-form textarea {
  width: 100%;
  resize: vertical;
  min-height: 110px;
}

.conversation-actions {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  align-items: center;
}

@media (max-width: 800px) {
  .conversation-header,
  .conversation-item__meta,
  .conversation-actions {
    display: grid;
    grid-template-columns: 1fr;
  }
}
</style>
