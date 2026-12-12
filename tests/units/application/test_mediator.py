import asyncio
from collections.abc import Generator
from dataclasses import dataclass
from typing import Any

import pytest

from github_auto_publish.application import mediator as mediator_module
from github_auto_publish.application.mediator import (
    CommandHandler,
    HandlerNotFoundError,
    InvalidHandlerError,
    InvalidRequestError,
    Mediator,
    QueryHandler,
    ensure_handlers_registered,
    register_handlers,
)


@dataclass(frozen=True)
class _SampleCommand:
    value: int


@dataclass(frozen=True)
class _SampleQuery:
    label: str


@dataclass(frozen=True)
class _UnknownRequest:
    pass


@pytest.fixture(autouse=True)
def _restore_handlers() -> Generator[None, None, None]:
    snapshot = dict(mediator_module.__handlers__)
    yield
    mediator_module.__handlers__.clear()
    mediator_module.__handlers__.update(snapshot)


def test_mediator_dispatches_registered_command_and_query() -> None:
    """Verify mediator dispatches registered command and query."""

    @Mediator.register
    class _SampleCommandHandler(CommandHandler[_SampleCommand, int]):
        def handle(self, request: _SampleCommand) -> int:
            return request.value * 2

    @Mediator.register
    class _DuplicateHandler(CommandHandler[_SampleCommand, int]):
        def handle(self, request: _SampleCommand) -> int:
            return 0

    @Mediator.register
    class _AsyncQueryHandler(QueryHandler[_SampleQuery, Any]):
        async def handle(self, request: _SampleQuery) -> str:
            return request.label.upper()

    assert Mediator.registered_handlers()[_SampleCommand] is _SampleCommandHandler
    assert _DuplicateHandler is not _SampleCommandHandler
    assert Mediator.send(_SampleCommand(value=21)) == 42
    assert asyncio.run(Mediator.send_async(_SampleCommand(value=21))) == 42
    assert asyncio.run(Mediator.send_async(_SampleQuery(label="ok"))) == "OK"
    with pytest.raises(InvalidHandlerError):
        Mediator.send(_SampleQuery(label="ok"))


def test_mediator_validation_and_builtin_registration() -> None:
    """Verify validation errors and built-in handler re-registration."""
    with pytest.raises(InvalidHandlerError):
        Mediator.register("not-a-class")  # type: ignore[type-var]

    class _MissingHandle:
        pass

    class _NonFuncHandle:
        handle = 123

    class _WrongArity:
        def handle(self) -> None:
            return None

    class _UntypedRequest:
        def handle(self, request: Any) -> None:
            del request

    for bad in (_MissingHandle, _NonFuncHandle, _WrongArity, _UntypedRequest):
        with pytest.raises(InvalidHandlerError):
            Mediator.register(bad)

    with pytest.raises(InvalidRequestError):
        Mediator.send(None)
    with pytest.raises(HandlerNotFoundError):
        Mediator.send(_UnknownRequest())

    mediator_module.__handlers__.clear()
    ensure_handlers_registered()
    assert len(Mediator.registered_handlers()) == 2
    register_handlers()
    ensure_handlers_registered()
    assert len(Mediator.registered_handlers()) == 2
