from dataclasses import dataclass

from app.core.exceptions import NotFoundError
from app.schemas.exercise import AnswerType


@dataclass(frozen=True)
class ExerciseDefinition:
    id: int
    scenario: str
    correct_answer: AnswerType
    fallback_explanation: str


EXERCISES: tuple[ExerciseDefinition, ...] = (
    ExerciseDefinition(
        id=1,
        scenario="Summarise an email once.",
        correct_answer=AnswerType.single_call,
        fallback_explanation="This is a single call because the model receives one request, produces one response, and does not need to act again based on new observations.",
    ),
    ExerciseDefinition(
        id=2,
        scenario="Open a repository, run tests, repair failures, and rerun.",
        correct_answer=AnswerType.agent_loop,
        fallback_explanation="This is an agent loop because the system must take actions, observe results, decide on repairs, and repeat until the tests pass.",
    ),
    ExerciseDefinition(
        id=3,
        scenario="Translate a paragraph.",
        correct_answer=AnswerType.single_call,
        fallback_explanation="This is a single call because translation usually needs one input and one output without repeated tool use or observation.",
    ),
    ExerciseDefinition(
        id=4,
        scenario="Monitor a task until an acceptance check passes.",
        correct_answer=AnswerType.agent_loop,
        fallback_explanation="This is an agent loop because the system keeps checking progress, observing the result, and repeating until the acceptance condition is satisfied.",
    ),
)


def list_exercises() -> list[dict[str, object]]:
    return [{"id": exercise.id, "scenario": exercise.scenario} for exercise in EXERCISES]


def get_exercise(exercise_id: int) -> ExerciseDefinition:
    for exercise in EXERCISES:
        if exercise.id == exercise_id:
            return exercise
    raise NotFoundError(f"Exercise {exercise_id} was not found.")


def check_answer(exercise_id: int, selected_answer: AnswerType) -> bool:
    exercise = get_exercise(exercise_id)
    return exercise.correct_answer == selected_answer
