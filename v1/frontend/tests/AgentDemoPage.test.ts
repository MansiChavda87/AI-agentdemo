import { mount } from '@vue/test-utils'

import AgentDemoPage from '../src/pages/AgentDemoPage.vue'

class MockEventSource {
  static instance: MockEventSource | null = null
  onmessage: ((event: MessageEvent) => void) | null = null
  onerror: (() => void) | null = null

  constructor(_url: string) {
    MockEventSource.instance = this
  }

  close() {}
}

describe('AgentDemoPage', () => {
  beforeEach(() => {
    vi.stubGlobal('EventSource', MockEventSource as unknown as typeof EventSource)
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    MockEventSource.instance = null
  })

  it('updates step states correctly', async () => {
    const wrapper = mount(AgentDemoPage)
    await wrapper.find('button').trigger('click')

    MockEventSource.instance?.onmessage?.(
      new MessageEvent('message', {
        data: JSON.stringify({ step: 'Inspect repository', state: 'running', message: 'Inspecting repository' }),
      }),
    )
    await wrapper.vm.$nextTick()

    expect(wrapper.text()).toContain('Inspecting repository')

    MockEventSource.instance?.onmessage?.(
      new MessageEvent('message', {
        data: JSON.stringify({ step: 'Acceptance check', state: 'completed', message: 'Acceptance check passed' }),
      }),
    )
    await wrapper.vm.$nextTick()

    expect(wrapper.text()).toContain('Acceptance check passed')
  })
})
