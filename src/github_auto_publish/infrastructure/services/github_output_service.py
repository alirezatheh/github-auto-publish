import os
from pathlib import Path

from github_auto_publish.application.interfaces import IOutputWriter


class GitHubOutputService(IOutputWriter):
    """Writes key-value pairs to the GitHub Actions GITHUB_OUTPUT file."""

    def __init__(self, output_path: Path | None = None) -> None:
        self._output_path = output_path

    def write_output(self, name: str, value: str) -> None:
        """Append a named output value to GITHUB_OUTPUT if configured.

        Args:
            name: Output variable name.
            value: Output string value (single-line or multiline).
        """
        target = self._resolve_target()
        if target is None:
            return
        if "\n" in value:
            delimiter = "GITHUB_AUTO_PUBLISH_EOF"
            entry = f"{name}<<{delimiter}\n{value}\n{delimiter}\n"
        else:
            entry = f"{name}={value}\n"
        with target.open("a", encoding="utf-8") as handle:
            handle.write(entry)

    def _resolve_target(self) -> Path | None:
        if self._output_path is not None:
            return self._output_path
        env_path = (os.getenv("GITHUB_OUTPUT") or "").strip()
        return Path(env_path) if env_path else None
