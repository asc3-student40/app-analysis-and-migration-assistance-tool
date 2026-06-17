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
    return TechQueryAgent(registry)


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
