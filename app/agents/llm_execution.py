import json
import re
import ast
from collections.abc import Callable
from typing import Any

from pydantic import ValidationError

from app.agents.pydantic_ai_runtime import build_agent_handle, request_structured_output
from app.config import settings
from app.logging.runtime_logger import log_runtime_message
from app.logging.runtime_logger import log_llm_key_usage_end, log_llm_key_usage_start
from app.models.schema import AgentDecision


def make_trace_logger(agent_name: str, request_id: str | None = None) -> Callable[[str], None]:
    """Build a lightweight print logger with stable agent/request prefixes."""

    prefix = f"[agent={agent_name}]"
    if request_id:
        prefix = f"{prefix}[request_id={request_id}]"

    def _log(message: str) -> None:
        print(f"{prefix} {message}", flush=True)
        log_runtime_message(f"{prefix} {message}")

    return _log


class LLMToolExecutionLoop:
    """Shared loop for one-tool-per-step LLM orchestration."""

    def __init__(
        self,
        *,
        model: str,
        client: Any | None,
        system_prompt: str,
        available_tools: list[str],
        max_steps: int = 8,
        logger: Callable[[str], None] | None = None,
    ) -> None:
        self.model = model
        self.client = client
        self.system_prompt = system_prompt
        self.available_tools = sorted(set(available_tools))
        self.max_steps = max_steps
        self.logger = logger or print
        self._decision_agent = build_agent_handle(
            model=self.model,
            system_prompt=self.system_prompt,
            output_type=AgentDecision,
        )

    def run(
        self,
        *,
        state: dict[str, Any],
        dispatch_tool: Callable[[str, dict[str, Any], dict[str, Any]], Any],
        finalize: Callable[[dict[str, Any]], Any],
        fallback: Callable[[dict[str, Any]], Any],
        user_prompt_builder: Callable[[dict[str, Any], list[str]], str],
        validate_tool_input: Callable[[str, dict[str, Any], dict[str, Any]], tuple[bool, str | None]] | None = None,
    ) -> Any:
        state.setdefault("history", [])

        for step in range(1, self.max_steps + 1):
            decision = self._request_decision(state=state, user_prompt_builder=user_prompt_builder)
            if decision is None:
                self._log(
                    step=step,
                    thought="<invalid-decision>",
                    action="invalid_decision",
                    tool_input={},
                    tool_output={"error": "unable to parse decision"},
                )
                continue

            action_input = decision.input or {}
            if decision.action != "final_answer" and decision.action not in self.available_tools:
                retried = self._retry_once_for_invalid_decision(
                    step=step,
                    state=state,
                    reason=f"invalid action '{decision.action}'",
                    user_prompt_builder=user_prompt_builder,
                )
                if retried is None:
                    self.logger(f"[agent-step={step}] action=fallback reason=invalid_action")
                    return fallback(state)
                decision = retried
                action_input = decision.input or {}

            if decision.action == "final_answer":
                state["final_answer_input"] = action_input
                state["final_answer_thought"] = decision.thought
                self._log(
                    step=step,
                    thought=decision.thought,
                    action=decision.action,
                    tool_input=action_input,
                    tool_output={"status": "completed"},
                )
                return finalize(state)

            if validate_tool_input is not None:
                is_valid, error_message = validate_tool_input(decision.action, action_input, state)
                if not is_valid:
                    retried = self._retry_once_for_invalid_decision(
                        step=step,
                        state=state,
                        reason=error_message or f"invalid input for action '{decision.action}'",
                        user_prompt_builder=user_prompt_builder,
                    )
                    if retried is None:
                        self.logger(f"[agent-step={step}] action=fallback reason=invalid_tool_input")
                        return fallback(state)
                    decision = retried
                    action_input = decision.input or {}
                    is_valid, error_message = validate_tool_input(decision.action, action_input, state)
                    if not is_valid:
                        self.logger(f"[agent-step={step}] action=fallback reason=invalid_tool_input_after_retry")
                        return fallback(state)

            try:
                tool_output = dispatch_tool(decision.action, action_input, state)
            except Exception as exc:  # noqa: BLE001
                self.logger(
                    f"[agent-step={step}] action=fallback reason=tool_call_exception tool={decision.action} error={exc}"
                )
                return fallback(state)

            state["history"].append(
                {
                    "step": step,
                    "thought": decision.thought,
                    "action": decision.action,
                    "input": action_input,
                    "output": tool_output,
                }
            )
            self._log(
                step=step,
                thought=decision.thought,
                action=decision.action,
                tool_input=action_input,
                tool_output=tool_output,
            )

        self.logger(f"[agent-step={self.max_steps}] action=fallback reason=max_steps_exceeded")
        return fallback(state)

    def _retry_once_for_invalid_decision(
        self,
        *,
        step: int,
        state: dict[str, Any],
        reason: str,
        user_prompt_builder: Callable[[dict[str, Any], list[str]], str],
    ) -> AgentDecision | None:
        self.logger(f"[agent-step={step}] retry=1 reason={reason}")
        retry_decision = self._request_decision(state=state, user_prompt_builder=user_prompt_builder)
        if retry_decision is None:
            self.logger(f"[agent-step={step}] termination_reason={reason}")
            return None
        if retry_decision.action != "final_answer" and retry_decision.action not in self.available_tools:
            self.logger(f"[agent-step={step}] termination_reason=invalid_action_after_retry")
            return None
        return retry_decision

    def _request_decision(
        self,
        *,
        state: dict[str, Any],
        user_prompt_builder: Callable[[dict[str, Any], list[str]], str],
    ) -> AgentDecision | None:
        for _ in range(2):
            try:
                user_prompt = user_prompt_builder(state, self.available_tools)
                log_llm_key_usage_start(
                    stage="agent_decision_loop",
                    model=self.model,
                    configured_model=settings.AI_MODEL,
                )
                try:
                    return request_structured_output(
                        model=self.model,
                        system_prompt=self.system_prompt,
                        user_prompt=user_prompt,
                        output_model=AgentDecision,
                        client=self.client,
                        parser=self._parse_decision,
                        temperature=0,
                        max_output_tokens=900,
                    )
                finally:
                    log_llm_key_usage_end(stage="agent_decision_loop", model=self.model)
            except (ValidationError, json.JSONDecodeError, ValueError, TypeError) as exc:
                preview = str(exc).replace("\n", " ")[:220]
                self.logger(
                    f"[agent-decision] parse_failed reason={type(exc).__name__} preview={json.dumps(preview, ensure_ascii=True)}"
                )
                continue
            except Exception:
                return None
        return None

    @staticmethod
    def _parse_decision(output_text: str) -> AgentDecision:
        candidates: list[str] = []
        stripped = output_text.strip()
        if stripped:
            candidates.append(stripped)

        fenced_match = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", stripped, flags=re.IGNORECASE)
        if fenced_match:
            candidates.append(fenced_match.group(1).strip())

        start = stripped.find("{")
        end = stripped.rfind("}")
        if start != -1 and end != -1 and end > start:
            candidates.append(stripped[start : end + 1].strip())

        seen: set[str] = set()
        first_error: Exception | None = None
        for candidate in candidates:
            if not candidate or candidate in seen:
                continue
            seen.add(candidate)

            try:
                return AgentDecision.model_validate_json(candidate)
            except ValidationError as exc:
                if first_error is None:
                    first_error = exc

            try:
                return AgentDecision.model_validate(json.loads(candidate))
            except (json.JSONDecodeError, ValidationError) as exc:
                if first_error is None:
                    first_error = exc

            try:
                parsed = ast.literal_eval(candidate)
                if isinstance(parsed, dict):
                    return AgentDecision.model_validate(parsed)
            except (ValueError, SyntaxError, ValidationError) as exc:
                if first_error is None:
                    first_error = exc

        if first_error:
            raise first_error
        raise ValidationError.from_exception_data("AgentDecision", [])

    def _log(
        self,
        *,
        step: int,
        thought: str,
        action: str,
        tool_input: dict[str, Any],
        tool_output: Any,
    ) -> None:
        self.logger(f"[agent-step={step}] thought={thought}")
        self.logger(f"[agent-step={step}] action={action}")
        self.logger(f"[agent-step={step}] input={json.dumps(tool_input, ensure_ascii=True)}")
        self.logger(f"[agent-step={step}] output={json.dumps(tool_output, default=str, ensure_ascii=True)}")
