# Testing Guide

`github-auto-publish` maintains 100% line and branch coverage across `src/github_auto_publish/` with fast, deterministic unit and integration suites.

---

## Suite Structure
`tests/units/` and `tests/integration/` mirror `src/github_auto_publish/` directory by directory (`domain/`, `application/`, `infrastructure/`, `presentation/`). `local/precommit/check_test_layout.py` enforces this mapping on every commit.

- **`tests/units/`**: Pure unit tests for SemVer parsing, Keep a Changelog release-notes extraction, publish planning, AST architecture boundaries, `Mediator`, `DIContainer`, isolated handlers, adapters, facade, and CLI behavior.
- **`tests/integration/`**: End-to-end tests exercising real `CHANGELOG.md` files, real local HTTP servers simulating the GitHub Releases and Uploads REST APIs, real globbed asset uploads, real `GITHUB_OUTPUT` files, and Typer `CliRunner` invocations.

Do not add `@pytest.mark.integration` manually; `tests/conftest.py` attaches it automatically to every test under `tests/integration/`.

---

## Conventions
- Write plain module-level pytest functions using Arrange, Act, Assert structure (never `class Test...` containers).
- Do not write hand-written fake or stub classes; use real files, local HTTP servers, or `unittest.mock.MagicMock(spec=...)` via `override_dependencies` at application interfaces.
- Keep every test under `TEST_BUDGET_SECONDS` (`4`s default).
- Run the full gate locally with:

```bash
.venv/bin/pytest --cov --cov-report=term-missing --cov-fail-under=100 --enforce-test-budget
```
