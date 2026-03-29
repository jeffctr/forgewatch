"""Telegram user allowlist check."""

from telegram import Update


def is_allowed(update: Update, allowed_ids: list[int]) -> bool:
    """Return True if the message sender is in the allowlist."""
    if not allowed_ids:
        return True  # No allowlist configured — open access
    user = update.effective_user
    if user is None:
        return False
    return user.id in allowed_ids


def get_user_label(update: Update) -> str:
    user = update.effective_user
    if user is None:
        return "unknown"
    return user.username or str(user.id)
