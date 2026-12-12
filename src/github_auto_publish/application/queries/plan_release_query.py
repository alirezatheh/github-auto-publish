from dataclasses import dataclass
from pathlib import Path

import inject

from github_auto_publish.application.interfaces import (
    IGitHubReleaseGateway,
    IOutputWriter,
)
from github_auto_publish.application.mediator import Mediator, QueryHandler
from github_auto_publish.domain import (
    ChangelogDomainService,
    ChangelogError,
    PublishPlan,
)


@dataclass(frozen=True)
class PlanReleaseQuery:
    """Query computing whether the local changelog should be published."""

    repository: str
    token: str
    changelog_path: Path = Path("CHANGELOG.md")
    tag_prefix: str = "v"
    write_github_output: bool = False


@Mediator.register
class PlanReleaseQueryHandler(QueryHandler[PlanReleaseQuery, PublishPlan]):
    """Compare CHANGELOG.md with the latest GitHub Release."""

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

    def handle(self, query: PlanReleaseQuery) -> PublishPlan:
        """Compute the publish plan and optionally write GitHub outputs.

        Args:
            query: Release planning parameters.

        Returns:
            Computed ``PublishPlan``.

        Raises:
            ChangelogError: If the changelog file does not exist.
        """
        if not query.changelog_path.is_file():
            raise ChangelogError(f"Changelog file not found: {query.changelog_path}")
        markdown = query.changelog_path.read_text(encoding="utf-8")
        remote_tag = self._github_gateway.get_latest_release_tag(
            repository=query.repository,
            token=query.token,
        )
        plan = self._changelog_service.build_plan(
            markdown=markdown,
            remote_tag=remote_tag,
            tag_prefix=query.tag_prefix,
        )
        if query.write_github_output:
            self._output_writer.write_output("version", plan.tag_name)
            self._output_writer.write_output(
                "should-publish",
                "true" if plan.should_publish else "false",
            )
        return plan
