import { createPinia, setActivePinia } from 'pinia'
import { mount, flushPromises } from '@vue/test-utils'

import AppLayout from '../src/layouts/AppLayout.vue'

vi.mock('../src/api/tasks', () => ({
  fetchTasks: vi.fn().mockResolvedValue([]),
  fetchWorkspaces: vi.fn().mockResolvedValue([]),
  fetchModels: vi.fn().mockResolvedValue({ model: 'qwen3:8b', provider: 'ollama', ollama_available: false }),
  fetchDemo: vi.fn().mockResolvedValue({ task_id: 1, title: 'Demo', status: 'draft', current_stage: 'task', request: 'demo' }),
}))

vi.mock('vue-router', async () => {
  const actual = await vi.importActual<typeof import('vue-router')>('vue-router')
  return {
    ...actual,
    RouterLink: { props: ['to'], template: '<a><slot /></a>' },
    RouterView: { template: '<div>view</div>' },
    useRouter: () => ({ push: vi.fn() }),
  }
})

describe('AppLayout', () => {
  it('renders the sidebar navigation', async () => {
    setActivePinia(createPinia())
    const wrapper = mount(AppLayout, {
      global: {
        stubs: {
          RouterLink: { template: '<a><slot /></a>' },
          RouterView: { template: '<div>view</div>' },
        },
      },
    })
    await flushPromises()
    expect(wrapper.text()).toContain('New Task')
    expect(wrapper.text()).toContain('Volume 1 Demo')
    expect(wrapper.find('input').attributes('placeholder')).toContain('Search tasks, files, failures, commands, evidence...')
  })
})
