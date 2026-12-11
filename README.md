<p align="center">
  <img src="docs/assets/social-preview.png" alt="github-auto-publish — Automated GitHub Releases from Keep a Changelog" width="100%" />
</p>

<h1 align="center">github-auto-publish</h1>

<p align="center">
  <strong>Automatically publish GitHub Releases, extracted changelog notes, and globbed build assets whenever <code>CHANGELOG.md</code> introduces a newer semantic version.</strong>
</p>

<p align="center">
  <a href="https://github.com/alirezatheh/github-auto-publish/actions/workflows/ci.yml">
    <img src="https://github.com/alirezatheh/github-auto-publish/actions/workflows/ci.yml/badge.svg" alt="CI" />
  </a>
  <a href="https://codecov.io/gh/alirezatheh/github-auto-publish">
    <img src="https://codecov.io/gh/alirezatheh/github-auto-publish/branch/main/graph/badge.svg" alt="Coverage" />
  </a>
  <a href="https://www.python.org/downloads/">
    <img src="https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13%20%7C%203.14-3776AB?logo=python&logoColor=white" alt="Python 3.11-3.14" />
  </a>
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/license-MIT-green.svg" alt="MIT License" />
  </a>
</p>

---

## Highlights
- **Zero-config Keep a Changelog parsing** — parses released SemVer headings (`## [x.y.z] - YYYY-MM-DD` or `## [x.y.z]`), extracts clean Markdown release notes without leaking footer reference links, and compares against the latest GitHub Release tag.
- **Direct GitHub Releases API & Asset Uploads** — creates releases and uploads glob-matched files directly via `httpx` with MIME-type detection, eliminating shell interpolation and `gh` CLI dependencies.
- **Idempotent & Safe by Default** — skips cleanly when the latest changelog version is already published (or fails fast with `fail-if-up-to-date: true`), installs inside `${RUNNER_TEMP}` to keep runner Python clean, and supports `dry-run`, `draft`, and `prerelease` modes.
- **Typed Python CLI & API** — structured with Clean Architecture, CQRS mediator, `inject` DI container, strict `mypy`, and 100% line and branch coverage.

---

## GitHub Action Usage
```yaml
name: Publish Release

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: write

jobs:
  github-publish:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.14"
      - uses: alirezatheh/github-auto-publish@v2
        id: release
        with:
          github-token: ${{ secrets.GITHUB_TOKEN }}
          files: |
            ./dist/*.whl
            ./dist/*.tar.gz
```

Pair with [auto-bump-versions](https://github.com/alirezatheh/auto-bump-versions) to stamp `CHANGELOG.md` and version files automatically before publishing.

### Action Inputs
| Input                | Required | Default        | Description                                                            |
|----------------------|----------|----------------|------------------------------------------------------------------------|
| `github-token`       | Yes      | —              | GitHub token with `contents: write` permission.                        |
| `files`              | No       | `""`           | Whitespace- or newline-separated asset file paths or glob patterns.    |
| `changelog-path`     | No       | `CHANGELOG.md` | Path to the Keep a Changelog file.                                     |
| `tag-prefix`         | No       | `v`            | Prefix prepended to the version to form the Git tag (for example `v`). |
| `draft`              | No       | `"false"`      | Create the release as a draft (`"true"` or `"false"`).                 |
| `prerelease`         | No       | `"false"`      | Mark the release as a prerelease (`"true"` or `"false"`).              |
| `dry-run`            | No       | `"false"`      | Compute plan and notes without calling GitHub's create-release API.    |
| `fail-if-up-to-date` | No       | `"false"`      | Exit non-zero if the latest changelog version is already published.    |

### Action Outputs
| Output           | Description                                                               |
|------------------|---------------------------------------------------------------------------|
| `version`        | Release tag name (for example `v2.0.0`) when a release is publishable.    |
| `should-publish` | `"true"` when the changelog version exceeds the latest GitHub Release.    |
| `release-url`    | HTML URL of the created GitHub Release (empty on dry-run or skipped run). |

---

## Local CLI & Python API
Install locally to inspect release plans, preview extracted notes, or publish from scripts:

```bash
pip install -e .

# Inspect whether CHANGELOG.md has an unpublished version
github-auto-publish plan --repository owner/repo --token "$GITHUB_TOKEN"

# Dry-run release creation and asset glob resolution
github-auto-publish publish --repository owner/repo --files "./dist/*" --dry-run
```

```python
from pathlib import Path
from github_auto_publish import plan_release, publish_release

plan = plan_release(
    repository="owner/repo",
    token="...",
    changelog_path=Path("CHANGELOG.md"),
)
if plan.should_publish:
    result = publish_release(
        repository="owner/repo",
        token="...",
        files="./dist/*.whl",
        dry_run=True,
    )
    print(result.tag_name, result.uploaded_assets)
```

---

## Documentation
- [Architecture](docs/architecture.md)
- [Testing Guide](docs/testing.md)
- [Contributing](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)
- [Security Policy](SECURITY.md)

---

## Acknowledgements
Inspired by [etils-actions/pypi-auto-publish](https://github.com/etils-actions/pypi-auto-publish) and [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
