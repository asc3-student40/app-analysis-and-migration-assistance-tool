import json
from collections.abc import Callable
from typing import Any

from pydantic import ValidationError

from app.logging.runtime_logger import log_runtime_message
from app.models.schema import AgentStepDecision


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
        client: Any,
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

    def run(
        self,
        *,
        state: dict[str, Any],
        dispatch_tool: Callable[[str, dict[str, Any], dict[str, Any]], Any],
        finalize: Callable[[dict[str, Any]], Any],
        fallback: Callable[[dict[str, Any]], Any],
        user_prompt_builder: Callable[[dict[str, Any], list[str]], str],
    ) -> Any:
        state.setdefault("history", [])

        for step in range(1, self.max_steps + 1):
            decision = self._request_decision(state=state, user_prompt_builder=user_prompt_builder)
            if decision is None:
                self._log(step=step, thought="<invalid-decision>", action="invalid_decision", tool_input={}, tool_output={"error": "unable to parse decision"})
                continue

            action_input = decision.input or {}
            if decision.action == "final_answer":
                self._log(step=step, thought=decision.thought, action=decision.action, tool_input=action_input, tool_output={"status": "completed"})
                return finalize(state)

            if decision.action not in self.available_tools:
                tool_output = {"error": f"unknown action '{decision.action}'"}
            else:
                tool_output = dispatch_tool(decision.action, action_input, state)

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

    def _request_decision(
        self,
        *,
        state: dict[str, Any],
        user_prompt_builder: Callable[[dict[str, Any], list[str]], str],
    ) -> AgentStepDecision | None:
        for _ in range(2):
            try:
                response = self.client.responses.create(
                    model=self.model,
                    input=[
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": user_prompt_builder(state, self.available_tools)},
                    ],
                    temperature=0,
                    max_output_tokens=900,
                )
                text = (getattr(response, "output_text", None) or "").strip()
                if not text:
                    continue
                return self._parse_decision(text)
            except (ValidationError, json.JSONDecodeError):
                continue
            except Exception:
                return None
        return None

    @staticmethod
    def _parse_decision(output_text: str) -> AgentStepDecision:
        cleaned = output_text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            cleaned = cleaned.replace("json", "", 1).strip()

        payload = json.loads(cleaned)
        return AgentStepDecision.model_validate(payload)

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
