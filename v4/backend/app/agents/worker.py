from app.agents.state import AgentLoopState


def generate_candidate(task_request: str, state: AgentLoopState, source_text: str, build_prompt: str) -> str:
    prompt_has_repairs = "Add a ## Risks section" in build_prompt and "Expand the summary to at least 120 words" in build_prompt
    if state.attempt == 1 and not prompt_has_repairs:
        return """## Overview

This summary explains that an agent loop begins with a goal and current state. The system chooses an action, uses a tool, and looks at the result before deciding what to do next.

## Key Concepts

Evaluation compares evidence against acceptance criteria so the next attempt can apply a targeted fix.

## Next Steps

Use objective checks, keep retries bounded, and involve a human gate when risk remains.
"""

    return """## Overview

An agent loop starts with a goal and a visible current state. The system decides on a bounded action, performs that action through a safe tool, and then observes the result instead of assuming success.

## Key Concepts

The evaluator compares concrete evidence with acceptance criteria. When a result fails, the exact findings are carried forward so the next attempt knows what to repair instead of retrying blindly.

## Risks

Without limits, an agent can waste time or repeat weak actions. Clear stop conditions, explicit failures, and objective checks reduce that risk and keep the loop understandable.

## Next Steps

Use deterministic tests where possible, collect evidence after every action, and pause for human approval when automated checks have passed but a final review is still required.
"""
