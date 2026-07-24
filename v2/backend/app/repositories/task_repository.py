from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import NotFoundError
from app.models.agent_models import Task


def get_task_or_404(db: Session, task_id: int) -> Task:
    task = (
        db.query(Task)
        .options(
            joinedload(Task.workspace),
            joinedload(Task.plan),
            joinedload(Task.criteria),
            joinedload(Task.events),
            joinedload(Task.files),
            joinedload(Task.decisions),
        )
        .filter(Task.id == task_id)
        .first()
    )
    if not task:
        raise NotFoundError("The requested task could not be found.")
    return task
