from abc import ABC, abstractmethod
from pathlib import Path


class IGitHubReleaseGateway(ABC):
    """Port for querying and creating GitHub Releases and uploading assets."""

    @abstractmethod
    def get_latest_release_tag(self, repository: str, token: str) -> str | None:
        """Fetch the latest published GitHub Release tag name.

        Args:
            repository: Repository slug in ``owner/repo`` format.
            token: GitHub API bearer token.

        Returns:
            Latest release tag name, or ``None`` when no release exists.
        """
        raise NotImplementedError

    @abstractmethod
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
            tag_name: Tag name for the release (for example ``v2.0.0``).
            title: Human-readable title for the release.
            body: Markdown release notes body.
            draft: Whether to mark the release as a draft.
            prerelease: Whether to mark the release as a prerelease.
            assets: Validated regular file paths to upload as release assets.

        Returns:
            HTML URL of the created GitHub Release.
        """
        raise NotImplementedError
