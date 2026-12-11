class GitHubAutoPublishError(Exception):
    """Base exception for all github-auto-publish domain errors."""


class VersionError(GitHubAutoPublishError):
    """Raised when a version string or comparison fails validation."""


class ChangelogError(GitHubAutoPublishError):
    """Raised when a Keep a Changelog file is missing or malformed."""


class GitHubReleaseError(GitHubAutoPublishError):
    """Raised when interacting with the GitHub Releases API fails."""


class AssetError(GitHubAutoPublishError):
    """Raised when release asset globbing or file validation fails."""
