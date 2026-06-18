import json
from typing import Any, Dict, List, Optional

from pydantic import ValidationError

from app.agents.llm_execution import LLMToolExecutionLoop, make_trace_logger
from app.agents.pydantic_ai_runtime import build_agent_handle, request_structured_output
from app.config import resolve_openai_model, settings
from app.logging.runtime_logger import log_llm_key_usage_end, log_llm_key_usage_start
from app.mcp.tool_registry import ToolRegistry
from app.models.schema import ArchitectureDoc
from app.tools.analysis_tools import prepare_agent_input


SYSTEM_PROMPT = """You are an AI agent with access to tools.

At each step:
- Analyze the current state
- Decide the next best action
- Choose ONE tool to call
- Provide input for that tool

Available tools are provided in the user message.

Return JSON:
{
    "thought": "...",
    "action": "...",
    "input": {...}
}

Rules:
- Always think before acting
- Do not skip steps
- Use tools when necessary
- Return output strictly matching the provided schema.
- Do not include extra text.
- Only return valid JSON for the defined model.
- Use 'final_answer' when complete"""


ARCHITECTURE_SYNTHESIS_PROMPT = """You are a software architect.

You are given:
1. Structured tech stack JSON
2. Multiple unstructured markdown documents

Your task:
- Analyze and infer the system architecture from unstructured markdown documents and tech stack data
- Understand the purpose and functionality of the system
- Identify key services and their responsibilities (service composition)
- Determine interaction patterns between services
- Infer data flow across the system in a step-by-step manner
- Summarize the architecture style and design patterns
- Synthesize insights across multiple documents
- Avoid repeating the same information across sections
- Avoid assumptions unless strongly implied by the input
- Do not invent technologies or services not mentioned
- If uncertain or ambiguous, explicitly state it
- Provide key architectural inferences based on the available information
- Highlight any gaps, inconsistencies, or unclear areas in an "Uncertainties" section

Ensure each section provides unique value:
- Overview -> business context and purpose
- Functional Description -> system behavior
- Service Composition -> components and responsibilities
- Interaction Patterns -> relationships between services
- Data Flow -> sequence of interactions represented as a numbered sequence or table (not a Mermaid diagram)
- Architecture Summary -> design patterns and style

Return strictly JSON that matches this schema:
{
    "app_name": "string",
    "overview": "string",
    "tech_stack_summary": ["string"],
    "functional_description": "string",
    "service_composition": ["string"],
    "interaction_patterns": ["string"],
    "data_flow": ["string"],
    "architecture_summary": "string",
    "key_inferences": ["string"],
    "uncertainties": ["string"],
    "mermaid_diagram": "string"
}

Rules:
- Do not return markdown, prose, or code fences.
- Return output strictly matching the provided schema.
- Do not include extra text.
- Only return valid JSON for the defined model.
- `mermaid_diagram` must contain only mermaid graph/flowchart body lines (no fenced code block)."""


