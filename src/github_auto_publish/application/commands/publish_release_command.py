import glob
from dataclasses import dataclass
from pathlib import Path

import inject

from github_auto_publish.application.interfaces import (
    IGitHubReleaseGateway,
    IOutputWriter,
)
from github_auto_publish.application.mediator import Command, CommandHandler
from github_auto_publish.domain import (
    AssetError,
    ChangelogDomainService,
    ChangelogError,
    PublishResult,
    VersionError,
)


@dataclass(frozen=True)
class PublishReleaseCommand(Command[PublishResult]):
    """Command to publish a GitHub Release with notes and globbed assets."""

    repository: str
    token: str
    changelog_path: Path = Path("CHANGELOG.md")
    files: str = ""
    tag_prefix: str = "v"
    draft: bool = False
    prerelease: bool = False
    dry_run: bool = False
    fail_if_up_to_date: bool = False
    write_github_output: bool = False
    working_dir: Path | None = None


class PublishReleaseCommandHandler(
    CommandHandler[PublishReleaseCommand, PublishResult]
):
    """Execute release planning, asset resolution, and GitHub publishing."""

    @inject.autoparams()
    def __init__(
        self,
        changelog_service: ChangelogDomainService,
        github_gateway: IGitHubReleaseGateway,
        output_writer: IOutputWriter,
    ) -> None:
        self._changelog_service = changelog_service
        self._github_gateway = github_gateway
        self._output_writer = output_writer

    def handle(self, command: PublishReleaseCommand) -> PublishResult:
        """Create a GitHub Release when changelog exceeds the latest release.

        Args:
            command: Release publishing configuration.

        Returns:
            ``PublishResult`` describing the outcome and uploaded assets.

        Raises:
            ChangelogError: If the changelog file is missing or invalid.
            VersionError: If ``fail_if_up_to_date`` is set and nothing is new.
            AssetError: If a configured asset glob matches no regular files.
        """
        if not command.changelog_path.is_file():
            raise ChangelogError(f"Changelog file not found: {command.changelog_path}")
        markdown = command.changelog_path.read_text(encoding="utf-8")
        remote_tag = self._github_gateway.get_latest_release_tag(
            repository=command.repository,
            token=command.token,
        )
        plan = self._changelog_service.build_plan(
            markdown=markdown,
            remote_tag=remote_tag,
            tag_prefix=command.tag_prefix,
        )

        if not plan.should_publish:
            if command.fail_if_up_to_date:
                raise VersionError(
                    "Local changelog version is not ahead of the latest "
                    f"GitHub Release (local={plan.local_version}, "
                    f"remote={plan.remote_version})."
                )
            self._emit_outputs(
                enabled=command.write_github_output,
                tag_name=plan.tag_name,
                should_publish=False,
                release_url="",
            )
            return PublishResult(
                published=False,
                should_publish=False,
                tag_name=plan.tag_name,
                release_url="",
                uploaded_assets=(),
                dry_run=command.dry_run,
                notes=plan.notes,
            )

        base_dir = (
            command.working_dir if command.working_dir is not None else Path.cwd()
        )
        assets = self._resolve_assets(command.files, base_dir=base_dir)
        release_url = ""
        published = False
        if not command.dry_run:
            release_url = self._github_gateway.create_release(
                repository=command.repository,
                token=command.token,
                tag_name=plan.tag_name,
                title=plan.tag_name,
                body=plan.notes,
                draft=command.draft,
                prerelease=command.prerelease,
                assets=assets,
            )
            published = True

        self._emit_outputs(
            enabled=command.write_github_output,
            tag_name=plan.tag_name,
            should_publish=True,
            release_url=release_url,
        )
        return PublishResult(
            published=published,
            should_publish=True,
            tag_name=plan.tag_name,
            release_url=release_url,
            uploaded_assets=assets,
            dry_run=command.dry_run,
            notes=plan.notes,
        )

    def _emit_outputs(
        self,
        *,
        enabled: bool,
        tag_name: str,
        should_publish: bool,
        release_url: str,
    ) -> None:
        if not enabled:
            return
        self._output_writer.write_output("version", tag_name)
        self._output_writer.write_output(
            "should-publish",
            "true" if should_publish else "false",
        )
        self._output_writer.write_output("release-url", release_url)

    def _resolve_assets(self, files: str, base_dir: Path) -> tuple[Path, ...]:
        patterns = [token.strip() for token in files.split() if token.strip()]
        if not patterns:
            return ()

        matched_paths: dict[Path, None] = {}
        for pattern in patterns:
            raw_pattern = (
                pattern if Path(pattern).is_absolute() else str(base_dir / pattern)
            )
            candidates = sorted(
                Path(item).resolve() for item in glob.glob(raw_pattern, recursive=True)
            )
            regular_files = [item for item in candidates if item.is_file()]
            if not regular_files:
                raise AssetError(f"Asset pattern {pattern!r} matched no files.")
            for file_path in regular_files:
                matched_paths[file_path] = None
        return tuple(matched_paths.keys())
