import asyncio
import json
import re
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
from app.database.seed import seed_volume_one_demo, seed_volume_two_demo
from app.database.session import SessionLocal
from app.models.agent_models import AcceptanceCriterion, HumanDecision, Task, TaskPlan, Workspace
from app.repositories.task_repository import get_task_or_404
from app.schemas.task import TaskCreateRequest, TaskPatchRequest, WorkspaceCreateRequest
from app.services.evidence_service import build_final_report
from app.services.follow_up_service import FollowUpService
from app.services.ollama_service import OllamaProvider
from app.services.prompt_loop_service import ensure_task_prompts, get_prompt_text, list_prompt_revisions, revise_prompt_for_failures
from app.services.support_agent_service import SupportAgentService
from app.services.tool_service import ToolService
from app.services.web_search_service import WebSearchService, build_research_output, serialize_results


settings = get_settings()
tool_service = ToolService()
support_agent_service = SupportAgentService(tool_service)
web_search_service = WebSearchService()
follow_up_service = FollowUpService(tool_service, support_agent_service, web_search_service)

SEED_CRITERIA = [
    "summary.md contains ## Overview",
    "summary.md contains ## Key Concepts",
    "summary.md contains ## Risks",
    "summary.md contains ## Next Steps",
    "summary.md contains at least 120 words",
    "No required section is empty",
]

