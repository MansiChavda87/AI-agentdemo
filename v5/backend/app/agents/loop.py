"""Dark Factory — autonomous agent loop with retry on failure.

The agent:
1. Builds a solution attempt
2. Evaluates it against criteria
3. If failed, passes exact failures back for the next attempt
4. Bounded by max_attempts
5. No hardcoded stubs — everything goes through the LLM
"""

import json
import logging

from app.services.llm_service import LLMService

logger = logging.getLogger(__name__)

EVALUATOR_PROMPT = """You are a strict evaluator. Check if the agent's output satisfies the task request.

Task: {task}
Attempt output: {output}

Evaluate against these criteria:
{criteria}

Return a JSON object with:
- "passed": true/false
- "failures": list of {criterion, evidence, required_change} for each failed check
- "evidence": list of evidence strings for passed checks

Be strict. If anything is missing or wrong, mark it as failed."""


def run_dark_factory_loop(task: str, criteria: list[str], model: str | None = None, max_attempts: int = 4) -> dict:
    """Run the agent loop: build → evaluate → refine → retry."""
    llm = LLMService()
    attempts = []

    for attempt_num in range(1, max_attempts + 1):
        logger.info("Dark Factory attempt %d/%d", attempt_num, max_attempts)

        # BUILD
        build_prompt = f"Task: {task}\n\nProvide a thorough answer."
        if attempts:
            last = attempts[-1]
            build_prompt = f"Task: {task}\n\nPrevious attempt failed. Apply these fixes:\n{json.dumps(last.get('failures', []), indent=2)}\n\nProvide an improved answer."

        output = llm.generate(build_prompt, model=model)

        # EVALUATE
        eval_prompt = EVALUATOR_PROMPT.format(task=task, output=output, criteria="\n".join(f"- {c}" for c in criteria))
        eval_raw = llm.generate(eval_prompt, model=model)

        try:
            evaluation = json.loads(eval_raw)
        except json.JSONDecodeError:
            evaluation = {"passed": False, "failures": [{"criterion": "Evaluation parsing failed", "evidence": eval_raw[:200], "required_change": "Format evaluation as JSON."}]}

        result = {
            "attempt": attempt_num,
            "output": output,
            "evaluation": evaluation,
            "passed": evaluation.get("passed", False),
            "failures": evaluation.get("failures", []),
        }
        attempts.append(result)

        if result["passed"]:
            logger.info("Dark Factory passed on attempt %d", attempt_num)
            return {
                "passed": True,
                "attempts": attempts,
                "final_output": output,
                "total_attempts": attempt_num,
            }

        logger.info("Attempt %d failed: %s", attempt_num, result["failures"])

    return {
        "passed": False,
        "attempts": attempts,
        "final_output": attempts[-1]["output"],
        "total_attempts": max_attempts,
    }
