<template>
  <div class="app-shell">
    <header class="topbar">
      <div class="brand-block">
        <div class="brand">NightMule</div>
        <div class="workspace-name">Volume 1 Agent Board</div>
      </div>
      <input v-model="headerSearch" class="search-input" placeholder="Search tasks, files, failures, commands, evidence..." @keyup.enter="goSearch" />
      <div class="header-actions">
        <div class="meta-chip">{{ store.modelInfo?.model || 'loading model...' }}</div>
        <div class="meta-chip" :class="{ online: store.modelInfo?.ollama_available }">
          {{ store.modelInfo?.ollama_available ? 'Ollama connected' : 'Ollama fallback' }}
        </div>
        <button class="ghost-button" @click="toggleTheme">Theme</button>
        <div class="meta-chip">User Menu</div>
      </div>
    </header>

    <div class="workspace-shell">
      <aside class="sidebar">
        <RouterLink class="nav-link" to="/tasks/new">New Task</RouterLink>
        <RouterLink class="nav-link" to="/">All Tasks</RouterLink>
        <RouterLink class="nav-link" to="/tasks">Running</RouterLink>
        <RouterLink class="nav-link" to="/search">Waiting for Approval</RouterLink>
        <RouterLink class="nav-link" to="/demo/volume-1">Volume 1 Demo</RouterLink>
        <RouterLink class="nav-link" to="/settings">Settings</RouterLink>
        <p class="sidebar-title">Recent task sessions</p>
        <SidebarTaskList :tasks="store.tasks.slice(0, 6)" />
      </aside>

      <main class="content-area">
        <RouterView />
      </main>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import SidebarTaskList from '../components/task/SidebarTaskList.vue'
import { useTaskStore } from '../stores/taskStore'

const store = useTaskStore()
const router = useRouter()
const headerSearch = ref('')

onMounted(() => {
  if (!store.tasks.length) {
    store.bootstrap()
  }
})

function goSearch() {
  router.push({ path: '/search', query: { q: headerSearch.value } })
}

function toggleTheme() {
  document.body.classList.toggle('light-theme')
}
</script>
