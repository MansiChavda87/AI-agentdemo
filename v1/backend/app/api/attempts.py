from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.attempt import Attempt
from app.schemas.attempt import AttemptCreateRequest, AttemptResponse
from app.services.exercise_service import EXERCISES, check_answer


router = APIRouter(prefix="/api/attempts", tags=["attempts"])


@router.post("", response_model=AttemptResponse)
def create_attempt(payload: AttemptCreateRequest, db: Session = Depends(get_db)) -> Attempt:
    total = len(EXERCISES)
    score = sum(1 for item in payload.submitted_answers if check_answer(item.exercise_id, item.selected_answer))
    percentage = round((score / total) * 100, 2)
    attempt = Attempt(
        score=score,
        total_exercises=total,
        percentage=percentage,
        submitted_answers=[item.model_dump() for item in payload.submitted_answers],
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return attempt


@router.get("", response_model=list[AttemptResponse])
def list_attempts(db: Session = Depends(get_db)) -> list[Attempt]:
    return db.query(Attempt).order_by(Attempt.created_at.desc(), Attempt.id.desc()).all()
