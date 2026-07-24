from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.exercise import AnswerType


class SubmittedAnswer(BaseModel):
    exercise_id: int = Field(gt=0)
    selected_answer: AnswerType


class AttemptCreateRequest(BaseModel):
    submitted_answers: list[SubmittedAnswer] = Field(min_length=1)


class AttemptResponse(BaseModel):
    id: int
    score: int
    total_exercises: int
    percentage: float
    submitted_answers: list[SubmittedAnswer]
    created_at: datetime

    model_config = {"from_attributes": True}
