from app.agents.tech_query_agent import TechQueryAgent
from app.mcp.tool_registry import ToolRegistry
from app.tools.policy_tools import list_supported_technologies, list_unsupported_technologies
from app.tools.support_tools import (
    check_tech_support,
    compare_versions,
    generate_recommendation,
    get_minimum_version,
    get_unsupported_reason,
)


POLICY = {
    "supported_tech": {
        "Java": {"min_version": "21"},
        "Spring Boot": {"min_version": "3.3"},
    },
    "unsupported_tech": {
        "Struts": {"reason": "Deprecated framework"},
    },
}


def _build_agent() -> TechQueryAgent:
    registry = ToolRegistry()
    registry.register("check_tech_support", check_tech_support)
    registry.register("get_minimum_version", get_minimum_version)
    registry.register("compare_versions", compare_versions)
    registry.register("generate_recommendation", generate_recommendation)
    registry.register("list_supported_technologies", list_supported_technologies)
    registry.register("list_unsupported_technologies", list_unsupported_technologies)
    registry.register("get_unsupported_reason", get_unsupported_reason)
    return TechQueryAgent(registry, enable_llm_parse=False)


class _FakeResponses:
    def __init__(self, outputs: list[str]) -> None:
        self.outputs = outputs
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return type("Response", (), {"output_text": self.outputs.pop(0) if self.outputs else ""})()


class _FakeClient:
    def __init__(self, outputs: list[str]) -> None:
        self.responses = _FakeResponses(outputs)


def test_classify_intents() -> None:
    agent = _build_agent()

    assert agent.classify_intent("Java 17") == "tech_version_check"
    assert agent.classify_intent("Spring Boot") == "tech_only_check"
    assert agent.classify_intent("List supported technologies") == "list_supported"
    assert agent.classify_intent("List unsupported technologies") == "list_unsupported"


def test_version_check_returns_upgrade_required_message() -> None:
    agent = _build_agent()

    result = agent.run("Java 17", POLICY)

    assert result == "⚠️ Upgrade Required: Upgrade Java to version 21 for cloud readiness"


def test_tech_only_check_returns_supported_message() -> None:
    agent = _build_agent()

    result = agent.run("Spring Boot", POLICY)

    assert result == "✅ Supported: Spring Boot is supported. Recommended version: 3.3+"


def test_list_queries_and_unknown_tech() -> None:
    agent = _build_agent()

    supported = agent.run("List supported technologies", POLICY)
    unsupported = agent.run("List unsupported technologies", POLICY)
    unknown = agent.run("SomeNewToolX", POLICY)

    assert "✅ Supported technologies:" in supported
    assert "- Java (min 21+)" in supported
    assert "❌ Not Supported technologies:" in unsupported
    assert "- Struts: Deprecated framework" in unsupported
    assert unknown == "❓ Unknown: Technology not present in policy. Requires human analysis"


def test_structured_parse_path_produces_same_recommendation(monkeypatch) -> None:
    monkeypatch.setattr("app.agents.tech_query_agent.settings.OPENAI_API_KEY", "test-key")
    agent = _build_agent()
    agent.enable_llm_parse = True
    agent.client = _FakeClient(
        [
            '{"intent":"tech_version_check","tech_name":"Java","version":"17"}',
            '{"thought":"Check support","action":"check_tech_support","input":{"tech_name":"Java"}}',
            '{"thought":"Get minimum","action":"get_minimum_version","input":{"tech_name":"Java"}}',
            '{"thought":"Compare","action":"compare_versions","input":{"queried_version":"17","required_version":"21"}}',
            '{"thought":"Generate recommendation","action":"generate_recommendation","input":{}}',
            '{"thought":"Done","action":"final_answer","input":{}}',
        ]
    )

    result = agent.run("Can Java 17 move to cloud?", POLICY)

    assert result == "⚠️ Upgrade Required: Upgrade Java to version 21 for cloud readiness"


def test_structured_parse_retries_once_then_succeeds(monkeypatch) -> None:
    monkeypatch.setattr("app.agents.tech_query_agent.settings.OPENAI_API_KEY", "test-key")
    agent = _build_agent()
    agent.enable_llm_parse = True
    fake_client = _FakeClient(
        [
            "not-json",
            '{"intent":"tech_only_check","tech_name":"Spring Boot","version":null}',
            '{"thought":"Check support","action":"check_tech_support","input":{"tech_name":"Spring Boot"}}',
            '{"thought":"Get minimum","action":"get_minimum_version","input":{"tech_name":"Spring Boot"}}',
            '{"thought":"Generate recommendation","action":"generate_recommendation","input":{}}',
            '{"thought":"Done","action":"final_answer","input":{}}',
        ]
    )
    agent.client = fake_client

    result = agent.run("spring boot", POLICY)

    assert result == "✅ Supported: Spring Boot is supported. Recommended version: 3.3+"
    assert len(fake_client.responses.calls) == 6


def test_structured_parse_fallbacks_to_deterministic_on_repeated_failure(monkeypatch) -> None:
    monkeypatch.setattr("app.agents.tech_query_agent.settings.OPENAI_API_KEY", "test-key")
    agent = _build_agent()
    agent.enable_llm_parse = True
    agent.client = _FakeClient(["not-json", "{}"])

    result = agent.run("Java 17", POLICY)

    assert result == "⚠️ Upgrade Required: Upgrade Java to version 21 for cloud readiness"


def test_orchestrated_query_logs_steps(monkeypatch, capsys) -> None:
    monkeypatch.setattr("app.agents.tech_query_agent.settings.OPENAI_API_KEY", "test-key")
    agent = _build_agent()
    agent.enable_llm_parse = True
    agent.client = _FakeClient(
        [
            '{"intent":"tech_version_check","tech_name":"Java","version":"17"}',
            '{"thought":"Check support","action":"check_tech_support","input":{"tech_name":"Java"}}',
            '{"thought":"Finish","action":"final_answer","input":{}}',
        ]
    )

    result = agent.run("Java 17", POLICY)

    captured = capsys.readouterr()
    assert "Upgrade Required" in result
    assert "[agent-step=1] action=check_tech_support" in captured.out
