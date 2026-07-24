from app.models.agent_models import AgentEvent, Task


def build_final_report(task: Task, events: list[AgentEvent]) -> str:
    lines = [
        f"Task: {task.title}",
        f"Status: {task.status}",
        f"Current stage: {task.current_stage}",
        f"Attempts used: {task.current_attempt}/{task.max_attempts}",
        "",
        "Recent evidence:",
    ]
    for event in events[-5:]:
        lines.append(f"- {event.event_type}: {event.message}")
    return "\n".join(lines)
