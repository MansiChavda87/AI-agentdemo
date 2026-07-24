import { defineStore } from 'pinia'
import { api } from '../api/client'
import type { Conversation, ConversationSummary, Message } from '../types'

export const useChatStore = defineStore('chat', {
  state: () => ({
    conversations: [] as ConversationSummary[],
    currentConv: null as Conversation | null,
    loading: false,
    sending: false,
    error: '',
  }),

  getters: {
    messages: (state) => state.currentConv?.messages || [],
  },

  actions: {
    async loadConversations() {
      this.loading = true
      try { this.conversations = await api.listConversations() }
      catch { this.error = 'Failed to load conversations' }
      finally { this.loading = false }
    },

    async createConversation() {
      this.loading = true
      try {
        const conv = await api.createConversation()
        this.currentConv = conv
        await this.loadConversations()
      } catch { this.error = 'Failed to create conversation' }
      finally { this.loading = false }
    },

    async selectConversation(id: string) {
      this.loading = true
      try { this.currentConv = await api.getConversation(id) }
      catch { this.error = 'Failed to load conversation' }
      finally { this.loading = false }
    },

    async sendMessage(text: string) {
      if (!this.currentConv) return
      this.sending = true
      try {
        const result = await api.sendMessage(this.currentConv.id, text)
        if (this.currentConv) {
          this.currentConv.messages.push(result.user_message)
          this.currentConv.messages.push(result.assistant_message)
          this.currentConv.updated_at = result.assistant_message.timestamp
        }
        await this.loadConversations()
      } catch { this.error = 'Failed to send message' }
      finally { this.sending = false }
    },
  },
})
