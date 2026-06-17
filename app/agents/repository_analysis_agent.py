import json
from typing import Any, Dict, List, Optional

from pydantic import ValidationError

from app.config import settings
from app.models.schema import ArchitectureDoc
from app.tools.analysis_tools import prepare_agent_input


SYSTEM_PROMPT = """You are a software architect.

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
- Return only valid JSON object.
- `mermaid_diagram` must contain only mermaid graph/flowchart body lines (no fenced code block)."""


class RepositoryAnalysisAgent:
    def __init__(self, model: str = "gpt-4.1-mini", client: Optional[Any] = None) -> None:
        self.model = model
        self.client = client

    def generate_architecture_document(self, tech_stack: Dict[str, Any], docs: List[str]) -> ArchitectureDoc:
        agent_input = prepare_agent_input(tech_stack, docs)
        client = self.client or self._create_client()

        last_error: Exception | None = None
        for attempt in range(2):
            try:
                response = client.responses.create(
                    model=self.model,
                    input=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": self._format_user_input(agent_input)},
                    ],
                    temperature=0,
                    max_output_tokens=2500,
                )

                output_text = (getattr(response, "output_text", None) or "").strip()
                if not output_text:
                    raise RuntimeError("OpenAI returned no structured output.")

                return self._parse_architecture_document(output_text)
            except (ValidationError, json.JSONDecodeError, RuntimeError) as exc:
                last_error = exc
                if attempt == 1:
                    break
            except Exception as exc:
                raise RuntimeError(f"Repository architecture analysis failed: {exc}") from exc

        raise RuntimeError(f"Repository architecture analysis failed: {last_error}")

    @staticmethod
    def _parse_architecture_document(output_text: str) -> ArchitectureDoc:
        cleaned = output_text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            cleaned = cleaned.replace("json", "", 1).strip()

        payload = json.loads(cleaned)
        return ArchitectureDoc.model_validate(payload)

    def _create_client(self) -> Any:
        if not settings.OPENAI_API_KEY:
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