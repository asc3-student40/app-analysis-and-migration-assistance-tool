from fastapi.testclient import TestClient

from app import main


client = TestClient(main.app)


def test_health_endpoint() -> None:
    response = client.get("/")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["message"] == "GitHub tech stack extractor is running."
    assert "log_file" in payload


def test_techstack_endpoint_for_team_slug_uses_env_org_and_extractor(monkeypatch) -> None:
    monkeypatch.setattr(main.settings, "GITHUB_ORG", "example-org")
    monkeypatch.setattr(
        main,
        "fetch_repo_readmes_for_team",
        lambda org_name, team_slug: [{"repo_name": "api", "readme": "# API", "error": None}],
    )
    monkeypatch.setattr(
        main,
        "extract_tech_stack_hybrid",
        lambda readme: [{"name": "FastAPI", "version": "0.115"}],
    )

    response = client.get("/techstack", params={"team": "platform-team"})

    assert response.status_code == 200
    assert response.json() == {
        "team": "example-org/platform-team",
        "results": [
            {
                "repo_name": "api",
                "tech_stack": [{"name": "FastAPI", "version": "0.115"}],
            }
        ],
    }


def test_techstack_endpoint_falls_back_to_org_mode_when_env_org_missing(monkeypatch) -> None:
    monkeypatch.setattr(main.settings, "GITHUB_ORG", "")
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
    assert response.json()["team"] == "example-org"


def test_techstack_endpoint_returns_502_when_github_lookup_fails(monkeypatch) -> None:
    monkeypatch.setattr(main.settings, "GITHUB_ORG", "")

    def raise_lookup_error(team: str):
        raise RuntimeError("rate limited")

    monkeypatch.setattr(main, "fetch_repo_readmes_for_org", raise_lookup_error)

    response = client.get("/techstack", params={"team": "example-org"})

    assert response.status_code == 502
    assert "GitHub lookup failed" in response.json()["detail"]


def test_techstack_endpoint_logs_github_lookup_repo_list_and_evaluation(monkeypatch) -> None:
    messages: list[str] = []

    monkeypatch.setattr(main.settings, "GITHUB_ORG", "example-org")
    monkeypatch.setattr(
        main,
        "fetch_repo_readmes_for_team",
        lambda org_name, team_slug: [
            {"repo_name": "api", "readme": "# API", "error": None},
            {"repo_name": "worker", "readme": "# Worker", "error": None},
        ],
    )
    monkeypatch.setattr(
        main,
        "extract_tech_stack_hybrid",
        lambda readme: [{"name": "FastAPI", "version": "0.115"}],
    )
    monkeypatch.setattr(main, "log_runtime_message", lambda message: messages.append(message))

    response = client.get("/techstack", params={"team": "platform-team"})

    assert response.status_code == 200
    assert any("github_lookup mode=team" in message for message in messages)
    assert any("repos_identified" in message and "api" in message and "worker" in message for message in messages)
    assert any("evaluating the techstack for 'api'" in message for message in messages)
    assert any("evaluating the techstack for 'worker'" in message for message in messages)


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


def test_app_cloud_readiness_endpoint_returns_structured_json(monkeypatch) -> None:
    monkeypatch.setattr(
        main,
        "run_app_cloud_readiness",
        lambda team_name: {
            "app_name": "ride-sharing-app",
            "summary": {
                "overall_status": "UPGRADES_REQUIRED",
                "summary": "Upgrade Java to 21.",
                "blockers": [],
                "upgrades_required": ["api:Java"],
                "modernization_recommendations": [],
            },
            "repos": [],
        },
    )

    response = client.get("/app-cloud-readiness/cloud-mins-demo/ride-sharing-app-team")

    assert response.status_code == 200
    assert response.json()["app_name"] == "ride-sharing-app"
    assert response.json()["summary"]["overall_status"] == "UPGRADES_REQUIRED"


def test_app_cloud_readiness_endpoint_returns_404_for_missing_inputs(monkeypatch) -> None:
    def raise_missing(team_name: str):
        raise FileNotFoundError("Tech stack JSON not found: missing")

    monkeypatch.setattr(main, "run_app_cloud_readiness", raise_missing)

    response = client.get("/app-cloud-readiness/cloud-mins-demo/missing-team")

    assert response.status_code == 404
    assert response.json()["detail"] == "Tech stack JSON not found: missing"


def test_app_cloud_readiness_endpoint_returns_400_for_invalid_payload(monkeypatch) -> None:
    def raise_invalid(team_name: str):
        raise ValueError("Tech stack payload must include a 'results' array")

    monkeypatch.setattr(main, "run_app_cloud_readiness", raise_invalid)

    response = client.get("/app-cloud-readiness/cloud-mins-demo/ride-sharing-app-team")

    assert response.status_code == 400
    assert "results" in response.json()["detail"]


def test_assessment_endpoint_returns_combined_payload(monkeypatch) -> None:
    monkeypatch.setattr(
        main,
        "run_parallel_assessment_via_mcp",
        lambda team_name: {
            "team_name": team_name,
            "architecture_analysis": "# Architecture",
            "cloud_readiness": {
                "app_name": "ride-sharing-app",
                "summary": {
                    "overall_status": "READY",
                    "summary": "Cloud-ready.",
                    "blockers": [],
                    "upgrades_required": [],
                    "modernization_recommendations": [],
                },
                "repos": [],
            },
        },
    )

    response = client.get("/assessment/cloud-mins-demo/ride-sharing-app-team")

    assert response.status_code == 200
    payload = response.json()
    assert payload["team_name"] == "cloud-mins-demo/ride-sharing-app-team"
    assert payload["architecture_analysis"] == "# Architecture"
    assert payload["cloud_readiness"]["summary"]["overall_status"] == "READY"


def test_assessment_endpoint_returns_400_for_invalid_team(monkeypatch) -> None:
    def raise_invalid(team_name: str) -> dict:
        raise ValueError("Team name is required")

    monkeypatch.setattr(main, "run_parallel_assessment_via_mcp", raise_invalid)

    response = client.get("/assessment/ ")

    assert response.status_code == 400
    assert response.json()["detail"] == "Team name is required"


def test_dashboard_entry_route_serves_html_with_no_cache_headers() -> None:
    response = client.get("/dashboard")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "no-store" in response.headers.get("cache-control", "")
    assert response.headers.get("pragma") == "no-cache"
    assert response.headers.get("expires") == "0"


def test_dashboard_assets_route_serves_required_static_files() -> None:
    for asset in ["index.html", "dashboard.css", "dashboard.js", "apiClient.js"]:
        response = client.get(f"/dashboard-assets/{asset}")
        assert response.status_code == 200


def test_dashboard_mock_results_returns_output_files_listing() -> None:
    response = client.get("/dashboard/mock-results", params={"team": "cloud-mins-demo/ride-sharing-app-team"})

    assert response.status_code == 200
    payload = response.json()
    assert "pdf_files" in payload
    assert "json_files" in payload
    assert "markdown_files" in payload
    assert isinstance(payload["pdf_files"], list)
    assert isinstance(payload["json_files"], list)
    assert isinstance(payload["markdown_files"], list)


def test_dashboard_mock_results_defaults_have_dashboard_output_urls_when_available() -> None:
    response = client.get("/dashboard/mock-results")

    assert response.status_code == 200
    payload = response.json()
    if payload.get("default_pdf"):
        assert payload["default_pdf_url"].startswith("/dashboard-output/")
    if payload.get("default_json"):
        assert payload["default_json_url"].startswith("/dashboard-output/")
