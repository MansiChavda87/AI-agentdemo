from enum import Enum

from pydantic import BaseModel, Field


class AnswerType(str, Enum):
    single_call = "single_call"
    agent_loop = "agent_loop"


class ExercisePublic(BaseModel):
    id: int
    scenario: str


class ExerciseCheckRequest(BaseModel):
    exercise_id: int = Field(gt=0)
    selected_answer: AnswerType


class ExerciseCheckResponse(BaseModel):
    correct: bool
    correct_answer: AnswerType
    explanation: str


class ExplanationRequest(BaseModel):
    exercise_id: int = Field(gt=0)
    selected_answer: AnswerType


class ExplanationResponse(BaseModel):
    explanation: str
