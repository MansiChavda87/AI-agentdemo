import { createPinia, setActivePinia } from 'pinia'
import { mount } from '@vue/test-utils'

import DemoPage from '../src/pages/DemoPage.vue'
import { useTaskStore } from '../src/stores/taskStore'

const push = vi.fn()

vi.mock('vue-router', () => ({
  useRouter: () => ({ push }),
}))

describe('DemoPage', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    const store = useTaskStore()
    store.demo = { task_id: 1, title: 'Markdown Improvement Loop', status: 'draft', current_stage: 'task', request: 'demo request' }
    store.events = []
    store.generatePlan = vi.fn().mockResolvedValue({})
    store.launchTask = vi.fn().mockResolvedValue(undefined)
    store.resetVolumeDemo = vi.fn().mockResolvedValue(undefined)
  })

  it('renders the volume 1 controls', async () => {
    const wrapper = mount(DemoPage)
    expect(wrapper.text()).toContain('Volume 1 Demo')
    expect(wrapper.text()).toContain('Start Demo')
    expect(wrapper.text()).toContain('Reset Demo')
  })
})
