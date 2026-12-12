import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import pytest
from typer.testing import CliRunner

from github_auto_publish.presentation.cli import app

RUNNER = CliRunner()


def _start_github_server(
    latest_tag: str | None,
) -> tuple[HTTPServer, str, dict[str, Any]]:
    recorded: dict[str, Any] = {"releases": [], "uploads": []}

    class _Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path.endswith("/releases/latest"):
                if latest_tag is None:
                    self.send_response(404)
                    self.end_headers()
                    self.wfile.write(b'{"message":"Not Found"}')
                    return
                body = json.dumps({"tag_name": latest_tag}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(body)
                return
            self.send_response(404)
            self.end_headers()

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(length)
            parsed = urlparse(self.path)
            if parsed.path.endswith("/releases"):
                payload = json.loads(raw_body.decode("utf-8"))
                recorded["releases"].append(
                    {
                        "auth": self.headers.get("Authorization"),
                        "payload": payload,
                    }
                )
                host = self.headers.get("Host")
                response = {
                    "html_url": (
                        "https://github.com/owner/repo/releases/tag/"
                        f"{payload['tag_name']}"
                    ),
                    "upload_url": f"http://{host}/uploads/1{{?name,label}}",
                }
                encoded = json.dumps(response).encode("utf-8")
                self.send_response(201)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(encoded)
                return

            if parsed.path == "/uploads/1":
                query = parse_qs(parsed.query)
                recorded["uploads"].append(
                    {
                        "name": query["name"][0],
                        "content_type": self.headers.get("Content-Type"),
                        "body": raw_body,
                    }
                )
                self.send_response(201)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"state":"uploaded"}')
                return

            self.send_response(404)
            self.end_headers()

        def log_message(self, format: str, *args: object) -> None:
            return

    server = HTTPServer(("127.0.0.1", 0), _Handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{port}", recorded


def test_end_to_end_cli_publish_creates_release_uploads_assets_and_outputs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify CLI publish creates a release, uploads assets, and outputs."""
    server, base_url, recorded = _start_github_server(latest_tag="v1.0.0")
    try:
        changelog = tmp_path / "CHANGELOG.md"
        changelog.write_text(
            "# Changelog\n\n"
            "## [2.0.0] - 2026-05-01\n\n"
            "### Added\n"
            "- Direct API asset uploads.\n\n"
            "## [1.0.0] - 2025-01-01\n\n"
            "### Added\n"
            "- Initial release.\n\n"
            "[2.0.0]: https://github.com/owner/repo/releases/tag/v2.0.0\n",
            encoding="utf-8",
        )
        dist = tmp_path / "dist"
        dist.mkdir()
        (dist / "pkg-2.0.0.zip").write_bytes(b"PK\x03\x04zipdata")
        (dist / "checksums.txt").write_text("abc123\n", encoding="utf-8")
        output_file = tmp_path / "github_output.txt"

        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv("GITHUB_API_URL", base_url)
        monkeypatch.setenv("GITHUB_OUTPUT", str(output_file))

        result = RUNNER.invoke(
            app,
            [
                "publish",
                "--repository",
                "owner/repo",
                "--token",
                "example-test-token",
                "--changelog",
                str(changelog),
                "--files",
                "./dist/*.zip\n./dist/*.txt",
                "--github-output",
            ],
        )

        assert result.exit_code == 0, result.output
        assert len(recorded["releases"]) == 1
        rel = recorded["releases"][0]
        assert rel["auth"] == "Bearer example-test-token"
        assert rel["payload"]["tag_name"] == "v2.0.0"
        assert rel["payload"]["body"] == "### Added\n- Direct API asset uploads."

        upload_names = [u["name"] for u in recorded["uploads"]]
        assert upload_names == ["pkg-2.0.0.zip", "checksums.txt"]
        assert recorded["uploads"][0]["body"] == b"PK\x03\x04zipdata"

        output_text = output_file.read_text(encoding="utf-8")
        assert "version=v2.0.0\n" in output_text
        assert "should-publish=true\n" in output_text
        assert (
            "release-url=https://github.com/owner/repo/releases/tag/v2.0.0\n"
            in output_text
        )
    finally:
        server.shutdown()
        server.server_close()


def test_end_to_end_cli_publish_first_release_when_github_returns_404(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify end to end cli publish first release when github returns 404."""
    server, base_url, recorded = _start_github_server(latest_tag=None)
    try:
        changelog = tmp_path / "CHANGELOG.md"
        changelog.write_text(
            "## [1.0.0] - 2026-05-01\n\n### Added\n- First release.\n",
            encoding="utf-8",
        )
        monkeypatch.setenv("GITHUB_API_URL", base_url)

        result = RUNNER.invoke(
            app,
            [
                "publish",
                "--repository",
                "owner/repo",
                "--changelog",
                str(changelog),
            ],
        )

        assert result.exit_code == 0, result.output
        assert len(recorded["releases"]) == 1
        assert recorded["releases"][0]["payload"]["tag_name"] == "v1.0.0"
    finally:
        server.shutdown()
        server.server_close()
