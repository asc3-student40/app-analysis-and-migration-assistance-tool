import base64

import pytest
import requests

from app.github.client import GitHubClient


class _FakeResponse:
    def __init__(self, payload, status_code=200, text="") -> None:
        self._payload = payload
        self.status_code = status_code
        self.text = text

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise requests.HTTPError(response=self)

    def json(self):
        return self._payload


def test_headers_include_authorization_when_token_present() -> None:
    client = GitHubClient(token="abc")

    headers = client._headers()

    assert headers["Authorization"] == "Bearer abc"
    assert headers["Accept"] == "application/vnd.github+json"


def test_request_success_and_pagination(monkeypatch) -> None:
    calls = []

    def fake_get(url, headers, params, timeout):
        calls.append((url, params, timeout, headers.get("Authorization")))
        if params["page"] == 1:
            return _FakeResponse([{"name": "repo1"}])
        return _FakeResponse([])

    monkeypatch.setattr("app.github.client.requests.get", fake_get)
    client = GitHubClient(token="tok", timeout=9)

    repos = client.get_org_repos("my-org")

    assert repos == [{"name": "repo1"}]
    assert calls[0][0].endswith("/orgs/my-org/repos")
    assert calls[0][1] == {"per_page": 100, "page": 1}
    assert calls[0][2] == 9
    assert calls[0][3] == "Bearer tok"


def test_request_http_error_raises_runtime_error(monkeypatch) -> None:
    def fake_get(url, headers, params, timeout):
        return _FakeResponse({"message": "bad"}, status_code=403, text="forbidden")

    monkeypatch.setattr("app.github.client.requests.get", fake_get)
    client = GitHubClient(token="tok")

    with pytest.raises(RuntimeError, match="GitHub API HTTP error"):
        client.get_org_repos("my-org")


def test_request_transport_error_raises_runtime_error(monkeypatch) -> None:
    def fake_get(url, headers, params, timeout):
        raise requests.RequestException("network down")

    monkeypatch.setattr("app.github.client.requests.get", fake_get)
    client = GitHubClient(token="tok")

    with pytest.raises(RuntimeError, match="GitHub API request failed"):
        client.get_org_repos("my-org")


def test_get_readme_decodes_base64(monkeypatch) -> None:
    encoded = base64.b64encode(b"# hello").decode("ascii")

    def fake_get(url, headers, params, timeout):
        return _FakeResponse({"content": encoded, "encoding": "base64"})

    monkeypatch.setattr("app.github.client.requests.get", fake_get)
    client = GitHubClient(token="tok")

    readme = client.get_readme("o", "r")

    assert readme == "# hello"


def test_get_readme_returns_plain_or_none(monkeypatch) -> None:
    payloads = [
        {"content": "plain text", "encoding": "utf-8"},
        {"content": None, "encoding": "base64"},
    ]

    def fake_get(url, headers, params, timeout):
        return _FakeResponse(payloads.pop(0))

    monkeypatch.setattr("app.github.client.requests.get", fake_get)
    client = GitHubClient(token="tok")

    assert client.get_readme("o", "r") == "plain text"
    assert client.get_readme("o", "r") is None
