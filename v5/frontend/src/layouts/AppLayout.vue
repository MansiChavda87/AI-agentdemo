<template>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="brand">
        <span class="brand-icon">AI</span>
        <span class="brand-text">AI-Agent Demo v5</span>
      </div>

      <div class="mode-toggle">
        <button :class="['mode-btn', { active: store.mode === 'user' }]" @click="store.setMode('user')">
          <span class="mode-icon">U</span> User
        </button>
        <button :class="['mode-btn', { active: store.mode === 'developer' }]" @click="store.setMode('developer')">
          <span class="mode-icon">D</span> Dev
        </button>
        <button :class="['mode-btn', { active: store.mode === 'hermes' }]" @click="store.setMode('hermes')">
          <span class="mode-icon">H</span> Hermes
        </button>
      </div>

      <nav class="nav">
        <RouterLink to="/" class="nav-link">
          <span class="nav-icon">C</span> Chat
        </RouterLink>
        <RouterLink to="/tasks" class="nav-link">
          <span class="nav-icon">T</span> Tasks
        </RouterLink>
        <RouterLink to="/knowledge" class="nav-link" v-if="store.mode !== 'user'">
          <span class="nav-icon">K</span> Knowledge
        </RouterLink>
        <RouterLink to="/settings" class="nav-link">
          <span class="nav-icon">S</span> Settings
        </RouterLink>
      </nav>

      <div class="sidebar-section">
        <div class="sidebar-label">Conversations</div>
        <div class="conv-list">
          <button
            v-for="conv in store.conversations.slice(0, 10)"
            :key="conv.id"
            :class="['conv-item', { active: store.currentConv?.id === conv.id }]"
            @click="store.selectConversation(conv.id)"
          >
            <div class="conv-title">{{ conv.title }}</div>
            <div class="conv-meta">{{ conv.message_count }} msgs · {{ conv.mode }}</div>
          </button>
          <p v-if="!store.conversations.length" class="conv-empty">No conversations yet</p>
        </div>
      </div>

      <div class="sidebar-footer">
        <span class="footer-chip">MCP Tools</span>
        <span class="footer-chip">ArXiv</span>
        <span class="footer-chip">KB</span>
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

onMounted(() => {
  store.loadConversations()
  store.loadAgentInfo()
})
</script>

<style scoped>
.app-shell { display: flex; height: 100vh; background: #070d16; color: #e8edf4; }

.sidebar {
  width: 250px;
  display: flex;
  flex-direction: column;
  border-right: 1px solid rgba(34, 52, 73, 0.25);
  background: rgba(7, 13, 20, 0.95);
  padding: 0.65rem;
  gap: 0.35rem;
  flex-shrink: 0;
}

.brand { display: flex; align-items: center; gap: 0.45rem; padding: 0.4rem 0.6rem; font-size: 1.05rem; font-weight: 700; letter-spacing: -0.02em; }
.brand-icon {
  width: 1.7rem;
  height: 1.7rem;
  display: grid;
  place-items: center;
  border-radius: 0.45rem;
  background: linear-gradient(135deg, #ff8a4c, #ff6b4a);
  color: #fff;
  font-size: 0.68rem;
}
.brand-text { background: linear-gradient(135deg, #ff8a4c, #ff6b4a); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text; }

.mode-toggle { display: flex; gap: 0.2rem; padding: 0.15rem; border-radius: 8px; background: rgba(10, 18, 28, 0.5); }
.mode-btn {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.25rem;
  padding: 0.35rem 0.4rem;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: #6f8aa8;
  font-size: 0.74rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.12s;
}
.mode-btn.active { background: rgba(255, 138, 76, 0.1); color: #ffb88a; }
.mode-icon {
  width: 1rem;
  height: 1rem;
  display: inline-grid;
  place-items: center;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.05);
  font-size: 0.65rem;
}

.nav { display: flex; flex-direction: column; gap: 0.1rem; }

.nav-link {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  padding: 0.55rem 0.7rem;
  border-radius: 8px;
  color: #aec2d8;
  font-size: 0.85rem;
  font-weight: 500;
  text-decoration: none;
  transition: all 0.1s;
}
.nav-link:hover { background: rgba(19, 34, 53, 0.5); color: #e8edf4; }
.nav-link.router-link-active { background: rgba(255, 138, 76, 0.07); color: #ffb88a; }
.nav-icon {
  width: 1rem;
  color: #6f8aa8;
  font-size: 0.78rem;
  text-align: center;
}

.sidebar-section { flex: 1; display: flex; flex-direction: column; gap: 0.2rem; overflow: hidden; }
.sidebar-label { font-size: 0.68rem; font-weight: 600; color: #6f8aa8; text-transform: uppercase; letter-spacing: 0.08em; padding: 0.4rem 0.6rem 0.15rem; }

.conv-list { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 0.1rem; }
.conv-item {
  text-align: left;
  padding: 0.4rem 0.6rem;
  border-radius: 6px;
  border: none;
  background: transparent;
  color: #aec2d8;
  cursor: pointer;
  font-size: 0.8rem;
  transition: all 0.1s;
}
.conv-item:hover { background: rgba(19, 34, 53, 0.4); color: #e8edf4; }
.conv-item.active { background: rgba(255, 138, 76, 0.06); color: #ffb88a; }
.conv-title { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.conv-meta { font-size: 0.65rem; color: #6f8aa8; margin-top: 0.05rem; }
.conv-empty { font-size: 0.75rem; color: #6f8aa8; padding: 0.4rem 0.6rem; }

.sidebar-footer { display: flex; gap: 0.2rem; padding: 0.4rem 0.6rem; border-top: 1px solid rgba(34, 52, 73, 0.15); flex-wrap: wrap; }
.footer-chip { font-size: 0.62rem; padding: 0.15rem 0.35rem; border-radius: 5px; background: rgba(255, 138, 76, 0.06); color: #ffb88a; font-weight: 600; }

.main { flex: 1; display: flex; flex-direction: column; min-width: 0; }
</style>
