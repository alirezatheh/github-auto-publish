from pathlib import Path
from unittest.mock import MagicMock

import inject

from github_auto_publish.application.interfaces import IGitHubReleaseGateway
from github_auto_publish.di import DIContainer, override_dependencies


def test_di_container_initializes_lazily_and_supports_overrides() -> None:
    """Verify di container initializes lazily and supports overrides."""
    mediator = DIContainer.get_mediator()
    assert mediator is DIContainer.get_mediator()

    fake_gateway = MagicMock(spec=IGitHubReleaseGateway)
    with override_dependencies({IGitHubReleaseGateway: fake_gateway}):
        assert inject.instance(IGitHubReleaseGateway) is fake_gateway

    assert DIContainer._initialized is False
    assert Path("src").name == "src"
