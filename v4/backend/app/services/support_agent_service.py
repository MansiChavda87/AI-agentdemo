import json
import os
import re
from dataclasses import dataclass, field
from typing import Any

import agents
from openai import AsyncOpenAI
from pydantic import BaseModel, Field, ValidationError

from app.core.config import get_settings
from app.core.exceptions import ValidationAppError
from app.models.agent_models import Task, Workspace
from app.services.tool_service import ToolService
from app.services.web_search_service import WebSearchService

try:
    from agents import Agent, GuardrailFunctionOutput, RunContextWrapper, Runner, function_tool, output_guardrail
    from agents.exceptions import OutputGuardrailTripwireTriggered
    from agents.tool_context import ToolContext
except ImportError:  # pragma: no cover - exercised through config validation
    Agent = None  # type: ignore[assignment]
    GuardrailFunctionOutput = None  # type: ignore[assignment]
    RunContextWrapper = None  # type: ignore[assignment]
    Runner = None  # type: ignore[assignment]
    function_tool = None  # type: ignore[assignment]
    output_guardrail = None  # type: ignore[assignment]
    OutputGuardrailTripwireTriggered = Exception  # type: ignore[assignment]
    ToolContext = None  # type: ignore[assignment]


class SupportDecision(BaseModel):
    answer: str = Field(min_length=1)
    order_status: str | None = None
    needs_human: bool
    reason: str = Field(min_length=1)
    sources: list[str] = Field(default_factory=list)


@dataclass
class SupportRunResult:
    decision: SupportDecision
    tool_trace: list[dict[str, object]]
    guardrail_failures: list[dict[str, str]]
    evidence_payload: dict[str, object]


@dataclass
class SupportAgentContext:
    workspace: Workspace
    tool_service: ToolService
    agent_service: "SupportAgentService"
    request: str
    requested_order_id: str | None
    tool_trace: list[dict[str, object]] = field(default_factory=list)


