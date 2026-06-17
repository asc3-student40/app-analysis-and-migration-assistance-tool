import base64
from typing import Any, Dict, List, Optional

import requests

from app.config import settings


class GitHubClient:
    BASE_URL = "https://api.github.com"

    def __init__(self, token: Optional[str] = None, timeout: int = 15) -> None:
        self.token = token or settings.GITHUB_TOKEN
        self.timeout = timeout

    def _headers(self, accept: str = "application/vnd.github+json") -> Dict[str, str]:
        headers = {
            "Accept": accept,
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _request(self, path: str, params: Optional[Dict[str, Any]] = None, accept: str = "application/vnd.github+json") -> Any:
        url = f"{self.BASE_URL}{path}"
        try:
            response = requests.get(
                url,
                headers=self._headers(accept=accept),
                params=params,
                timeout=self.timeout,
            )
            response.raise_for_status()
            return response.json()
        except requests.HTTPError as exc:
            status_code = exc.response.status_code if exc.response is not None else "unknown"
            detail = exc.response.text if exc.response is not None else str(exc)
            raise RuntimeError(f"GitHub API HTTP error ({status_code}) for {path}: {detail}") from exc
        except requests.RequestException as exc:
            raise RuntimeError(f"GitHub API request failed for {path}: {exc}") from exc

    def _get_paginated_repos(self, path: str) -> List[Dict[str, Any]]:
        repos: List[Dict[str, Any]] = []
        page = 1

        while True:
            payload = self._request(
                path,
                params={"per_page": 100, "page": page},
            )
            if not isinstance(payload, list) or not payload:
                break

            repos.extend(payload)
            page += 1

        return repos

    def get_org_repos(self, org_name: str) -> List[Dict[str, Any]]:
        return self._get_paginated_repos(f"/orgs/{org_name}/repos")

    def get_team_repos(self, org_name: str, team_slug: str) -> List[Dict[str, Any]]:
        return self._get_paginated_repos(f"/orgs/{org_name}/teams/{team_slug}/repos")

    def get_readme(self, owner: str, repo: str) -> Optional[str]:
        payload = self._request(f"/repos/{owner}/{repo}/readme")
        content = payload.get("content") if isinstance(payload, dict) else None
        encoding = payload.get("encoding") if isinstance(payload, dict) else None

        if not content:
            return None

        if encoding == "base64":
            decoded = base64.b64decode(content)
            return decoded.decode("utf-8", errors="replace")

        return content
