"""
Módulo: bot/global_countries.py
Soporte global para todos los países ISO-3166 mediante botones paginados, búsqueda o comandos.
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass

import pycountry
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

SPANISH_COUNTRY_ALIASES: dict[str, str] = {
    "estados unidos": "US",
    "eeuu": "US",
    "usa": "US",
    "reino unido": "GB",
    "inglaterra": "GB",
    "alemania": "DE",
    "francia": "FR",
    "espana": "ES",
    "brasil": "BR",
    "japon": "JP",
    "corea del sur": "KR",
    "paises bajos": "NL",
    "holanda": "NL",
    "suiza": "CH",
    "suecia": "SE",
    "rusia": "RU",
    "italia": "IT",
    "canada": "CA",
    "bolivia": "BO",
    "mexico": "MX",
    "argentina": "AR",
    "colombia": "CO",
    "chile": "CL",
    "peru": "PE",
    "ecuador": "EC",
    "venezuela": "VE",
    "paraguay": "PY",
    "uruguay": "UY",
    "panama": "PA",
    "costa rica": "CR",
    "republica dominicana": "DO",
    "india": "IN",
    "singapur": "SG",
    "australia": "AU",
    "polonia": "PL",
    "ucrania": "UA",
    "turquia": "TR",
}


@dataclass(frozen=True, slots=True)
class CountryEntry:
    code: str
    name: str
    flag: str


def iso_to_flag(code: str) -> str:
    cleaned = code.strip().upper()
    if cleaned == "ALL" or len(cleaned) != 2 or not cleaned.isalpha():
        return "🌍"
    return "".join(chr(127397 + ord(ch)) for ch in cleaned)


def format_country_badge(code: str) -> str:
    cleaned = (code or "ALL").strip().upper()
    if cleaned == "ALL":
        return "🌍 TODOS"
    return f"{iso_to_flag(cleaned)} {cleaned}"


def _strip_accents(text: str) -> str:
    normalized = unicodedata.normalize("NFD", text)
    return "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn").lower().strip()


def resolve_country_input(raw_input: str | None) -> str | None:
    """
    Convierte 'ALL', 'TODOS', código ISO ('MX', 'BO', 'US') o nombre ('México', 'Bolivia')
    en 'ALL' o código ISO-2 oficial.
    """
    if not raw_input:
        return None
    cleaned = _strip_accents(raw_input)
    if cleaned in {"all", "todos", "todo", "global", "world", "*"}:
        return "ALL"

    if cleaned in SPANISH_COUNTRY_ALIASES:
        return SPANISH_COUNTRY_ALIASES[cleaned]

    upper = raw_input.strip().upper()
    if len(upper) == 2 and upper.isalpha():
        country = pycountry.countries.get(alpha_2=upper)
        if country is not None:
            return country.alpha_2

    if len(upper) == 3 and upper.isalpha():
        country = pycountry.countries.get(alpha_3=upper)
        if country is not None:
            return country.alpha_2

    try:
        matches = pycountry.countries.search_fuzzy(raw_input.strip())
        if matches:
            return matches[0].alpha_2
    except LookupError:
        pass

    return None


def get_all_world_countries() -> list[CountryEntry]:
    entries: list[CountryEntry] = []
    for c in pycountry.countries:
        code = getattr(c, "alpha_2", None)
        name = getattr(c, "name", None)
        if code and name:
            entries.append(CountryEntry(code=code, name=name, flag=iso_to_flag(code)))
    entries.sort(key=lambda item: item.name)
    return entries


def build_world_country_keyboard(
    *,
    active_code: str = "ALL",
    page: int = 0,
    page_size: int = 8,
    scope: str = "user",
) -> InlineKeyboardMarkup:
    """Teclado paginado con TODOS + todos los países ISO + stock vivo + entrada manual."""
    all_countries = get_all_world_countries()
    total_pages = max(1, (len(all_countries) + page_size - 1) // page_size)
    safe_page = max(0, min(page, total_pages - 1))

    start = safe_page * page_size
    chunk = all_countries[start : start + page_size]
    active = active_code.strip().upper() or "ALL"

    all_label = "✅ 🌍 TODOS" if active == "ALL" else "🌍 TODOS"
    rows: list[list[InlineKeyboardButton]] = [
        [
            InlineKeyboardButton(
                text=all_label,
                callback_data=f"country:{scope}:set:ALL",
            ),
            InlineKeyboardButton(
                text="📊 Stock Vivo",
                callback_data=f"country:{scope}:live",
            ),
        ]
    ]

    for idx in range(0, len(chunk), 2):
        pair = chunk[idx : idx + 2]
        row_btns: list[InlineKeyboardButton] = []
        for item in pair:
            short_name = item.name[:13] + "…" if len(item.name) > 14 else item.name
            prefix = "✅ " if active == item.code else ""
            row_btns.append(
                InlineKeyboardButton(
                    text=f"{prefix}{item.flag} {item.code} · {short_name}",
                    callback_data=f"country:{scope}:set:{item.code}",
                )
            )
        rows.append(row_btns)

    prev_page = (safe_page - 1) % total_pages
    next_page = (safe_page + 1) % total_pages
    rows.append(
        [
            InlineKeyboardButton(
                text="◀️ Ant.",
                callback_data=f"country:{scope}:page:{prev_page}",
            ),
            InlineKeyboardButton(
                text=f"Pág. {safe_page + 1}/{total_pages}",
                callback_data="noop",
            ),
            InlineKeyboardButton(
                text="Sig. ▶️",
                callback_data=f"country:{scope}:page:{next_page}",
            ),
        ]
    )

    rows.append(
        [
            InlineKeyboardButton(
                text="✍️ Escribir País o Código",
                callback_data=f"country:{scope}:custom",
            ),
            InlineKeyboardButton(text="⬅️ Volver", callback_data="panel:home"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)
