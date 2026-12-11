from pathlib import Path
from typing import Annotated

import typer

from github_auto_publish.domain import GitHubAutoPublishError
from github_auto_publish.presentation.facade import plan_release, publish_release

app = typer.Typer(
    name="github-auto-publish",
    help="Automate GitHub Releases from Keep a Changelog entries.",
    no_args_is_help=True,
)


@app.command("plan")
def plan_command(
    repository: Annotated[
        str,
        typer.Option(
            "--repository",
            envvar="GITHUB_REPOSITORY",
            help="Repository slug in owner/repo format.",
        ),
    ],
    token: Annotated[
        str | None,
        typer.Option(
            "--token",
            envvar="GITHUB_TOKEN",
            help="GitHub API token.",
        ),
    ] = None,
    changelog: Annotated[
        Path,
        typer.Option("--changelog", help="Path to CHANGELOG.md."),
    ] = Path("CHANGELOG.md"),
    tag_prefix: Annotated[
        str,
        typer.Option("--tag-prefix", help="Prefix prepended to release tags."),
    ] = "v",
    notes_output: Annotated[
        Path | None,
        typer.Option(
            "--notes-output",
            help="Optional file path where extracted release notes are saved.",
        ),
    ] = None,
    github_output: Annotated[
        bool,
        typer.Option(
            "--github-output",
            help="Write outputs to GITHUB_OUTPUT.",
        ),
    ] = False,
) -> None:
    """Inspect CHANGELOG.md against the latest GitHub Release."""
    try:
        plan = plan_release(
            repository=repository,
            token=token or "",
            changelog_path=changelog,
            tag_prefix=tag_prefix,
            write_github_output=github_output,
        )
    except GitHubAutoPublishError as exc:
        typer.secho(f"Error: {exc}", err=True, fg=typer.colors.RED)
        raise typer.Exit(code=1) from exc

    if notes_output is not None and plan.notes:
        notes_output.write_text(f"{plan.notes}\n", encoding="utf-8")

    typer.echo(f"version={plan.tag_name}")
    typer.echo(f"should-publish={'true' if plan.should_publish else 'false'}")


@app.command("publish")
def publish_command(
    repository: Annotated[
        str,
        typer.Option(
            "--repository",
            envvar="GITHUB_REPOSITORY",
            help="Repository slug in owner/repo format.",
        ),
    ],
    token: Annotated[
        str | None,
        typer.Option(
            "--token",
            envvar="GITHUB_TOKEN",
            help="GitHub API token.",
        ),
    ] = None,
    changelog: Annotated[
        Path,
        typer.Option("--changelog", help="Path to CHANGELOG.md."),
    ] = Path("CHANGELOG.md"),
    files: Annotated[
        str,
        typer.Option(
            "--files",
            help="Whitespace- or newline-separated asset globs.",
        ),
    ] = "",
    tag_prefix: Annotated[
        str,
        typer.Option("--tag-prefix", help="Prefix prepended to release tags."),
    ] = "v",
    draft: Annotated[
        bool,
        typer.Option("--draft", help="Create the release as a draft."),
    ] = False,
    prerelease: Annotated[
        bool,
        typer.Option("--prerelease", help="Mark the release as prerelease."),
    ] = False,
    dry_run: Annotated[
        bool,
        typer.Option(
            "--dry-run",
            help="Plan release and resolve assets without creating on GitHub.",
        ),
    ] = False,
    fail_if_up_to_date: Annotated[
        bool,
        typer.Option(
            "--fail-if-up-to-date",
            help="Exit non-zero if changelog is not ahead of GitHub.",
        ),
    ] = False,
    github_output: Annotated[
        bool,
        typer.Option(
            "--github-output",
            help="Write outputs to GITHUB_OUTPUT.",
        ),
    ] = False,
) -> None:
    """Publish a GitHub Release when CHANGELOG.md has a newer version."""
    try:
        result = publish_release(
            repository=repository,
            token=token or "",
            changelog_path=changelog,
            files=files,
            tag_prefix=tag_prefix,
            draft=draft,
            prerelease=prerelease,
            dry_run=dry_run,
            fail_if_up_to_date=fail_if_up_to_date,
            write_github_output=github_output,
        )
    except GitHubAutoPublishError as exc:
        typer.secho(f"Error: {exc}", err=True, fg=typer.colors.RED)
        raise typer.Exit(code=1) from exc

    if not result.should_publish:
        typer.echo("Already up to date; skipping GitHub Release creation.")
        return

    if result.dry_run:
        typer.echo(
            f"Dry run: would publish {result.tag_name} "
            f"with {len(result.uploaded_assets)} asset(s)."
        )
        return

    typer.echo(f"Published {result.tag_name}: {result.release_url}")


def main() -> None:
    """Entry point for the github-auto-publish CLI."""
    app()
