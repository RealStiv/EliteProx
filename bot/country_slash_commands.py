"""
Módulo: bot/country_slash_commands.py
Permite usar comandos directos de país como /mx, /us, /bo, /br o /all en EliteProx.
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

import re

from aiogram import Router
from aiogram.filters import BaseFilter
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message

from bot.global_countries import format_country_badge, resolve_country_input
from bot.user_protocol_store import UserPreferencesManager
from services.state_manager import StateManager

RESERVED_COMMANDS: frozenset[str] = frozenset(
    {
        "start",
        "help",
        "menu",
        "panel",
        "owner",
        "lang",
        "language",
        "pais",
        "country",
        "scan",
        "scrape",
        "purge",
        "download",
        "status",
    }
)

_COUNTRY_SLASH_RE = re.compile(r"^/([a-zA-Z]{2,5})(?:@\w+)?(?:\s+(.*))?$")


class CountrySlashFilter(BaseFilter):
    """Detecta comandos /xx (ej. /mx, /us, /bo) o /all / /todos."""

    async def __call__(self, message: Message) -> dict[str, str] | bool:
        if not message.text:
            return False

        match = _COUNTRY_SLASH_RE.match(message.text.strip())
        if not match:
            return False

        cmd = match.group(1).lower()
        if cmd in RESERVED_COMMANDS:
            return False

        if cmd in {"all", "todos"}:
            return {"resolved_country": "ALL"}

        if len(cmd) == 2:
            resolved = resolve_country_input(cmd)
            if resolved and resolved != "ALL":
                return {"resolved_country": resolved}

        return False


country_slash_router = Router(name="country_slash_commands")


@country_slash_router.message(CountrySlashFilter())
async def handle_country_slash_command(
    message: Message,
    resolved_country: str,
    owner_id: int,
    user_prefs: UserPreferencesManager,
    state_manager: StateManager,
) -> None:
    """Aplica el país del comando /xx al Owner (scraping + descarga) o al Usuario (descarga)."""
    user_id = message.from_user.id if message.from_user else 0
    is_owner = user_id == owner_id

    if is_owner:
        state_manager.state.scrape_country = resolved_country
        state_manager.save()
        await user_prefs.set_country(user_id, resolved_country)
        scope_label = "Scraping & Entrega (Owner)"
    else:
        await user_prefs.set_country(user_id, resolved_country)
        scope_label = "Descarga (Usuario)"

    badge = format_country_badge(resolved_country)
    await message.answer(
        "💠 <b>EliteProx</b> · <i>País Actualizado</i>\n\n"
        f"> <b>Modo:</b> <code>{scope_label}</code>\n"
        f"> <b>País activo:</b> <code>{badge}</code>\n\n"
        "<i>Owner: DevStiv</i>",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="📥 Descargar Ahora", callback_data="pool:download"),
                    InlineKeyboardButton(text="⬅️ Panel", callback_data="panel:home"),
                ]
            ]
        ),
    )
