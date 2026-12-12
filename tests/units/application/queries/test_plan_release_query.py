from pathlib import Path
from unittest.mock import MagicMock

import pytest

from github_auto_publish.application.interfaces import (
    IGitHubReleaseGateway,
    IOutputWriter,
)
from github_auto_publish.application.queries import (
    PlanReleaseQuery,
    PlanReleaseQueryHandler,
)
from github_auto_publish.domain import (
    ChangelogDomainService,
    ChangelogError,
    SemanticVersion,
)


def test_plan_release_handler_raises_when_changelog_missing(
    tmp_path: Path,
) -> None:
    """Verify plan release handler raises when changelog missing."""
    gateway = MagicMock(spec=IGitHubReleaseGateway)
    output = MagicMock(spec=IOutputWriter)
    handler = PlanReleaseQueryHandler(
        changelog_service=ChangelogDomainService(),
        github_gateway=gateway,
        output_writer=output,
    )

    with pytest.raises(ChangelogError, match="not found"):
        handler.handle(
            PlanReleaseQuery(
                repository="owner/repo",
                token="tok",
                changelog_path=tmp_path / "missing.md",
            )
        )


def test_plan_release_handler_computes_plan_and_writes_outputs(
    tmp_path: Path,
) -> None:
    """Verify plan release handler computes plan and writes outputs."""
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text(
        "## [1.2.0] - 2026-05-01\n\n### Added\n- Feature.\n",
        encoding="utf-8",
    )
    gateway = MagicMock(spec=IGitHubReleaseGateway)
    gateway.get_latest_release_tag.return_value = "v1.1.0"
    output = MagicMock(spec=IOutputWriter)
    handler = PlanReleaseQueryHandler(
        changelog_service=ChangelogDomainService(),
        github_gateway=gateway,
        output_writer=output,
    )

    plan = handler.handle(
        PlanReleaseQuery(
            repository="owner/repo",
            token="tok",
            changelog_path=changelog,
            write_github_output=True,
        )
    )

    assert plan.should_publish is True
    assert plan.local_version == SemanticVersion(1, 2, 0)
    assert plan.tag_name == "v1.2.0"
    output.write_output.assert_any_call("version", "v1.2.0")
    output.write_output.assert_any_call("should-publish", "true")


def test_plan_release_handler_skips_output_when_disabled(
    tmp_path: Path,
) -> None:
    """Verify plan release handler skips output when disabled."""
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text(
        "## [1.0.0] - 2026-05-01\n\n### Added\n- Init.\n",
        encoding="utf-8",
    )
    gateway = MagicMock(spec=IGitHubReleaseGateway)
    gateway.get_latest_release_tag.return_value = "v1.0.0"
    output = MagicMock(spec=IOutputWriter)
    handler = PlanReleaseQueryHandler(
        changelog_service=ChangelogDomainService(),
        github_gateway=gateway,
        output_writer=output,
    )

    plan = handler.handle(
        PlanReleaseQuery(
            repository="owner/repo",
            token="tok",
            changelog_path=changelog,
            write_github_output=False,
        )
    )

    assert plan.should_publish is False
    output.write_output.assert_not_called()
