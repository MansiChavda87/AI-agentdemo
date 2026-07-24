import { createRouter, createWebHistory } from 'vue-router'
import ChatPage from '../pages/ChatPage.vue'
import TasksPage from '../pages/TasksPage.vue'

const routes = [
  { path: '/', name: 'chat', component: ChatPage },
  { path: '/tasks', name: 'tasks', component: TasksPage },
]

export default createRouter({ history: createWebHistory(), routes })
