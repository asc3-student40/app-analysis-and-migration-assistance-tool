from fastapi.testclient import TestClient

from app import main


client = TestClient(main.app)


def test_health_endpoint() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "message": "GitHub tech stack extractor is running."}


def test_techstack_endpoint_for_org_uses_readmes_and_extractor(monkeypatch) -> None:
    monkeypatch.setattr(
        main,
        "fetch_repo_readmes_for_org",
        lambda team: [{"repo_name": "api", "readme": "# API", "error": None}],
    )
    monkeypatch.setattr(
        main,
        "extract_tech_stack_hybrid",
        lambda readme: [{"name": "FastAPI", "version": "0.115"}],
    )

    response = client.get("/techstack", params={"team": "example-org"})

    assert response.status_code == 200
    assert response.json() == {
        "team": "example-org",
        "results": [
            {
                "repo_name": "api",
                "tech_stack": [{"name": "FastAPI", "version": "0.115"}],
            }
        ],
    }


def test_techstack_endpoint_returns_502_when_github_lookup_fails(monkeypatch) -> None:
    def raise_lookup_error(team: str):
        raise RuntimeError("rate limited")

    monkeypatch.setattr(main, "fetch_repo_readmes_for_org", raise_lookup_error)

    response = client.get("/techstack", params={"team": "example-org"})

    assert response.status_code == 502
    assert "GitHub lookup failed" in response.json()["detail"]


def test_analyze_endpoint_returns_generated_markdown(monkeypatch) -> None:
    monkeypatch.setattr(main, "run_repository_analysis", lambda team_name: "# Overview")

    response = client.get("/analyze/cloud-mins-demo/ride-sharing-app-team")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/markdown")
    assert response.text == "# Overview"


def test_analyze_endpoint_preserves_slash_containing_team_name(monkeypatch) -> None:
    captured = {}

    def fake_run_repository_analysis(team_name: str) -> str:
        captured["team_name"] = team_name
        return "# Overview"

    monkeypatch.setattr(main, "run_repository_analysis", fake_run_repository_analysis)

    response = client.get("/analyze/cloud-mins-demo/ride-sharing-app-team")

    assert response.status_code == 200
    assert captured["team_name"] == "cloud-mins-demo/ride-sharing-app-team"


def test_analyze_endpoint_returns_clear_missing_input_error(monkeypatch) -> None:
    def raise_missing_input(team_name: str) -> str:
        raise FileNotFoundError("Tech stack JSON not found: missing")

    monkeypatch.setattr(main, "run_repository_analysis", raise_missing_input)

    response = client.get("/analyze/cloud-mins-demo/missing-team")

    assert response.status_code == 404
    assert response.json()["detail"] == "Tech stack JSON not found: missing"


def test_tech_query_endpoint_returns_text_response(monkeypatch) -> None:
    monkeypatch.setattr(main, "run_tech_query", lambda query: "✅ Supported: Java 21 is supported and ready for cloud migration")

    response = client.get("/tech-query", params={"query": "Java 21"})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert response.text == "✅ Supported: Java 21 is supported and ready for cloud migration"


def test_tech_query_endpoint_returns_400_for_blank_query(monkeypatch) -> None:
    def raise_bad_query(query: str) -> str:
        raise ValueError("Query is required")

    monkeypatch.setattr(main, "run_tech_query", raise_bad_query)

    response = client.get("/tech-query", params={"query": "   "})

    assert response.status_code == 400
    assert response.json()["detail"] == "Query is required"
