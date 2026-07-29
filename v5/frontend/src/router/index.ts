import { createRouter, createWebHistory } from 'vue-router'
import ChatPage from '../pages/ChatPage.vue'
import TasksPage from '../pages/TasksPage.vue'
import KnowledgePage from '../pages/KnowledgePage.vue'
import SettingsPage from '../pages/SettingsPage.vue'

const routes = [
  { path: '/', name: 'chat', component: ChatPage },
  { path: '/tasks', name: 'tasks', component: TasksPage },
  { path: '/knowledge', name: 'knowledge', component: KnowledgePage },
  { path: '/settings', name: 'settings', component: SettingsPage },
]

export default createRouter({ history: createWebHistory(), routes })
