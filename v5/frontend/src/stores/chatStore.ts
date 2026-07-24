import { defineStore } from 'pinia'
import { api } from '../api/client'
import type { Conversation, ConversationSummary } from '../types'

export const useChatStore = defineStore('chat', {
  state: () => ({
    conversations: [] as ConversationSummary[],
    currentConv: null as Conversation | null,
    loading: false,
    sending: false,
    error: '',
    mode: 'user' as 'user' | 'developer',
    agentInfo: null as any,
    lastToolTrace: null as string | null,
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

    async loadAgentInfo() {
      try { this.agentInfo = await api.getAgentInfo() }
      catch { /* ignore */ }
    },

    async createConversation() {
      this.loading = true
      try {
        const conv = await api.createConversation('New Chat', this.mode)
        this.currentConv = conv
        this.lastToolTrace = null
        await this.loadConversations()
      } catch { this.error = 'Failed to create conversation' }
      finally { this.loading = false }
    },

    async selectConversation(id: string) {
      this.loading = true
      try {
        const conv = await api.getConversation(id)
        this.currentConv = conv
        this.mode = conv.mode || 'user'
        this.lastToolTrace = null
      } catch { this.error = 'Failed to load conversation' }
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
          this.currentConv.mode = result.mode
        }
        if (result.mode === 'developer') {
          this.lastToolTrace = JSON.stringify(
            result.tool_trace?.length
              ? result.tool_trace
              : [{ info: 'No tools were used for this response.' }],
            null,
            2,
          )
        }
        await this.loadConversations()
      } catch { this.error = 'Failed to send message' }
      finally { this.sending = false }
    },

    async setMode(mode: 'user' | 'developer') {
      this.mode = mode
      if (this.currentConv) {
        try {
          await api.setMode(this.currentConv.id, mode)
          this.currentConv.mode = mode
        } catch { /* ignore */ }
      }
    },
  },
})