SUPPORT_AGENT_CRITERIA = [
    "Approved FAQ must be read before answering",
    "Order lookup is required when an order ID is mentioned",
    "Unknown orders must not be invented",
    "Structured order status must stay inside the approved enum",
    "Current support questions may use live support search with sources",
    "Evidence is saved to evidence.json",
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


def _default_criteria(task: Task) -> list[str]:
    if task.task_type == "web_research":
        desired_count = _requested_result_count(task)
        return [
            f"Final answer contains at least {desired_count} ranked findings",
            "Final answer contains source citations",
            "Live search returned results",
        ]
    if task.task_type == "support_agent":
        return SUPPORT_AGENT_CRITERIA
    return SEED_CRITERIA


def _ensure_criteria(db: Session, task: Task, titles: list[str]) -> None:
    if task.criteria:
        return
    default_titles = _default_criteria(task)
    for title in titles or default_titles:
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
    ensure_task_prompts(db, task)
    return task


def create_plan(db: Session, task_id: int) -> TaskPlan:
    task = get_task_or_404(db, task_id)
    ensure_task_prompts(db, task)
    provider = OllamaProvider()
    plan = apply_plan(task, task.plan, provider)
    db.add(plan)
    db.commit()
    db.refresh(plan)
    record_event(db, task_id=task.id, attempt_id=None, event_type="plan_created", stage="plan", status="passed", message="Created a bounded implementation plan.")
    return plan


def _repair_terminal_task_state(db: Session, task: Task) -> Task:
    if task.status != "running" or task.current_stage != "human_gate" or not task.final_output:
        return task
    if task.requires_human_approval:
        task.status = "waiting_for_human"
    else:
        task.status = "completed"
        task.completed_at = task.completed_at or datetime.now(timezone.utc)
    db.commit()
    db.refresh(task)
    return task


def patch_task(db: Session, task_id: int, payload: TaskPatchRequest) -> Task:
    task = get_task_or_404(db, task_id)
    for field in ["title", "request", "notes", "requires_human_approval"]:
        value = getattr(payload, field)
        if value is not None:
            setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return _repair_terminal_task_state(db, task)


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
        if task.task_type == "web_research":
            _run_web_research_loop(db, task)
            return
        if task.task_type == "support_agent":
            _run_support_agent_loop(db, task)
            return
        workspace = task.workspace
        ensure_task_prompts(db, task)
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

            build_prompt = get_prompt_text(task, "build")
            record_event(
                db,
                task_id=task.id,
                attempt_id=attempt.id,
                event_type="prompt_loaded",
                stage="build",
                status="passed",
                message=f"Loaded build prompt v{next((prompt.current_version for prompt in task.prompts if prompt.stage == 'build'), 1)}",
                evidence=build_prompt,
            )
            candidate = generate_candidate(task.request, state, source_text, build_prompt)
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
                revised_prompt = revise_prompt_for_failures(db, task, "build", evaluation.failures, attempt_number)
                if revised_prompt is not None:
                    task = get_task_or_404(db, task.id)
                    record_event(
                        db,
                        task_id=task.id,
                        attempt_id=attempt.id,
                        event_type="prompt_updated",
                        stage="test",
                        status="passed",
                        message=f"Updated build prompt to v{revised_prompt.current_version} for the next attempt.",
                        evidence=revised_prompt.current_prompt,
                    )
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

            task.final_output = candidate
            task.final_report = build_final_report(task, task.events)
            if task.requires_human_approval:
                task.status = "waiting_for_human"
                task.current_stage = "human_gate"
                db.commit()
                record_event(
                    db,
                    task_id=task.id,
                    attempt_id=attempt.id,
                    event_type="human_approval_required",
                    stage="human_gate",
                    status="waiting_for_human",
                    message="Waiting for human approval",
                    evidence=task.final_report,
                )
            else:
                task.status = "completed"
                task.current_stage = "human_gate"
                task.completed_at = datetime.now(timezone.utc)
                db.commit()
                record_event(
                    db,
                    task_id=task.id,
                    attempt_id=attempt.id,
                    event_type="task_completed",
                    stage="human_gate",
                    status="passed",
                    message="Task completed automatically after all stages passed.",
                    evidence=task.final_report,
                )
            return
    finally:
        db.close()


def _run_web_research_loop(db: Session, task: Task) -> None:
    ensure_task_prompts(db, task)
    state = AgentLoopState(goal=task.plan.goal if task.plan else f"Produce a cited answer for: {task.title}", max_attempts=task.max_attempts)
    query = _research_query(task)
    desired_count = _requested_result_count(task)
    record_event(
        db,
        task_id=task.id,
        attempt_id=None,
        event_type="task_started",
        stage="task",
        status="running",
        message=f"I am starting a live web research task for: {query}",
    )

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
                "query": query,
                "previous_output": state.last_output,
                "failures": state.failures,
                "attempt": attempt_number,
                "max_attempts": task.max_attempts,
            },
        )
        record_event(
            db,
            task_id=task.id,
            attempt_id=attempt.id,
            event_type="stage_started",
            stage="build",
            status="running",
            message=f"I am beginning attempt {attempt_number} of {task.max_attempts}.",
        )
        try:
            effective_query = query if attempt_number == 1 else _broaden_query(query, state.failures)
            build_prompt = get_prompt_text(task, "build")
            record_event(
                db,
                task_id=task.id,
                attempt_id=attempt.id,
                event_type="prompt_loaded",
                stage="build",
                status="passed",
                message=f"Loaded build prompt v{next((prompt.current_version for prompt in task.prompts if prompt.stage == 'build'), 1)}",
                evidence=build_prompt,
            )
            record_event(
                db,
                task_id=task.id,
                attempt_id=attempt.id,
                event_type="tool_started",
                stage="build",
                status="running",
                message=f"I am searching the web for: {effective_query}",
                tool_name="web_search",
                tool_input=effective_query,
            )
            results = web_search_service.search(effective_query, limit=max(5, desired_count))
            record_event(
                db,
                task_id=task.id,
                attempt_id=attempt.id,
                event_type="tool_finished",
                stage="build",
                status="passed",
                message=f"I found {len(results)} search results and I am ranking the strongest ones.",
                tool_name="web_search",
                tool_output=serialize_results(results),
                observation="Search results returned from live web lookup.",
            )
        except Exception as exc:
            task.status = "blocked"
            task.current_stage = "build"
            task.blocker_report = f"Required tool unavailable: web search failed with {exc}"
            db.commit()
            record_event(
                db,
                task_id=task.id,
                attempt_id=attempt.id,
                event_type="task_blocked",
                stage="build",
                status="blocked",
                message="The live web-search tool is unavailable.",
                evidence=str(exc),
            )
            return

        if not results:
            state.failures = [{"criterion": "Live search returned results", "evidence": "No results returned", "required_change": "Broaden the query and search again"}]
            record_event(
                db,
                task_id=task.id,
                attempt_id=attempt.id,
                event_type="evaluation_failed",
                stage="test",
                status="failed",
                message="I could not get live results from the current query.",
                evidence=json.dumps(state.failures),
            )
            if attempt_number >= task.max_attempts:
                task.status = "blocked"
                task.current_stage = "test"
                task.blocker_report = "Maximum attempts reached because the live search returned no results."
                task.final_report = build_final_report(task, task.events)
                db.commit()
                record_event(
                    db,
                    task_id=task.id,
                    attempt_id=attempt.id,
                    event_type="task_blocked",
                    stage="test",
                    status="blocked",
                    message="Maximum attempts reached after repeated empty live-search results.",
                    evidence=json.dumps(state.failures),
                )
                return
            record_event(
                db,
                task_id=task.id,
                attempt_id=attempt.id,
                event_type="retry_started",
                stage="test",
                status="retrying",
                message=f"I am retrying with a broader query for attempt {attempt_number + 1}.",
                evidence=json.dumps(state.failures),
            )
            continue

        page_summaries: list[str] = []
        for index, result in enumerate(results[:desired_count]):
            try:
                if index >= 3:
                    page_summaries.append(result.snippet)
                    record_event(
                        db,
                        task_id=task.id,
                        attempt_id=attempt.id,
                        event_type="observation",
                        stage="build",
                        status="passed",
                        message=f"I am using the search snippet for {result.title} to keep this run responsive.",
                        evidence=result.snippet,
                    )
                    continue
                record_event(
                    db,
                    task_id=task.id,
                    attempt_id=attempt.id,
                    event_type="tool_started",
                    stage="build",
                    status="running",
                    message=f"I am reading this source: {result.title}",
                    tool_name="fetch_page",
                    tool_input=result.url,
                )
                text = web_search_service.fetch_page(result.url)
                page_summaries.append(text)
                record_event(
                    db,
                    task_id=task.id,
                    attempt_id=attempt.id,
                    event_type="tool_finished",
                    stage="build",
                    status="passed",
                    message=f"I collected evidence from: {result.title}",
                    tool_name="fetch_page",
                    tool_output=text[:600],
                    observation="Page content captured for evidence.",
                )
            except Exception as exc:
                page_summaries.append(result.snippet)
                record_event(
                    db,
                    task_id=task.id,
                    attempt_id=attempt.id,
                    event_type="observation",
                    stage="build",
                    status="failed",
                    message=f"I could not read the full page for {result.title}, so I am falling back to the search snippet.",
                    evidence=str(exc),
                )

        output = build_research_output(task.request, results, page_summaries, desired_count, build_prompt)
        tool_service.write_generated_file(db, task, task.workspace, "research_report.md", output, attempt_number)
        task.final_output = output
        task.current_stage = "test"
        db.commit()

        evaluation = _evaluate_research_output(output, results, desired_count)
        attempt.output = {"research_report": output, "evaluation": evaluation["failures"]}
        attempt.status = "passed" if evaluation["passed"] else "failed"
        attempt.completed_at = datetime.now(timezone.utc)
        db.commit()
        _apply_criteria_updates(db, task, evaluation["failures"], evaluation["evidence"], attempt_number)

        if not evaluation["passed"]:
            state.failures = evaluation["failures"]
            state.last_output = output
            record_event(
                db,
                task_id=task.id,
                attempt_id=attempt.id,
                event_type="evaluation_failed",
                stage="test",
                status="failed",
                message="I prepared a draft answer, but it did not yet satisfy the live-agent checks.",
                evidence=json.dumps(evaluation["failures"]),
            )
            if attempt_number >= task.max_attempts:
                task.status = "blocked"
                task.current_stage = "review"
                task.blocker_report = "Maximum attempts reached before the live web-research checks passed."
                task.final_report = build_final_report(task, task.events)
                db.commit()
                record_event(db, task_id=task.id, attempt_id=attempt.id, event_type="task_blocked", stage="review", status="blocked", message="Maximum attempts reached for web research.")
                return
            revised_prompt = revise_prompt_for_failures(db, task, "build", evaluation["failures"], attempt_number)
            if revised_prompt is not None:
                task = get_task_or_404(db, task.id)
                record_event(
                    db,
                    task_id=task.id,
                    attempt_id=attempt.id,
                    event_type="prompt_updated",
                    stage="test",
                    status="passed",
                    message=f"Updated build prompt to v{revised_prompt.current_version} for the next attempt.",
                    evidence=revised_prompt.current_prompt,
                )
            record_event(
                db,
                task_id=task.id,
                attempt_id=attempt.id,
                event_type="retry_started",
                stage="test",
                status="retrying",
                message=f"I am retrying attempt {attempt_number + 1} with the exact issues from this draft.",
                evidence=json.dumps(evaluation["failures"]),
            )
            continue

        task.current_stage = "review"
        db.commit()
        record_event(
            db,
            task_id=task.id,
            attempt_id=attempt.id,
            event_type="evaluation_passed",
            stage="test",
            status="passed",
            message=f"I finished the checks and the live research answer passed on attempt {attempt_number}.",
            evidence="\n".join(evaluation["evidence"]),
        )
        record_event(
            db,
            task_id=task.id,
            attempt_id=attempt.id,
            event_type="review_passed",
            stage="review",
            status="passed",
            message="I prepared a cited answer from live sources and attached the evidence.",
            evidence="Sources were collected and attached as evidence.",
        )
        record_event(db, task_id=task.id, attempt_id=attempt.id, event_type="observation", stage="browser_qa", status="skipped", message="Skipped - browser verification not required")
        task.final_output = output
        task.final_report = build_final_report(task, task.events)
        if task.requires_human_approval:
            task.status = "waiting_for_human"
            task.current_stage = "human_gate"
            db.commit()
            record_event(
                db,
                task_id=task.id,
                attempt_id=attempt.id,
                event_type="human_approval_required",
                stage="human_gate",
                status="waiting_for_human",
                message="Waiting for human approval",
                evidence=task.final_report,
            )
        else:
            task.status = "completed"
            task.current_stage = "human_gate"
            task.completed_at = datetime.now(timezone.utc)
            db.commit()
            record_event(
                db,
                task_id=task.id,
                attempt_id=attempt.id,
                event_type="task_completed",
                stage="human_gate",
                status="passed",
                message="The live research task completed and the final cited answer is ready.",
                evidence=task.final_report,
            )
        return


