"""
Módulo: bot/dual_views.py
Estética Tarjeta Ejecutiva / SaaS con separación estricta entre Usuario y Owner (DevStiv).
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.global_countries import format_country_badge
from bot.i18n import t
from bot.quantity_ui import format_quantity_label
from bot.scrape_limit_ui import format_scrape_limit_label
from services.state_manager import StateManager


def _format_protos_label(protocols: list[str]) -> str:
    cleaned = [p.upper() for p in protocols]
    if len(cleaned) >= 4:
        return "TODOS"
    return ", ".join(cleaned) if cleaned else "TODOS"


def render_owner_dashboard(
    *,
    lang: str,
    state_manager: StateManager,
    saved_count: int,
    best_latency_ms: int | None,
    user_export_limit: int | None,
    user_country: str,
    user_format: str,
    is_scanning: bool,
) -> str:
    st = state_manager.state
    best_str = f"{best_latency_ms} ms" if best_latency_ms is not None else "N/A"
    auto_str = (
        f"🟢 Activo (cada {st.auto_check_interval_minutes}m)"
        if st.auto_check_enabled
        else "🔴 Pausado"
    )
    scan_badge = " · 🔄 <b>Escaneando en 2do plano...</b>" if is_scanning else ""
    qty_str = format_quantity_label(user_export_limit)
    scrape_qty_str = format_scrape_limit_label(st.scrape_limit)
    scrape_country_str = format_country_badge(st.scrape_country)
    delivery_country_str = format_country_badge(user_country)

    return (
        f"💠 <b>EliteProx</b> · <i>{t(lang, 'owner_subtitle')}</i>{scan_badge}\n\n"
        f"> <b>Pool Guardado (MongoDB):</b> <code>{saved_count} proxies élite</code> (Mín: <code>{best_str}</code>)\n"
        f"> <b>Auto-Check:</b> <code>{auto_str}</code> · Purgados: <code>-{st.last_purged_count}</code>\n"
        f"> <b>Scraping (2do plano):</b> <code>{len(state_manager.get_active_sources())} fuentes</code> · País: <code>{scrape_country_str}</code> · Límite: <code>{scrape_qty_str}</code>\n"
        f"> <b>Entrega / Filtro:</b> <code>{qty_str}</code> · <code>{delivery_country_str}</code> · <code>{_format_protos_label(st.enabled_protocols)}</code> · Máx. <code>{st.max_latency_ms} ms</code> · <code>.{user_format.upper()}</code>\n"
        f"> <b>Idioma Global:</b> <code>{st.global_language.upper()}</code>\n\n"
        "<i>Owner: DevStiv</i>"
    )


def build_owner_keyboard(
    *,
    lang: str,
    state_manager: StateManager,
    user_export_limit: int | None,
    user_country: str,
    user_format: str,
) -> InlineKeyboardMarkup:
    st = state_manager.state
    qty_str = format_quantity_label(user_export_limit)
    scrape_qty_str = format_scrape_limit_label(st.scrape_limit)
    auto_label = "🔄 Auto: ON" if st.auto_check_enabled else "⏸️ Auto: OFF"

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=t(lang, "btn_scan"), callback_data="scan:run"),
            ],
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_download", qty=qty_str),
                    callback_data="pool:download",
                ),
                InlineKeyboardButton(
                    text=t(lang, "btn_purge"),
                    callback_data="pool:purge",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_scrape_country", country=st.scrape_country),
                    callback_data="country:scrape:menu",
                ),
                InlineKeyboardButton(
                    text=t(lang, "btn_scrape_qty", qty=scrape_qty_str),
                    callback_data="scrapelimit:menu",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_qty", qty=qty_str),
                    callback_data="qty:menu",
                ),
                InlineKeyboardButton(
                    text=t(lang, "btn_sources", count=len(state_manager.get_active_sources())),
                    callback_data="sources:menu",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_protocols"),
                    callback_data="proto:menu",
                ),
                InlineKeyboardButton(
                    text=t(lang, "btn_country", country=user_country),
                    callback_data="country:user:menu",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_latency", ms=st.max_latency_ms),
                    callback_data="latency:menu",
                ),
                InlineKeyboardButton(
                    text=t(lang, "btn_format", fmt=user_format.upper()),
                    callback_data="format:menu",
                ),
            ],
            [
                InlineKeyboardButton(text=auto_label, callback_data="autocheck:toggle"),
                InlineKeyboardButton(
                    text=t(lang, "btn_global_lang"),
                    callback_data="globallang:menu",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_lang", lang=lang.upper()),
                    callback_data="tr:menu",
                ),
            ],
        ]
    )


def render_user_dashboard(
    *,
    lang: str,
    saved_count: int,
    best_latency_ms: int | None,
    user_protocols: list[str],
    user_country: str,
    user_export_limit: int | None,
    user_format: str,
) -> str:
    best_str = f"{best_latency_ms} ms" if best_latency_ms is not None else "N/A"
    qty_str = format_quantity_label(user_export_limit)
    country_str = format_country_badge(user_country)

    return (
        "💠 <b>EliteProx</b>\n\n"
        f"> <b>Pool Disponible:</b> <code>{saved_count} proxies élite</code> verificados\n"
        f"> <b>Velocidad:</b> Desde <code>{best_str}</code> · <b>País:</b> <code>{country_str}</code>\n"
        f"> <b>Tu Selección:</b> <code>{qty_str} proxies</code> · <code>{_format_protos_label(user_protocols)}</code> · <code>.{user_format.upper()}</code>\n\n"
        "<i>Owner: DevStiv</i>"
    )


def build_user_keyboard(
    *,
    lang: str,
    user_country: str,
    user_export_limit: int | None,
    user_format: str,
) -> InlineKeyboardMarkup:
    qty_str = format_quantity_label(user_export_limit)

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_download", qty=qty_str),
                    callback_data="pool:download",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_qty", qty=qty_str),
                    callback_data="qty:menu",
                ),
                InlineKeyboardButton(
                    text=t(lang, "btn_country", country=user_country),
                    callback_data="country:user:menu",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_protocols"),
                    callback_data="proto:menu",
                ),
                InlineKeyboardButton(
                    text=t(lang, "btn_format", fmt=user_format.upper()),
                    callback_data="format:menu",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_lang", lang=lang.upper()),
                    callback_data="tr:menu",
                ),
                InlineKeyboardButton(
                    text=t(lang, "btn_owner"),
                    callback_data="owner:contact",
                ),
            ],
        ]
    )


def render_protocols_card(active_protocols: list[str], is_owner: bool) -> str:
    role_note = (
        "Configura los protocolos activos para el motor de scraping y verificación."
        if is_owner
        else "Elige los protocolos que quieres incluir en tu descarga."
    )
    return (
        "💠 <b>EliteProx</b> · <i>Selector de Protocolos</i>\n\n"
        f"> <b>Activos:</b> <code>{_format_protos_label(active_protocols)}</code>\n"
        f"> <b>Detalle:</b> {role_note}\n\n"
        "<i>Owner: DevStiv</i>"
    )


def build_protocols_keyboard(active_protocols: list[str]) -> InlineKeyboardMarkup:
    active = {p.lower() for p in active_protocols}

    def _pbtn(proto: str) -> InlineKeyboardButton:
        mark = "✅" if proto in active else "⬜"
        return InlineKeyboardButton(
            text=f"{mark} {proto.upper()}",
            callback_data=f"proto:toggle:{proto}",
        )

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_pbtn("http"), _pbtn("https")],
            [_pbtn("socks4"), _pbtn("socks5")],
            [
                InlineKeyboardButton(text="🌐 Solo HTTP/S", callback_data="proto:preset:http_all"),
                InlineKeyboardButton(text="🔗 Solo SOCKS", callback_data="proto:preset:socks_all"),
            ],
            [
                InlineKeyboardButton(text="🌍 Todos", callback_data="proto:preset:all"),
                InlineKeyboardButton(text="⬅️ Volver", callback_data="panel:home"),
            ],
        ]
    )


def render_formats_card(active_format: str) -> str:
    return (
        "💠 <b>EliteProx</b> · <i>Formato de Exportación</i>\n\n"
        f"> <b>Formato activo:</b> <code>.{active_format.upper()}</code>\n"
        "> <b>Soporte:</b> Cualquier extensión textual o comprimido (.ZIP).\n\n"
        "<i>Owner: DevStiv</i>"
    )


def build_formats_keyboard(active_format: str) -> InlineKeyboardMarkup:
    current = active_format.strip().lower().lstrip(".")
    presets = ("txt", "json", "csv", "yaml", "xml", "md", "html", "zip")

    btns = [
        InlineKeyboardButton(
            text=f"✅ .{ext.upper()}" if current == ext else f".{ext.upper()}",
            callback_data=f"format:set:{ext}",
        )
        for ext in presets
    ]

    rows: list[list[InlineKeyboardButton]] = []
    for idx in range(0, len(btns), 3):
        rows.append(btns[idx : idx + 3])

    rows.append(
        [
            InlineKeyboardButton(text="✍️ Otra Extensión", callback_data="format:custom"),
            InlineKeyboardButton(text="⬅️ Volver", callback_data="panel:home"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def render_latency_card(current_ms: int) -> str:
    return (
        "💠 <b>EliteProx</b> · <i>Latencia Máxima (Owner)</i>\n\n"
        f"> <b>Umbral actual:</b> <code>{current_ms} ms</code>\n"
        "> <b>Efecto:</b> Descarta automáticamente proxies más lentos que este límite.\n\n"
        "<i>Owner: DevStiv</i>"
    )


def build_latency_keyboard(current_ms: int) -> InlineKeyboardMarkup:
    presets = (150, 250, 400, 500, 800, 1200)
    btns = [
        InlineKeyboardButton(
            text=f"✅ {ms}ms" if current_ms == ms else f"{ms}ms",
            callback_data=f"latency:set:{ms}",
        )
        for ms in presets
    ]
    return InlineKeyboardMarkup(
        inline_keyboard=[
            btns[:3],
            btns[3:],
            [InlineKeyboardButton(text="⬅️ Volver", callback_data="panel:home")],
        ]
    )


def render_sources_card(state_manager: StateManager) -> str:
    active_count = len(state_manager.get_active_sources())
    extra_count = len(state_manager.state.extra_source_urls)
    return (
        "💠 <b>EliteProx</b> · <i>Fuentes Públicas (Owner)</i>\n\n"
        f"> <b>Fuentes activas:</b> <code>{active_count}</code>\n"
        f"> <b>URLs personalizadas:</b> <code>{extra_count}</code>\n"
        "> <b>Tip:</b> También puedes enviarme cualquier archivo o texto con <code>ip:puerto</code> directamente.\n\n"
        "<i>Owner: DevStiv</i>"
    )


def build_sources_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="➕ Añadir URL Pública", callback_data="sources:add_url"),
                InlineKeyboardButton(text="🗑️ Limpiar URLs Extra", callback_data="sources:clear_extra"),
            ],
            [
                InlineKeyboardButton(text="🔄 Reactivar Todas", callback_data="sources:reset_all"),
                InlineKeyboardButton(text="⬅️ Volver", callback_data="panel:home"),
            ],
        ]
    )


def render_owner_contact_card(owner_brand: str) -> str:
    return (
        "💠 <b>EliteProx</b> · <i>Soporte y Contacto</i>\n\n"
        f"> <b>Owner:</b> <code>{owner_brand}</code>\n"
        "> <b>Acceso:</b> Pulsa el botón inferior para contactar directamente al administrador.\n\n"
        "<i>Owner: DevStiv</i>"
    )


def build_owner_contact_keyboard(contact_url: str, owner_brand: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=f"💬 Abrir Chat con {owner_brand}", url=contact_url)],
            [InlineKeyboardButton(text="⬅️ Volver", callback_data="panel:home")],
        ]
    )
