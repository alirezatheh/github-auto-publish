from pathlib import Path
from unittest.mock import MagicMock

import pytest
from typer.testing import CliRunner

from github_auto_publish.application.interfaces import (
    IGitHubReleaseGateway,
    IOutputWriter,
)
from github_auto_publish.di import override_dependencies
from github_auto_publish.presentation.cli import app, main
from github_auto_publish.presentation.facade import plan_release, publish_release

RUNNER = CliRunner()


def _sample_changelog(tmp_path: Path) -> Path:
    path = tmp_path / "CHANGELOG.md"
    path.write_text(
        "## [2.0.0] - 2026-05-01\n\n### Added\n- Major update.\n",
        encoding="utf-8",
    )
    return path


def test_facade_plan_and_publish_delegate_via_di(tmp_path: Path) -> None:
    """Verify facade plan and publish delegate via di."""
    changelog = _sample_changelog(tmp_path)
    gateway = MagicMock(spec=IGitHubReleaseGateway)
    gateway.get_latest_release_tag.return_value = "v1.0.0"
    gateway.create_release.return_value = "https://github.com/o/r/releases/tag/v2.0.0"
    output = MagicMock(spec=IOutputWriter)

    with override_dependencies({IGitHubReleaseGateway: gateway, IOutputWriter: output}):
        plan = plan_release(repository="o/r", changelog_path=changelog)
        result = publish_release(
            repository="o/r",
            changelog_path=changelog,
            working_dir=tmp_path,
        )

    assert plan.should_publish is True
    assert result.published is True


def test_cli_plan_outputs_version_and_writes_notes(tmp_path: Path) -> None:
    """Verify cli plan outputs version and writes notes."""
    changelog = _sample_changelog(tmp_path)
    notes_file = tmp_path / "NOTES.md"
    gateway = MagicMock(spec=IGitHubReleaseGateway)
    gateway.get_latest_release_tag.return_value = "v1.0.0"

    with override_dependencies({IGitHubReleaseGateway: gateway}):
        res = RUNNER.invoke(
            app,
            [
                "plan",
                "--repository",
                "owner/repo",
                "--changelog",
                str(changelog),
                "--notes-output",
                str(notes_file),
            ],
        )
        plain_res = RUNNER.invoke(
            app,
            [
                "plan",
                "--repository",
                "owner/repo",
                "--changelog",
                str(changelog),
            ],
        )

    assert res.exit_code == 0
    assert plain_res.exit_code == 0
    assert "version=v2.0.0" in res.output
    assert "should-publish=true" in res.output
    assert "Major update." in notes_file.read_text(encoding="utf-8")


def test_cli_plan_exits_nonzero_on_domain_error(tmp_path: Path) -> None:
    """Verify cli plan exits nonzero on domain error."""
    res = RUNNER.invoke(
        app,
        [
            "plan",
            "--repository",
            "owner/repo",
            "--changelog",
            str(tmp_path / "missing.md"),
        ],
    )

    assert res.exit_code == 1
    assert "Error:" in res.output


def test_cli_publish_handles_publish_dry_run_skip_and_errors(
    tmp_path: Path,
) -> None:
    """Verify cli publish handles publish dry run skip and errors."""
    changelog = _sample_changelog(tmp_path)
    gateway = MagicMock(spec=IGitHubReleaseGateway)
    gateway.get_latest_release_tag.return_value = "v1.0.0"
    gateway.create_release.return_value = (
        "https://github.com/owner/repo/releases/tag/v2.0.0"
    )

    with override_dependencies({IGitHubReleaseGateway: gateway}):
        pub_res = RUNNER.invoke(
            app,
            [
                "publish",
                "--repository",
                "owner/repo",
                "--changelog",
                str(changelog),
            ],
        )
        dry_res = RUNNER.invoke(
            app,
            [
                "publish",
                "--repository",
                "owner/repo",
                "--changelog",
                str(changelog),
                "--dry-run",
            ],
        )

    assert pub_res.exit_code == 0
    assert "Published v2.0.0:" in pub_res.output
    assert dry_res.exit_code == 0
    assert "Dry run: would publish v2.0.0" in dry_res.output

    gateway.get_latest_release_tag.return_value = "v2.0.0"
    with override_dependencies({IGitHubReleaseGateway: gateway}):
        skip_res = RUNNER.invoke(
            app,
            [
                "publish",
                "--repository",
                "owner/repo",
                "--changelog",
                str(changelog),
            ],
        )
        fail_res = RUNNER.invoke(
            app,
            [
                "publish",
                "--repository",
                "owner/repo",
                "--changelog",
                str(changelog),
                "--fail-if-up-to-date",
            ],
        )

    assert skip_res.exit_code == 0
    assert "Already up to date" in skip_res.output
    assert fail_res.exit_code == 1
    assert "Error:" in fail_res.output


def test_cli_main_invokes_typer_app(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify cli main invokes typer app."""
    called = False

    def _fake_app() -> None:
        nonlocal called
        called = True

    monkeypatch.setattr(
        "github_auto_publish.presentation.cli.app",
        _fake_app,
    )
    main()

    assert called is True
