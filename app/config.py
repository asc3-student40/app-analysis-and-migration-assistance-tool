import os

from dotenv import load_dotenv


load_dotenv()


class Settings:
    """Application settings loaded from environment variables."""

    GITHUB_TOKEN: str = os.getenv("GITHUB_TOKEN", "")
    GITHUB_ORG: str = os.getenv("GITHUB_ORG", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    AI_MODEL: str = os.getenv("AI_MODEL", "")
    GUARDRAIL_MODE: str = os.getenv("GUARDRAIL_MODE", "report_only")


settings = Settings()


def resolve_openai_model(default_model: str) -> str:
    """Resolve OpenAI model from AI_MODEL config while preserving a safe default.

    Supported values:
    - gpt-5.4-mini
    - openai:gpt-5.4-mini
    """
    configured = (settings.AI_MODEL or "").strip()
    if not configured:
        return default_model

    lowered = configured.lower()
    if lowered.startswith("openai:"):
        model_name = configured.split(":", 1)[1].strip()
        return model_name or default_model

    return configured
