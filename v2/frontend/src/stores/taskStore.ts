import { defineStore } from 'pinia'

import {
  approveTask,
  createPlan,
  createTask,
  fetchDemo,
  fetchModels,
  fetchTask,
  fetchTaskEvents,
  fetchTaskEvidence,
  fetchTaskFiles,
  fetchTasks,
  fetchTaskState,
  fetchWorkspaces,
  rejectTask,
  requestTaskChanges,
  resetDemo,
  searchAll,
  startTask,
} from '../api/tasks'
import type { DemoSummary, ModelInfo, SearchResult, Task, TaskEvent, TaskFile, TaskPlan, TaskState, Workspace } from '../types'

export const useTaskStore = defineStore('task-store', {
  state: () => ({
    tasks: [] as Task[],
    workspaces: [] as Workspace[],
    selectedTask: null as Task | null,
    plan: null as TaskPlan | null,
    events: [] as TaskEvent[],
    stateDetails: null as TaskState | null,
    files: [] as TaskFile[],
    evidence: [] as string[],
    searchResults: [] as SearchResult[],
    modelInfo: null as ModelInfo | null,
    demo: null as DemoSummary | null,
    loading: false,
    actionLoading: false,
    errorMessage: '',
    streamStatus: 'idle' as 'idle' | 'connected' | 'reconnecting',
  }),
  getters: {
    groupedSearchResults(state) {
      return state.searchResults.reduce<Record<string, SearchResult[]>>((groups, result) => {
        groups[result.category] ||= []
        groups[result.category].push(result)
        return groups
      }, {})
    },
    waitingForApproval(state) {
      return state.tasks.filter((task) => task.status === 'waiting_for_human')
    },
    runningTasks(state) {
      return state.tasks.filter((task) => task.status === 'running')
    },
    blockedTasks(state) {
      return state.tasks.filter((task) => task.status === 'blocked')
    },
    completedTasks(state) {
      return state.tasks.filter((task) => task.status === 'completed')
    },
  },
  actions: {
    async bootstrap() {
      this.loading = true
      this.errorMessage = ''
      try {
        const [tasks, workspaces, modelInfo, demo] = await Promise.all([
          fetchTasks(),
          fetchWorkspaces(),
          fetchModels(),
          fetchDemo(),
        ])
        this.tasks = tasks
        this.workspaces = workspaces
        this.modelInfo = modelInfo
        this.demo = demo
      } catch {
        this.errorMessage = 'We could not load the NightMule workspace right now.'
      } finally {
        this.loading = false
      }
    },
    async loadTask(taskId: number) {
      this.loading = true
      this.errorMessage = ''
      try {
        const [task, events, stateDetails, files, evidence] = await Promise.all([
          fetchTask(taskId),
          fetchTaskEvents(taskId),
          fetchTaskState(taskId),
          fetchTaskFiles(taskId),
          fetchTaskEvidence(taskId),
        ])
        this.selectedTask = task
        this.events = events
        this.stateDetails = stateDetails
        this.files = files
        this.evidence = evidence.items
      } catch {
        this.errorMessage = 'We could not load this task board.'
      } finally {
        this.loading = false
      }
    },
    async createNewTask(payload: Record<string, unknown>) {
      this.actionLoading = true
      this.errorMessage = ''
      try {
        const task = await createTask(payload)
        this.tasks.unshift(task)
        return task
      } catch {
        this.errorMessage = 'We could not create that task.'
        return null
      } finally {
        this.actionLoading = false
      }
    },
    async generatePlan(taskId: number) {
      this.actionLoading = true
      try {
        this.plan = await createPlan(taskId)
        return this.plan
      } catch {
        this.errorMessage = 'We could not create a bounded plan.'
        return null
      } finally {
        this.actionLoading = false
      }
    },
    async launchTask(taskId: number) {
      this.actionLoading = true
      try {
        const task = await startTask(taskId)
        this.selectedTask = task
        await this.refreshTask(taskId)
      } catch {
        this.errorMessage = 'We could not start the task.'
      } finally {
        this.actionLoading = false
      }
    },
    async refreshTask(taskId: number) {
      const [task, events, stateDetails, files, evidence] = await Promise.all([
        fetchTask(taskId),
        fetchTaskEvents(taskId),
        fetchTaskState(taskId),
        fetchTaskFiles(taskId),
        fetchTaskEvidence(taskId),
      ])
      this.selectedTask = task
      this.events = events
      this.stateDetails = stateDetails
      this.files = files
      this.evidence = evidence.items
      this.tasks = this.tasks.map((item) => (item.id === task.id ? task : item))
    },
    openTaskStream(taskId: number) {
      const url = `${import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api'}/tasks/${taskId}/stream`
      const source = new EventSource(url)
      this.streamStatus = 'connected'

      source.onmessage = async () => {
        await this.refreshTask(taskId)
      }

      source.onerror = () => {
        this.streamStatus = 'reconnecting'
        source.close()
      }

      return source
    },
    async approve(taskId: number, reason?: string) {
      await approveTask(taskId, reason)
      await this.refreshTask(taskId)
    },
    async reject(taskId: number, reason: string) {
      await rejectTask(taskId, reason)
      await this.refreshTask(taskId)
    },
    async requestChanges(taskId: number, reason: string) {
      await requestTaskChanges(taskId, reason)
      await this.refreshTask(taskId)
    },
    async runSearch(query: string) {
      if (!query.trim()) {
        this.searchResults = []
        return
      }
      try {
        const response = await searchAll(query)
        this.searchResults = response.results
      } catch {
        this.errorMessage = 'Search is temporarily unavailable.'
      }
    },
    async resetVolumeDemo() {
      try {
        this.demo = await resetDemo()
        await this.bootstrap()
      } catch {
        this.errorMessage = 'We could not reset the Volume 1 demo.'
      }
    },
  },
})
