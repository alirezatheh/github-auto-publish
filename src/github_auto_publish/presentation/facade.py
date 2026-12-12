from pathlib import Path

from github_auto_publish.application.commands import PublishReleaseCommand
from github_auto_publish.application.mediator import (
    Mediator,
    ensure_handlers_registered,
)
from github_auto_publish.application.queries import PlanReleaseQuery
from github_auto_publish.di import DIContainer
from github_auto_publish.domain import PublishPlan, PublishResult


def plan_release(
    *,
    repository: str,
    token: str = "",
    changelog_path: Path = Path("CHANGELOG.md"),
    tag_prefix: str = "v",
    write_github_output: bool = False,
) -> PublishPlan:
    """Compute whether the local changelog version exceeds GitHub Releases.

    Args:
        repository: Repository slug in ``owner/repo`` format.
        token: GitHub API bearer token.
        changelog_path: Path to the Keep a Changelog file.
        tag_prefix: Prefix prepended to the version tag.
        write_github_output: Whether to append values to ``GITHUB_OUTPUT``.

    Returns:
        Computed ``PublishPlan``.
    """
    DIContainer.ensure_initialized()
    ensure_handlers_registered()
    plan: PublishPlan = Mediator.send(
        PlanReleaseQuery(
            repository=repository,
            token=token,
            changelog_path=changelog_path,
            tag_prefix=tag_prefix,
            write_github_output=write_github_output,
        )
    )
    return plan


def publish_release(
    *,
    repository: str,
    token: str = "",
    changelog_path: Path = Path("CHANGELOG.md"),
    files: str = "",
    tag_prefix: str = "v",
    draft: bool = False,
    prerelease: bool = False,
    dry_run: bool = False,
    fail_if_up_to_date: bool = False,
    write_github_output: bool = False,
    working_dir: Path | None = None,
) -> PublishResult:
    """Publish a GitHub Release with extracted notes and globbed assets.

    Args:
        repository: Repository slug in ``owner/repo`` format.
        token: GitHub API bearer token.
        changelog_path: Path to the Keep a Changelog file.
        files: Whitespace- or newline-separated asset file paths or globs.
        tag_prefix: Prefix prepended to the version tag.
        draft: Whether to create a draft release.
        prerelease: Whether to mark as a prerelease.
        dry_run: Compute plan and resolve assets without calling GitHub.
        fail_if_up_to_date: Raise ``VersionError`` if already published.
        write_github_output: Whether to append values to ``GITHUB_OUTPUT``.
        working_dir: Base directory for relative asset glob patterns.

    Returns:
        ``PublishResult`` describing the publish outcome.
    """
    DIContainer.ensure_initialized()
    ensure_handlers_registered()
    result: PublishResult = Mediator.send(
        PublishReleaseCommand(
            repository=repository,
            token=token,
            changelog_path=changelog_path,
            files=files,
            tag_prefix=tag_prefix,
            draft=draft,
            prerelease=prerelease,
            dry_run=dry_run,
            fail_if_up_to_date=fail_if_up_to_date,
            write_github_output=write_github_output,
            working_dir=working_dir,
        )
    )
    return result
