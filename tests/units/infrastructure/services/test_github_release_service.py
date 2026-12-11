from pathlib import Path
from unittest.mock import MagicMock

import httpx
import pytest

from github_auto_publish.domain import GitHubReleaseError
from github_auto_publish.infrastructure.services import GitHubReleaseService


def _mock_response(
    status_code: int,
    payload: object = None,
    text: str = "",
) -> MagicMock:
    resp = MagicMock(spec=httpx.Response)
    resp.status_code = status_code
    resp.text = text
    resp.json.return_value = payload
    return resp


def test_get_latest_release_tag_handles_success_404_and_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify get latest release tag handles success 404 and errors."""
    service = GitHubReleaseService(api_base_url="https://api.example.test/")

    monkeypatch.setattr(
        httpx,
        "get",
        lambda *a, **kw: _mock_response(200, {"tag_name": " v2.0.0 "}),
    )
    assert service.get_latest_release_tag("owner/repo", "secret") == "v2.0.0"

    monkeypatch.setattr(
        httpx,
        "get",
        lambda *a, **kw: _mock_response(404, {"message": "Not Found"}),
    )
    assert service.get_latest_release_tag("owner/repo", "") is None

    monkeypatch.setattr(
        httpx,
        "get",
        lambda *a, **kw: _mock_response(500, text="boom"),
    )
    with pytest.raises(GitHubReleaseError, match="HTTP 500"):
        service.get_latest_release_tag("owner/repo", "secret")

    monkeypatch.setattr(
        httpx,
        "get",
        lambda *a, **kw: _mock_response(200, {"tag_name": ""}),
    )
    with pytest.raises(GitHubReleaseError, match="invalid payload"):
        service.get_latest_release_tag("owner/repo", "secret")

    def _raise_http(*args: object, **kwargs: object) -> object:
        raise httpx.ConnectError("down")

    monkeypatch.setattr(httpx, "get", _raise_http)
    with pytest.raises(GitHubReleaseError, match="Failed to query"):
        service.get_latest_release_tag("owner/repo", "secret")


def test_create_release_handles_errors_and_asset_upload_failures(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify create release handles errors and asset upload failures."""
    asset = tmp_path / "artifact.bin"
    asset.write_bytes(b"binary")
    service = GitHubReleaseService(api_base_url="https://api.example.test")

    def _raise_post(*args: object, **kwargs: object) -> object:
        raise httpx.ReadTimeout("timeout")

    monkeypatch.setattr(httpx, "post", _raise_post)
    with pytest.raises(GitHubReleaseError, match="Failed to create"):
        service.create_release(
            "owner/repo", "tok", "v1.0.0", "v1.0.0", "notes", False, False, ()
        )

    monkeypatch.setattr(
        httpx, "post", lambda *a, **kw: _mock_response(422, text="exists")
    )
    with pytest.raises(GitHubReleaseError, match="HTTP 422"):
        service.create_release(
            "owner/repo", "tok", "v1.0.0", "v1.0.0", "notes", False, False, ()
        )

    monkeypatch.setattr(httpx, "post", lambda *a, **kw: _mock_response(201, {}))
    with pytest.raises(GitHubReleaseError, match="missing html_url"):
        service.create_release(
            "owner/repo", "tok", "v1.0.0", "v1.0.0", "notes", False, False, ()
        )

    monkeypatch.setattr(
        httpx,
        "post",
        lambda *a, **kw: _mock_response(201, {"html_url": "https://example.test/rel"}),
    )
    with pytest.raises(GitHubReleaseError, match="missing upload_url"):
        service.create_release(
            "owner/repo",
            "tok",
            "v1.0.0",
            "v1.0.0",
            "notes",
            False,
            False,
            (asset,),
        )

    calls = iter(
        [
            _mock_response(
                201,
                {
                    "html_url": "https://example.test/rel",
                    "upload_url": "https://uploads.example.test/1{?name}",
                },
            ),
            _mock_response(502, text="bad gateway"),
        ]
    )
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: next(calls))
    with pytest.raises(GitHubReleaseError, match="HTTP 502"):
        service.create_release(
            "owner/repo",
            "tok",
            "v1.0.0",
            "v1.0.0",
            "notes",
            False,
            False,
            (asset,),
        )

    def _create_ok_upload_err(*args: object, **kwargs: object) -> object:
        if "params" in kwargs:
            raise httpx.ConnectError("upload failed")
        return _mock_response(
            201,
            {
                "html_url": "https://example.test/rel",
                "upload_url": "https://uploads.example.test/1{?name}",
            },
        )

    monkeypatch.setattr(httpx, "post", _create_ok_upload_err)
    with pytest.raises(GitHubReleaseError, match="Failed to upload"):
        service.create_release(
            "owner/repo",
            "tok",
            "v1.0.0",
            "v1.0.0",
            "notes",
            False,
            False,
            (asset,),
        )