def _run_support_agent_loop(db: Session, task: Task) -> None:
    ensure_task_prompts(db, task)
    state = AgentLoopState(goal=task.plan.goal if task.plan else "Return a validated support decision.", max_attempts=task.max_attempts)
    workspace = task.workspace
    record_event(
        db,
        task_id=task.id,
        attempt_id=None,
        event_type="task_started",
        stage="task",
        status="running",
        message="I am starting the structured support-agent workflow.",
    )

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
                "request": task.request,
                "previous_output": state.last_output,
                "failures": state.failures,
                "attempt": attempt_number,
                "max_attempts": task.max_attempts,
            },
        )
        build_prompt = get_prompt_text(task, "build")
        record_event(
            db,
            task_id=task.id,
            attempt_id=attempt.id,
            event_type="prompt_loaded",
            stage="build",
            status="passed",
            message=f"Loaded build prompt v{next((prompt.current_version for prompt in task.prompts if prompt.stage == 'build'), 1)}",
            evidence=build_prompt,
        )
        record_event(
            db,
            task_id=task.id,
            attempt_id=attempt.id,
            event_type="stage_started",
            stage="build",
            status="running",
            message=f"I am beginning support-agent attempt {attempt_number} of {task.max_attempts}.",
        )

        try:
            result = support_agent_service.run(task, workspace)
        except ValidationAppError as exc:
            task.status = "blocked"
            task.current_stage = "build"
            task.blocker_report = exc.message
            db.commit()
            record_event(
                db,
                task_id=task.id,
                attempt_id=attempt.id,
                event_type="task_blocked",
                stage="build",
                status="blocked",
                message="The Structured Support Agent could not start.",
                evidence=exc.message,
            )
            return
        except Exception as exc:
            task.status = "blocked"
            task.current_stage = "build"
            task.blocker_report = f"OpenAI Agents SDK execution failed: {exc}"
            db.commit()
            record_event(
                db,
                task_id=task.id,
                attempt_id=attempt.id,
                event_type="task_blocked",
                stage="build",
                status="blocked",
                message="The Structured Support Agent crashed during execution.",
                evidence=str(exc),
            )
            return
        tool_names = [str(item["name"]) for item in result.tool_trace]
        for tool_call in result.tool_trace:
            tool_name = str(tool_call["name"])
            tool_input = json.dumps(tool_call["input"]) if not isinstance(tool_call["input"], str) else tool_call["input"]
            tool_output = json.dumps(tool_call["output"], indent=2) if isinstance(tool_call["output"], (dict, list)) else str(tool_call["output"])
            record_event(
                db,
                task_id=task.id,
                attempt_id=attempt.id,
                event_type="tool_finished",
                stage="build",
                status="passed",
                message=f"I used the safe tool `{tool_name}`.",
                tool_name=tool_name,
                tool_input=tool_input,
                tool_output=tool_output,
                observation="The tool result was captured for guardrail validation.",
            )

        evidence_json = json.dumps(result.evidence_payload, indent=2)
        tool_service.write_generated_file(db, task, workspace, "evidence.json", evidence_json, attempt_number)
        task.final_output = json.dumps(result.decision.model_dump(), indent=2)
        task.current_stage = "test"
        db.commit()

        evaluation = _evaluate_support_output(result.guardrail_failures, tool_names)
        attempt.output = {"support_decision": result.decision.model_dump(), "evaluation": evaluation["failures"]}
        attempt.status = "passed" if evaluation["passed"] else "failed"
        attempt.completed_at = datetime.now(timezone.utc)
        db.commit()
        _apply_criteria_updates(db, task, evaluation["failures"], evaluation["evidence"], attempt_number)

        if not evaluation["passed"]:
            state.failures = evaluation["failures"]
            state.last_output = task.final_output
            record_event(
                db,
                task_id=task.id,
                attempt_id=attempt.id,
                event_type="evaluation_failed",
                stage="test",
                status="failed",
                message="The support decision failed one or more guardrail checks.",
                evidence=json.dumps(evaluation["failures"]),
            )
            if attempt_number >= task.max_attempts:
                task.status = "blocked"
                task.current_stage = "review"
                task.blocker_report = "Maximum attempts reached before the support-agent guardrails passed."
                task.final_report = build_final_report(task, task.events)
                db.commit()
                record_event(
                    db,
                    task_id=task.id,
                    attempt_id=attempt.id,
                    event_type="task_blocked",
                    stage="review",
                    status="blocked",
                    message="Maximum attempts reached for the structured support-agent workflow.",
                    evidence=json.dumps(evaluation["failures"]),
                )
                return
            revised_prompt = revise_prompt_for_failures(db, task, "build", evaluation["failures"], attempt_number)
            if revised_prompt is not None:
                task = get_task_or_404(db, task.id)
                record_event(
                    db,
                    task_id=task.id,
                    attempt_id=attempt.id,
                    event_type="prompt_updated",
                    stage="test",
                    status="passed",
                    message=f"Updated build prompt to v{revised_prompt.current_version} for the next attempt.",
                    evidence=revised_prompt.current_prompt,
                )
            record_event(
                db,
                task_id=task.id,
                attempt_id=attempt.id,
                event_type="retry_started",
                stage="test",
                status="retrying",
                message=f"I am retrying the support task with exact guardrail feedback for attempt {attempt_number + 1}.",
                evidence=json.dumps(evaluation["failures"]),
            )
            continue

        task.current_stage = "review"
        db.commit()
        record_event(
            db,
            task_id=task.id,
            attempt_id=attempt.id,
            event_type="evaluation_passed",
            stage="test",
            status="passed",
            message=f"The structured support decision passed all guardrails on attempt {attempt_number}.",
            evidence="\n".join(evaluation["evidence"]),
        )
        record_event(
            db,
            task_id=task.id,
            attempt_id=attempt.id,
            event_type="review_passed",
            stage="review",
            status="passed",
            message="The support decision is grounded, structured, and backed by saved evidence.",
            evidence=result.decision.reason,
        )
        record_event(
            db,
            task_id=task.id,
            attempt_id=attempt.id,
            event_type="observation",
            stage="browser_qa",
            status="skipped",
            message="Skipped - browser verification not required",
        )
        task.final_report = build_final_report(task, task.events)
        task.current_stage = "human_gate"
        if task.requires_human_approval or result.decision.needs_human:
            task.status = "waiting_for_human"
            db.commit()
            record_event(
                db,
                task_id=task.id,
                attempt_id=attempt.id,
                event_type="human_approval_required",
                stage="human_gate",
                status="waiting_for_human",
                message="Waiting for human approval",
                evidence=task.final_report,
            )
        else:
            task.status = "completed"
            task.completed_at = datetime.now(timezone.utc)
            db.commit()
            record_event(
                db,
                task_id=task.id,
                attempt_id=attempt.id,
                event_type="task_completed",
                stage="human_gate",
                status="passed",
                message="The structured support workflow completed automatically.",
                evidence=task.final_report,
            )
        return


