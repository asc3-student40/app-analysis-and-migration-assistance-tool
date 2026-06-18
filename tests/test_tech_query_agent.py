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
import pytest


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


def test_unknown_tech_logs_guardrail_escalation_without_output_change(capsys) -> None:
    agent = _build_agent()

    result = agent.run("SomeNewToolX", POLICY)

    captured = capsys.readouterr()
    assert result == "❓ Unknown: Technology not present in policy. Requires human analysis"
    assert "[guardrail] stage=policy decision=escalate reason=unknown_technology" in captured.out


def test_blank_query_logs_guardrail_and_preserves_error_contract(capsys) -> None:
    agent = _build_agent()

    try:
        agent.run("   ", POLICY)
        assert False, "Expected ValueError for blank query"
    except ValueError as exc:
        assert str(exc) == "Query is required"

    captured = capsys.readouterr()
    assert "[guardrail] stage=input decision=escalate reason=invalid_query" in captured.out


def test_multi_tech_or_query_returns_stable_comparison() -> None:
    agent = _build_agent()

    result = agent.run("spring boot or struts for cloud?", POLICY)

    assert result == "For cloud-readiness, use Spring Boot. Spring Boot is supported; Struts is unsupported."


def test_partial_policy_with_one_missing_tech_falls_back_to_unknown_recommendation() -> None:
    agent = _build_agent()
    partial_policy = {
        "supported_tech": {"Spring Boot": {"min_version": "3.3"}},
        "unsupported_tech": {},
    }

    result = agent.run("spring boot or struts for cloud?", partial_policy)

    assert result == "❓ Unknown: Technology not present in policy. Requires human analysis"


def test_multi_tech_comparison_uses_reasons_when_both_unsupported() -> None:
    agent = _build_agent()
    partial_policy = {
        "supported_tech": {},
        "unsupported_tech": {
            "Struts": {"reason": "Deprecated framework"},
            "COBOL": {"reason": "Legacy modernization required"},
        },
    }

    result = agent.run("struts or cobol for cloud?", partial_policy)

    assert result.startswith("Neither option is cloud-ready: Struts, COBOL.")
    assert "Struts: Deprecated framework" in result
    assert "COBOL: Legacy modernization required" in result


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
    assert "[tool-selection] tool=check_tech_support reason=" in captured.out


def test_orchestrated_final_answer_text_is_returned_when_provided(monkeypatch) -> None:
    monkeypatch.setattr("app.agents.tech_query_agent.settings.OPENAI_API_KEY", "test-key")
    agent = _build_agent()
    agent.enable_llm_parse = True
    agent.client = _FakeClient(
        [
            '{"intent":"tech_only_check","tech_name":"spring or struts for cloud","version":null}',
            '{"thought":"Check support for spring","action":"check_tech_support","input":{"tech_name":"spring"}}',
            '{"thought":"Check support for struts","action":"check_tech_support","input":{"tech_name":"struts"}}',
            '{"thought":"Done","action":"final_answer","input":{"answer":"For cloud-readiness, use Spring. Spring is supported; Struts is unsupported."}}',
        ]
    )

    result = agent.run("spring or struts for cloud?", POLICY)

    assert result == "For cloud-readiness, use Spring. Spring is supported; Struts is unsupported."


def test_multi_tech_or_query_bypasses_orchestration_even_with_llm_enabled(monkeypatch) -> None:
    monkeypatch.setattr("app.agents.tech_query_agent.settings.OPENAI_API_KEY", "test-key")
    agent = _build_agent()
    agent.enable_llm_parse = True
    fake_client = _FakeClient([
        '{"intent":"tech_only_check","tech_name":"ignored","version":null}'
    ])
    agent.client = fake_client

    result = agent.run("spring boot or struts for cloud?", POLICY)

    assert result == "For cloud-readiness, use Spring Boot. Spring Boot is supported; Struts is unsupported."
    assert len(fake_client.responses.calls) == 0


def test_deterministic_query_logs_tool_selection_with_reason(capsys) -> None:
    agent = _build_agent()

    result = agent.run("Java 17", POLICY)

    captured = capsys.readouterr()
    assert "Upgrade Required" in result
    assert "[tool-selection] tool=check_tech_support reason=" in captured.out
    assert "[tool-selection] tool=get_minimum_version reason=" in captured.out
    assert "[tool-selection] tool=compare_versions reason=" in captured.out
    assert "[tool-selection] tool=generate_recommendation reason=" in captured.out


def test_orchestrated_invalid_action_retries_once_then_falls_back(monkeypatch) -> None:
    monkeypatch.setattr("app.agents.tech_query_agent.settings.OPENAI_API_KEY", "test-key")
    agent = _build_agent()
    agent.enable_llm_parse = True
    agent.client = _FakeClient(
        [
            '{"intent":"tech_version_check","tech_name":"Java","version":"17"}',
            '{"thought":"Do thing","action":"not_a_tool","input":{}}',
            '{"thought":"Still bad","action":"still_bad","input":{}}',
        ]
    )

    result = agent.run("Java 17", POLICY)

    assert result == "⚠️ Upgrade Required: Upgrade Java to version 21 for cloud readiness"


