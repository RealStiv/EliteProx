"""
Módulo: bot/scrape_limit_ui.py
Selector exclusivo del Owner para definir cuántos candidatos scrapear/verificar por escaneo.
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def format_scrape_limit_label(limit: int | None) -> str:
    return "TODOS" if limit is None else f"{limit:,}"


def scrape_limit_keyboard(current_limit: int | None) -> InlineKeyboardMarkup:
    def _btn(qty: int) -> InlineKeyboardButton:
        label = f"✅ {qty:,}" if current_limit == qty else f"{qty:,}"
        return InlineKeyboardButton(text=label, callback_data=f"scrapelimit:set:{qty}")

    all_label = "✅ ♾️ TODOS" if current_limit is None else "♾️ TODOS"

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_btn(500), _btn(1500), _btn(3000)],
            [
                _btn(5000),
                _btn(10000),
                InlineKeyboardButton(text=all_label, callback_data="scrapelimit:set:all"),
            ],
            [
                InlineKeyboardButton(
                    text="✍️ Escribir Cantidad Exacta",
                    callback_data="scrapelimit:custom",
                )
            ],
            [
                InlineKeyboardButton(text="🚀 Scrapear Ahora", callback_data="scan:run"),
                InlineKeyboardButton(text="⬅️ Volver", callback_data="panel:home"),
            ],
        ]
    )