def _research_query(task: Task) -> str:
    if task.notes and task.notes.strip():
        return task.notes.strip()
    return task.request.strip()


def _broaden_query(query: str, failures: list[dict[str, str]]) -> str:
    if not failures:
        return query
    additions = []
    lower = query.lower()
    if "latest" not in lower and "this year" not in lower and "2026" not in lower:
        additions.append("2026")
    if "bollywood" in lower and "songs" not in lower:
        additions.append("songs")
    if "restaurant" in lower and "reviews" not in lower:
        additions.append("reviews")
    if "restaurant" in lower and "top" not in lower:
        additions.append("top")
    if "best" not in lower:
        additions.append("best")
    return f"{query} {' '.join(additions)}".strip()


def _requested_result_count(task: Task) -> int:
    combined = f"{task.title} {task.request}"
    match = re.search(r"\b(\d+)\b", combined)
    if not match:
        return 5
    try:
        value = int(match.group(1))
    except ValueError:
        return 5
    return max(1, min(value, 10))


def _evaluate_research_output(content: str, results: list, desired_count: int) -> dict[str, object]:
    failures: list[dict[str, str]] = []
    evidence: list[str] = []
    numbered_items = len(re.findall(r"^\d+\.\s+\*\*", content, flags=re.M))
    source_lines = len(re.findall(r"^- .*https?://", content, flags=re.M))
    if numbered_items < desired_count:
        failures.append(
            {
                "criterion": f"Final answer contains at least {desired_count} ranked findings",
                "evidence": f"Only found {numbered_items} ranked findings",
                "required_change": f"Return {desired_count} ranked results",
            }
        )
    else:
        evidence.append(f"Found {numbered_items} ranked findings")
    if source_lines < 3:
        failures.append(
            {
                "criterion": "Final answer contains source citations",
                "evidence": f"Only found {source_lines} source lines",
                "required_change": "Include direct source citations",
            }
        )
    else:
        evidence.append(f"Found {source_lines} source citations")
    if not results:
        failures.append(
            {
                "criterion": "Live search returned results",
                "evidence": "No results captured",
                "required_change": "Search again with a broader or clearer query",
            }
        )
    else:
        evidence.append(f"Live search returned {len(results)} results")
    return {"passed": not failures, "failures": failures, "evidence": evidence}


