"""
Defines which actions are available for a printer based on its current print state.

This is pure domain logic — no Telegram or UI dependency.
Other integrations (REST, future bots) should import from here.
"""

from forgewatch_core.shared.enums import PrintState

# (button label, callback action name)
_PRINTING: list[tuple[str, str]] = [
    ("⏸ Pause", "pause"),
    ("⏹ Cancel", "cancel_confirm"),
    ("📷 Snapshot", "snapshot"),
    ("🔄 Status", "status"),
]

_PAUSED: list[tuple[str, str]] = [
    ("▶ Resume", "resume"),
    ("⏹ Cancel", "cancel_confirm"),
    ("📷 Snapshot", "snapshot"),
    ("🔄 Status", "status"),
]

_DEFAULT: list[tuple[str, str]] = [
    ("📷 Snapshot", "snapshot"),
    ("🔄 Status", "status"),
]


def available_actions(print_state: "PrintState | str | None") -> list[tuple[str, str]]:
    """Return (label, action_name) pairs for the given print state."""
    if print_state == PrintState.PRINTING:
        return _PRINTING
    if print_state == PrintState.PAUSED:
        return _PAUSED
    return _DEFAULT
