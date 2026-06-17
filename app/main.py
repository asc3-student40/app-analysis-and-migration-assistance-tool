from fastapi import FastAPI, HTTPException, Query, Response

from app.extraction.hybrid import extract_tech_stack_hybrid
from app.github.service import fetch_repo_readmes_for_org, fetch_repo_readmes_for_team
from app.models.schema import RepoTechStack, RepoTechStackResponse, TechItem
from app.pipeline.repository_analysis_orchestrator import run_repository_analysis
from app.pipeline.tech_query_orchestrator import run_tech_query


app = FastAPI(title="GitHub Tech Stack Extractor")


@app.get("/")
def health() -> dict:
    return {"status": "ok", "message": "GitHub tech stack extractor is running."}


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
    org: str | None = Query(None, description="GitHub org name when team is a team slug"),
) -> RepoTechStackResponse:
    try:
        if org:
            repo_readme_items = fetch_repo_readmes_for_team(org_name=org, team_slug=team)
            response_team = f"{org}/{team}"
        else:
            repo_readme_items = fetch_repo_readmes_for_org(team)
            response_team = team
    except RuntimeError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"GitHub lookup failed. Use team=<org> for org repos, or team=<team-slug>&org=<org> for team repos. {exc}",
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
