import { createPinia, setActivePinia } from 'pinia'
import { mount, flushPromises } from '@vue/test-utils'

import NewTaskPage from '../src/pages/NewTaskPage.vue'
import { useTaskStore } from '../src/stores/taskStore'

const push = vi.fn()

vi.mock('vue-router', () => ({
  useRouter: () => ({ push }),
}))

describe('NewTaskPage', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    const store = useTaskStore()
    store.workspaces = [{ id: 1, name: 'Volume 1 Demo', path: '/demo', created_at: '2026-07-22T00:00:00Z' }]
    store.createNewTask = vi.fn().mockResolvedValue({ id: 10 })
    store.generatePlan = vi.fn().mockResolvedValue({})
    store.launchTask = vi.fn().mockResolvedValue(undefined)
  })

  it('renders the task creation form and submits', async () => {
    const wrapper = mount(NewTaskPage)
    expect(wrapper.text()).toContain('New Task Composer')
    await wrapper.find('form').trigger('submit.prevent')
    await flushPromises()
    expect(push).toHaveBeenCalledWith('/tasks/10')
  })
})
