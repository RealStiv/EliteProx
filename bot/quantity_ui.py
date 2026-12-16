"""
Módulo: bot/quantity_ui.py
Selector de cantidad de entrega (presets + entrada exacta) para Usuario y Owner.
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def format_quantity_label(limit: int | None) -> str:
    return "TODOS" if limit is None else f"{limit:,}"


def export_quantity_keyboard(current_limit: int | None) -> InlineKeyboardMarkup:
    def _btn(qty: int) -> InlineKeyboardButton:
        label = f"✅ {qty:,}" if current_limit == qty else f"{qty:,}"
        return InlineKeyboardButton(text=label, callback_data=f"qty:set:{qty}")

    all_label = "✅ ♾️ TODOS" if current_limit is None else "♾️ TODOS"

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_btn(10), _btn(25), _btn(50)],
            [
                _btn(100),
                _btn(250),
                InlineKeyboardButton(text=all_label, callback_data="qty:set:all"),
            ],
            [
                InlineKeyboardButton(
                    text="✍️ Escribir Cantidad Exacta",
                    callback_data="qty:custom",
                )
            ],
            [
                InlineKeyboardButton(text="📥 Descargar Ahora", callback_data="pool:download"),
                InlineKeyboardButton(text="⬅️ Volver", callback_data="panel:home"),
            ],
        ]
    )
