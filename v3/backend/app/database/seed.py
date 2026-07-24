from pathlib import Path

from sqlalchemy.orm import Session

from app.models.agent_models import Task, TaskPlan, Workspace
from app.services.prompt_loop_service import ensure_task_prompts


TASK_MD = """# Task: Build a learning summary

## Goal

Create summary.md from source.md.

## Acceptance criteria

- summary.md contains ## Overview
- summary.md contains ## Key Concepts
- summary.md contains ## Risks
- summary.md contains ## Next Steps
- summary.md contains at least 120 words
- No required section is empty

## Rules

- Do not modify source.md
- Do not weaken the evaluator
- Maximum four attempts

## Stop condition

Stop when every check passes or after four attempts.
"""

SOURCE_MD = """# Agent Loop Notes

An agent loop starts with a goal and current state. The agent chooses an
action, uses a tool and observes the result. An evaluator compares evidence
with acceptance criteria. If the result fails, the failure is returned to the
next attempt. The loop needs a maximum iteration count and may stop for human
approval. Tests should be objective where possible. Model reviewers can help
with requirements and UX, but they should provide concrete findings.
"""


def seed_volume_one_demo(db: Session, workspace_root: Path) -> Task:
    workspace = db.query(Workspace).filter(Workspace.name == "Volume 1 Demo").first()
    if not workspace:
        workspace_path = workspace_root / "volume-1-demo"
        workspace_path.mkdir(parents=True, exist_ok=True)
        (workspace_path / "task.md").write_text(TASK_MD, encoding="utf-8")
        (workspace_path / "source.md").write_text(SOURCE_MD, encoding="utf-8")
        workspace = Workspace(name="Volume 1 Demo", path=str(workspace_path))
        db.add(workspace)
        db.flush()

    task = db.query(Task).filter(Task.title == "Markdown Improvement Loop").first()
    if task:
        return task

    task = Task(
        workspace_id=workspace.id,
        title="Markdown Improvement Loop",
        request="Read source.md and create summary.md with the required headings and a minimum of 120 words.",
        status="draft",
        current_stage="task",
        max_attempts=4,
        current_attempt=0,
        model_name="qwen3:8b",
        requires_human_approval=True,
        task_type="volume_1_demo",
        browser_qa_required=False,
        review_required=True,
    )
    db.add(task)
    db.flush()

    plan = TaskPlan(
        task_id=task.id,
        goal="Create an accepted summary.md",
        scope="Read source.md, generate summary.md, and validate against the Markdown acceptance criteria.",
        risks="The first attempt may miss required headings or fail the word-count threshold.",
        verification="Run deterministic heading and word-count checks after each attempt.",
        stop_condition="Stop when all checks pass or after four attempts.",
    )
    db.add(plan)
    db.commit()
    db.refresh(task)
    ensure_task_prompts(db, task)
    return task
