"""GitHub integration — repository + issue lookups via the REST API."""

import httpx

from app.core.config import settings
from app.core.exceptions import IntegrationError

BASE_URL = "https://api.github.com"
TIMEOUT = 10.0


class GitHubClient:
    """Thin typed wrapper over the endpoints ThunderFlow uses."""

    def __init__(self, token: str | None = None) -> None:
        self.token = token or settings.GITHUB_TOKEN

    def _headers(self) -> dict:
        headers = {"Accept": "application/vnd.github+json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def get_repository(self, owner: str, repo: str) -> dict:
        try:
            response = httpx.get(
                f"{BASE_URL}/repos/{owner}/{repo}",
                headers=self._headers(),
                timeout=TIMEOUT,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as exc:
            raise IntegrationError(f"GitHub repository lookup failed: {exc}") from exc

    def list_open_issues(self, owner: str, repo: str, *, limit: int = 10) -> list[dict]:
        try:
            response = httpx.get(
                f"{BASE_URL}/repos/{owner}/{repo}/issues",
                headers=self._headers(),
                params={"state": "open", "per_page": limit},
                timeout=TIMEOUT,
            )
            response.raise_for_status()
            return [item for item in response.json() if "pull_request" not in item]
        except httpx.HTTPError as exc:
            raise IntegrationError(f"GitHub issues lookup failed: {exc}") from exc


github_client = GitHubClient()
