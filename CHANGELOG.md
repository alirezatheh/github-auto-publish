# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [2.0.0] - 2026-12-12

### Changed
- Rebuilt package with Clean Architecture, CQRS mediator, `inject` DI container, and Typer CLI (`github-auto-publish`) targeting Python 3.11-3.14.
- Replaced private `keepachangelog` internals and shell `gh release create` invocation with a pure Keep a Changelog parser and direct `httpx` GitHub Releases API + asset upload gateway.
- Hardened `action.yaml` with an isolated `${RUNNER_TEMP}` virtual environment and step `env:` inputs to eliminate shell interpolation and token exposure in process arguments.

### Fixed
- Fixed `GITHUB_OUTPUT` writing to append directly to the file in `GITHUB_OUTPUT` instead of printing redirection syntax to stdout.
- Fixed release notes extraction to stop before footer reference links and support release headings with or without dates.
- Fixed non-zero exit handling on version validation failures and made repeat runs idempotent by default when the latest changelog version is already published.

### Added
- Added `changelog-path`, `tag-prefix`, `draft`, `prerelease`, `dry-run`, and `fail-if-up-to-date` inputs plus `version`, `should-publish`, and `release-url` outputs.
- Added full unit and integration test suites with 100% line and branch coverage, AST architecture boundary checks, and CI across Python 3.11-3.14.

## [1.0.0] - 2022-11-24

### Added
- Initial GitHub Action release publishing GitHub Releases from Keep a Changelog entries.

[unreleased]: https://github.com/alirezatheh/github-auto-publish/compare/v2.0.0...HEAD
[2.0.0]: https://github.com/alirezatheh/github-auto-publish/compare/v1.0.0...v2.0.0
[1.0.0]: https://github.com/alirezatheh/github-auto-publish/releases/tag/v1.0.0
