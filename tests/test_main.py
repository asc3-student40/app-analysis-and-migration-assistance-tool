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
