import pytest

from github_auto_publish.domain import (
    ChangelogDomainService,
    ChangelogError,
    SemanticVersion,
    VersionError,
)


def test_semantic_version_parses_plain_and_prefixed_strings() -> None:
    """Verify semantic version parses plain and prefixed strings."""
    assert SemanticVersion.parse("1.2.3") == SemanticVersion(1, 2, 3)
    assert SemanticVersion.parse("v2.0.10") == SemanticVersion(2, 0, 10)
    assert str(SemanticVersion(1, 4, 0)) == "1.4.0"


@pytest.mark.parametrize("raw", ["", "1.2", "01.2.3", "v1.2.3-rc1", "abc"])
def test_semantic_version_rejects_invalid_strings(raw: str) -> None:
    """Verify semantic version rejects invalid strings."""
    with pytest.raises(VersionError):
        SemanticVersion.parse(raw)


def test_extract_latest_release_picks_highest_version_and_strips_links() -> None:
    """Verify extract latest release picks highest version and strips links."""
    markdown = """# Changelog

## [Unreleased]

### Added
- Pending work.

## [1.10.0] - 2026-05-01

### Added
- New asset uploader.

### Fixed
- Cleaned footer links.

## [1.2.0]

### Added
- Earlier release.

[unreleased]: https://example.com/compare/v1.10.0...HEAD
[1.10.0]: https://example.com/releases/tag/v1.10.0
"""
    service = ChangelogDomainService()

    candidate = service.extract_latest_release(markdown)

    assert candidate is not None
    assert candidate.version == SemanticVersion(1, 10, 0)
    assert candidate.release_date == "2026-05-01"
    assert "New asset uploader." in candidate.notes
    assert "Earlier release." not in candidate.notes
    assert "[unreleased]:" not in candidate.notes


def test_extract_latest_release_stops_before_footer_links_on_single_release() -> None:
    """Verify extract latest release stops before footer links on single."""
    markdown = """# Changelog

## [1.0.0] - 2026-01-01

### Added
- First release.

[1.0.0]: https://example.com/releases/tag/v1.0.0
"""
    service = ChangelogDomainService()

    candidate = service.extract_latest_release(markdown)

    assert candidate is not None
    assert candidate.notes == "### Added\n- First release."


def test_extract_latest_release_returns_none_when_only_unreleased() -> None:
    """Verify extract latest release returns none when only unreleased."""
    markdown = "# Changelog\n\n## [Unreleased]\n\n### Added\n- Draft.\n"
    service = ChangelogDomainService()

    assert service.extract_latest_release(markdown) is None


def test_extract_latest_release_rejects_malformed_version_heading() -> None:
    """Verify extract latest release rejects malformed version heading."""
    markdown = "# Changelog\n\n## [bad-ver] - 2026-01-01\n\n### Added\n- X.\n"
    service = ChangelogDomainService()

    with pytest.raises(ChangelogError, match="Malformed release heading"):
        service.extract_latest_release(markdown)


def test_build_plan_when_changelog_has_no_released_version() -> None:
    """Verify build plan when changelog has no released version."""
    service = ChangelogDomainService()

    plan = service.build_plan(
        markdown="# Changelog\n\n## [Unreleased]\n",
        remote_tag="v1.0.0",
    )

    assert plan.local_version is None
    assert plan.remote_version == SemanticVersion(1, 0, 0)
    assert plan.should_publish is False
    assert plan.tag_name == ""
    assert plan.notes == ""


def test_build_plan_detects_publishable_and_already_published_versions() -> None:
    """Verify build plan detects publishable and already published versions."""
    markdown = "## [2.0.0] - 2026-05-01\n\n### Added\n- V2 release.\n"
    service = ChangelogDomainService()

    fresh_plan = service.build_plan(markdown, remote_tag=None, tag_prefix="v")
    newer_plan = service.build_plan(markdown, remote_tag="v1.9.0", tag_prefix="rel-")
    equal_plan = service.build_plan(markdown, remote_tag="v2.0.0")

    assert fresh_plan.should_publish is True
    assert fresh_plan.tag_name == "v2.0.0"
    assert newer_plan.should_publish is True
    assert newer_plan.tag_name == "rel-2.0.0"
    assert equal_plan.should_publish is False
