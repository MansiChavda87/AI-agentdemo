import { createRouter, createWebHistory } from 'vue-router'

import AgentDemoPage from '../pages/AgentDemoPage.vue'
import ExercisePage from '../pages/ExercisePage.vue'
import HomePage from '../pages/HomePage.vue'
import PreviousAttemptsPage from '../pages/PreviousAttemptsPage.vue'
import ResultPage from '../pages/ResultPage.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: HomePage },
    { path: '/exercise', name: 'exercise', component: ExercisePage },
    { path: '/results', name: 'results', component: ResultPage },
    { path: '/agent-demo', name: 'agent-demo', component: AgentDemoPage },
    { path: '/attempts', name: 'attempts', component: PreviousAttemptsPage },
  ],
})

export default router
