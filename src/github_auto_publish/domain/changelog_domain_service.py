import re

from github_auto_publish.domain.exceptions import ChangelogError, VersionError
from github_auto_publish.domain.models import (
    PublishPlan,
    ReleaseCandidate,
    SemanticVersion,
)

_RELEASE_HEADING_RE = re.compile(
    r"^##\s+\[(?P<version>[^\]]+)\](?:\s*-\s*(?P<date>\d{4}-\d{2}-\d{2}))?\s*$"
)
_REF_LINK_RE = re.compile(r"^\[[^\]]+\]:\s+\S+")


class ChangelogDomainService:
    """Pure Keep a Changelog parser and release planning domain service."""

    def extract_latest_release(self, markdown: str) -> ReleaseCandidate | None:
        """Extract the newest semantic release entry and its Markdown notes.

        Args:
            markdown: Full text of a Keep a Changelog document.

        Returns:
            ``ReleaseCandidate`` for the highest released version, or ``None``
            when no released version heading exists.

        Raises:
            ChangelogError: If a released heading contains an invalid version.
        """
        lines = markdown.splitlines()
        candidates: list[ReleaseCandidate] = []

        for idx, line in enumerate(lines):
            match = _RELEASE_HEADING_RE.match(line.strip())
            if match is None:
                continue
            raw_version = match.group("version").strip()
            if raw_version.lower() == "unreleased":
                continue
            try:
                version = SemanticVersion.parse(raw_version)
            except VersionError as exc:
                raise ChangelogError(
                    f"Malformed release heading version {raw_version!r} in changelog."
                ) from exc
            notes = self._slice_section_notes(lines, start=idx + 1)
            candidates.append(
                ReleaseCandidate(
                    version=version,
                    release_date=match.group("date"),
                    notes=notes,
                )
            )

        if not candidates:
            return None
        return max(candidates, key=lambda item: item.version)

    def build_plan(
        self,
        markdown: str,
        remote_tag: str | None,
        tag_prefix: str = "v",
    ) -> PublishPlan:
        """Compare changelog and remote release tags to build a publish plan.

        Args:
            markdown: Full text of the changelog document.
            remote_tag: Latest GitHub Release tag name, or ``None`` if none.
            tag_prefix: Prefix prepended to the version for the release tag.

        Returns:
            Computed ``PublishPlan``.
        """
        candidate = self.extract_latest_release(markdown)
        remote_version = (
            SemanticVersion.parse(remote_tag) if remote_tag is not None else None
        )
        if candidate is None:
            return PublishPlan(
                local_version=None,
                remote_version=remote_version,
                should_publish=False,
                tag_name="",
                notes="",
            )

        tag_name = f"{tag_prefix}{candidate.version}"
        should_publish = remote_version is None or candidate.version > remote_version
        return PublishPlan(
            local_version=candidate.version,
            remote_version=remote_version,
            should_publish=should_publish,
            tag_name=tag_name,
            notes=candidate.notes,
        )

    def _slice_section_notes(self, lines: list[str], start: int) -> str:
        body: list[str] = []
        for line in lines[start:]:
            stripped = line.strip()
            if stripped.startswith("## ") or _REF_LINK_RE.match(stripped):
                break
            body.append(line)
        return "\n".join(body).strip()
