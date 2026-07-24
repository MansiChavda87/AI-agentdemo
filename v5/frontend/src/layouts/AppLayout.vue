<template>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="brand">
        <span class="brand-icon">🌙</span>
        <span class="brand-text">NightMule v5</span>
      </div>

      <nav class="nav">
        <RouterLink to="/" class="nav-link">
          <span class="nav-icon">💬</span>
          Chat
        </RouterLink>
        <RouterLink to="/tasks" class="nav-link">
          <span class="nav-icon">📋</span>
          Tasks
        </RouterLink>
      </nav>

      <div class="sidebar-section">
        <div class="sidebar-label">Conversations</div>
        <div class="conv-list">
          <button v-for="conv in store.conversations.slice(0, 10)" :key="conv.id" class="conv-item" @click="store.selectConversation(conv.id)">
            <div class="conv-title">{{ conv.title }}</div>
            <div class="conv-meta">{{ conv.message_count }} msgs</div>
          </button>
          <p v-if="!store.conversations.length" class="conv-empty">No conversations yet</p>
        </div>
      </div>

      <div class="sidebar-footer">
        <div class="meta-chip">Live Agent</div>
        <div class="meta-chip">Dark Factory</div>
      </div>
    </aside>

    <main class="main">
      <RouterView />
    </main>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { useChatStore } from '../stores/chatStore'

const store = useChatStore()
onMounted(() => { store.loadConversations() })
</script>

<style scoped>
.app-shell { display: flex; height: 100vh; background: #070d16; color: #e8edf4; }

.sidebar {
  width: 260px;
  display: flex;
  flex-direction: column;
  border-right: 1px solid rgba(34, 52, 73, 0.3);
  background: rgba(7, 13, 20, 0.95);
  padding: 0.75rem;
  gap: 0.5rem;
  flex-shrink: 0;
}

.brand {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 0.65rem;
  font-size: 1.1rem;
  font-weight: 700;
  letter-spacing: -0.02em;
}
.brand-icon { font-size: 1.3rem; }
.brand-text { background: linear-gradient(135deg, #ff8a4c, #ff6b4a); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text; }

.nav { display: flex; flex-direction: column; gap: 0.15rem; }

.nav-link {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.6rem 0.75rem;
  border-radius: 10px;
  color: #aec2d8;
  font-size: 0.88rem;
  font-weight: 500;
  text-decoration: none;
  transition: all 0.12s;
}
.nav-link:hover { background: rgba(19, 34, 53, 0.6); color: #e8edf4; }
.nav-link.router-link-active { background: rgba(255, 138, 76, 0.08); color: #ffb88a; }
.nav-icon { font-size: 1rem; }

.sidebar-section { flex: 1; display: flex; flex-direction: column; gap: 0.3rem; overflow: hidden; }
.sidebar-label { font-size: 0.7rem; font-weight: 600; color: #6f8aa8; text-transform: uppercase; letter-spacing: 0.08em; padding: 0.5rem 0.65rem 0.2rem; }

.conv-list { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 0.15rem; }
.conv-item {
  text-align: left;
  padding: 0.5rem 0.65rem;
  border-radius: 8px;
  border: none;
  background: transparent;
  color: #aec2d8;
  cursor: pointer;
  font-size: 0.82rem;
  transition: all 0.1s;
}
.conv-item:hover { background: rgba(19, 34, 53, 0.5); color: #e8edf4; }
.conv-title { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.conv-meta { font-size: 0.7rem; color: #6f8aa8; margin-top: 0.1rem; }
.conv-empty { font-size: 0.78rem; color: #6f8aa8; padding: 0.5rem 0.65rem; }

.sidebar-footer {
  display: flex;
  gap: 0.3rem;
  padding: 0.5rem 0.65rem;
  border-top: 1px solid rgba(34, 52, 73, 0.2);
}
.meta-chip {
  font-size: 0.68rem;
  padding: 0.2rem 0.45rem;
  border-radius: 6px;
  background: rgba(255, 138, 76, 0.08);
  color: #ffb88a;
  font-weight: 600;
}

.main { flex: 1; display: flex; flex-direction: column; min-width: 0; }
</style>