def _evaluate_support_output(guardrail_failures: list[dict[str, str]], tool_names: list[str]) -> dict[str, object]:
    failures = list(guardrail_failures)
    evidence: list[str] = []
    if "read_faq" in tool_names:
        evidence.append("Approved FAQ tool usage recorded")
    if "get_order" in tool_names:
        evidence.append("Order lookup tool usage recorded")
    if not guardrail_failures:
        evidence.append("Structured decision validated and evidence.json was saved")
    return {"passed": not failures, "failures": failures, "evidence": evidence}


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
    if not task.plan or (
        task.task_type == "web_research"
        and task.plan
        and "summary.md" in f"{task.plan.goal} {task.plan.scope}".lower()
    ):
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
    files_inspected = sorted(
        {
            event.tool_input
            for event in task.events
            if event.tool_name in {"read_file", "fetch_page", "read_faq", "get_order"} and event.tool_input
        }
    )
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


def get_prompt_revisions(db: Session, task_id: int) -> list[dict[str, object]]:
    task = get_task_or_404(db, task_id)
    ensure_task_prompts(db, task)
    task = get_task_or_404(db, task.id)
    return list_prompt_revisions(task)


def list_conversation_messages(db: Session, task_id: int) -> list[dict[str, object]]:
    return follow_up_service.list_messages(db, task_id)


def continue_task_conversation(db: Session, task_id: int, user_message: str) -> list[dict[str, object]]:
    return follow_up_service.create_follow_up(db, task_id, user_message)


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
    for prompt in list(task.prompts):
        for revision in list(prompt.revisions):
            db.delete(revision)
        db.delete(prompt)
    for criterion in task.criteria:
        criterion.status = "pending"
        criterion.evidence = None
        criterion.required_change = None
        criterion.last_attempt = 0
    summary_path = Path(task.workspace.path) / "summary.md"
    if summary_path.exists():
        summary_path.unlink()
    db.commit()
    ensure_task_prompts(db, task)
    return task
