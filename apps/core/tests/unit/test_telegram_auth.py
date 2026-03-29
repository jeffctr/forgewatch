from types import SimpleNamespace

import pytest

from forgewatch_core.integrations.telegram.auth import is_allowed
from forgewatch_core.integrations.telegram.handlers import TelegramHandlers


class FakeMessage:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    async def reply_text(self, text: str, **kwargs) -> None:
        self.calls.append({"text": text, **kwargs})


def _make_update(user_id: int | None) -> SimpleNamespace:
    effective_user = None if user_id is None else SimpleNamespace(id=user_id, username=None)
    return SimpleNamespace(
        effective_user=effective_user,
        message=FakeMessage(),
        callback_query=None,
    )


def test_is_allowed_rejects_when_allowlist_is_empty() -> None:
    update = _make_update(123)

    assert is_allowed(update, []) is False


def test_is_allowed_accepts_matching_user_id() -> None:
    update = _make_update(123)

    assert is_allowed(update, [123]) is True


def test_is_allowed_rejects_non_matching_user_id() -> None:
    update = _make_update(456)

    assert is_allowed(update, [123]) is False


@pytest.mark.asyncio
async def test_cmd_help_ignores_messages_from_users_not_in_allowlist() -> None:
    update = _make_update(456)
    handlers = TelegramHandlers(
        allowed_ids=[123],
        state_store=SimpleNamespace(),
        command_service=SimpleNamespace(),
        db_engine=SimpleNamespace(),
    )

    await handlers.cmd_help(update, SimpleNamespace())

    assert update.message.calls == []


@pytest.mark.asyncio
async def test_cmd_help_ignores_messages_when_allowlist_is_empty() -> None:
    update = _make_update(123)
    handlers = TelegramHandlers(
        allowed_ids=[],
        state_store=SimpleNamespace(),
        command_service=SimpleNamespace(),
        db_engine=SimpleNamespace(),
    )

    await handlers.cmd_help(update, SimpleNamespace())

    assert update.message.calls == []
