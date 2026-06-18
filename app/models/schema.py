from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


class TechItem(BaseModel):
    name: str
    version: Optional[str] = None


class RepoTechStack(BaseModel):
    repo_name: str
    tech_stack: List[TechItem] = Field(default_factory=list)


class RepoTechStackResponse(BaseModel):
    team: str
    results: List[RepoTechStack] = Field(default_factory=list)


class ArchitectureDoc(BaseModel):
    app_name: str
    overview: str
    tech_stack_summary: List[str] = Field(default_factory=list)
    functional_description: str
    service_composition: List[str] = Field(default_factory=list)
    interaction_patterns: List[str] = Field(default_factory=list)
    data_flow: List[str] = Field(default_factory=list)
    architecture_summary: str
    key_inferences: List[str] = Field(default_factory=list)
    uncertainties: List[str] = Field(default_factory=list)
    mermaid_diagram: str


class TechEvaluation(BaseModel):
    tech: str
    current_version: Optional[str] = None
    required_version: Optional[str] = None
    status: Literal["PASS", "UPGRADE_REQUIRED", "UNSUPPORTED", "UNKNOWN"]
    recommendation: str


class RepoEvaluation(BaseModel):
    repo_name: str
    tech_evaluation: List[TechEvaluation] = Field(default_factory=list)


class CloudReadinessSummary(BaseModel):
    overall_status: Literal["READY", "UPGRADES_REQUIRED", "NOT_READY", "NEEDS_ANALYSIS"]
    summary: str
    blockers: List[str] = Field(default_factory=list)
    upgrades_required: List[str] = Field(default_factory=list)
    modernization_recommendations: List[str] = Field(default_factory=list)


class AppCloudReadinessResponse(BaseModel):
    app_name: str
    summary: CloudReadinessSummary
    repos: List[RepoEvaluation] = Field(default_factory=list)


class AppCloudReadiness(AppCloudReadinessResponse):
    """Alias model for internal agent boundaries without changing response shape."""


class LLMTechItem(BaseModel):
    name: str
    version: Optional[str] = None


class TechQueryParseResult(BaseModel):
    intent: Literal["tech_version_check", "tech_only_check", "list_supported", "list_unsupported"]
    tech_name: Optional[str] = None
    version: Optional[str] = None


class TechQueryInput(BaseModel):
    query: str

    @field_validator("query")
    @classmethod
    def _validate_query(cls, value: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Query is required")
        return value


class TechQueryResponse(BaseModel):
    response: str


class AgentStepDecision(BaseModel):
    thought: str
    action: str
    input: dict = Field(default_factory=dict)


class AgentDecision(AgentStepDecision):
    """Canonical agent decision model used for structured LLM orchestration."""
