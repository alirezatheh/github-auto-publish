from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import inject

from github_auto_publish.application.commands import (
    PublishReleaseCommand,
    PublishReleaseCommandHandler,
)
from github_auto_publish.application.interfaces import (
    IGitHubReleaseGateway,
    IOutputWriter,
)
from github_auto_publish.application.mediator import Mediator
from github_auto_publish.application.queries import (
    PlanReleaseQuery,
    PlanReleaseQueryHandler,
)
from github_auto_publish.domain import ChangelogDomainService
from github_auto_publish.infrastructure.services import (
    GitHubOutputService,
    GitHubReleaseService,
)


def register_handlers(mediator: Mediator) -> None:
    """Register all CQRS command and query handlers on the mediator.

    Args:
        mediator: Mediator instance to populate.
    """
    mediator.register_query(PlanReleaseQuery, PlanReleaseQueryHandler)
    mediator.register_command(
        PublishReleaseCommand,
        PublishReleaseCommandHandler,
    )


class DIContainer:
    """Application composition root managing inject bindings and overrides."""

    _initialized: bool = False
    _mediator: Mediator | None = None

    @classmethod
    def initialize(
        cls,
        overrides: dict[type[Any], Any] | None = None,
    ) -> None:
        """Configure the inject container with production bindings.

        Args:
            overrides: Optional mapping of interface types to instances.
        """
        mediator = Mediator()
        register_handlers(mediator)
        cls._mediator = mediator

        default_bindings: dict[type[Any], Any] = {
            Mediator: mediator,
            ChangelogDomainService: ChangelogDomainService(),
            IGitHubReleaseGateway: GitHubReleaseService(),
            IOutputWriter: GitHubOutputService(),
        }
        if overrides:
            default_bindings.update(overrides)

        def _configure(binder: inject.Binder) -> None:
            for interface, implementation in default_bindings.items():
                binder.bind(interface, implementation)

        inject.clear_and_configure(_configure)
        cls._initialized = True

    @classmethod
    def get_mediator(cls) -> Mediator:
        """Return the configured Mediator, initializing defaults if needed.

        Returns:
            Configured ``Mediator`` instance.
        """
        if not cls._initialized or cls._mediator is None:
            cls.initialize()
        return inject.instance(Mediator)

    @classmethod
    def reset(cls) -> None:
        """Clear all inject bindings and reset initialization state."""
        inject.clear()
        cls._initialized = False
        cls._mediator = None


@contextmanager
def override_dependencies(overrides: dict[type[Any], Any]) -> Iterator[None]:
    """Temporarily replace DI bindings inside a context block.

    Args:
        overrides: Mapping of abstract interfaces or classes to test doubles.

    Yields:
        Control while the overridden container is active.
    """
    DIContainer.initialize(overrides=overrides)
    try:
        yield
    finally:
        DIContainer.reset()
