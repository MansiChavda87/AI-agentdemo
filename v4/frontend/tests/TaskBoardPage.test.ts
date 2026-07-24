import { createPinia, setActivePinia } from 'pinia'
import { mount, flushPromises } from '@vue/test-utils'

import TaskBoardPage from '../src/pages/TaskBoardPage.vue'
import { useTaskStore } from '../src/stores/taskStore'

class MockEventSource {
  onmessage: ((event: MessageEvent) => void) | null = null
  onerror: (() => void) | null = null
  close = vi.fn()
}

vi.mock('vue-router', () => ({
  useRoute: () => ({ params: { id: '1' } }),
}))

describe('TaskBoardPage', () => {
  beforeEach(() => {
    vi.stubGlobal('EventSource', MockEventSource as unknown as typeof EventSource)
    setActivePinia(createPinia())
    const store = useTaskStore()
    store.loadTask = vi.fn().mockImplementation(async () => {
      store.selectedTask = {
        id: 1,
        workspace_id: 1,
        title: 'Markdown Improvement Loop',
        request: 'Create summary.md',
        status: 'waiting_for_human',
        current_stage: 'human_gate',
        max_attempts: 4,
        current_attempt: 2,
        model_name: 'qwen3:8b',
        requires_human_approval: true,
        task_type: 'volume_1_demo',
        final_output: 'Original answer ready for follow-up',
        final_report: null,
        blocker_report: null,
        created_at: '2026-07-22T00:00:00Z',
        updated_at: '2026-07-22T00:00:00Z',
        completed_at: null,
      }
      store.events = [
        {
          id: 1,
          task_id: 1,
          attempt_id: 1,
          event_type: 'evaluation_failed',
          stage: 'test',
          status: 'failed',
          message: 'Missing required heading: ## Risks',
          tool_name: null,
          tool_input: null,
          tool_output: null,
          observation: null,
          evidence: 'Heading not found',
          duration_ms: null,
          created_at: '2026-07-22T00:00:00Z',
        },
        {
          id: 2,
          task_id: 1,
          attempt_id: 2,
          event_type: 'retry_started',
          stage: 'test',
          status: 'retrying',
          message: 'Attempt 2 will use the exact failures from attempt 1.',
          tool_name: null,
          tool_input: null,
          tool_output: null,
          observation: null,
          evidence: null,
          duration_ms: null,
          created_at: '2026-07-22T00:00:00Z',
        },
      ]
      store.stateDetails = {
        goal: 'Create an accepted summary.md',
        status: 'waiting_for_human',
        current_stage: 'human_gate',
        attempt: 2,
        max_attempts: 4,
        files_inspected: ['source.md'],
        files_changed: ['summary.md'],
        failures: [],
        evidence: ['Accepted by evaluator on attempt 2'],
      }
      store.files = []
      store.evidence = ['Accepted by evaluator on attempt 2']
      store.conversationMessages = [
        {
          id: 0,
          role: 'assistant',
          content: 'Original answer ready for follow-up',
          created_at: '2026-07-22T00:00:00Z',
        },
      ]
    })
    store.openTaskStream = vi.fn().mockReturnValue(new MockEventSource())
    store.approve = vi.fn().mockResolvedValue(undefined)
    store.sendFollowUp = vi.fn().mockResolvedValue(undefined)
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('shows the task timeline, retry state, human approval controls, and follow-up chat panel', async () => {
    const wrapper = mount(TaskBoardPage)
    await flushPromises()
    expect(wrapper.text()).toContain('Markdown Improvement Loop')
    expect(wrapper.text()).toContain('Missing required heading: ## Risks')
    expect(wrapper.text()).toContain('Attempt 2 will use the exact failures from attempt 1.')
    expect(wrapper.text()).toContain('Retry')
    expect(wrapper.text()).toContain('Approve')
    expect(wrapper.text()).toContain('Continue This Task')
    await wrapper.find('textarea').setValue('Rewrite this in simpler language.')
    await wrapper.find('form').trigger('submit.prevent')
    await flushPromises()
    const store = useTaskStore()
    expect(store.sendFollowUp).toHaveBeenCalledWith(1, 'Rewrite this in simpler language.')
  })
})
