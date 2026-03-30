"""Tests for domain-level printer action availability logic."""

from forgewatch_core.domain.printers.actions import available_actions
from forgewatch_core.shared.enums import PrintState


def _action_names(print_state) -> list[str]:
    return [action for _, action in available_actions(print_state)]


def _labels(print_state) -> list[str]:
    return [label for label, _ in available_actions(print_state)]


def test_printing_actions_are_pause_cancel_snapshot_status() -> None:
    names = _action_names(PrintState.PRINTING)
    assert names == ["pause", "cancel_confirm", "snapshot", "status"]


def test_paused_actions_are_resume_cancel_snapshot_status() -> None:
    names = _action_names(PrintState.PAUSED)
    assert names == ["resume", "cancel_confirm", "snapshot", "status"]


def test_standby_actions_are_snapshot_and_status() -> None:
    assert _action_names(PrintState.STANDBY) == ["snapshot", "status"]


def test_none_state_actions_are_snapshot_and_status() -> None:
    assert _action_names(None) == ["snapshot", "status"]


def test_printing_has_no_resume() -> None:
    assert "resume" not in _action_names(PrintState.PRINTING)


def test_paused_has_no_pause() -> None:
    assert "pause" not in _action_names(PrintState.PAUSED)


def test_printing_labels_include_pause_emoji() -> None:
    assert any("Pause" in lbl for lbl in _labels(PrintState.PRINTING))


def test_paused_labels_include_resume_emoji() -> None:
    assert any("Resume" in lbl for lbl in _labels(PrintState.PAUSED))
