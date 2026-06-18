from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.extraction.hybrid import extract_tech_stack_hybrid
from app.github.service import fetch_repo_readmes_for_org, fetch_repo_readmes_for_team
from app.logging.runtime_logger import get_current_log_file, init_runtime_logging, log_runtime_message, shutdown_runtime_logging
from app.models.schema import RepoTechStack, RepoTechStackResponse, TechItem
from app.pipeline.app_cloud_readiness_orchestrator import run_app_cloud_readiness
from app.pipeline.parallel_assessment_orchestrator import run_parallel_assessment_via_mcp
from app.pipeline.repository_analysis_orchestrator import run_repository_analysis
from app.pipeline.tech_query_orchestrator import run_tech_query


DASHBOARD_ASSETS_DIR = Path(__file__).resolve().parent / "dashboard_assets"
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "output"


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_runtime_logging()
    try:
        yield
    finally:
        shutdown_runtime_logging()


app = FastAPI(title="GitHub Tech Stack Extractor", lifespan=lifespan)
app.mount("/dashboard-assets", StaticFiles(directory=str(DASHBOARD_ASSETS_DIR)), name="dashboard-assets")
app.mount("/dashboard-output", StaticFiles(directory=str(OUTPUT_DIR)), name="dashboard-output")


@app.get("/")
def health() -> dict:
    return {
        "status": "ok",
        "message": "GitHub tech stack extractor is running.",
        "log_file": get_current_log_file(),
    }


@app.get("/dashboard")
def dashboard() -> Response:
    index_path = DASHBOARD_ASSETS_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Dashboard entry file not found")

    response = FileResponse(index_path)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


@app.get("/dashboard/mock-results")
def dashboard_mock_results(team: str = Query("", description="Team name for mock dashboard context")) -> dict:
    if not OUTPUT_DIR.exists():
        raise HTTPException(status_code=404, detail="Output directory not found")

    files = sorted([item for item in OUTPUT_DIR.iterdir() if item.is_file()], key=lambda item: item.name.lower())
    pdf_files = [item.name for item in files if item.suffix.lower() == ".pdf"]
    json_files = [item.name for item in files if item.suffix.lower() == ".json"]
    markdown_files = [item.name for item in files if item.suffix.lower() in {".md", ".markdown"}]

    default_pdf = pdf_files[0] if pdf_files else None
    default_json = json_files[0] if json_files else None
    default_markdown = markdown_files[0] if markdown_files else None

    return {
        "team_name": team,
        "default_pdf": default_pdf,
        "default_pdf_url": f"/dashboard-output/{default_pdf}" if default_pdf else None,
        "default_json": default_json,
        "default_json_url": f"/dashboard-output/{default_json}" if default_json else None,
        "default_markdown": default_markdown,
        "default_markdown_url": f"/dashboard-output/{default_markdown}" if default_markdown else None,
        "pdf_files": pdf_files,
        "json_files": json_files,
        "markdown_files": markdown_files,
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
    log_runtime_message(f"[techstack] request_received team='{team}'")

    try:
        configured_org = settings.GITHUB_ORG.strip()
        if configured_org:
            log_runtime_message(
                f"[techstack] github_lookup mode=team org='{configured_org}' team_slug='{team}'"
            )
            repo_readme_items = fetch_repo_readmes_for_team(org_name=configured_org, team_slug=team)
            response_team = f"{configured_org}/{team}"
        else:
            log_runtime_message(f"[techstack] github_lookup mode=org org='{team}'")
            repo_readme_items = fetch_repo_readmes_for_org(team)
            response_team = team
    except RuntimeError as exc:
        log_runtime_message(f"[techstack] github_lookup_failed team='{team}' error='{exc}'")
        raise HTTPException(
            status_code=502,
            detail=(
                "GitHub lookup failed. Set GITHUB_ORG in environment for team-slug queries, "
                f"or pass team=<org> for org-wide queries. {exc}"
            ),
        ) from exc

    repo_names = [str(item.get("repo_name") or "") for item in repo_readme_items]
    log_runtime_message(
        f"[techstack] repos_identified team='{response_team}' count={len(repo_names)} repos={repo_names}"
    )

    results = []
    for item in repo_readme_items:
        repo_name = str(item.get("repo_name") or "")
        log_runtime_message(f"[techstack] evaluating the techstack for '{repo_name}'")

        error = item.get("error")
        if error:
            log_runtime_message(
                f"[techstack] readme_unavailable repo='{repo_name}' error='{error}'"
            )

        readme = item.get("readme") or ""
        extracted_items = extract_tech_stack_hybrid(readme)
        tech_stack = [TechItem(name=t["name"], version=t.get("version")) for t in extracted_items]
        results.append(RepoTechStack(repo_name=repo_name, tech_stack=tech_stack))

    log_runtime_message(f"[techstack] completed team='{response_team}' repos_processed={len(results)}")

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
