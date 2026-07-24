import asyncio
import json
import threading
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from app.agents.events import create_attempt, record_event
from app.agents.evaluator import evaluate_summary
from app.agents.planner import apply_plan
from app.agents.reviewer import review_candidate
from app.agents.state import AgentLoopState
from app.agents.worker import generate_candidate
from app.core.config import get_settings
from app.core.exceptions import ConflictError, NotFoundError, ValidationAppError
from app.database.seed import seed_volume_one_demo
from app.database.session import SessionLocal
from app.models.agent_models import AcceptanceCriterion, HumanDecision, Task, TaskPlan, Workspace
from app.repositories.task_repository import get_task_or_404
from app.schemas.task import TaskCreateRequest, TaskPatchRequest, WorkspaceCreateRequest
from app.services.evidence_service import build_final_report
from app.services.ollama_service import OllamaProvider
from app.services.tool_service import ToolService


settings = get_settings()
tool_service = ToolService()

SEED_CRITERIA = [
    "summary.md contains ## Overview",
    "summary.md contains ## Key Concepts",
    "summary.md contains ## Risks",
    "summary.md contains ## Next Steps",
    "summary.md contains at least 120 words",
    "No required section is empty",
]


def workspace_root() -> Path:
    root = settings.workspace_root_path
    root.mkdir(parents=True, exist_ok=True)
    return root


def list_workspaces(db: Session) -> list[Workspace]:
    return db.query(Workspace).order_by(Workspace.created_at.desc()).all()


def create_workspace(db: Session, payload: WorkspaceCreateRequest) -> Workspace:
    base = workspace_root()
    if Path(payload.path).is_absolute():
        raise ValidationAppError("INVALID_PATH", "Absolute workspace paths are not allowed for this demo.")
    else:
        target = base / payload.path
    if ".." in Path(payload.path).parts:
        raise ValidationAppError("INVALID_PATH", "Path traversal is not allowed.")
    target.mkdir(parents=True, exist_ok=True)
    workspace = Workspace(name=payload.name, path=str(target.resolve()))
    db.add(workspace)
    db.commit()
    db.refresh(workspace)
    return workspace


def list_tasks(db: Session) -> list[Task]:
    return db.query(Task).order_by(Task.updated_at.desc()).all()


def _ensure_criteria(db: Session, task: Task, titles: list[str]) -> None:
    if task.criteria:
        return
    for title in titles or SEED_CRITERIA:
        db.add(AcceptanceCriterion(task_id=task.id, title=title))
    db.commit()


