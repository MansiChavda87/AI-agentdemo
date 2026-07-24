from app.models.agent_models import Task, TaskPlan
from app.services.ai_provider import AIProvider


def build_plan(task: Task, provider: AIProvider) -> dict[str, str]:
    fallback = {
        "goal": "Create an accepted summary.md",
        "scope": "Read the source file, create summary.md, validate headings and word count, and stop at the human gate after passing checks.",
        "risks": "A first attempt may miss a required heading or fail the minimum word count.",
        "verification": "Run deterministic heading, emptiness, and word-count checks after every write.",
        "stop_condition": "Stop when all checks pass, the maximum attempts are reached, or human approval is required.",
    }
    guidance = provider.generate_plan(task.request, fallback)
    return guidance


def apply_plan(task: Task, existing: TaskPlan | None, provider: AIProvider) -> TaskPlan:
    values = build_plan(task, provider)
    if existing:
        existing.goal = values["goal"]
        existing.scope = values["scope"]
        existing.risks = values["risks"]
        existing.verification = values["verification"]
        existing.stop_condition = values["stop_condition"]
        return existing
    return TaskPlan(task_id=task.id, **values)
