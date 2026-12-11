from pathlib import Path
from unittest.mock import MagicMock

import pytest

from github_auto_publish.application.commands import (
    PublishReleaseCommand,
    PublishReleaseCommandHandler,
)
from github_auto_publish.application.interfaces import (
    IGitHubReleaseGateway,
    IOutputWriter,
)
from github_auto_publish.domain import (
    AssetError,
    ChangelogDomainService,
    ChangelogError,
    VersionError,
)


def _write_changelog(tmp_path: Path, version: str = "2.0.0") -> Path:
    path = tmp_path / "CHANGELOG.md"
    path.write_text(
        f"## [{version}] - 2026-05-01\n\n### Added\n- Release {version}.\n",
        encoding="utf-8",
    )
    return path


def test_publish_handler_rejects_missing_changelog(tmp_path: Path) -> None:
    """Verify publish handler rejects missing changelog."""
    handler = PublishReleaseCommandHandler(
        changelog_service=ChangelogDomainService(),
        github_gateway=MagicMock(spec=IGitHubReleaseGateway),
        output_writer=MagicMock(spec=IOutputWriter),
    )

    with pytest.raises(ChangelogError, match="not found"):
        handler.handle(
            PublishReleaseCommand(
                repository="owner/repo",
                token="tok",
                changelog_path=tmp_path / "missing.md",
            )
        )


def test_publish_handler_skips_when_up_to_date(tmp_path: Path) -> None:
    """Verify publish handler skips when up to date."""
    changelog = _write_changelog(tmp_path, "1.0.0")
    gateway = MagicMock(spec=IGitHubReleaseGateway)
    gateway.get_latest_release_tag.return_value = "v1.0.0"
    output = MagicMock(spec=IOutputWriter)
    handler = PublishReleaseCommandHandler(
        changelog_service=ChangelogDomainService(),
        github_gateway=gateway,
        output_writer=output,
    )

    result = handler.handle(
        PublishReleaseCommand(
            repository="owner/repo",
            token="tok",
            changelog_path=changelog,
            write_github_output=True,
        )
    )

    assert result.published is False
    assert result.should_publish is False
    gateway.create_release.assert_not_called()
    output.write_output.assert_any_call("should-publish", "false")
    output.write_output.assert_any_call("release-url", "")


def test_publish_handler_fails_when_up_to_date_and_strict(
    tmp_path: Path,
) -> None:
    """Verify publish handler fails when up to date and strict."""
    changelog = _write_changelog(tmp_path, "1.0.0")
    gateway = MagicMock(spec=IGitHubReleaseGateway)
    gateway.get_latest_release_tag.return_value = "v1.0.0"
    handler = PublishReleaseCommandHandler(
        changelog_service=ChangelogDomainService(),
        github_gateway=gateway,
        output_writer=MagicMock(spec=IOutputWriter),
    )

    with pytest.raises(VersionError, match="not ahead"):
        handler.handle(
            PublishReleaseCommand(
                repository="owner/repo",
                token="tok",
                changelog_path=changelog,
                fail_if_up_to_date=True,
            )
        )


def test_publish_handler_dry_run_resolves_relative_and_absolute_assets(
    tmp_path: Path,
) -> None:
    """Verify publish handler dry run resolves relative and absolute assets."""
    changelog = _write_changelog(tmp_path, "2.0.0")
    dist_dir = tmp_path / "dist"
    dist_dir.mkdir()
    wheel = dist_dir / "pkg-2.0.0.whl"
    wheel.write_bytes(b"wheel")
    tarball = dist_dir / "pkg-2.0.0.tar.gz"
    tarball.write_bytes(b"tarball")

    gateway = MagicMock(spec=IGitHubReleaseGateway)
    gateway.get_latest_release_tag.return_value = "v1.0.0"
    output = MagicMock(spec=IOutputWriter)
    handler = PublishReleaseCommandHandler(
        changelog_service=ChangelogDomainService(),
        github_gateway=gateway,
        output_writer=output,
    )

    result = handler.handle(
        PublishReleaseCommand(
            repository="owner/repo",
            token="tok",
            changelog_path=changelog,
            files=f"./dist/*.whl\n{tarball}\n./dist/*.whl",
            dry_run=True,
            working_dir=tmp_path,
        )
    )

    assert result.published is False
    assert result.should_publish is True
    assert result.dry_run is True
    assert result.uploaded_assets == (wheel.resolve(), tarball.resolve())
    gateway.create_release.assert_not_called()
    output.write_output.assert_not_called()


def test_publish_handler_rejects_unmatched_or_directory_only_globs(
    tmp_path: Path,
) -> None:
    """Verify publish handler rejects unmatched or directory only globs."""
    changelog = _write_changelog(tmp_path, "2.0.0")
    (tmp_path / "empty_dir").mkdir()
    gateway = MagicMock(spec=IGitHubReleaseGateway)
    gateway.get_latest_release_tag.return_value = None
    handler = PublishReleaseCommandHandler(
        changelog_service=ChangelogDomainService(),
        github_gateway=gateway,
        output_writer=MagicMock(spec=IOutputWriter),
    )

    with pytest.raises(AssetError, match="matched no files"):
        handler.handle(
            PublishReleaseCommand(
                repository="owner/repo",
                token="tok",
                changelog_path=changelog,
                files="./empty_dir",
                working_dir=tmp_path,
            )
        )


def test_publish_handler_creates_release_and_writes_outputs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify publish handler creates release and writes outputs."""
    monkeypatch.chdir(tmp_path)
    changelog = _write_changelog(tmp_path, "2.1.0")
    gateway = MagicMock(spec=IGitHubReleaseGateway)
    gateway.get_latest_release_tag.return_value = None
    gateway.create_release.return_value = (
        "https://github.com/owner/repo/releases/tag/v2.1.0"
    )
    output = MagicMock(spec=IOutputWriter)
    handler = PublishReleaseCommandHandler(
        changelog_service=ChangelogDomainService(),
        github_gateway=gateway,
        output_writer=output,
    )

    result = handler.handle(
        PublishReleaseCommand(
            repository="owner/repo",
            token="tok",
            changelog_path=changelog,
            draft=True,
            prerelease=True,
            write_github_output=True,
        )
    )

    assert result.published is True
    assert result.release_url == "https://github.com/owner/repo/releases/tag/v2.1.0"
    gateway.create_release.assert_called_once_with(
        repository="owner/repo",
        token="tok",
        tag_name="v2.1.0",
        title="v2.1.0",
        body="### Added\n- Release 2.1.0.",
        draft=True,
        prerelease=True,
        assets=(),
    )
    output.write_output.assert_any_call("version", "v2.1.0")
    output.write_output.assert_any_call("should-publish", "true")
    output.write_output.assert_any_call(
        "release-url",
        "https://github.com/owner/repo/releases/tag/v2.1.0",
    )
