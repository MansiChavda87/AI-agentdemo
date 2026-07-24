from app.models.agent_models import Task, TaskPlan
from app.services.ai_provider import AIProvider


def _requested_result_count(task: Task) -> int:
    import re

    combined = f"{task.title} {task.request}"
    match = re.search(r"\b(\d+)\b", combined)
    if not match:
        return 5
    try:
        value = int(match.group(1))
    except ValueError:
        return 5
    return max(1, min(value, 10))


def build_plan(task: Task, provider: AIProvider) -> dict[str, str]:
    if task.task_type == "web_research":
        desired_count = _requested_result_count(task)
        fallback = {
            "goal": f"Return the best {desired_count} results for the user's request using live web research.",
            "scope": "Search the live web, inspect the strongest sources, rank the findings, include direct citations, and stop after preparing a user-facing final answer.",
            "risks": "Search providers may return weak or empty results, some pages may block fetches, and the first ranking pass may not fully match the user's intent.",
            "verification": f"Confirm the final answer includes at least {desired_count} ranked findings, direct source citations, and evidence that live search results were collected.",
            "stop_condition": "Stop when the cited answer passes the live research checks, the maximum attempts are reached, or human approval is required.",
        }
        return provider.generate_plan(task.request, fallback)

    if task.task_type == "support_agent":
        fallback = {
            "goal": "Return a validated support decision using only approved tools.",
            "scope": "Read the FAQ, look up the requested order when an order ID is present, validate the structured decision, and save evidence.json.",
            "risks": "The agent could skip a required lookup, invent a status for an unknown order, or return a value outside the approved schema.",
            "verification": "Confirm the FAQ tool was used, order lookup was used when needed, the structured output validates, and evidence.json was saved.",
            "stop_condition": "Stop when all guardrails pass, the maximum attempts are reached, or human approval is required.",
        }
        return provider.generate_plan(task.request, fallback)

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