def create_task(db: Session, payload: TaskCreateRequest) -> Task:
    workspace = db.query(Workspace).filter(Workspace.id == payload.workspace_id).first()
    if not workspace:
        raise NotFoundError("The requested workspace could not be found.")
    task = Task(
        workspace_id=payload.workspace_id,
        title=payload.title,
        request=payload.request,
        status="draft",
        current_stage="task",
        max_attempts=payload.max_attempts,
        current_attempt=0,
        model_name=payload.model_name,
        requires_human_approval=payload.requires_human_approval,
        task_type=payload.task_type,
        execution_mode=payload.execution_mode,
        allowed_files=payload.allowed_files,
        allowed_tools=payload.allowed_tools,
        acceptance_criteria_text=payload.acceptance_criteria,
        notes=payload.notes,
        time_limit_seconds=payload.time_limit_seconds,
        token_limit=payload.token_limit,
        browser_qa_required=payload.browser_qa_required,
        review_required=payload.review_required,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    _ensure_criteria(db, task, payload.acceptance_criteria)
    return task


def create_plan(db: Session, task_id: int) -> TaskPlan:
    task = get_task_or_404(db, task_id)
    provider = OllamaProvider()
    plan = apply_plan(task, task.plan, provider)
    db.add(plan)
    db.commit()
    db.refresh(plan)
    record_event(db, task_id=task.id, attempt_id=None, event_type="plan_created", stage="plan", status="passed", message="Created a bounded implementation plan.")
    return plan


def patch_task(db: Session, task_id: int, payload: TaskPatchRequest) -> Task:
    task = get_task_or_404(db, task_id)
    for field in ["title", "request", "notes", "requires_human_approval"]:
        value = getattr(payload, field)
        if value is not None:
            setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


def delete_task(db: Session, task_id: int) -> None:
    task = get_task_or_404(db, task_id)
    if task.status == "running":
        raise ConflictError("TASK_RUNNING", "Running tasks cannot be deleted.")
    db.delete(task)
    db.commit()


def _set_task_status(db: Session, task: Task, status: str, stage: str | None = None) -> Task:
    task.status = status
    if stage:
        task.current_stage = stage
    if status in {"completed", "blocked"}:
        task.completed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(task)
    return task


def _run_task_loop(task_id: int) -> None:
    db = SessionLocal()
    try:
        task = get_task_or_404(db, task_id)
        workspace = task.workspace
        state = AgentLoopState(goal=task.plan.goal if task.plan else "Create an accepted summary.md", max_attempts=task.max_attempts)
        source_text = tool_service.read_file(workspace, "source.md") if task.task_type == "volume_1_demo" else task.request

        record_event(db, task_id=task.id, attempt_id=None, event_type="task_started", stage="task", status="running", message="Task execution started.")

        for attempt_number in range(1, task.max_attempts + 1):
            task.current_attempt = attempt_number
            task.status = "running"
            task.current_stage = "build"
            db.commit()
            state.attempt = attempt_number

            attempt = create_attempt(
                db,
                task.id,
                attempt_number,
                {
                    "previous_output": state.last_output,
                    "failures": state.failures,
                    "files_inspected": state.files_inspected,
                    "files_changed": state.files_changed,
                    "attempt": attempt_number,
                    "max_attempts": task.max_attempts,
                },
            )
            record_event(db, task_id=task.id, attempt_id=attempt.id, event_type="stage_started", stage="build", status="running", message=f"Attempt {attempt_number} build started.")

            if "source.md" not in state.files_inspected and task.task_type == "volume_1_demo":
                state.files_inspected.append("source.md")
                record_event(
                    db,
                    task_id=task.id,
                    attempt_id=attempt.id,
                    event_type="tool_started",
                    stage="build",
                    status="running",
                    message="Read source.md",
                    tool_name="read_file",
                    tool_input="source.md",
                )
                record_event(
                    db,
                    task_id=task.id,
                    attempt_id=attempt.id,
                    event_type="tool_finished",
                    stage="build",
                    status="passed",
                    message="Loaded source.md",
                    tool_name="read_file",
                    tool_output=source_text,
                    observation="Source notes loaded successfully.",
                )

            candidate = generate_candidate(task.request, state, source_text)
            tool_service.write_generated_file(db, task, workspace, "summary.md", candidate, attempt_number)
            if "summary.md" not in state.files_changed:
                state.files_changed.append("summary.md")

            record_event(
                db,
                task_id=task.id,
                attempt_id=attempt.id,
                event_type="tool_finished",
                stage="build",
                status="passed",
                message="Wrote summary.md",
                tool_name="write_generated_file",
                tool_input="summary.md",
                tool_output=candidate,
                observation="Candidate summary generated.",
            )

            task.current_stage = "test"
            db.commit()
            evaluation = evaluate_summary(candidate)
            state.evidence.extend(evaluation.evidence)
            attempt.output = {"summary_md": candidate, "evaluation": evaluation.failures}
            attempt.status = "passed" if evaluation.passed else "failed"
            attempt.completed_at = datetime.now(timezone.utc)
            db.commit()

            _apply_criteria_updates(db, task, evaluation.failures, evaluation.evidence, attempt_number)

            if not evaluation.passed:
                state.failures = evaluation.failures
                state.last_output = candidate
                record_event(
                    db,
                    task_id=task.id,
                    attempt_id=attempt.id,
                    event_type="evaluation_failed",
                    stage="test",
                    status="failed",
                    message=_failure_summary(evaluation.failures),
                    evidence="\n".join(evaluation.evidence),
                )
                if attempt_number >= task.max_attempts:
                    task.status = "blocked"
                    task.current_stage = "review"
                    task.blocker_report = "Maximum attempts reached before the acceptance criteria passed."
                    task.final_report = build_final_report(task, task.events)
                    db.commit()
                    record_event(db, task_id=task.id, attempt_id=attempt.id, event_type="task_blocked", stage="review", status="blocked", message="Maximum attempts reached.")
                    return
                record_event(
                    db,
                    task_id=task.id,
                    attempt_id=attempt.id,
                    event_type="retry_started",
                    stage="test",
                    status="retrying",
                    message=f"Attempt {attempt_number + 1} will use the exact failures from attempt {attempt_number}.",
                    evidence=json.dumps(evaluation.failures),
                )
                continue

            task.current_stage = "review"
            db.commit()
            record_event(db, task_id=task.id, attempt_id=attempt.id, event_type="evaluation_passed", stage="test", status="passed", message=f"Accepted by evaluator on attempt {attempt_number}", evidence="\n".join(evaluation.evidence))

            review = review_candidate(candidate, task.request)
            state.evidence.extend(review.evidence)
            if not review.passed:
                state.failures = review.failures
                record_event(db, task_id=task.id, attempt_id=attempt.id, event_type="task_failed", stage="review", status="failed", message="Review failed.", evidence=json.dumps(review.failures))
                continue

            record_event(db, task_id=task.id, attempt_id=attempt.id, event_type="review_passed", stage="review", status="passed", message="Review passed with concrete findings only.", evidence="\n".join(review.evidence))

            task.current_stage = "browser_qa"
            if task.browser_qa_required:
                record_event(db, task_id=task.id, attempt_id=attempt.id, event_type="observation", stage="browser_qa", status="passed", message="Browser QA simulated as passed for the safe demo.")
            else:
                record_event(db, task_id=task.id, attempt_id=attempt.id, event_type="observation", stage="browser_qa", status="skipped", message="Skipped - browser verification not required")

            task.status = "waiting_for_human"
            task.current_stage = "human_gate"
            task.final_output = candidate
            task.final_report = build_final_report(task, task.events)
            db.commit()
            record_event(db, task_id=task.id, attempt_id=attempt.id, event_type="human_approval_required", stage="human_gate", status="waiting_for_human", message="Waiting for human approval", evidence=task.final_report)
            return
    finally:
        db.close()


def _failure_summary(failures: list[dict[str, str]]) -> str:
    messages = []
    for failure in failures:
        criterion = failure["criterion"]
        if "## Risks" in criterion:
            messages.append("Missing required heading: ## Risks")
        elif "120 words" in criterion:
            messages.append("Summary has fewer than 120 words")
        else:
            messages.append(failure["criterion"])
    return "\n".join(messages)


def _apply_criteria_updates(db: Session, task: Task, failures: list[dict[str, str]], evidence: list[str], attempt_number: int) -> None:
    failed_titles = {failure["criterion"]: failure for failure in failures}
    for criterion in task.criteria:
        match = next((failure for title, failure in failed_titles.items() if criterion.title.replace("summary.md ", "") in title or criterion.title in title), None)
        criterion.last_attempt = attempt_number
        if match:
            criterion.status = "failed"
            criterion.evidence = match["evidence"]
            criterion.required_change = match["required_change"]
        else:
            criterion.status = "passed"
            criterion.evidence = "; ".join(evidence[:2]) if evidence else "Passed"
            criterion.required_change = None
    db.commit()


def start_task(task_id: int, db: Session) -> Task:
    task = get_task_or_404(db, task_id)
    if task.status in {"running", "waiting_for_human", "completed"}:
        raise ConflictError("TASK_ALREADY_RUNNING", "Duplicate task execution is not allowed.")
    if not task.plan:
        create_plan(db, task.id)
        task = get_task_or_404(db, task.id)
    _set_task_status(db, task, "running", "task")
    if settings.testing:
        _run_task_loop(task.id)
    else:
        thread = threading.Thread(target=_run_task_loop, args=(task.id,), daemon=True)
        thread.start()
    return task


def stop_task(db: Session, task_id: int, status: str) -> Task:
    task = get_task_or_404(db, task_id)
    return _set_task_status(db, task, status, task.current_stage)


def retry_task(db: Session, task_id: int) -> Task:
    task = get_task_or_404(db, task_id)
    if task.status not in {"blocked", "failed", "waiting_for_human"}:
        raise ConflictError("TASK_NOT_RETRYABLE", "Only blocked, failed, or waiting tasks can retry.")
    task.status = "draft"
    task.current_stage = "task"
    db.commit()
    return start_task(task.id, db)


def list_events(db: Session, task_id: int):
    task = get_task_or_404(db, task_id)
    return task.events


async def stream_task_events(db: Session, task_id: int):
    get_task_or_404(db, task_id)
    last_event_id = 0
    while True:
        stream_db = SessionLocal()
        try:
            task = get_task_or_404(stream_db, task_id)
            events = [event for event in task.events if event.id > last_event_id]
            for event in events:
                last_event_id = event.id
                payload = {
                    "id": event.id,
                    "event_type": event.event_type,
                    "stage": event.stage,
                    "status": event.status,
                    "message": event.message,
                    "attempt_id": event.attempt_id,
                    "evidence": event.evidence,
                }
                yield f"data: {json.dumps(payload)}\n\n"
            if task.status in {"waiting_for_human", "completed", "blocked", "failed", "stopped"} and not events:
                break
        finally:
            stream_db.close()
        await asyncio.sleep(0.1)


def get_state(db: Session, task_id: int):
    task = get_task_or_404(db, task_id)
    plan_goal = task.plan.goal if task.plan else "Create an accepted summary.md"
    failures = [
        {"criterion": criterion.title, "evidence": criterion.evidence or "", "required_change": criterion.required_change or ""}
        for criterion in task.criteria
        if criterion.status == "failed"
    ]
    evidence = [event.evidence for event in task.events if event.evidence]
    files_inspected = sorted({event.tool_input for event in task.events if event.tool_name == "read_file" and event.tool_input})
    files_changed = sorted({task_file.file_path for task_file in task.files})
    return {
        "goal": plan_goal,
        "status": task.status,
        "current_stage": task.current_stage,
        "attempt": task.current_attempt,
        "max_attempts": task.max_attempts,
        "files_inspected": files_inspected,
        "files_changed": files_changed,
        "failures": failures,
        "evidence": evidence,
    }


def get_evidence(db: Session, task_id: int) -> list[str]:
    task = get_task_or_404(db, task_id)
    items = [event.evidence for event in task.events if event.evidence]
    if task.final_report:
        items.append(task.final_report)
    return items


def get_files(db: Session, task_id: int):
    task = get_task_or_404(db, task_id)
    return task.files


def approve_task(db: Session, task_id: int, reason: str | None) -> Task:
    task = get_task_or_404(db, task_id)
    if task.status != "waiting_for_human":
        raise ConflictError("TASK_NOT_WAITING", "This task is not waiting for approval.")
    db.add(HumanDecision(task_id=task.id, decision="approved", reason=reason))
    task.status = "completed"
    task.current_stage = "human_gate"
    task.completed_at = datetime.now(timezone.utc)
    db.commit()
    record_event(db, task_id=task.id, attempt_id=None, event_type="task_approved", stage="human_gate", status="approved", message="Task Completed\nApproved by Human", evidence=reason)
    db.refresh(task)
    return task


def reject_task(db: Session, task_id: int, reason: str | None) -> Task:
    if not reason:
        raise ValidationAppError("REASON_REQUIRED", "A rejection reason is required.")
    task = get_task_or_404(db, task_id)
    db.add(HumanDecision(task_id=task.id, decision="rejected", reason=reason))
    task.status = "blocked"
    task.current_stage = "human_gate"
    task.blocker_report = reason
    db.commit()
    record_event(db, task_id=task.id, attempt_id=None, event_type="task_failed", stage="human_gate", status="rejected", message="Human approval rejected the task.", evidence=reason)
    db.refresh(task)
    return task


def request_changes(db: Session, task_id: int, reason: str | None) -> Task:
    if not reason:
        raise ValidationAppError("REASON_REQUIRED", "A reason is required when requesting changes.")
    task = get_task_or_404(db, task_id)
    db.add(HumanDecision(task_id=task.id, decision="request_changes", reason=reason))
    task.status = "blocked"
    task.current_stage = "review"
    task.blocker_report = reason
    db.commit()
    record_event(db, task_id=task.id, attempt_id=None, event_type="task_blocked", stage="review", status="blocked", message="Human requested changes.", evidence=reason)
    db.refresh(task)
    return task


def reset_demo_task(db: Session) -> Task:
    workspace = workspace_root()
    task = seed_volume_one_demo(db, workspace)
    task = get_task_or_404(db, task.id)
    task.status = "draft"
    task.current_stage = "task"
    task.current_attempt = 0
    task.completed_at = None
    task.final_output = None
    task.final_report = None
    task.blocker_report = None
    for event in list(task.events):
        db.delete(event)
    for task_file in list(task.files):
        db.delete(task_file)
    for attempt in list(task.attempts):
        db.delete(attempt)
    for decision in list(task.decisions):
        db.delete(decision)
    for criterion in task.criteria:
        criterion.status = "pending"
        criterion.evidence = None
        criterion.required_change = None
        criterion.last_attempt = 0
    summary_path = Path(task.workspace.path) / "summary.md"
    if summary_path.exists():
        summary_path.unlink()
    db.commit()
    return task
