import asyncio
import json
from collections.abc import AsyncGenerator

from app.schemas.agent_demo import AgentDemoEvent


DEMO_EVENTS = (
    AgentDemoEvent(step="Read task", state="completed", message="The agent reads the repair goal and acceptance condition."),
    AgentDemoEvent(step="Inspect repository", state="running", message="Inspecting repository"),
    AgentDemoEvent(step="Inspect repository", state="completed", message="Repository inspection completed"),
    AgentDemoEvent(step="Run tests", state="running", message="Running tests"),
    AgentDemoEvent(step="Observe failure", state="failed", message="Two tests failed"),
    AgentDemoEvent(step="Analyse error", state="running", message="Analysing failures"),
    AgentDemoEvent(step="Analyse error", state="completed", message="The agent decides a repair is needed before the next run."),
    AgentDemoEvent(step="Apply simulated repair", state="retrying", message="Applying repair"),
    AgentDemoEvent(step="Apply simulated repair", state="completed", message="Repair applied in the safe simulation"),
    AgentDemoEvent(step="Rerun tests", state="running", message="Rerunning tests"),
    AgentDemoEvent(step="Rerun tests", state="completed", message="All tests passed"),
    AgentDemoEvent(step="Acceptance check", state="completed", message="Acceptance check passed"),
)


async def stream_agent_demo() -> AsyncGenerator[str, None]:
    for event in DEMO_EVENTS:
        yield f"data: {json.dumps(event.model_dump())}\n\n"
        await asyncio.sleep(0.15)