class SupportAgentService:
    ORDER_ID_PATTERN = re.compile(r"\bORD-\d{4}\b", flags=re.I)
    VALID_STATUSES = {"processing", "shipped", "delivered", "refunded", "delayed"}

    def __init__(self, tool_service: ToolService) -> None:
        self.tool_service = tool_service
        self.web_search_service = WebSearchService()
        self.settings = get_settings()
        self._sdk_configured = False

    def _ensure_sdk_ready(self) -> None:
        if Agent is None or Runner is None or function_tool is None or output_guardrail is None:
            raise ValidationAppError(
                "OPENAI_AGENTS_UNAVAILABLE",
                "The OpenAI Agents SDK is not installed. Install `openai-agents` before starting this task.",
            )
        if not self.settings.testing and not self._effective_api_key():
            raise ValidationAppError(
                "OPENAI_API_KEY_MISSING",
                "Set OPENAI_API_KEY or OPENROUTER_API_KEY before starting the Structured Support Agent in v4.",
            )

    def _effective_api_key(self) -> str | None:
        return self.settings.openai_api_key or os.environ.get("OPENAI_API_KEY") or self.settings.openrouter_api_key or os.environ.get("OPENROUTER_API_KEY")

    def _using_openrouter(self) -> bool:
        if self.settings.openai_api_key or os.environ.get("OPENAI_API_KEY"):
            return False
        return bool(self.settings.openrouter_api_key or os.environ.get("OPENROUTER_API_KEY"))

    def _configure_sdk_client(self) -> None:
        if self._sdk_configured:
            return
        api_key = self._effective_api_key()
        if not api_key:
            return
        base_url = self.settings.openai_base_url or os.environ.get("OPENAI_BASE_URL")
        default_headers: dict[str, str] | None = None
        if self._using_openrouter():
            base_url = base_url or self.settings.openrouter_base_url
            default_headers = {
                "HTTP-Referer": "http://localhost:5173",
                "X-Title": self.settings.app_name,
            }
        client = AsyncOpenAI(api_key=api_key, base_url=base_url, default_headers=default_headers)
        agents.set_default_openai_client(client, use_for_tracing=False)
        agents.set_default_openai_api("chat_completions" if self._using_openrouter() else "responses")
        self._sdk_configured = True

    def _record_tool(self, trace: list[dict[str, object]], name: str, tool_input: str, tool_output: object) -> None:
        trace.append({"name": name, "input": tool_input, "output": tool_output})

    def _read_faq_content(self, context: SupportAgentContext) -> str:
        faq = context.tool_service.read_file(context.workspace, "faq.md")
        self._record_tool(context.tool_trace, "read_faq", "faq.md", faq)
        return faq

    def _lookup_order_data(self, context: SupportAgentContext, order_id: str) -> dict[str, object]:
        normalized = order_id.upper().strip()
        if not self.ORDER_ID_PATTERN.fullmatch(normalized):
            raise ValidationAppError("INVALID_ORDER_ID", "Order IDs must use the ORD-1234 format.")
        orders = json.loads(context.tool_service.read_file(context.workspace, "orders.json"))
        order = orders.get(normalized, {"error": "not found"})
        self._record_tool(context.tool_trace, "get_order", normalized, order)
        return order

    def _live_support_search(self, context: SupportAgentContext, query: str) -> list[dict[str, str]]:
        normalized_query = query.strip()
        if not normalized_query:
            return []
        results = self.web_search_service.search(normalized_query, limit=3)
        summaries: list[dict[str, str]] = []
        for result in results[:3]:
            try:
                page_text = self.web_search_service.fetch_page(result.url)
                evidence = page_text[:500].strip()
            except Exception:
                evidence = result.snippet
            summaries.append(
                {
                    "title": result.title,
                    "url": result.url,
                    "snippet": result.snippet,
                    "evidence": evidence,
                }
            )
        self._record_tool(context.tool_trace, "live_support_search", normalized_query, summaries)
        return summaries

    def _extract_order_id(self, request: str) -> str | None:
        match = self.ORDER_ID_PATTERN.search(request)
        return match.group(0).upper() if match else None

    def _build_answer(self, request: str, faq: str, order_id: str | None, order: dict[str, object] | None, live_results: list[dict[str, str]] | None = None) -> SupportDecision:
        request_lower = request.lower()
        faq_lines = [line.strip("- ").strip() for line in faq.splitlines() if line.strip().startswith("-")]

        sources: list[str] = []
        if live_results:
            for r in live_results:
                url = r.get("url", "")
                title = r.get("title", "")
                if url:
                    sources.append(f"{title} - {url}")

        if live_results and not (order_id and order and order.get("error") != "not found"):
            evidence_block = "\n".join(
                f"- {r.get('title', 'Untitled')}: {r.get('evidence', r.get('snippet', ''))[:300]}"
                for r in live_results[:3]
            )
            answer = f"Based on current web sources:\n\n{evidence_block}"
            return SupportDecision(
                answer=answer,
                order_status=None,
                needs_human=False,
                reason="Answer grounded in live web search results.",
                sources=sources,
            )

        if order_id:
            if order and order.get("error") == "not found":
                return SupportDecision(
                    answer=f"I could not find order {order_id}. Please verify the order ID before we take further action.",
                    order_status=None,
                    needs_human=True,
                    reason="The requested order ID was not found in the approved order data.",
                )
            status = str(order.get("status", "")).strip().lower() or None
            eta = order.get("eta")
            customer = order.get("customer_name", "the customer")
            carrier = order.get("carrier")
            tracking = order.get("tracking_number")
            last_location = order.get("last_scan_location")
            if "refund" in request_lower:
                refund_rule = next((line for line in faq_lines if "refund" in line.lower()), "Refund eligibility must be checked against the FAQ.")
                needs_human = status in {"delivered", "refunded"} or bool(order.get("high_value"))
                answer = (
                    f"Order {order_id} for {customer} is currently {status}. "
                    f"{refund_rule} The order {'needs' if needs_human else 'does not need'} human approval for the next step."
                )
                if eta:
                    answer = f"{answer} Current ETA: {eta}."
                return SupportDecision(
                    answer=answer,
                    order_status=status,
                    needs_human=needs_human,
                    reason="Refund guidance was grounded in the FAQ and matched against the order status.",
                )

            delivery_rule = next((line for line in faq_lines if "delivery" in line.lower() or "shipment" in line.lower()), "Delivery guidance comes from the approved FAQ.")
            location_prompt = any(phrase in request_lower for phrase in {"where is", "location", "where's", "track"})
            answer = f"Order {order_id} for {customer} is currently {status}."
            if eta:
                answer = f"{answer} Estimated delivery: {eta}."
            if carrier:
                answer = f"{answer} Carrier: {carrier}."
            if tracking:
                answer = f"{answer} Tracking number: {tracking}."
            if last_location:
                answer = f"{answer} Last recorded scan location: {last_location}."
            elif location_prompt:
                answer = f"{answer} I do not have a precise live package location in the approved order record, but this is the latest verified status."
            answer = f"{answer} {delivery_rule}"
            return SupportDecision(
                answer=answer,
                order_status=status,
                needs_human=status in {"delayed", "refunded"},
                reason="The answer used the approved FAQ and the matching order record.",
            )

        refund_rule = next((line for line in faq_lines if "refund" in line.lower()), None)
        if "refund" in request_lower and refund_rule:
            return SupportDecision(
                answer=refund_rule,
                order_status=None,
                needs_human=False,
                reason="The answer was taken directly from the approved FAQ without needing order data.",
            )

        delivery_rule = next((line for line in faq_lines if "delivery" in line.lower() or "shipment" in line.lower()), None)
        if delivery_rule:
            return SupportDecision(
                answer=delivery_rule,
                order_status=None,
                needs_human=False,
                reason="The answer was grounded in the approved FAQ.",
            )

        return SupportDecision(
            answer="I could not find an approved answer in the FAQ, so this should go to a human teammate.",
            order_status=None,
            needs_human=True,
            reason="The request was outside the approved FAQ and order data.",
        )

    def _validate_guardrails(
        self,
        request: str,
        order_id: str | None,
        tool_trace: list[dict[str, object]],
        decision: SupportDecision,
    ) -> list[dict[str, str]]:
        failures: list[dict[str, str]] = []
        tool_names = [str(item["name"]) for item in tool_trace]
        if "read_faq" not in tool_names:
            failures.append(
                {
                    "criterion": "Approved FAQ must be read before answering",
                    "evidence": "The run completed without calling read_faq.",
                    "required_change": "Read the FAQ before producing the final answer.",
                }
            )
        if order_id and "get_order" not in tool_names:
            failures.append(
                {
                    "criterion": "Order lookup is required when an order ID is mentioned",
                    "evidence": f"The request referenced {order_id}, but no order lookup was recorded.",
                    "required_change": f"Call get_order for {order_id} before answering.",
                }
            )
        if decision.order_status is not None and decision.order_status not in self.VALID_STATUSES:
            failures.append(
                {
                    "criterion": "Structured order status must stay inside the approved enum",
                    "evidence": f"Received unsupported status: {decision.order_status}",
                    "required_change": "Return only an approved order status or null.",
                }
            )
        if order_id:
            order_tool = next((item for item in tool_trace if item["name"] == "get_order"), None)
            order_output = order_tool["output"] if order_tool else {}
            if isinstance(order_output, dict) and order_output.get("error") == "not found" and decision.order_status is not None:
                failures.append(
                    {
                        "criterion": "Unknown orders must not be invented",
                        "evidence": f"The tool returned not found for {order_id}, but the structured output still included {decision.order_status}.",
                        "required_change": "Return null for order_status when the order is not found.",
                    }
                )
            if isinstance(order_output, dict) and order_output.get("error") == "not found" and not decision.needs_human:
                failures.append(
                    {
                        "criterion": "Unknown orders must be escalated to a human",
                        "evidence": f"The tool returned not found for {order_id}, but needs_human was false.",
                        "required_change": "Set needs_human to true when the order is not found.",
                    }
                )
        if "refund" in request.lower() and "refund" not in f"{decision.answer} {decision.reason}".lower():
            failures.append(
                {
                    "criterion": "Refund requests must stay grounded in refund policy language",
                    "evidence": "The final answer did not reference refund guidance.",
                    "required_change": "Reference the approved refund policy in the final answer.",
                }
            )
        return failures

    def _resolved_model_name(self, task: Task) -> str:
        if task.model_name and task.model_name != "qwen3:8b":
            return task.model_name
        return self.settings.openai_agent_model

    def _build_sdk_agent(self, task: Task):
        service = self

        @function_tool
        def read_faq(ctx: ToolContext[SupportAgentContext]) -> str:
            """Read the approved support FAQ before answering the customer."""
            return service._read_faq_content(ctx.context)

        @function_tool
        def get_order(ctx: ToolContext[SupportAgentContext], order_id: str) -> str:
            """Look up an approved order record by order ID. Return only known order data."""
            order = service._lookup_order_data(ctx.context, order_id)
            return json.dumps(order)

        @function_tool
        def live_support_search(ctx: ToolContext[SupportAgentContext], query: str) -> str:
            """Search live web sources for current support information, policies, or public help content."""
            findings = service._live_support_search(ctx.context, query)
            return json.dumps(findings)

        @output_guardrail(name="support_decision_guardrail")
        def support_decision_guardrail(
            ctx: RunContextWrapper[SupportAgentContext],
            agent: Any,
            output: SupportDecision,
        ) -> GuardrailFunctionOutput:
            decision = SupportDecision.model_validate(output)
            failures = service._validate_guardrails(
                ctx.context.request,
                ctx.context.requested_order_id,
                ctx.context.tool_trace,
                decision,
            )
            return GuardrailFunctionOutput(output_info={"failures": failures}, tripwire_triggered=bool(failures))

        return Agent[SupportAgentContext](
            name="Structured Support Agent",
            instructions=(
                "You are a support agent. Use tools for facts. "
                "You must call read_faq before answering. "
                "ALWAYS call live_support_search after read_faq to get current support context, policies, and web evidence. "
                "If the user mentions an order ID, call get_order with that exact ID before answering. "
                "Never invent order status. If the order is unknown, set order_status to null and needs_human to true. "
                "Answer naturally and helpfully, not as raw stored data. "
                "If the user asks where an order is, summarize the latest verified status, ETA, and any tracking details available. "
                "Include source URLs in the sources field whenever live_support_search is used. "
                "Return a concise structured support decision."
            ),
            model=self._resolved_model_name(task),
            tools=[read_faq, get_order, live_support_search],
            output_type=SupportDecision,
            output_guardrails=[support_decision_guardrail],
        )

    def _build_follow_up_agent(self, task: Task):
        service = self

        @function_tool
        def read_faq(ctx: ToolContext[SupportAgentContext]) -> str:
            """Read the approved support FAQ before answering a follow-up question."""
            return service._read_faq_content(ctx.context)

        @function_tool
        def get_order(ctx: ToolContext[SupportAgentContext], order_id: str) -> str:
            """Look up an approved order record by order ID for follow-up support questions."""
            order = service._lookup_order_data(ctx.context, order_id)
            return json.dumps(order)

        @function_tool
        def live_support_search(ctx: ToolContext[SupportAgentContext], query: str) -> str:
            """Search live web sources for current support information during a follow-up."""
            findings = service._live_support_search(ctx.context, query)
            return json.dumps(findings)

        return Agent[SupportAgentContext](
            name="Structured Support Follow-Up Agent",
            instructions=(
                "You are continuing the same support task like ChatGPT continuing a conversation. "
                "Use tools for facts when the follow-up mentions an order or asks for policy details. "
                "ALWAYS use live_support_search first to get current information before answering. "
                "If the user asks to rewrite, rewrite directly. "
                "Answer like a live support assistant, not like a database dump. "
                "Never invent order status."
            ),
            model=self._resolved_model_name(task),
            tools=[read_faq, get_order, live_support_search],
        )

    def _run_agent(self, task: Task, context: SupportAgentContext) -> SupportDecision:
        agent = self._build_sdk_agent(task)
        result = Runner.run_sync(agent, task.request, context=context, max_turns=6)
        return SupportDecision.model_validate(result.final_output)

    def answer_follow_up(self, task: Task, workspace: Workspace, history: list[dict[str, str]], user_message: str) -> str:
        self._ensure_sdk_ready()
        self._configure_sdk_client()
        context = SupportAgentContext(
            workspace=workspace,
            tool_service=self.tool_service,
            agent_service=self,
            request=task.request,
            requested_order_id=self._extract_order_id(user_message) or self._extract_order_id(task.request),
        )
        conversation = []
        for entry in history[-10:]:
            conversation.append(f"{entry['role'].upper()}: {entry['content']}")
        prompt = (
            f"Original task request: {task.request}\n\n"
            f"Conversation so far:\n{chr(10).join(conversation) if conversation else 'ASSISTANT: No prior answer.'}\n\n"
            f"User follow-up: {user_message}\n\n"
            "Return only the assistant reply."
        )
        agent = self._build_follow_up_agent(task)
        result = Runner.run_sync(agent, prompt, context=context, max_turns=6)
        return str(result.final_output).strip()

    def run(self, task: Task, workspace: Workspace) -> SupportRunResult:
        self._ensure_sdk_ready()
        self._configure_sdk_client()
        order_id = self._extract_order_id(task.request)
        context = SupportAgentContext(
            workspace=workspace,
            tool_service=self.tool_service,
            agent_service=self,
            request=task.request,
            requested_order_id=order_id,
        )

        try:
            decision = self._run_agent(task, context)
        except OutputGuardrailTripwireTriggered as exc:
            try:
                decision = SupportDecision.model_validate(exc.guardrail_result.agent_output)
            except ValidationError as validation_error:
                raise ValidationAppError("STRUCTURED_OUTPUT_INVALID", str(validation_error)) from validation_error
        except ValidationError as exc:
            raise ValidationAppError("STRUCTURED_OUTPUT_INVALID", str(exc)) from exc

        guardrail_failures = self._validate_guardrails(task.request, order_id, context.tool_trace, decision)
        evidence_payload = {
            "task_id": task.id,
            "task_title": task.title,
            "request": task.request,
            "task_type": task.task_type,
            "sdk": "openai-agents",
            "model": self._resolved_model_name(task),
            "used_tools": context.tool_trace,
            "structured_output": decision.model_dump(),
            "guardrails_passed": not guardrail_failures,
            "guardrail_failures": guardrail_failures,
        }
        self.tool_service.write_workspace_file(workspace, "evidence.json", json.dumps(evidence_payload, indent=2))
        return SupportRunResult(
            decision=decision,
            tool_trace=context.tool_trace,
            guardrail_failures=guardrail_failures,
            evidence_payload=evidence_payload,
        )