def test_orchestrated_invalid_input_retries_once_then_falls_back(monkeypatch) -> None:
    monkeypatch.setattr("app.agents.tech_query_agent.settings.OPENAI_API_KEY", "test-key")
    agent = _build_agent()
    agent.enable_llm_parse = True
    agent.client = _FakeClient(
        [
            '{"intent":"tech_version_check","tech_name":"Java","version":"17"}',
            '{"thought":"Compare directly","action":"compare_versions","input":{}}',
            '{"thought":"Still compare","action":"compare_versions","input":{}}',
        ]
    )

    result = agent.run("Java 17", POLICY)

    assert result == "⚠️ Upgrade Required: Upgrade Java to version 21 for cloud readiness"


def test_orchestrated_max_steps_triggers_deterministic_fallback(monkeypatch) -> None:
    monkeypatch.setattr("app.agents.tech_query_agent.settings.OPENAI_API_KEY", "test-key")
    agent = _build_agent()
    agent.enable_llm_parse = True
    agent.client = _FakeClient(
        [
            '{"intent":"tech_version_check","tech_name":"Java","version":"17"}',
            '{"thought":"1","action":"check_tech_support","input":{"tech_name":"Java"}}',
            '{"thought":"2","action":"check_tech_support","input":{"tech_name":"Java"}}',
            '{"thought":"3","action":"check_tech_support","input":{"tech_name":"Java"}}',
            '{"thought":"4","action":"check_tech_support","input":{"tech_name":"Java"}}',
            '{"thought":"5","action":"check_tech_support","input":{"tech_name":"Java"}}',
            '{"thought":"6","action":"check_tech_support","input":{"tech_name":"Java"}}',
        ]
    )

    result = agent.run("Java 17", POLICY)

    assert result == "⚠️ Upgrade Required: Upgrade Java to version 21 for cloud readiness"


def test_deterministic_tool_failure_returns_partial_recommendation(monkeypatch) -> None:
    agent = _build_agent()

    original_invoke = agent.tool_registry.invoke

    def flaky_invoke(name, *args, **kwargs):
        if name == "generate_recommendation":
            raise RuntimeError("tool unavailable")
        return original_invoke(name, *args, **kwargs)

    monkeypatch.setattr(agent.tool_registry, "invoke", flaky_invoke)

    result = agent.run("Java 17", POLICY)

    assert "Partial Recommendation" in result


def test_orchestrated_tool_failure_falls_back_in_loop(monkeypatch) -> None:
    monkeypatch.setattr("app.agents.tech_query_agent.settings.OPENAI_API_KEY", "test-key")
    agent = _build_agent()
    agent.enable_llm_parse = True
    agent.client = _FakeClient(
        [
            '{"intent":"tech_version_check","tech_name":"Java","version":"17"}',
            '{"thought":"Check support","action":"check_tech_support","input":{"tech_name":"Java"}}',
        ]
    )

    def raise_invoke(*args, **kwargs):
        raise RuntimeError("registry down")

    monkeypatch.setattr(agent.tool_registry, "invoke", raise_invoke)

    result = agent.run("Java 17", POLICY)

    assert "Partial Recommendation" in result


def test_tech_query_agent_constructs_pydantic_ai_handles(monkeypatch) -> None:
    sentinels = [object(), object()]

    def fake_build_agent_handle(**kwargs):
        return sentinels.pop(0)

    monkeypatch.setattr("app.agents.tech_query_agent.build_agent_handle", fake_build_agent_handle)

    agent = _build_agent()

    assert agent._query_parse_agent is not None
    assert agent._orchestration_decision_agent is not None


@pytest.mark.parametrize(
    "failing_tool,query",
    [
        ("check_tech_support", "Java 17"),
        ("get_minimum_version", "Java 17"),
        ("compare_versions", "Java 17"),
        ("generate_recommendation", "Java 17"),
        ("get_unsupported_reason", "Struts"),
        ("list_supported_technologies", "List supported technologies"),
        ("list_unsupported_technologies", "List unsupported technologies"),
    ],
)
def test_deterministic_has_fallback_for_each_tool_call(monkeypatch, failing_tool: str, query: str) -> None:
    agent = _build_agent()
    original_invoke = agent.tool_registry.invoke

    def flaky_invoke(name, *args, **kwargs):
        if name == failing_tool:
            raise RuntimeError(f"forced failure for {name}")
        return original_invoke(name, *args, **kwargs)

    monkeypatch.setattr(agent.tool_registry, "invoke", flaky_invoke)

    result = agent.run(query, POLICY)

    assert isinstance(result, str)
    assert result.strip()
