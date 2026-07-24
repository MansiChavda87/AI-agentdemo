from fastapi import APIRouter

from app.schemas.exercise import (
    ExerciseCheckRequest,
    ExerciseCheckResponse,
    ExercisePublic,
    ExplanationRequest,
    ExplanationResponse,
)
from app.services.exercise_service import check_answer, get_exercise, list_exercises
from app.services.ollama_service import OllamaService


router = APIRouter(prefix="/api/exercises", tags=["exercises"])
ollama_service = OllamaService()


@router.get("", response_model=list[ExercisePublic])
def get_exercises() -> list[dict[str, object]]:
    return list_exercises()


@router.post("/check", response_model=ExerciseCheckResponse)
def check_exercise(payload: ExerciseCheckRequest) -> ExerciseCheckResponse:
    exercise = get_exercise(payload.exercise_id)
    explanation = ollama_service.generate_explanation(payload.exercise_id, payload.selected_answer.value)
    return ExerciseCheckResponse(
        correct=check_answer(payload.exercise_id, payload.selected_answer),
        correct_answer=exercise.correct_answer,
        explanation=explanation,
    )


@router.post("/explanation", response_model=ExplanationResponse)
def get_exercise_explanation(payload: ExplanationRequest) -> ExplanationResponse:
    explanation = ollama_service.generate_explanation(payload.exercise_id, payload.selected_answer.value)
    return ExplanationResponse(explanation=explanation)
