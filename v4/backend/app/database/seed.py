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

FAQ_MD = """# Support FAQ

- Refunds are allowed within 30 days when the order is still processing or shipped and no refund has already been issued.
- Delivery updates should use the latest approved order status and ETA from the order system.
- Unknown order IDs must be escalated to a human teammate instead of inventing a status.
- High-value orders and already delivered orders require human review before a refund is approved.
"""

ORDERS_JSON = """{
  "ORD-1001": {
    "customer_name": "Ava Patel",
    "status": "shipped",
    "eta": "2026-07-25",
    "carrier": "BlueDart",
    "tracking_number": "BD-7781001",
    "last_scan_location": "Mumbai Sort Facility",
    "high_value": false
  },
  "ORD-1002": {
    "customer_name": "Noah Kim",
    "status": "delivered",
    "eta": "2026-07-21",
    "carrier": "Delhivery",
    "tracking_number": "DL-7781002",
    "last_scan_location": "Delivered in Bengaluru",
    "high_value": true
  }
}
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


def seed_volume_two_demo(db: Session, workspace_root: Path) -> Task:
    workspace = db.query(Workspace).filter(Workspace.name == "Volume 2 Support Demo").first()
    if not workspace:
        workspace_path = workspace_root / "volume-2-support-demo"
        workspace_path.mkdir(parents=True, exist_ok=True)
        (workspace_path / "faq.md").write_text(FAQ_MD, encoding="utf-8")
        (workspace_path / "orders.json").write_text(ORDERS_JSON, encoding="utf-8")
        workspace = Workspace(name="Volume 2 Support Demo", path=str(workspace_path))
        db.add(workspace)
        db.flush()

    task = db.query(Task).filter(Task.title == "Structured Support Decision").first()
    if task:
        return task

    task = Task(
        workspace_id=workspace.id,
        title="Structured Support Decision",
        request="A customer asks: Where is ORD-1001 and does it qualify for a refund?",
        status="draft",
        current_stage="task",
        max_attempts=3,
        current_attempt=0,
        model_name="openai/gpt-4o-mini",
        requires_human_approval=False,
        task_type="support_agent",
        browser_qa_required=False,
        review_required=True,
        allowed_files=["faq.md", "orders.json", "evidence.json"],
        allowed_tools=["read_faq", "get_order", "live_support_search", "write_evidence"],
        acceptance_criteria_text=[
            "Approved FAQ must be read before answering",
            "Order lookup is required when an order ID is mentioned",
            "Unknown orders must not be invented",
            "Structured order status must stay inside the approved enum",
            "Current support questions may use live support search with sources",
            "Evidence is saved to evidence.json",
        ],
    )
    db.add(task)
    db.flush()

    plan = TaskPlan(
        task_id=task.id,
        goal="Return a validated support decision using approved tools only.",
        scope="Read the FAQ, look up ORD-1001, produce a structured answer, and save evidence.json.",
        risks="The run could skip a required lookup, invent unknown data, or return an unsupported status value.",
        verification="Check tool usage, validate the structured output, and confirm evidence.json was written.",
        stop_condition="Stop when all support-agent guardrails pass or after three attempts.",
    )
    db.add(plan)
    db.commit()
    db.refresh(task)
    ensure_task_prompts(db, task)
    return task
