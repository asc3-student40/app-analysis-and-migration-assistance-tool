import json
from typing import Any, Dict, List, Optional

from app.config import settings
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

Output:
- Clean Markdown document
- Include sections:
    Overview
    Tech Stack Summary
    Functional Description
    Service Composition
    Interaction Patterns
    Data Flow
    Architecture Diagram
    Architecture Summary
    Key Inferences
    Uncertainties

- Include one Mermaid diagram under the "Architecture Diagram" section:
    - Use flowchart or graph syntax
    - Keep it simple and valid
    - Focus on static component relationships and major connections

- Do not use Mermaid under the Data Flow section
- Ensure Data Flow and Architecture Diagram do not duplicate each other"""


class RepositoryAnalysisAgent:
    def __init__(self, model: str = "gpt-4.1-mini", client: Optional[Any] = None) -> None:
        self.model = model
        self.client = client

    def generate_architecture_document(self, tech_stack: Dict[str, Any], docs: List[str]) -> str:
        agent_input = prepare_agent_input(tech_stack, docs)
        client = self.client or self._create_client()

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
        except Exception as exc:
            raise RuntimeError(f"Repository architecture analysis failed: {exc}") from exc

        markdown = (getattr(response, "output_text", None) or "").strip()
        if not markdown:
            raise RuntimeError("Repository architecture analysis failed: OpenAI returned no Markdown output.")

        return markdown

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