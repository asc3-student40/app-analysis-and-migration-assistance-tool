from typing import List, Optional

from pydantic import BaseModel, Field


class TechItem(BaseModel):
    name: str
    version: Optional[str] = None


class RepoTechStack(BaseModel):
    repo_name: str
    tech_stack: List[TechItem] = Field(default_factory=list)


class RepoTechStackResponse(BaseModel):
    team: str
    results: List[RepoTechStack] = Field(default_factory=list)
