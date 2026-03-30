"""Inline keyboard builders for Telegram confirmation flows."""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from forgewatch_core.domain.printers.actions import available_actions


def printer_action_keyboard(
    printer_id: str, print_state=None
) -> InlineKeyboardMarkup:
    """Build a context-aware action keyboard for a printer status message."""
    buttons = [
        InlineKeyboardButton(label, callback_data=f"{action}:{printer_id}")
        for label, action in available_actions(print_state)
    ]
    return InlineKeyboardMarkup([buttons])


def confirm_cancel_keyboard(printer_id: str) -> InlineKeyboardMarkup:
    """Confirmation step before cancelling a print."""
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "✅ Yes, cancel print", callback_data=f"cancel:{printer_id}"
                ),
                InlineKeyboardButton(
                    "❌ No, keep printing", callback_data=f"noop:{printer_id}"
                ),
            ]
        ]
    )
