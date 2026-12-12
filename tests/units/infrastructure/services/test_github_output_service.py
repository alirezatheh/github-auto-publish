from pathlib import Path

import pytest

from github_auto_publish.infrastructure.services import GitHubOutputService


def test_output_service_writes_single_and_multiline_to_explicit_file(
    tmp_path: Path,
) -> None:
    """Verify output service writes single and multiline to explicit file."""
    out_file = tmp_path / "github_output.txt"
    service = GitHubOutputService(output_path=out_file)

    service.write_output("version", "v2.0.0")
    service.write_output("notes", "Line 1\nLine 2")

    content = out_file.read_text(encoding="utf-8")
    assert "version=v2.0.0\n" in content
    assert "notes<<GITHUB_AUTO_PUBLISH_EOF\nLine 1\nLine 2\n" in content


def test_output_service_uses_env_var_and_noops_when_unset(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify output service uses env var and noops when unset."""
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
    service = GitHubOutputService()
    service.write_output("version", "v1.0.0")

    out_file = tmp_path / "env_output.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(out_file))
    service.write_output("should-publish", "true")

    assert out_file.read_text(encoding="utf-8") == "should-publish=true\n"
