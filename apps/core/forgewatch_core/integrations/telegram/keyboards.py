"""Inline keyboard builders for Telegram confirmation flows."""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup


def printer_action_keyboard(
    printer_id: str, show_cancel: bool = True
) -> InlineKeyboardMarkup:
    """Quick actions for a printer status message."""
    buttons = [
        InlineKeyboardButton("⏸ Pause", callback_data=f"pause:{printer_id}"),
        InlineKeyboardButton("▶ Resume", callback_data=f"resume:{printer_id}"),
    ]
    if show_cancel:
        buttons.append(
            InlineKeyboardButton(
                "⏹ Cancel", callback_data=f"cancel_confirm:{printer_id}"
            )
        )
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
