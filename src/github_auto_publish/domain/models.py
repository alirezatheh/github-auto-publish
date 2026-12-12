import re
from dataclasses import dataclass
from pathlib import Path

from github_auto_publish.domain.exceptions import VersionError

_SEMVER_RE = re.compile(
    r"^[vV]?(?P<major>0|[1-9]\d*)\.(?P<minor>0|[1-9]\d*)\.(?P<patch>0|[1-9]\d*)$"
)


@dataclass(frozen=True, order=True)
class SemanticVersion:
    """Immutable semantic version (major.minor.patch)."""

    major: int
    minor: int
    patch: int

    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"

    @classmethod
    def parse(cls, raw: str) -> "SemanticVersion":
        """Parse a semantic version with optional leading 'v' prefix.

        Args:
            raw: Version string such as ``1.2.3`` or ``v1.2.3``.

        Returns:
            Parsed ``SemanticVersion``.

        Raises:
            VersionError: If the string is not valid ``major.minor.patch``.
        """
        match = _SEMVER_RE.match(raw.strip())
        if match is None:
            raise VersionError(f"Invalid semantic version: {raw!r}")
        return cls(
            major=int(match.group("major")),
            minor=int(match.group("minor")),
            patch=int(match.group("patch")),
        )


@dataclass(frozen=True)
class ReleaseCandidate:
    """Latest released entry extracted from a changelog."""

    version: SemanticVersion
    release_date: str | None
    notes: str


@dataclass(frozen=True)
class PublishPlan:
    """Decision and metadata computed before publishing a GitHub Release."""

    local_version: SemanticVersion | None
    remote_version: SemanticVersion | None
    should_publish: bool
    tag_name: str
    notes: str


@dataclass(frozen=True)
class PublishResult:
    """Outcome produced after executing a release publish command."""

    published: bool
    should_publish: bool
    tag_name: str
    release_url: str
    uploaded_assets: tuple[Path, ...]
    dry_run: bool
    notes: str
