<template>
  <div class="kb-page">
    <div class="kb-header">
      <h1>Knowledge Base</h1>
      <p>Persistent memory across conversations — auto-summarized from chats.</p>
    </div>

    <div class="kb-search">
      <input v-model="query" placeholder="Search knowledge..." @input="search" />
    </div>

    <div v-if="results.length" class="kb-results">
      <div v-for="item in results" :key="item.topic + (item.source_url || '')" class="kb-card">
        <div class="kb-card__head">
          <strong>{{ item.topic }}</strong>
          <span class="kb-source">{{ item.source || 'chat' }}</span>
        </div>
        <p class="kb-content">{{ item.content }}</p>
        <div v-if="item.source_url" class="kb-url">{{ item.source_url }}</div>
      </div>
    </div>
    <p v-else class="kb-empty">{{ query ? 'No results found.' : 'Search the knowledge base or have conversations to build it.' }}</p>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { api } from '../api/client'

const query = ref('')
const results = ref<any[]>([])

async function search() {
  if (!query.value.trim()) { results.value = []; return }
  try { results.value = await api.getKnowledge(query.value) }
  catch { results.value = [] }
}
</script>

<style scoped>
.kb-page { padding: 1.25rem; display: grid; gap: 1rem; max-width: 800px; }
.kb-header h1 { margin: 0; font-size: 1.2rem; }
.kb-header p { margin: 0.15rem 0 0; font-size: 0.82rem; color: #8ba5c2; }
.kb-search input { font-size: 0.88rem; }
.kb-results { display: grid; gap: 0.65rem; }
.kb-card { background: rgba(14, 22, 34, 0.92); border: 1px solid rgba(34, 52, 73, 0.25); border-radius: 12px; padding: 0.85rem; }
.kb-card__head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.3rem; font-size: 0.82rem; }
.kb-source { font-size: 0.65rem; padding: 0.1rem 0.3rem; border-radius: 4px; background: rgba(255, 138, 76, 0.06); color: #ffb88a; }
.kb-content { margin: 0; font-size: 0.82rem; color: #8ba5c2; line-height: 1.5; }
.kb-url { font-size: 0.72rem; color: #7fbbff; margin-top: 0.25rem; }
.kb-empty { font-size: 0.82rem; color: #6f8aa8; }
</style>
