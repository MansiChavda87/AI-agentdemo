from sqlalchemy.orm import Session

from app.models.agent_models import AgentAttempt, AgentEvent


def record_event(
    db: Session,
    *,
    task_id: int,
    attempt_id: int | None,
    event_type: str,
    stage: str,
    status: str,
    message: str,
    tool_name: str | None = None,
    tool_input: str | None = None,
    tool_output: str | None = None,
    observation: str | None = None,
    evidence: str | None = None,
    duration_ms: int | None = None,
) -> AgentEvent:
    event = AgentEvent(
        task_id=task_id,
        attempt_id=attempt_id,
        event_type=event_type,
        stage=stage,
        status=status,
        message=message,
        tool_name=tool_name,
        tool_input=tool_input,
        tool_output=tool_output,
        observation=observation,
        evidence=evidence,
        duration_ms=duration_ms,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def create_attempt(db: Session, task_id: int, attempt_number: int, input_payload: dict) -> AgentAttempt:
    attempt = AgentAttempt(task_id=task_id, attempt_number=attempt_number, status="running", input=input_payload)
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return attempt
