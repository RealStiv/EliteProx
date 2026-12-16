"""
Módulo: bot/translator_ui.py
Traductor interactivo con botones (Auto Telegram o idioma manual).
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.i18n import SUPPORTED_LANGUAGES, t


def render_translator_card(
    *,
    effective_lang: str,
    manual_lang: str | None,
    telegram_lang: str | None,
) -> str:
    mode_text = (
        f"⚡ Auto (Telegram: {(telegram_lang or effective_lang).upper()})"
        if manual_lang is None
        else f"🎛️ Manual ({manual_lang.upper()})"
    )
    return (
        "💠 <b>EliteProx</b> · <i>Traductor de Interfaz</i>\n\n"
        f"> <b>Modo actual:</b> <code>{mode_text}</code>\n"
        f"> <b>Idioma activo:</b> <code>{effective_lang.upper()}</code>\n\n"
        "<i>Owner: DevStiv</i>"
    )


def translator_keyboard(
    *,
    effective_lang: str,
    manual_lang: str | None,
) -> InlineKeyboardMarkup:
    auto_label = "⚡ ✅ Auto (Telegram)" if manual_lang is None else "⚡ Auto (Telegram)"
    rows: list[list[InlineKeyboardButton]] = [
        [InlineKeyboardButton(text=auto_label, callback_data="tr:auto")]
    ]

    lang_buttons: list[InlineKeyboardButton] = []
    for code, label in SUPPORTED_LANGUAGES:
        is_selected = manual_lang == code
        btn_text = f"✅ {label}" if is_selected else label
        lang_buttons.append(
            InlineKeyboardButton(text=btn_text, callback_data=f"tr:set:{code}")
        )

    for idx in range(0, len(lang_buttons), 2):
        rows.append(lang_buttons[idx : idx + 2])

    rows.append(
        [InlineKeyboardButton(text=t(effective_lang, "btn_back"), callback_data="panel:home")]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)
