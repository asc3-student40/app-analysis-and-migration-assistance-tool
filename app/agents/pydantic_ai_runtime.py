import json
from typing import Any, Callable, TypeVar

from pydantic import BaseModel


TModel = TypeVar("TModel", bound=BaseModel)


def _normalize_model_name(model: str) -> str:
    if ":" in model:
        return model
    return f"openai-chat:{model}"


def _extract_response_text(response: Any) -> str:
    text = (getattr(response, "output_text", None) or "").strip()
    if text:
        return text

    output_items = getattr(response, "output", None)
    if not isinstance(output_items, list):
        return ""

    fragments: list[str] = []
    for item in output_items:
        item_content = getattr(item, "content", None)
        if not isinstance(item_content, list):
            continue
        for content_item in item_content:
            candidate = getattr(content_item, "text", None)
            if isinstance(candidate, str) and candidate.strip():
                fragments.append(candidate.strip())

    return "\n".join(fragments).strip()


def _create_pydantic_ai_agent(*, model: str, system_prompt: str, output_type: Any) -> Any:
    from pydantic_ai import Agent

    normalized_model = _normalize_model_name(model)
    try:
        return Agent(normalized_model, system_prompt=system_prompt, output_type=output_type)
    except TypeError:
        # Compatibility across pydantic-ai versions that use result_type.
        return Agent(normalized_model, system_prompt=system_prompt, result_type=output_type)


def _extract_agent_output(result: Any) -> Any:
    for attr in ("output", "data", "result"):
        if hasattr(result, attr):
            return getattr(result, attr)
    return result


def request_structured_output(
    *,
    model: str,
    system_prompt: str,
    user_prompt: str,
    output_model: type[TModel],
    client: Any | None,
    max_output_tokens: int,
    temperature: float,
    parser: Callable[[str], TModel] | None = None,
) -> TModel:
    """Request structured model output via OpenAI client or pydantic-ai fallback.

    Uses the OpenAI responses API when a client is provided; otherwise uses a
    pydantic-ai agent and normalizes returned payloads into ``output_model``.
    """

    if client is not None:
        response = client.responses.create(
            model=model,
            input=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )
        text = _extract_response_text(response)
        if parser is not None:
            return parser(text)
        return output_model.model_validate_json(text)

    agent = _create_pydantic_ai_agent(model=model, system_prompt=system_prompt, output_type=output_model)
    if not hasattr(agent, "run_sync"):
        raise RuntimeError("Installed pydantic-ai version does not provide run_sync.")
    result = agent.run_sync(user_prompt)
    output = _extract_agent_output(result)
    if isinstance(output, output_model):
        return output
    if isinstance(output, str):
        if parser is not None:
            return parser(output)
        return output_model.model_validate_json(output)
    return output_model.model_validate(output)


def request_text_output(
    *,
    model: str,
    system_prompt: str,
    user_prompt: str,
    client: Any | None,
    max_output_tokens: int,
    temperature: float,
) -> str:
    """Request text output via OpenAI client or pydantic-ai fallback.

    Returns normalized plain text regardless of whether the backend returns
    a string, Pydantic model, or JSON-like structure.
    """

    if client is not None:
        response = client.responses.create(
            model=model,
            input=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )
        return _extract_response_text(response)

    agent = _create_pydantic_ai_agent(model=model, system_prompt=system_prompt, output_type=str)
    if not hasattr(agent, "run_sync"):
        raise RuntimeError("Installed pydantic-ai version does not provide run_sync.")
    result = agent.run_sync(user_prompt)
    output = _extract_agent_output(result)
    if isinstance(output, str):
        return output.strip()
    if isinstance(output, BaseModel):
        return output.model_dump_json()
    if isinstance(output, (dict, list)):
        return json.dumps(output, ensure_ascii=True)
    return str(output)


def build_agent_handle(*, model: str, system_prompt: str, output_type: Any) -> Any:
    """Build a pydantic-ai agent handle for construction tracking and future execution.

    Returns None when pydantic-ai is unavailable to keep deterministic behavior intact
    for local environments that have not installed optional dependencies yet.
    """

    try:
        return _create_pydantic_ai_agent(model=model, system_prompt=system_prompt, output_type=output_type)
    except Exception:
        return None