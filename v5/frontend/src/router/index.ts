import { createRouter, createWebHistory } from 'vue-router'
import ChatPage from '../pages/ChatPage.vue'
import TasksPage from '../pages/TasksPage.vue'
import KnowledgePage from '../pages/KnowledgePage.vue'

const routes = [
  { path: '/', name: 'chat', component: ChatPage },
  { path: '/tasks', name: 'tasks', component: TasksPage },
  { path: '/knowledge', name: 'knowledge', component: KnowledgePage },
]

export default createRouter({ history: createWebHistory(), routes })
