from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.agent_models import AcceptanceCriterion, AgentEvent, Task, TaskFile


def search_all(db: Session, query: str) -> list[dict[str, str | int]]:
    needle = f"%{query}%"
    results: list[dict[str, str | int]] = []

    for task in db.scalars(select(Task).where(or_(Task.title.ilike(needle), Task.request.ilike(needle)))).all():
        results.append({"category": "Tasks", "task_id": task.id, "title": task.title, "snippet": task.request, "match_field": "request"})

    for event in db.scalars(
        select(AgentEvent).where(
            or_(
                AgentEvent.message.ilike(needle),
                AgentEvent.tool_output.ilike(needle),
                AgentEvent.evidence.ilike(needle),
            )
        )
    ).all():
        results.append({"category": "Agent Activity", "task_id": event.task_id, "title": event.event_type, "snippet": event.message, "match_field": "message"})

    for task_file in db.scalars(select(TaskFile).where(or_(TaskFile.file_path.ilike(needle), TaskFile.content_after.ilike(needle)))).all():
        results.append({"category": "Files", "task_id": task_file.task_id, "title": task_file.file_path, "snippet": task_file.content_after or "", "match_field": "file"})

    for criterion in db.scalars(
        select(AcceptanceCriterion).where(or_(AcceptanceCriterion.title.ilike(needle), AcceptanceCriterion.evidence.ilike(needle)))
    ).all():
        results.append({"category": "Acceptance Checks", "task_id": criterion.task_id, "title": criterion.title, "snippet": criterion.evidence or "", "match_field": "criterion"})

    return results[:100]
