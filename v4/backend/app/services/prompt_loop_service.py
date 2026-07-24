from sqlalchemy.orm import Session

from app.models.agent_models import PromptRevision, Task, TaskPrompt


DEFAULT_PROMPTS: dict[str, dict[str, str]] = {
    "volume_1_demo": {
        "build": (
            "You are an implementation agent for a markdown-improvement loop. "
            "Read the available source material, create summary.md, and keep the first draft concise."
        ),
        "review": (
            "You are a reviewer. Check the draft against the user's request and report only concrete issues."
        ),
    },
    "web_research": {
        "build": (
            "You are a research agent. Use live search evidence, rank the strongest findings, "
            "and include direct source citations in the final answer."
        ),
        "review": (
            "You are a reviewer. Confirm the answer is ranked, cited, and grounded in gathered evidence."
        ),
    },
    "support_agent": {
        "build": (
            "You are a support agent. Use the approved FAQ and order lookup tools before answering, "
            "never invent order status, and return a validated structured decision."
        ),
        "review": (
            "You are a reviewer. Confirm the support decision used the right tools, respected guardrails, "
            "and kept unknown data as unknown."
        ),
    },
    "generic": {
        "build": (
            "You are an implementation agent. Follow the task request, use the available inputs, "
            "and produce the requested artifact."
        ),
        "review": (
            "You are a reviewer. Check the output against the request and describe only concrete findings."
        ),
    },
}


def _task_family(task: Task) -> str:
    if task.task_type in DEFAULT_PROMPTS:
        return task.task_type
    return "generic"


def ensure_task_prompts(db: Session, task: Task) -> list[TaskPrompt]:
    if task.prompts:
        return task.prompts
    prompts: list[TaskPrompt] = []
    for stage, text in DEFAULT_PROMPTS[_task_family(task)].items():
        prompt = TaskPrompt(task_id=task.id, stage=stage, current_version=1, current_prompt=text)
        db.add(prompt)
        db.flush()
        db.add(
            PromptRevision(
                prompt_id=prompt.id,
                version=1,
                prompt_text=text,
                reason="Initial seeded prompt",
                attempt_number=0,
            )
        )
        prompts.append(prompt)
    db.commit()
    db.refresh(task)
    return task.prompts


def get_prompt_text(task: Task, stage: str) -> str:
    prompt = next((item for item in task.prompts if item.stage == stage), None)
    if prompt:
        return prompt.current_prompt
    family = _task_family(task)
    return DEFAULT_PROMPTS[family].get(stage, DEFAULT_PROMPTS["generic"]["build"])


def revise_prompt_for_failures(db: Session, task: Task, stage: str, failures: list[dict[str, str]], attempt_number: int) -> TaskPrompt | None:
    if not failures:
        return None
    ensure_task_prompts(db, task)
    prompt = next((item for item in task.prompts if item.stage == stage), None)
    if prompt is None:
        return None

    additions: list[str] = []
    for failure in failures:
        required_change = failure.get("required_change", "").strip()
        if not required_change:
            continue
        rule = f"- {required_change}"
        if rule not in prompt.current_prompt and rule not in additions:
            additions.append(rule)

    if not additions:
        return prompt

    updated_prompt = prompt.current_prompt.rstrip()
    if "Required fixes:" not in updated_prompt:
        updated_prompt = f"{updated_prompt}\n\nRequired fixes:\n"
    elif not updated_prompt.endswith("\n"):
        updated_prompt = f"{updated_prompt}\n"
    updated_prompt = f"{updated_prompt}{chr(10).join(additions)}"

    prompt.current_version += 1
    prompt.current_prompt = updated_prompt
    db.add(
        PromptRevision(
            prompt_id=prompt.id,
            version=prompt.current_version,
            prompt_text=updated_prompt,
            reason="Evaluator feedback applied to the next attempt",
            attempt_number=attempt_number,
        )
    )
    db.commit()
    db.refresh(prompt)
    return prompt


def list_prompt_revisions(task: Task) -> list[dict[str, object]]:
    items: list[dict[str, object]] = []
    for prompt in sorted(task.prompts, key=lambda value: (value.stage, value.id)):
        for revision in sorted(prompt.revisions, key=lambda value: value.version):
            items.append(
                {
                    "id": revision.id,
                    "stage": prompt.stage,
                    "version": revision.version,
                    "attempt_number": revision.attempt_number,
                    "reason": revision.reason,
                    "prompt_text": revision.prompt_text,
                    "created_at": revision.created_at,
                }
            )
    return items
