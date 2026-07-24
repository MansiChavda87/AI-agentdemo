import { createRouter, createWebHistory } from 'vue-router'

import DashboardPage from '../pages/DashboardPage.vue'
import DemoPage from '../pages/DemoPage.vue'
import NewTaskPage from '../pages/NewTaskPage.vue'
import SearchPage from '../pages/SearchPage.vue'
import SettingsPage from '../pages/SettingsPage.vue'
import TaskBoardPage from '../pages/TaskBoardPage.vue'
import TasksPage from '../pages/TasksPage.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: DashboardPage },
    { path: '/tasks', component: TasksPage },
    { path: '/tasks/new', component: NewTaskPage },
    { path: '/tasks/:id', component: TaskBoardPage },
    { path: '/search', component: SearchPage },
    { path: '/demo/volume-1', component: DemoPage },
    { path: '/settings', component: SettingsPage },
  ],
})

export default router
