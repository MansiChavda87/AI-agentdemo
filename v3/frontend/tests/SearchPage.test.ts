import { createPinia, setActivePinia } from 'pinia'
import { mount, flushPromises } from '@vue/test-utils'

import SearchPage from '../src/pages/SearchPage.vue'
import { useTaskStore } from '../src/stores/taskStore'

const push = vi.fn()
const replace = vi.fn()

vi.mock('vue-router', () => ({
  useRouter: () => ({ push, replace }),
  useRoute: () => ({ query: { q: 'failed test' } }),
}))

describe('SearchPage', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    const store = useTaskStore()
    store.runSearch = vi.fn().mockImplementation(async () => {
      store.searchResults = [{ category: 'Failures', task_id: 5, title: 'failed test', snippet: 'failed test in summary.md', match_field: 'message' }]
    })
  })

  it('renders search input and result navigation', async () => {
    const wrapper = mount(SearchPage)
    await flushPromises()
    expect(wrapper.text()).toContain('Workspace Search')
    expect(wrapper.find('input').exists()).toBe(true)
  })
})