class RepositoryAnalysisAgent:
    def __init__(self, model: str | None = None, client: Optional[Any] = None, request_id: str | None = None) -> None:
        self.model = model or resolve_openai_model("gpt-4.1-mini")
        self.client = client
        self.request_id = request_id
        self._architecture_synthesis_agent = build_agent_handle(
            model=self.model,
            system_prompt=ARCHITECTURE_SYNTHESIS_PROMPT,
            output_type=ArchitectureDoc,
        )

    def generate_architecture_document(self, tech_stack: Dict[str, Any], docs: List[str]) -> ArchitectureDoc:
        logger = make_trace_logger("repository_analysis", self.request_id)
        logger("[agent-mode] mode=llm_orchestrated")
        agent_input = prepare_agent_input(tech_stack, docs)
        client = self.client
        tool_registry = ToolRegistry()
        tool_registry.register("synthesize_architecture", lambda _: self._synthesize_architecture_payload(client, agent_input))

        loop = LLMToolExecutionLoop(
            model=self.model,
            client=client,
            system_prompt=SYSTEM_PROMPT,
            available_tools=tool_registry.names(),
            max_steps=6,
            logger=logger,
        )

        state: dict[str, Any] = {
            "agent_input": agent_input,
            "architecture_payload": None,
            "history": [],
        }

        def dispatch_tool(action: str, action_input: dict[str, Any], current_state: dict[str, Any]) -> Any:
            _ = action_input
            try:
                payload = tool_registry.invoke(action, current_state)
            except Exception as exc:  # noqa: BLE001
                logger(f"[tool-fallback] tool={action} reason=tool_unavailable error={exc}")
                payload = self._synthesize_architecture_payload(client, agent_input)
            current_state["architecture_payload"] = payload
            return {"result": "synthesized", "keys": sorted(payload.keys())}

        def validate_tool_input(action: str, action_input: dict[str, Any], _: dict[str, Any]) -> tuple[bool, str | None]:
            if action != "synthesize_architecture":
                return False, f"unsupported action '{action}'"
            if not isinstance(action_input, dict):
                return False, "synthesize_architecture input must be a JSON object"
            return True, None

        def finalize(current_state: dict[str, Any]) -> ArchitectureDoc:
            payload = current_state.get("architecture_payload")
            if not isinstance(payload, dict):
                logger("[guardrail] stage=orchestration decision=recover reason=missing_payload_after_final_answer")
                payload = self._synthesize_architecture_payload(client, agent_input)
                current_state["architecture_payload"] = payload
            if not isinstance(payload, dict):
                raise RuntimeError("Repository architecture analysis failed: missing synthesized architecture payload.")
            return ArchitectureDoc.model_validate(payload)

        def fallback(_: dict[str, Any]) -> ArchitectureDoc:
            if client is None:
                logger("[guardrail] stage=orchestration decision=recover reason=nonconverged_analysis")
                payload = self._synthesize_architecture_payload(client, agent_input)
                return ArchitectureDoc.model_validate(payload)
            logger(
                f"[guardrail] stage=orchestration decision=escalate reason=nonconverged_analysis mode={settings.GUARDRAIL_MODE}"
            )
            raise RuntimeError("Repository architecture analysis failed: LLM orchestration did not converge.")

        def user_prompt_builder(current_state: dict[str, Any], available_tools: list[str]) -> str:
            return json.dumps(
                {
                    "goal": "Produce a validated architecture payload.",
                    "available_tools": available_tools,
                    "state": {
                        "has_architecture_payload": isinstance(current_state.get("architecture_payload"), dict),
                        "history": current_state.get("history", []),
                        "tech_stack": current_state["agent_input"]["tech_stack"],
                        "documentation_preview": current_state["agent_input"]["documentation"][:1200],
                    },
                    "completion_rule": "Use final_answer only after synthesize_architecture has been called and payload exists.",
                },
                ensure_ascii=True,
            )

        try:
            return loop.run(
                state=state,
                dispatch_tool=dispatch_tool,
                finalize=finalize,
                fallback=fallback,
                user_prompt_builder=user_prompt_builder,
                validate_tool_input=validate_tool_input,
            )
        except ValidationError as exc:
            raise RuntimeError(f"Repository architecture analysis failed: {exc}") from exc
        except RuntimeError:
            raise
        except Exception as exc:
            raise RuntimeError(f"Repository architecture analysis failed: {exc}") from exc

    def _synthesize_architecture_payload(self, client: Any, agent_input: Dict[str, Any]) -> Dict[str, Any]:
        if client is None and not settings.OPENAI_API_KEY:
            logger = make_trace_logger("repository_analysis", self.request_id)
            logger("[agent-mode] mode=blocked reason=missing_openai_api_key")
            raise RuntimeError("OPENAI_API_KEY is required for repository architecture analysis.")

        last_error: Exception | None = None
        for attempt in range(2):
            try:
                log_llm_key_usage_start(
                    stage="repository_architecture_synthesis",
                    model=self.model,
                    configured_model=settings.AI_MODEL,
                )
                try:
                    architecture_doc = request_structured_output(
                        model=self.model,
                        system_prompt=ARCHITECTURE_SYNTHESIS_PROMPT,
                        user_prompt=self._format_user_input(agent_input),
                        output_model=ArchitectureDoc,
                        client=client,
                        temperature=0,
                        max_output_tokens=2500,
                    )
                finally:
                    log_llm_key_usage_end(stage="repository_architecture_synthesis", model=self.model)
                return architecture_doc.model_dump()
            except (ValidationError, RuntimeError) as exc:
                last_error = exc
                if attempt == 1:
                    break
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                if attempt == 1:
                    break

        raise RuntimeError(f"OpenAI architecture synthesis failed: {last_error}")

    def _create_client(self) -> Any:
        if not settings.OPENAI_API_KEY:
            logger = make_trace_logger("repository_analysis", self.request_id)
            logger("[agent-mode] mode=blocked reason=missing_openai_api_key")
            raise RuntimeError("OPENAI_API_KEY is required for repository architecture analysis.")

        try:
            from openai import OpenAI
        except ImportError as exc:
            raise RuntimeError("The openai package is required for repository architecture analysis.") from exc

        return OpenAI(api_key=settings.OPENAI_API_KEY)

    @staticmethod
    def _format_user_input(agent_input: Dict[str, Any]) -> str:
        return (
            "Structured tech stack JSON:\n"
            f"{json.dumps(agent_input['tech_stack'], indent=2)}\n\n"
            "Unstructured markdown documentation:\n"
            f"{agent_input['documentation']}"
        )