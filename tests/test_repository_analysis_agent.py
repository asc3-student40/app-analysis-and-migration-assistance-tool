import pytest

from app.agents.repository_analysis_agent import RepositoryAnalysisAgent, SYSTEM_PROMPT


class FakeResponses:
    def __init__(self, output_text: str) -> None:
        self.output_text = output_text
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return type("Response", (), {"output_text": self.output_text})()


class FakeClient:
    def __init__(self, output_text: str) -> None:
        self.responses = FakeResponses(output_text)


def test_agent_calls_openai_with_structured_prompt() -> None:
    client = FakeClient("# Overview\n\n```mermaid\nflowchart LR\n```")
    agent = RepositoryAnalysisAgent(client=client)

    result = agent.generate_architecture_document(
        {"team": "cloud-mins-demo/ride-sharing-app-team", "results": []},
        ["# Ride service"],
    )

    call = client.responses.calls[0]
    assert result.startswith("# Overview")
    assert call["model"] == "gpt-4.1-mini"
    assert call["temperature"] == 0
    assert call["input"][0] == {"role": "system", "content": SYSTEM_PROMPT}
    assert "Structured tech stack JSON" in call["input"][1]["content"]
    assert "# Ride service" in call["input"][1]["content"]


def test_agent_raises_when_generation_returns_empty_output() -> None:
    agent = RepositoryAnalysisAgent(client=FakeClient(""))

    with pytest.raises(RuntimeError, match="returned no Markdown output"):
        agent.generate_architecture_document({"team": "example/team"}, ["docs"])