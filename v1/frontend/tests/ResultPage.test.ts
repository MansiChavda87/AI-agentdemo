import { createPinia, setActivePinia } from 'pinia'
import { mount } from '@vue/test-utils'

import ResultPage from '../src/pages/ResultPage.vue'
import { useExerciseStore } from '../src/stores/exerciseStore'

const push = vi.fn()

vi.mock('vue-router', () => ({
  useRouter: () => ({ push }),
}))

describe('ResultPage', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    const store = useExerciseStore()
    store.exercises = [
      { id: 1, scenario: 'A' },
      { id: 2, scenario: 'B' },
      { id: 3, scenario: 'C' },
      { id: 4, scenario: 'D' },
    ]
    store.answers = [
      { exercise_id: 1, selected_answer: 'single_call', correct: true, explanation: 'one', correct_answer: 'single_call' },
      { exercise_id: 2, selected_answer: 'agent_loop', correct: true, explanation: 'two', correct_answer: 'agent_loop' },
      { exercise_id: 3, selected_answer: 'single_call', correct: true, explanation: 'three', correct_answer: 'single_call' },
      { exercise_id: 4, selected_answer: 'single_call', correct: false, explanation: 'four', correct_answer: 'agent_loop' },
    ]
  })

  it('shows the final score', () => {
    const wrapper = mount(ResultPage)
    expect(wrapper.text()).toContain('Score: 3/4')
    expect(wrapper.text()).toContain('Percentage: 75%')
  })
})
