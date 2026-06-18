from app.github.service import fetch_repo_readmes_for_org, fetch_repo_readmes_for_team, fetch_repos_for_org


class FakeGitHubClient:
    def get_org_repos(self, org_name: str):
        assert org_name == "example-org"
        return [
            {"name": "api", "owner": {"login": "example-org"}, "full_name": "example-org/api"},
            {"name": "worker", "owner": {}, "full_name": "example-org/worker"},
        ]

    def get_readme(self, owner: str, repo: str):
        if repo == "worker":
            raise RuntimeError("README missing")
        return f"# {owner}/{repo}"

    def get_team_repos(self, org_name: str, team_slug: str):
        assert org_name == "example-org"
        assert team_slug == "platform-team"
        return [
            {"name": "api", "owner": {"login": "example-org"}, "full_name": "example-org/api"},
            {"name": "worker", "owner": {}, "full_name": "example-org/worker"},
        ]


def test_fetch_repos_for_org_maps_github_payload() -> None:
    repos = fetch_repos_for_org("example-org", client=FakeGitHubClient())

    assert repos == [
        {"repo_name": "api", "owner": "example-org", "full_name": "example-org/api"},
        {"repo_name": "worker", "owner": "example-org", "full_name": "example-org/worker"},
    ]


def test_fetch_repo_readmes_for_org_captures_per_repo_errors() -> None:
    results = fetch_repo_readmes_for_org("example-org", client=FakeGitHubClient())

    assert results == [
        {"repo_name": "api", "owner": "example-org", "readme": "# example-org/api", "error": None},
        {"repo_name": "worker", "owner": "example-org", "readme": None, "error": "README missing"},
    ]


def test_fetch_repo_readmes_for_team_captures_per_repo_errors() -> None:
    results = fetch_repo_readmes_for_team("example-org", "platform-team", client=FakeGitHubClient())

    assert results == [
        {"repo_name": "api", "owner": "example-org", "readme": "# example-org/api", "error": None},
        {"repo_name": "worker", "owner": "example-org", "readme": None, "error": "README missing"},
    ]
