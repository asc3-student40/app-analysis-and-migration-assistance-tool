from pathlib import Path

from app.agents.tech_query_agent import TechQueryAgent
from app.config import settings
from app.mcp.tool_registry import ToolRegistry
from app.tools.policy_tools import load_policy, list_supported_technologies, list_unsupported_technologies
from app.tools.support_tools import (
    check_tech_support,
    compare_versions,
    generate_recommendation,
    get_minimum_version,
    get_unsupported_reason,
)


DEFAULT_POLICY_PATH = Path(__file__).resolve().parents[1] / "mock_data" / "policies" / "cloud_requirements.json"


def run_tech_query(user_query: str, policy_path: Path = DEFAULT_POLICY_PATH, request_id: str | None = None) -> str:
    """Run the full tech-query flow from natural language to final guidance.

    This orchestrator loads policy data, registers tools, and delegates query
    interpretation + response generation to the TechQueryAgent.

    Few-shot prompt examples:
        Input: "i use java 17 in my app, can my app move to cloud?"
        Output: "⚠️ Upgrade Required: Upgrade Java to version 21 for cloud readiness"

        Input: "what version of spring boot is recommended to move to cloud?"
        Output: "✅ Supported: Spring Boot is supported. Recommended version: 3.3+"

        Input: "list all techstacks that are eligible to move to cloud."
        Output: "✅ Supported technologies:\n- ..."

        Input: "list all techstacks that are not eligible to move to cloud."
        Output: "❌ Not Supported technologies:\n- ..."

    Swagger examples:
        GET /tech-query?query=i%20use%20java%2017%20in%20my%20app%2C%20can%20my%20app%20move%20to%20cloud%3F
        GET /tech-query?query=what%20version%20of%20spring%20boot%20is%20recommended%20to%20move%20to%20cloud%3F
        GET /tech-query?query=list%20all%20techstacks%20that%20are%20eligible%20to%20move%20to%20cloud.
        GET /tech-query?query=list%20all%20techstacks%20that%20are%20not%20eligible%20to%20move%20to%20cloud.
    """
    policy = load_policy(policy_path)

    registry = ToolRegistry()
    registry.register("check_tech_support", check_tech_support)
    registry.register("get_minimum_version", get_minimum_version)
    registry.register("compare_versions", compare_versions)
    registry.register("generate_recommendation", generate_recommendation)
    registry.register("list_supported_technologies", list_supported_technologies)
    registry.register("list_unsupported_technologies", list_unsupported_technologies)
    registry.register("get_unsupported_reason", get_unsupported_reason)

    agent = TechQueryAgent(registry, enable_llm_parse=bool(settings.OPENAI_API_KEY), request_id=request_id)
    return agent.run(user_query=user_query, policy=policy)
