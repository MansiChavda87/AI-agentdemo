import * as exerciseApi from '../src/api/exercises'
import { createPinia, setActivePinia } from 'pinia'
import { mount, flushPromises } from '@vue/test-utils'

import ExercisePage from '../src/pages/ExercisePage.vue'
import { useExerciseStore } from '../src/stores/exerciseStore'

vi.mock('../src/api/exercises', () => ({
  fetchExercises: vi.fn().mockResolvedValue([
    { id: 1, scenario: 'Summarise an email once.' },
    { id: 2, scenario: 'Open a repository, run tests, repair failures, and rerun.' },
    { id: 3, scenario: 'Translate a paragraph.' },
    { id: 4, scenario: 'Monitor a task until an acceptance check passes.' },
  ]),
  checkExercise: vi.fn().mockResolvedValue({
    correct: true,
    correct_answer: 'single_call',
    explanation: 'This is a single call because one input produces one response.',
  }),
}))

vi.mock('../src/api/attempts', () => ({
  createAttempt: vi.fn().mockResolvedValue({
    id: 1,
    score: 4,
    total_exercises: 4,
    percentage: 100,
    submitted_answers: [],
    created_at: '2026-07-22T00:00:00',
  }),
  fetchAttempts: vi.fn().mockResolvedValue([]),
}))

const push = vi.fn()

vi.mock('vue-router', async () => {
  const actual = await vi.importActual<typeof import('vue-router')>('vue-router')
  return {
    ...actual,
    useRouter: () => ({ push }),
    RouterLink: {
      props: ['to'],
      template: '<a><slot /></a>',
    },
  }
})

describe('ExercisePage', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    push.mockReset()
  })

  it('renders the exercise and lets the user select one answer', async () => {
    const wrapper = mount(ExercisePage, {
      global: {
        stubs: { LearningSection: true },
      },
    })
    await flushPromises()

    expect(wrapper.text()).toContain('Summarise an email once.')

    const buttons = wrapper.findAll('button')
    await buttons[0].trigger('click')
    expect(buttons[0].classes()).toContain('active')
    expect(buttons[1].classes()).not.toContain('active')
  })

  it('submits and shows the explanation', async () => {
    const wrapper = mount(ExercisePage, {
      global: {
        stubs: { LearningSection: true },
      },
    })
    await flushPromises()

    const buttons = wrapper.findAll('button')
    await buttons[0].trigger('click')
    await buttons[2].trigger('click')
    await flushPromises()

    expect(wrapper.text()).toContain('This is a single call because one input produces one response.')
    expect(wrapper.text()).toContain('Correct.')
  })

  it('loads the next exercise', async () => {
    const wrapper = mount(ExercisePage, {
      global: {
        stubs: { LearningSection: true },
      },
    })
    await flushPromises()

    const buttons = wrapper.findAll('button')
    await buttons[0].trigger('click')
    await buttons[2].trigger('click')
    await flushPromises()

    const nextButton = wrapper.findAll('button').find((button) => button.text().includes('Next Exercise'))
    expect(nextButton).toBeTruthy()
    await nextButton!.trigger('click')
    expect(wrapper.text()).toContain('Open a repository, run tests, repair failures, and rerun.')
  })

  it('shows a friendly API error', async () => {
    vi.mocked(exerciseApi.fetchExercises).mockRejectedValueOnce(new Error('network'))
    const wrapper = mount(ExercisePage, {
      global: {
        stubs: { LearningSection: true },
      },
    })
    await flushPromises()

    expect(wrapper.text()).toContain('We could not load the exercises right now.')
  })
})
