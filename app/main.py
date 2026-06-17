from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Response

from app.config import settings
from app.extraction.hybrid import extract_tech_stack_hybrid
from app.github.service import fetch_repo_readmes_for_org, fetch_repo_readmes_for_team
from app.logging.runtime_logger import get_current_log_file, init_runtime_logging, shutdown_runtime_logging
from app.models.schema import RepoTechStack, RepoTechStackResponse, TechItem
from app.pipeline.app_cloud_readiness_orchestrator import run_app_cloud_readiness
from app.pipeline.parallel_assessment_orchestrator import run_parallel_assessment_via_mcp
from app.pipeline.repository_analysis_orchestrator import run_repository_analysis
from app.pipeline.tech_query_orchestrator import run_tech_query



@asynccontextmanager
async def lifespan(_: FastAPI):
    init_runtime_logging()
    try:
        yield
    finally:
        shutdown_runtime_logging()


app = FastAPI(title="GitHub Tech Stack Extractor", lifespan=lifespan)


@app.get("/")
def health() -> dict:
    return {
        "status": "ok",
        "message": "GitHub tech stack extractor is running.",
        "log_file": get_current_log_file(),
    }


@app.get("/analyze/{team_name:path}")
def analyze_repository(team_name: str) -> Response:
    try:
        markdown = run_repository_analysis(team_name)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return Response(content=markdown, media_type="text/markdown")


@app.get("/techstack", response_model=RepoTechStackResponse)
def get_team_tech_stack(
    team: str = Query(..., description="GitHub org name or team slug"),
) -> RepoTechStackResponse:
    try:
        configured_org = settings.GITHUB_ORG.strip()
        if configured_org:
            repo_readme_items = fetch_repo_readmes_for_team(org_name=configured_org, team_slug=team)
            response_team = f"{configured_org}/{team}"
        else:
            repo_readme_items = fetch_repo_readmes_for_org(team)
            response_team = team
    except RuntimeError as exc:
        raise HTTPException(
            status_code=502,
            detail=(
                "GitHub lookup failed. Set GITHUB_ORG in environment for team-slug queries, "
                f"or pass team=<org> for org-wide queries. {exc}"
            ),
        ) from exc

    results = []
    for item in repo_readme_items:
        readme = item.get("readme") or ""
        extracted_items = extract_tech_stack_hybrid(readme)
        tech_stack = [TechItem(name=t["name"], version=t.get("version")) for t in extracted_items]
        results.append(RepoTechStack(repo_name=item.get("repo_name", ""), tech_stack=tech_stack))

    return RepoTechStackResponse(team=response_team, results=results)


@app.get("/tech-query")
def tech_query(query: str = Query(..., description="Natural-language technology policy query")) -> Response:
    try:
        response_text = run_tech_query(query)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return Response(content=response_text, media_type="text/plain")


@app.get("/app-cloud-readiness/{team_name:path}")
def app_cloud_readiness(team_name: str) -> dict:
    try:
        payload = run_app_cloud_readiness(team_name)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return payload


@app.get("/assessment/{team_name:path}")
def assessment(team_name: str) -> dict:
    try:
        payload = run_parallel_assessment_via_mcp(team_name)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return payload
