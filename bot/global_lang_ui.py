"""
Módulo: bot/global_lang_ui.py
Selector exclusivo del Owner para fijar el Idioma Global base de EliteProx.
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.i18n import SUPPORTED_LANGUAGES, t


def render_global_language_card(active_global_lang: str) -> str:
    code = active_global_lang.strip().lower()
    return (
        "💠 <b>EliteProx</b> · <i>Idioma Global del Bot</i>\n\n"
        f"> <b>Idioma Base Global:</b> <code>{code.upper()}</code>\n"
        "> <b>Efecto:</b> Define el idioma base y fallback global de EliteProx.\n\n"
        "<i>Owner: DevStiv</i>"
    )


def global_language_keyboard(active_global_lang: str) -> InlineKeyboardMarkup:
    current = active_global_lang.strip().lower()
    buttons: list[InlineKeyboardButton] = []

    for code, label in SUPPORTED_LANGUAGES:
        text = f"✅ {label}" if current == code else label
        buttons.append(
            InlineKeyboardButton(text=text, callback_data=f"globallang:set:{code}")
        )

    rows: list[list[InlineKeyboardButton]] = []
    for idx in range(0, len(buttons), 2):
        rows.append(buttons[idx : idx + 2])

    rows.append(
        [InlineKeyboardButton(text=t(current, "btn_back"), callback_data="panel:home")]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)
