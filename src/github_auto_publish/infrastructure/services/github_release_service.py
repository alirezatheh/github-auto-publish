import mimetypes
import os
from pathlib import Path

import httpx

from github_auto_publish.application.interfaces import IGitHubReleaseGateway
from github_auto_publish.domain import GitHubReleaseError


class GitHubReleaseService(IGitHubReleaseGateway):
    """HTTP adapter for GitHub Releases and release asset uploads."""

    def __init__(
        self,
        api_base_url: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        base_url = (
            api_base_url
            if api_base_url is not None
            else os.getenv("GITHUB_API_URL", "https://api.github.com")
        )
        self._api_base_url = base_url.rstrip("/")
        self._timeout = timeout

    def get_latest_release_tag(self, repository: str, token: str) -> str | None:
        """Fetch the tag name of the repository's latest GitHub Release.

        Args:
            repository: Repository slug in ``owner/repo`` format.
            token: GitHub API bearer token.

        Returns:
            Tag name string, or ``None`` when no release exists (HTTP 404).

        Raises:
            GitHubReleaseError: On network, HTTP, or payload errors.
        """
        url = f"{self._api_base_url}/repos/{repository}/releases/latest"
        headers = self._build_headers(token)
        try:
            response = httpx.get(url, headers=headers, timeout=self._timeout)
        except httpx.HTTPError as exc:
            raise GitHubReleaseError(
                f"Failed to query GitHub Releases for {repository}: {exc}"
            ) from exc

        if response.status_code == 404:
            return None
        if response.status_code >= 400:
            raise GitHubReleaseError(
                f"GitHub Releases API returned HTTP {response.status_code} "
                f"for {repository}: {response.text}"
            )

        payload = response.json()
        tag_name = payload.get("tag_name") if isinstance(payload, dict) else None
        if not isinstance(tag_name, str) or not tag_name.strip():
            raise GitHubReleaseError(
                f"GitHub Releases API returned invalid payload for {repository}."
            )
        return tag_name.strip()

    def create_release(
        self,
        repository: str,
        token: str,
        tag_name: str,
        title: str,
        body: str,
        draft: bool,
        prerelease: bool,
        assets: tuple[Path, ...],
    ) -> str:
        """Create a GitHub Release and upload any attached asset files.

        Args:
            repository: Repository slug in ``owner/repo`` format.
            token: GitHub API bearer token.
            tag_name: Git tag name for the release.
            title: Release title.
            body: Markdown release notes.
            draft: Whether to create a draft release.
            prerelease: Whether to mark as a prerelease.
            assets: Regular files to upload to the release's upload URL.

        Returns:
            HTML URL of the created release.

        Raises:
            GitHubReleaseError: If release creation or asset upload fails.
        """
        url = f"{self._api_base_url}/repos/{repository}/releases"
        headers = self._build_headers(token)
        request_body = {
            "tag_name": tag_name,
            "name": title,
            "body": body,
            "draft": draft,
            "prerelease": prerelease,
        }
        try:
            response = httpx.post(
                url,
                headers=headers,
                json=request_body,
                timeout=self._timeout,
            )
        except httpx.HTTPError as exc:
            raise GitHubReleaseError(
                f"Failed to create GitHub Release {tag_name} in {repository}: {exc}"
            ) from exc

        if response.status_code >= 400:
            raise GitHubReleaseError(
                f"GitHub create release failed with HTTP {response.status_code} "
                f"for {repository}: {response.text}"
            )

        payload = response.json()
        html_url = payload.get("html_url") if isinstance(payload, dict) else None
        upload_url = payload.get("upload_url") if isinstance(payload, dict) else None
        if not isinstance(html_url, str) or not html_url.strip():
            raise GitHubReleaseError(
                f"GitHub create release response missing html_url for {repository}."
            )

        if assets:
            if not isinstance(upload_url, str) or not upload_url.strip():
                raise GitHubReleaseError(
                    "GitHub create release response missing upload_url "
                    f"for {repository}."
                )
            upload_endpoint = upload_url.split("{", 1)[0]
            for asset in assets:
                self._upload_asset(
                    upload_endpoint=upload_endpoint,
                    token=token,
                    asset=asset,
                )

        return html_url.strip()

    def _upload_asset(
        self,
        *,
        upload_endpoint: str,
        token: str,
        asset: Path,
    ) -> None:
        content_type = mimetypes.guess_type(asset.name)[0] or "application/octet-stream"
        headers = self._build_headers(token)
        headers["Content-Type"] = content_type
        try:
            response = httpx.post(
                upload_endpoint,
                params={"name": asset.name},
                headers=headers,
                content=asset.read_bytes(),
                timeout=self._timeout,
            )
        except httpx.HTTPError as exc:
            raise GitHubReleaseError(
                f"Failed to upload release asset {asset.name}: {exc}"
            ) from exc

        if response.status_code >= 400:
            raise GitHubReleaseError(
                f"GitHub asset upload for {asset.name} returned HTTP "
                f"{response.status_code}: {response.text}"
            )

    def _build_headers(self, token: str) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if token.strip():
            headers["Authorization"] = f"Bearer {token.strip()}"
        return headers
