from typing import Any, Dict, List, Optional

from app.github.client import GitHubClient


def fetch_repos_for_org(org_name: str, client: Optional[GitHubClient] = None) -> List[Dict[str, Any]]:
    github_client = client or GitHubClient()
    repos = github_client.get_org_repos(org_name)

    return [
        {
            "repo_name": repo.get("name", ""),
            "owner": repo.get("owner", {}).get("login", org_name),
            "full_name": repo.get("full_name", ""),
        }
        for repo in repos
    ]


def fetch_repos_for_team(org_name: str, team_slug: str, client: Optional[GitHubClient] = None) -> List[Dict[str, Any]]:
    github_client = client or GitHubClient()
    repos = github_client.get_team_repos(org_name=org_name, team_slug=team_slug)

    return [
        {
            "repo_name": repo.get("name", ""),
            "owner": repo.get("owner", {}).get("login", org_name),
            "full_name": repo.get("full_name", ""),
        }
        for repo in repos
    ]


def fetch_repo_readmes_for_org(org_name: str, client: Optional[GitHubClient] = None) -> List[Dict[str, Any]]:
    github_client = client or GitHubClient()
    repo_items = fetch_repos_for_org(org_name, client=github_client)

    results: List[Dict[str, Any]] = []
    for repo in repo_items:
        repo_name = repo["repo_name"]
        owner = repo["owner"]
        try:
            readme = github_client.get_readme(owner=owner, repo=repo_name)
            results.append(
                {
                    "repo_name": repo_name,
                    "owner": owner,
                    "readme": readme,
                    "error": None,
                }
            )
        except RuntimeError as exc:
            results.append(
                {
                    "repo_name": repo_name,
                    "owner": owner,
                    "readme": None,
                    "error": str(exc),
                }
            )

    return results


def fetch_repo_readmes_for_team(org_name: str, team_slug: str, client: Optional[GitHubClient] = None) -> List[Dict[str, Any]]:
    github_client = client or GitHubClient()
    repo_items = fetch_repos_for_team(org_name=org_name, team_slug=team_slug, client=github_client)

    results: List[Dict[str, Any]] = []
    for repo in repo_items:
        repo_name = repo["repo_name"]
        owner = repo["owner"]
        try:
            readme = github_client.get_readme(owner=owner, repo=repo_name)
            results.append(
                {
                    "repo_name": repo_name,
                    "owner": owner,
                    "readme": readme,
                    "error": None,
                }
            )
        except RuntimeError as exc:
            results.append(
                {
                    "repo_name": repo_name,
                    "owner": owner,
                    "readme": None,
                    "error": str(exc),
                }
            )

    return results
