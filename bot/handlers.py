"""
Módulo: bot/handlers.py
Conecta todos los comandos, vistas duales (Usuario vs Owner DevStiv), scraping en 2do plano,
purga de muertos, cantidades, todos los países, protocolos, formatos, idioma global y traductor.
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

import logging

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from bot.dual_views import (
    build_formats_keyboard,
    build_latency_keyboard,
    build_owner_contact_keyboard,
    build_owner_keyboard,
    build_protocols_keyboard,
    build_sources_keyboard,
    build_user_keyboard,
    render_formats_card,
    render_latency_card,
    render_owner_contact_card,
    render_owner_dashboard,
    render_protocols_card,
    render_sources_card,
    render_user_dashboard,
)
from bot.global_countries import (
    build_world_country_keyboard,
    format_country_badge,
    resolve_country_input,
)
from bot.global_lang_ui import global_language_keyboard, render_global_language_card
from bot.i18n import resolve_effective_language, t
from bot.quantity_ui import export_quantity_keyboard, format_quantity_label
from bot.scrape_limit_ui import format_scrape_limit_label, scrape_limit_keyboard
from bot.translator_ui import render_translator_card, translator_keyboard
from bot.user_protocol_store import UserPreferencesManager
from config.settings import EliteProxSettings
from core.checker import EliteProxyChecker
from core.exporter import ProxyExporter
from core.filters import ProxyFilter, ProxyFilterCriteria
from core.models import ProxyCandidate, extract_candidates_from_any_text
from services.background_scanner import BackgroundScanRunner
from services.state_manager import StateManager
from storage.mongo_repo import MongoProxyRepository
from storage.redis_store import RedisRuntimeStore

logger = logging.getLogger("eliteprox.handlers")
router = Router(name="eliteprox_main_router")
exporter = ProxyExporter()


def _is_owner(user_id: int, settings: EliteProxSettings) -> bool:
    return user_id == settings.owner_id


def _resolve_user_lang(
    *,
    user_id: int,
    telegram_lang: str | None,
    user_prefs: UserPreferencesManager,
    state_manager: StateManager,
) -> str:
    rec = user_prefs.get(user_id)
    return resolve_effective_language(
        manual_user_lang=rec.manual_lang,
        telegram_lang_code=telegram_lang,
        global_bot_lang=state_manager.state.global_language,
    )


async def _render_home_payload(
    *,
    user_id: int,
    telegram_lang: str | None,
    settings: EliteProxSettings,
    mongo_repo: MongoProxyRepository,
    state_manager: StateManager,
    user_prefs: UserPreferencesManager,
    scan_runner: BackgroundScanRunner,
) -> tuple[str, InlineKeyboardMarkup]:
    lang = _resolve_user_lang(
        user_id=user_id,
        telegram_lang=telegram_lang,
        user_prefs=user_prefs,
        state_manager=state_manager,
    )
    saved = await mongo_repo.get_working_proxies()
    saved_count = len(saved)
    best_ms = saved[0].latency_ms if saved else None
    rec = user_prefs.get(user_id)

    if _is_owner(user_id, settings):
        text = render_owner_dashboard(
            lang=lang,
            state_manager=state_manager,
            saved_count=saved_count,
            best_latency_ms=best_ms,
            user_export_limit=rec.export_limit,
            user_country=rec.country,
            user_format=rec.export_format,
            is_scanning=scan_runner.is_running,
        )
        kb = build_owner_keyboard(
            lang=lang,
            state_manager=state_manager,
            user_export_limit=rec.export_limit,
            user_country=rec.country,
            user_format=rec.export_format,
        )
        return text, kb

    text = render_user_dashboard(
        lang=lang,
        saved_count=saved_count,
        best_latency_ms=best_ms,
        user_protocols=rec.protocols,
        user_country=rec.country,
        user_export_limit=rec.export_limit,
        user_format=rec.export_format,
    )
    kb = build_user_keyboard(
        lang=lang,
        user_country=rec.country,
        user_export_limit=rec.export_limit,
        user_format=rec.export_format,
    )
    return text, kb


async def _safe_edit(
    callback: CallbackQuery,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> None:
    if callback.message is None:
        return
    try:
        await callback.message.edit_text(
            text=text,
            parse_mode="HTML",
            reply_markup=reply_markup,
        )
    except TelegramBadRequest:
        pass


@router.message(Command("start", "menu", "panel", "help"))
async def cmd_start(
    message: Message,
    settings: EliteProxSettings,
    mongo_repo: MongoProxyRepository,
    redis_store: RedisRuntimeStore,
    state_manager: StateManager,
    user_prefs: UserPreferencesManager,
    scan_runner: BackgroundScanRunner,
) -> None:
    if message.from_user is None:
        return
    user_id = message.from_user.id
    await redis_store.clear_pending_input(user_id)
    text, kb = await _render_home_payload(
        user_id=user_id,
        telegram_lang=message.from_user.language_code,
        settings=settings,
        mongo_repo=mongo_repo,
        state_manager=state_manager,
        user_prefs=user_prefs,
        scan_runner=scan_runner,
    )
    await message.answer(text, parse_mode="HTML", reply_markup=kb)


@router.message(Command("pais", "country"))
async def cmd_country(
    message: Message,
    settings: EliteProxSettings,
    user_prefs: UserPreferencesManager,
    state_manager: StateManager,
) -> None:
    if message.from_user is None or not message.text:
        return
    user_id = message.from_user.id
    parts = message.text.strip().split(maxsplit=1)
    if len(parts) < 2:
        scope = "scrape" if _is_owner(user_id, settings) else "user"
        current = (
            state_manager.state.scrape_country
            if scope == "scrape"
            else user_prefs.get(user_id).country
        )
        await message.answer(
            "💠 <b>EliteProx</b> · <i>Selector Global de Países</i>\n\n"
            f"> <b>Filtro activo:</b> <code>{format_country_badge(current)}</code>\n"
            "> <b>Uso rápido:</b> Toca un país o envía <code>/mx</code>, <code>/us</code>, <code>/bo</code> o <code>/pais Brasil</code>.\n\n"
            "<i>Owner: DevStiv</i>",
            parse_mode="HTML",
            reply_markup=build_world_country_keyboard(active_code=current, page=0, scope=scope),
        )
        return

    resolved = resolve_country_input(parts[1])
    if not resolved:
        await message.answer(
            "⚠️ País no reconocido. Envía un código ISO de 2 letras (ej. <code>MX</code>, <code>US</code>, <code>BO</code>) o el nombre del país.",
            parse_mode="HTML",
        )
        return

    if _is_owner(user_id, settings):
        state_manager.state.scrape_country = resolved
        state_manager.save()
    await user_prefs.set_country(user_id, resolved)

    await message.answer(
        "💠 <b>EliteProx</b> · <i>País Actualizado</i>\n\n"
        f"> <b>País seleccionado:</b> <code>{format_country_badge(resolved)}</code>\n\n"
        "<i>Owner: DevStiv</i>",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="📥 Descargar", callback_data="pool:download"),
                    InlineKeyboardButton(text="⬅️ Panel", callback_data="panel:home"),
                ]
            ]
        ),
    )


@router.callback_query(F.data == "noop")
async def cb_noop(callback: CallbackQuery) -> None:
    await callback.answer()


@router.callback_query(F.data == "panel:home")
async def cb_panel_home(
    callback: CallbackQuery,
    settings: EliteProxSettings,
    mongo_repo: MongoProxyRepository,
    redis_store: RedisRuntimeStore,
    state_manager: StateManager,
    user_prefs: UserPreferencesManager,
    scan_runner: BackgroundScanRunner,
) -> None:
    user_id = callback.from_user.id
    await redis_store.clear_pending_input(user_id)
    text, kb = await _render_home_payload(
        user_id=user_id,
        telegram_lang=callback.from_user.language_code,
        settings=settings,
        mongo_repo=mongo_repo,
        state_manager=state_manager,
        user_prefs=user_prefs,
        scan_runner=scan_runner,
    )
    await _safe_edit(callback, text, kb)
    await callback.answer()


@router.callback_query(F.data == "owner:contact")
async def cb_owner_contact(callback: CallbackQuery, settings: EliteProxSettings) -> None:
    await _safe_edit(
        callback,
        render_owner_contact_card(settings.owner_brand),
        build_owner_contact_keyboard(settings.owner_contact_url, settings.owner_brand),
    )
    await callback.answer()


@router.callback_query(F.data == "scan:run")
async def cb_scan_run(
    callback: CallbackQuery,
    settings: EliteProxSettings,
    state_manager: StateManager,
    user_prefs: UserPreferencesManager,
    scan_runner: BackgroundScanRunner,
) -> None:
    user_id = callback.from_user.id
    lang = _resolve_user_lang(
        user_id=user_id,
        telegram_lang=callback.from_user.language_code,
        user_prefs=user_prefs,
        state_manager=state_manager,
    )
    if not _is_owner(user_id, settings):
        await callback.answer(t(lang, "owner_only_alert"), show_alert=True)
        return

    if callback.message is None:
        await callback.answer()
        return

    st = state_manager.state
    criteria = ProxyFilterCriteria(
        require_elite=True,
        max_latency_ms=st.max_latency_ms,
        allowed_protocols=tuple(st.enabled_protocols),
        country=st.scrape_country,
        limit=None,
    )
    started = await scan_runner.trigger_background_scan(
        chat_id=callback.message.chat.id,
        status_message_id=callback.message.message_id,
        criteria=criteria,
    )
    if not started:
        await callback.answer("⏳ Ya hay un escaneo corriendo en segundo plano.", show_alert=True)
        return

    await callback.answer("🚀 Scraping iniciado en segundo plano")


@router.callback_query(F.data == "pool:purge")
async def cb_purge_dead(
    callback: CallbackQuery,
    settings: EliteProxSettings,
    mongo_repo: MongoProxyRepository,
    state_manager: StateManager,
    user_prefs: UserPreferencesManager,
    checker: EliteProxyChecker,
    proxy_filter: ProxyFilter,
) -> None:
    user_id = callback.from_user.id
    lang = _resolve_user_lang(
        user_id=user_id,
        telegram_lang=callback.from_user.language_code,
        user_prefs=user_prefs,
        state_manager=state_manager,
    )
    if not _is_owner(user_id, settings):
        await callback.answer(t(lang, "owner_only_alert"), show_alert=True)
        return

    saved = await mongo_repo.get_working_proxies()
    if not saved:
        await callback.answer("El pool en MongoDB ya está vacío.", show_alert=True)
        return

    await callback.answer("🧹 Verificando y purgando muertos...")
    await _safe_edit(
        callback,
        "💠 <b>EliteProx</b> · <i>Limpieza de Pool (MongoDB)</i>\n\n"
        f"> <b>Revisando:</b> <code>{len(saved)}</code> proxies guardados...\n\n"
        "<i>Owner: DevStiv</i>",
    )

    candidates = [
        ProxyCandidate(ip=p.ip, port=p.port, protocol=p.protocol, source="purge")
        for p in saved
    ]
    alive_now = await checker.check_batch(candidates)
    criteria = ProxyFilterCriteria(
        require_elite=True,
        max_latency_ms=state_manager.state.max_latency_ms,
        allowed_protocols=tuple(state_manager.state.enabled_protocols),
    )
    survivors = proxy_filter.apply(alive_now, criteria=criteria)

    survivor_keys = {(p.ip, p.port, p.protocol) for p in survivors}
    dead_keys = [
        (p.ip, p.port, p.protocol)
        for p in saved
        if (p.ip, p.port, p.protocol) not in survivor_keys
    ]

    await mongo_repo.upsert_working_proxies(survivors)
    removed = await mongo_repo.delete_dead_proxies(dead_keys)
    state_manager.state.last_purged_count = removed
    state_manager.save()

    await _safe_edit(
        callback,
        "💠 <b>EliteProx</b> · <i>Limpieza Completada</i>\n\n"
        f"> <b>Revisados:</b> <code>{len(saved)}</code>\n"
        f"> <b>Purgados (muertos / lentos):</b> <code>-{removed}</code>\n"
        f"> <b>Sobrevivientes activos:</b> <code>{len(survivors)} ELITE</code>\n\n"
        "<i>Owner: DevStiv</i>",
        InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="⬅️ Volver al Panel", callback_data="panel:home")]
            ]
        ),
    )


@router.callback_query(F.data == "scrapelimit:menu")
async def cb_scrape_limit_menu(
    callback: CallbackQuery,
    settings: EliteProxSettings,
    state_manager: StateManager,
) -> None:
    if not _is_owner(callback.from_user.id, settings):
        await callback.answer("⛔ Solo Owner (DevStiv).", show_alert=True)
        return
    current = state_manager.state.scrape_limit
    await _safe_edit(
        callback,
        "💠 <b>EliteProx</b> · <i>Cantidad de Scraping (Owner)</i>\n\n"
        f"> <b>Límite actual:</b> <code>{format_scrape_limit_label(current)} candidatos</code>\n"
        "> <b>Efecto:</b> Mezcla las fuentes activas y verifica hasta este límite.\n\n"
        "<i>Owner: DevStiv</i>",
        scrape_limit_keyboard(current),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("scrapelimit:set:"))
async def cb_scrape_limit_set(
    callback: CallbackQuery,
    settings: EliteProxSettings,
    state_manager: StateManager,
) -> None:
    if not _is_owner(callback.from_user.id, settings):
        await callback.answer("⛔ Solo Owner (DevStiv).", show_alert=True)
        return
    raw_val = callback.data.split(":")[-1]
    state_manager.state.scrape_limit = None if raw_val == "all" else int(raw_val)
    state_manager.save()
    await _safe_edit(
        callback,
        "💠 <b>EliteProx</b> · <i>Cantidad de Scraping (Owner)</i>\n\n"
        f"> <b>Límite actual:</b> <code>{format_scrape_limit_label(state_manager.state.scrape_limit)} candidatos</code>\n\n"
        "<i>Owner: DevStiv</i>",
        scrape_limit_keyboard(state_manager.state.scrape_limit),
    )
    await callback.answer("✅ Límite de scraping actualizado")


@router.callback_query(F.data == "scrapelimit:custom")
async def cb_scrape_limit_custom(
    callback: CallbackQuery,
    settings: EliteProxSettings,
    redis_store: RedisRuntimeStore,
) -> None:
    if not _is_owner(callback.from_user.id, settings):
        await callback.answer("⛔ Solo Owner (DevStiv).", show_alert=True)
        return
    await redis_store.set_pending_input(callback.from_user.id, "scrape_limit_custom")
    await _safe_edit(
        callback,
        "💠 <b>EliteProx</b> · <i>Cantidad Exacta de Scraping</i>\n\n"
        "> Escribe ahora el número de candidatos a verificar (ej. <code>2500</code>) o escribe <code>TODOS</code>.\n\n"
        "<i>Owner: DevStiv</i>",
        InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="⬅️ Cancelar", callback_data="panel:home")]]
        ),
    )
    await callback.answer()


@router.callback_query(F.data == "qty:menu")
async def cb_qty_menu(
    callback: CallbackQuery,
    mongo_repo: MongoProxyRepository,
    user_prefs: UserPreferencesManager,
) -> None:
    rec = user_prefs.get(callback.from_user.id)
    saved = await mongo_repo.get_working_proxies(protocols=rec.protocols, country=rec.country)
    await _safe_edit(
        callback,
        "💠 <b>EliteProx</b> · <i>Cantidad a Entregar</i>\n\n"
        f"> <b>Cantidad elegida:</b> <code>{format_quantity_label(rec.export_limit)}</code>\n"
        f"> <b>Disponibles con tu filtro:</b> <code>{len(saved)} proxies élite</code>\n\n"
        "<i>Owner: DevStiv</i>",
        export_quantity_keyboard(rec.export_limit),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("qty:set:"))
async def cb_qty_set(
    callback: CallbackQuery,
    mongo_repo: MongoProxyRepository,
    user_prefs: UserPreferencesManager,
) -> None:
    raw_val = callback.data.split(":")[-1]
    limit = None if raw_val == "all" else int(raw_val)
    await user_prefs.set_export_limit(callback.from_user.id, limit)
    rec = user_prefs.get(callback.from_user.id)
    saved = await mongo_repo.get_working_proxies(protocols=rec.protocols, country=rec.country)
    await _safe_edit(
        callback,
        "💠 <b>EliteProx</b> · <i>Cantidad a Entregar</i>\n\n"
        f"> <b>Cantidad elegida:</b> <code>{format_quantity_label(rec.export_limit)}</code>\n"
        f"> <b>Disponibles con tu filtro:</b> <code>{len(saved)} proxies élite</code>\n\n"
        "<i>Owner: DevStiv</i>",
        export_quantity_keyboard(rec.export_limit),
    )
    await callback.answer("✅ Cantidad actualizada")


@router.callback_query(F.data == "qty:custom")
async def cb_qty_custom(callback: CallbackQuery, redis_store: RedisRuntimeStore) -> None:
    await redis_store.set_pending_input(callback.from_user.id, "export_limit_custom")
    await _safe_edit(
        callback,
        "💠 <b>EliteProx</b> · <i>Cantidad Exacta a Entregar</i>\n\n"
        "> Envía el número exacto de proxies que deseas (ej. <code>75</code>) o escribe <code>TODOS</code>.\n\n"
        "<i>Owner: DevStiv</i>",
        InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="⬅️ Cancelar", callback_data="panel:home")]]
        ),
    )
    await callback.answer()


@router.callback_query(F.data.regexp(r"^country:(user|scrape):menu$"))
async def cb_country_menu(
    callback: CallbackQuery,
    settings: EliteProxSettings,
    state_manager: StateManager,
    user_prefs: UserPreferencesManager,
) -> None:
    scope = callback.data.split(":")[1]
    user_id = callback.from_user.id
    if scope == "scrape" and not _is_owner(user_id, settings):
        await callback.answer("⛔ Solo Owner (DevStiv).", show_alert=True)
        return

    current = (
        state_manager.state.scrape_country
        if scope == "scrape"
        else user_prefs.get(user_id).country
    )
    title = "País de Scraping (Owner)" if scope == "scrape" else "Selector Global de Países"
    await _safe_edit(
        callback,
        f"💠 <b>EliteProx</b> · <i>{title}</i>\n\n"
        f"> <b>Filtro activo:</b> <code>{format_country_badge(current)}</code>\n"
        "> <b>Tip:</b> Navega por páginas, toca <code>Stock Vivo</code> o envía <code>/mx</code>, <code>/us</code>, <code>/bo</code>.\n\n"
        "<i>Owner: DevStiv</i>",
        build_world_country_keyboard(active_code=current, page=0, scope=scope),
    )
    await callback.answer()


@router.callback_query(F.data.regexp(r"^country:(user|scrape):page:\d+$"))
async def cb_country_page(
    callback: CallbackQuery,
    settings: EliteProxSettings,
    state_manager: StateManager,
    user_prefs: UserPreferencesManager,
) -> None:
    parts = callback.data.split(":")
    scope = parts[1]
    page = int(parts[3])
    user_id = callback.from_user.id
    if scope == "scrape" and not _is_owner(user_id, settings):
        await callback.answer("⛔ Solo Owner (DevStiv).", show_alert=True)
        return

    current = (
        state_manager.state.scrape_country
        if scope == "scrape"
        else user_prefs.get(user_id).country
    )
    await _safe_edit(
        callback,
        "💠 <b>EliteProx</b> · <i>Selector Global de Países</i>\n\n"
        f"> <b>Filtro activo:</b> <code>{format_country_badge(current)}</code>\n\n"
        "<i>Owner: DevStiv</i>",
        build_world_country_keyboard(active_code=current, page=page, scope=scope),
    )
    await callback.answer()


@router.callback_query(F.data.regexp(r"^country:(user|scrape):set:[A-Z]{2,3}$"))
async def cb_country_set(
    callback: CallbackQuery,
    settings: EliteProxSettings,
    state_manager: StateManager,
    user_prefs: UserPreferencesManager,
) -> None:
    parts = callback.data.split(":")
    scope = parts[1]
    code = parts[3]
    user_id = callback.from_user.id

    if scope == "scrape":
        if not _is_owner(user_id, settings):
            await callback.answer("⛔ Solo Owner (DevStiv).", show_alert=True)
            return
        state_manager.state.scrape_country = code
        state_manager.save()
    else:
        await user_prefs.set_country(user_id, code)

    await _safe_edit(
        callback,
        "💠 <b>EliteProx</b> · <i>País Seleccionado</i>\n\n"
        f"> <b>Filtro activo:</b> <code>{format_country_badge(code)}</code>\n\n"
        "<i>Owner: DevStiv</i>",
        build_world_country_keyboard(active_code=code, page=0, scope=scope),
    )
    await callback.answer(f"✅ País: {code}")


@router.callback_query(F.data.regexp(r"^country:(user|scrape):live$"))
async def cb_country_live_stock(
    callback: CallbackQuery,
    mongo_repo: MongoProxyRepository,
) -> None:
    scope = callback.data.split(":")[1]
    stock = await mongo_repo.get_country_stock()
    if not stock:
        await callback.answer("Aún no hay países específicos en el pool.", show_alert=True)
        return

    rows: list[list[InlineKeyboardButton]] = [
        [InlineKeyboardButton(text="🌍 TODOS", callback_data=f"country:{scope}:set:ALL")]
    ]
    btns = [
        InlineKeyboardButton(
            text=f"{format_country_badge(cc)} ({cnt})",
            callback_data=f"country:{scope}:set:{cc}",
        )
        for cc, cnt in stock[:18]
    ]
    for idx in range(0, len(btns), 3):
        rows.append(btns[idx : idx + 3])
    rows.append([InlineKeyboardButton(text="⬅️ Volver", callback_data=f"country:{scope}:menu")])

    await _safe_edit(
        callback,
        "💠 <b>EliteProx</b> · <i>Países con Stock Vivo en MongoDB</i>\n\n"
        "> Toca cualquier país con proxies élite verificados ahora mismo:\n\n"
        "<i>Owner: DevStiv</i>",
        InlineKeyboardMarkup(inline_keyboard=rows),
    )
    await callback.answer()


@router.callback_query(F.data.regexp(r"^country:(user|scrape):custom$"))
async def cb_country_custom(
    callback: CallbackQuery,
    settings: EliteProxSettings,
    redis_store: RedisRuntimeStore,
) -> None:
    scope = callback.data.split(":")[1]
    user_id = callback.from_user.id
    if scope == "scrape" and not _is_owner(user_id, settings):
        await callback.answer("⛔ Solo Owner (DevStiv).", show_alert=True)
        return
    await redis_store.set_pending_input(user_id, f"country_custom:{scope}")
    await _safe_edit(
        callback,
        "💠 <b>EliteProx</b> · <i>Buscar País por Nombre o Código</i>\n\n"
        "> Escribe el código ISO (ej. <code>MX</code>, <code>US</code>, <code>BO</code>) o el nombre del país (ej. <code>México</code>, <code>Brasil</code>, <code>TODOS</code>).\n\n"
        "<i>Owner: DevStiv</i>",
        InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="⬅️ Cancelar", callback_data="panel:home")]]
        ),
    )
    await callback.answer()


@router.callback_query(F.data == "proto:menu")
async def cb_proto_menu(
    callback: CallbackQuery,
    settings: EliteProxSettings,
    state_manager: StateManager,
    user_prefs: UserPreferencesManager,
) -> None:
    user_id = callback.from_user.id
    owner = _is_owner(user_id, settings)
    protos = (
        state_manager.state.enabled_protocols
        if owner
        else user_prefs.get(user_id).protocols
    )
    await _safe_edit(
        callback,
        render_protocols_card(protos, is_owner=owner),
        build_protocols_keyboard(protos),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("proto:toggle:"))
async def cb_proto_toggle(
    callback: CallbackQuery,
    settings: EliteProxSettings,
    state_manager: StateManager,
    user_prefs: UserPreferencesManager,
) -> None:
    proto = callback.data.split(":")[-1]
    user_id = callback.from_user.id
    owner = _is_owner(user_id, settings)
    if owner:
        protos = state_manager.toggle_protocol(proto)
    else:
        protos = await user_prefs.toggle_protocol(user_id, proto)
    await _safe_edit(
        callback,
        render_protocols_card(protos, is_owner=owner),
        build_protocols_keyboard(protos),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("proto:preset:"))
async def cb_proto_preset(
    callback: CallbackQuery,
    settings: EliteProxSettings,
    state_manager: StateManager,
    user_prefs: UserPreferencesManager,
) -> None:
    preset = callback.data.split(":")[-1]
    user_id = callback.from_user.id
    owner = _is_owner(user_id, settings)
    if owner:
        if preset == "http_all":
            state_manager.state.enabled_protocols = ["http", "https"]
        elif preset == "socks_all":
            state_manager.state.enabled_protocols = ["socks4", "socks5"]
        else:
            state_manager.state.enabled_protocols = ["http", "https", "socks4", "socks5"]
        state_manager.save()
        protos = list(state_manager.state.enabled_protocols)
    else:
        protos = await user_prefs.apply_protocol_preset(user_id, preset)

    await _safe_edit(
        callback,
        render_protocols_card(protos, is_owner=owner),
        build_protocols_keyboard(protos),
    )
    await callback.answer()


@router.callback_query(F.data == "format:menu")
async def cb_format_menu(callback: CallbackQuery, user_prefs: UserPreferencesManager) -> None:
    rec = user_prefs.get(callback.from_user.id)
    await _safe_edit(
        callback,
        render_formats_card(rec.export_format),
        build_formats_keyboard(rec.export_format),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("format:set:"))
async def cb_format_set(callback: CallbackQuery, user_prefs: UserPreferencesManager) -> None:
    ext = callback.data.split(":")[-1]
    chosen = await user_prefs.set_export_format(callback.from_user.id, ext)
    await _safe_edit(
        callback,
        render_formats_card(chosen),
        build_formats_keyboard(chosen),
    )
    await callback.answer(f"✅ Formato .{chosen.upper()}")


@router.callback_query(F.data == "format:custom")
async def cb_format_custom(callback: CallbackQuery, redis_store: RedisRuntimeStore) -> None:
    await redis_store.set_pending_input(callback.from_user.id, "format_custom")
    await _safe_edit(
        callback,
        "💠 <b>EliteProx</b> · <i>Extensión Personalizada</i>\n\n"
        "> Escribe la extensión que deseas (ej. <code>list</code>, <code>conf</code>, <code>lst</code>, <code>tsv</code>).\n\n"
        "<i>Owner: DevStiv</i>",
        InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="⬅️ Cancelar", callback_data="panel:home")]]
        ),
    )
    await callback.answer()


@router.callback_query(F.data == "latency:menu")
async def cb_latency_menu(
    callback: CallbackQuery,
    settings: EliteProxSettings,
    state_manager: StateManager,
) -> None:
    if not _is_owner(callback.from_user.id, settings):
        await callback.answer("⛔ Solo Owner (DevStiv).", show_alert=True)
        return
    ms = state_manager.state.max_latency_ms
    await _safe_edit(callback, render_latency_card(ms), build_latency_keyboard(ms))
    await callback.answer()


@router.callback_query(F.data.startswith("latency:set:"))
async def cb_latency_set(
    callback: CallbackQuery,
    settings: EliteProxSettings,
    state_manager: StateManager,
) -> None:
    if not _is_owner(callback.from_user.id, settings):
        await callback.answer("⛔ Solo Owner (DevStiv).", show_alert=True)
        return
    ms = int(callback.data.split(":")[-1])
    state_manager.state.max_latency_ms = ms
    state_manager.save()
    await _safe_edit(callback, render_latency_card(ms), build_latency_keyboard(ms))
    await callback.answer(f"✅ Latencia máx: {ms}ms")


@router.callback_query(F.data == "autocheck:toggle")
async def cb_autocheck_toggle(
    callback: CallbackQuery,
    settings: EliteProxSettings,
    mongo_repo: MongoProxyRepository,
    redis_store: RedisRuntimeStore,
    state_manager: StateManager,
    user_prefs: UserPreferencesManager,
    scan_runner: BackgroundScanRunner,
) -> None:
    user_id = callback.from_user.id
    if not _is_owner(user_id, settings):
        await callback.answer("⛔ Solo Owner (DevStiv).", show_alert=True)
        return
    state_manager.state.auto_check_enabled = not state_manager.state.auto_check_enabled
    state_manager.save()
    text, kb = await _render_home_payload(
        user_id=user_id,
        telegram_lang=callback.from_user.language_code,
        settings=settings,
        mongo_repo=mongo_repo,
        state_manager=state_manager,
        user_prefs=user_prefs,
        scan_runner=scan_runner,
    )
    await _safe_edit(callback, text, kb)
    await callback.answer(
        "🟢 Auto-Check activado" if state_manager.state.auto_check_enabled else "🔴 Auto-Check pausado"
    )


@router.callback_query(F.data == "sources:menu")
async def cb_sources_menu(
    callback: CallbackQuery,
    settings: EliteProxSettings,
    state_manager: StateManager,
) -> None:
    if not _is_owner(callback.from_user.id, settings):
        await callback.answer("⛔ Solo Owner (DevStiv).", show_alert=True)
        return
    await _safe_edit(callback, render_sources_card(state_manager), build_sources_keyboard())
    await callback.answer()


@router.callback_query(F.data == "sources:add_url")
async def cb_sources_add_url(
    callback: CallbackQuery,
    settings: EliteProxSettings,
    redis_store: RedisRuntimeStore,
) -> None:
    if not _is_owner(callback.from_user.id, settings):
        await callback.answer("⛔ Solo Owner (DevStiv).", show_alert=True)
        return
    await redis_store.set_pending_input(callback.from_user.id, "add_source_url")
    await _safe_edit(
        callback,
        "💠 <b>EliteProx</b> · <i>Añadir Fuente Pública</i>\n\n"
        "> Envía la URL pública (<code>https://...</code>) con lista de proxies.\n\n"
        "<i>Owner: DevStiv</i>",
        InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="⬅️ Cancelar", callback_data="panel:home")]]
        ),
    )
    await callback.answer()


@router.callback_query(F.data == "sources:clear_extra")
async def cb_sources_clear_extra(
    callback: CallbackQuery,
    settings: EliteProxSettings,
    state_manager: StateManager,
) -> None:
    if not _is_owner(callback.from_user.id, settings):
        await callback.answer("⛔ Solo Owner (DevStiv).", show_alert=True)
        return
    state_manager.state.extra_source_urls.clear()
    state_manager.save()
    await _safe_edit(callback, render_sources_card(state_manager), build_sources_keyboard())
    await callback.answer("🗑️ URLs extra eliminadas")


@router.callback_query(F.data == "sources:reset_all")
async def cb_sources_reset_all(
    callback: CallbackQuery,
    settings: EliteProxSettings,
    state_manager: StateManager,
) -> None:
    if not _is_owner(callback.from_user.id, settings):
        await callback.answer("⛔ Solo Owner (DevStiv).", show_alert=True)
        return
    state_manager.state.disabled_source_ids.clear()
    state_manager.save()
    await _safe_edit(callback, render_sources_card(state_manager), build_sources_keyboard())
    await callback.answer("🔄 Fuentes base reactivadas")


@router.callback_query(F.data == "globallang:menu")
async def cb_global_lang_menu(
    callback: CallbackQuery,
    settings: EliteProxSettings,
    state_manager: StateManager,
) -> None:
    if not _is_owner(callback.from_user.id, settings):
        await callback.answer("⛔ Solo Owner (DevStiv).", show_alert=True)
        return
    gl = state_manager.state.global_language
    await _safe_edit(callback, render_global_language_card(gl), global_language_keyboard(gl))
    await callback.answer()


@router.callback_query(F.data.startswith("globallang:set:"))
async def cb_global_lang_set(
    callback: CallbackQuery,
    settings: EliteProxSettings,
    state_manager: StateManager,
) -> None:
    if not _is_owner(callback.from_user.id, settings):
        await callback.answer("⛔ Solo Owner (DevStiv).", show_alert=True)
        return
    code = callback.data.split(":")[-1]
    state_manager.state.global_language = code
    state_manager.save()
    await _safe_edit(callback, render_global_language_card(code), global_language_keyboard(code))
    await callback.answer(f"🌍 Idioma Global: {code.upper()}")


@router.callback_query(F.data == "tr:menu")
async def cb_translator_menu(
    callback: CallbackQuery,
    state_manager: StateManager,
    user_prefs: UserPreferencesManager,
) -> None:
    user_id = callback.from_user.id
    tg_lang = callback.from_user.language_code
    rec = user_prefs.get(user_id)
    eff = _resolve_user_lang(
        user_id=user_id,
        telegram_lang=tg_lang,
        user_prefs=user_prefs,
        state_manager=state_manager,
    )
    await _safe_edit(
        callback,
        render_translator_card(effective_lang=eff, manual_lang=rec.manual_lang, telegram_lang=tg_lang),
        translator_keyboard(effective_lang=eff, manual_lang=rec.manual_lang),
    )
    await callback.answer()


@router.callback_query(F.data == "tr:auto")
async def cb_translator_auto(
    callback: CallbackQuery,
    state_manager: StateManager,
    user_prefs: UserPreferencesManager,
) -> None:
    user_id = callback.from_user.id
    tg_lang = callback.from_user.language_code
    await user_prefs.set_manual_lang(user_id, None)
    eff = _resolve_user_lang(
        user_id=user_id,
        telegram_lang=tg_lang,
        user_prefs=user_prefs,
        state_manager=state_manager,
    )
    await _safe_edit(
        callback,
        render_translator_card(effective_lang=eff, manual_lang=None, telegram_lang=tg_lang),
        translator_keyboard(effective_lang=eff, manual_lang=None),
    )
    await callback.answer("⚡ Modo Auto Telegram")


@router.callback_query(F.data.startswith("tr:set:"))
async def cb_translator_set(
    callback: CallbackQuery,
    state_manager: StateManager,
    user_prefs: UserPreferencesManager,
) -> None:
    user_id = callback.from_user.id
    tg_lang = callback.from_user.language_code
    code = callback.data.split(":")[-1]
    await user_prefs.set_manual_lang(user_id, code)
    eff = _resolve_user_lang(
        user_id=user_id,
        telegram_lang=tg_lang,
        user_prefs=user_prefs,
        state_manager=state_manager,
    )
    await _safe_edit(
        callback,
        render_translator_card(effective_lang=eff, manual_lang=code, telegram_lang=tg_lang),
        translator_keyboard(effective_lang=eff, manual_lang=code),
    )
    await callback.answer(f"✅ Idioma: {code.upper()}")


async def _send_proxy_batch_document(
    *,
    chat_id: int,
    bot: Bot,
    user_id: int,
    ext_override: str | None,
    mongo_repo: MongoProxyRepository,
    state_manager: StateManager,
    user_prefs: UserPreferencesManager,
) -> bool:
    rec = user_prefs.get(user_id)
    chosen_ext = ext_override or rec.export_format
    proxies = await mongo_repo.get_working_proxies(
        protocols=rec.protocols,
        country=rec.country,
        max_latency_ms=state_manager.state.max_latency_ms,
        limit=rec.export_limit,
    )
    if not proxies:
        return False

    filename, data_bytes, _ = exporter.export(
        proxies,
        ext=chosen_ext,
        country=rec.country,
    )
    top5_lines = "\n".join(
        f"<code>{idx:02d}.</code> <code>{p.endpoint}</code> · <code>{p.latency_ms} ms</code> ({p.country})"
        for idx, p in enumerate(proxies[:5], start=1)
    )
    best_ms = f"{proxies[0].latency_ms} ms" if proxies[0].latency_ms is not None else "N/A"

    caption = (
        "💠 <b>EliteProx</b> · <i>Lote Élite Listo</i>\n\n"
        f"> <b>Entregados:</b> <code>{len(proxies)}</code>\n"
        f"> <b>País:</b> <code>{format_country_badge(rec.country)}</code> · <b>Formato:</b> <code>.{chosen_ext.upper()}</code>\n"
        f"> <b>Mejor Latencia:</b> <code>{best_ms}</code> · <b>Nivel:</b> <code>🛡️ ELITE</code>\n\n"
        f"<b>Top más rápidos:</b>\n{top5_lines}\n\n"
        "<i>Owner: DevStiv</i>"
    )

    quick_kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📁 .JSON", callback_data="pool:reexport:json"),
                InlineKeyboardButton(text="📊 .CSV", callback_data="pool:reexport:csv"),
                InlineKeyboardButton(text="📦 .ZIP", callback_data="pool:reexport:zip"),
            ],
            [InlineKeyboardButton(text="⬅️ Volver al Panel", callback_data="panel:home")],
        ]
    )

    doc = BufferedInputFile(data_bytes, filename=filename)
    await bot.send_document(
        chat_id=chat_id,
        document=doc,
        caption=caption,
        parse_mode="HTML",
        reply_markup=quick_kb,
    )
    return True


@router.callback_query(F.data == "pool:download")
async def cb_pool_download(
    callback: CallbackQuery,
    bot: Bot,
    mongo_repo: MongoProxyRepository,
    state_manager: StateManager,
    user_prefs: UserPreferencesManager,
) -> None:
    if callback.message is None:
        await callback.answer()
        return
    user_id = callback.from_user.id
    lang = _resolve_user_lang(
        user_id=user_id,
        telegram_lang=callback.from_user.language_code,
        user_prefs=user_prefs,
        state_manager=state_manager,
    )
    ok = await _send_proxy_batch_document(
        chat_id=callback.message.chat.id,
        bot=bot,
        user_id=user_id,
        ext_override=None,
        mongo_repo=mongo_repo,
        state_manager=state_manager,
        user_prefs=user_prefs,
    )
    if not ok:
        await callback.answer(t(lang, "empty_pool_alert"), show_alert=True)
        return
    await callback.answer("📥 Lote enviado")


@router.callback_query(F.data.startswith("pool:reexport:"))
async def cb_pool_reexport(
    callback: CallbackQuery,
    bot: Bot,
    mongo_repo: MongoProxyRepository,
    state_manager: StateManager,
    user_prefs: UserPreferencesManager,
) -> None:
    if callback.message is None:
        await callback.answer()
        return
    ext = callback.data.split(":")[-1]
    ok = await _send_proxy_batch_document(
        chat_id=callback.message.chat.id,
        bot=bot,
        user_id=callback.from_user.id,
        ext_override=ext,
        mongo_repo=mongo_repo,
        state_manager=state_manager,
        user_prefs=user_prefs,
    )
    if not ok:
        await callback.answer("⚠️ Sin proxies disponibles para reexportar.", show_alert=True)
        return
    await callback.answer(f"📁 Exportado en .{ext.upper()}")


@router.message(F.document)
async def handle_uploaded_proxy_file(
    message: Message,
    bot: Bot,
    settings: EliteProxSettings,
    state_manager: StateManager,
    scan_runner: BackgroundScanRunner,
) -> None:
    """Permite al Owner subir cualquier archivo con ip:puerto para verificarlo en 2do plano."""
    if message.from_user is None or message.document is None:
        return
    if not _is_owner(message.from_user.id, settings):
        await message.answer("⛔ Solo el Owner (DevStiv) puede cargar archivos al motor de verificación.")
        return

    file_info = await bot.get_file(message.document.file_id)
    if not file_info.file_path:
        return
    downloaded = await bot.download_file(file_info.file_path)
    raw_bytes = downloaded.read()
    raw_text = raw_bytes.decode("utf-8", errors="ignore")

    extracted = extract_candidates_from_any_text(raw_text, source_name="owner_upload")
    if not extracted:
        await message.answer("⚠️ No se encontraron proxies válidos (ip:puerto) dentro del archivo.")
        return

    status_msg = await message.answer(
        "💠 <b>EliteProx</b> · <i>Archivo Recibido</i>\n\n"
        f"> <b>Candidatos extraídos:</b> <code>{len(extracted)}</code>\n"
        "> <b>Acción:</b> Iniciando verificación en segundo plano...\n\n"
        "<i>Owner: DevStiv</i>",
        parse_mode="HTML",
    )

    st = state_manager.state
    criteria = ProxyFilterCriteria(
        require_elite=True,
        max_latency_ms=st.max_latency_ms,
        allowed_protocols=tuple(st.enabled_protocols),
        country=st.scrape_country,
    )
    started = await scan_runner.trigger_background_scan(
        chat_id=message.chat.id,
        status_message_id=status_msg.message_id,
        criteria=criteria,
        extra_texts=[("owner_upload", raw_text)],
    )
    if not started:
        await status_msg.edit_text("⏳ Ya hay un escaneo corriendo en segundo plano. Intenta al finalizar.")


@router.message(F.text)
async def handle_pending_text_input(
    message: Message,
    settings: EliteProxSettings,
    redis_store: RedisRuntimeStore,
    state_manager: StateManager,
    user_prefs: UserPreferencesManager,
) -> None:
    if message.from_user is None or not message.text:
        return
    user_id = message.from_user.id
    text_val = message.text.strip()
    pending = await redis_store.pop_pending_input(user_id)

    if pending == "scrape_limit_custom" and _is_owner(user_id, settings):
        if text_val.lower() in {"all", "todos"}:
            state_manager.state.scrape_limit = None
        elif text_val.isdigit() and int(text_val) > 0:
            state_manager.state.scrape_limit = int(text_val)
        else:
            await message.answer("⚠️ Envía un número entero positivo o <code>TODOS</code>.", parse_mode="HTML")
            return
        state_manager.save()
        await message.answer(
            f"✅ Cantidad de scraping fijada en: <code>{format_scrape_limit_label(state_manager.state.scrape_limit)}</code>",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[[InlineKeyboardButton(text="⬅️ Volver al Panel", callback_data="panel:home")]]
            ),
        )
        return

    if pending == "export_limit_custom":
        if text_val.lower() in {"all", "todos"}:
            await user_prefs.set_export_limit(user_id, None)
        elif text_val.isdigit() and int(text_val) > 0:
            await user_prefs.set_export_limit(user_id, int(text_val))
        else:
            await message.answer("⚠️ Envía un número entero positivo o <code>TODOS</code>.", parse_mode="HTML")
            return
        rec = user_prefs.get(user_id)
        await message.answer(
            f"✅ Cantidad de entrega fijada en: <code>{format_quantity_label(rec.export_limit)}</code>",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[[InlineKeyboardButton(text="⬅️ Volver al Panel", callback_data="panel:home")]]
            ),
        )
        return

    if pending and pending.startswith("country_custom:"):
        scope = pending.split(":")[1]
        resolved = resolve_country_input(text_val)
        if not resolved:
            await message.answer("⚠️ No reconocí ese país. Prueba con <code>MX</code>, <code>US</code>, <code>Brasil</code> o <code>TODOS</code>.", parse_mode="HTML")
            return
        if scope == "scrape" and _is_owner(user_id, settings):
            state_manager.state.scrape_country = resolved
            state_manager.save()
        else:
            await user_prefs.set_country(user_id, resolved)
        await message.answer(
            f"✅ País actualizado a: <code>{format_country_badge(resolved)}</code>",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[[InlineKeyboardButton(text="⬅️ Volver al Panel", callback_data="panel:home")]]
            ),
        )
        return

    if pending == "format_custom":
        chosen = await user_prefs.set_export_format(user_id, text_val)
        await message.answer(
            f"✅ Formato de salida actualizado a: <code>.{chosen.upper()}</code>",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[[InlineKeyboardButton(text="⬅️ Volver al Panel", callback_data="panel:home")]]
            ),
        )
        return

    if pending == "add_source_url" and _is_owner(user_id, settings):
        if not (text_val.startswith("http://") or text_val.startswith("https://")):
            await message.answer("⚠️ La URL debe comenzar con <code>http://</code> o <code>https://</code>.", parse_mode="HTML")
            return
        if text_val not in state_manager.state.extra_source_urls:
            state_manager.state.extra_source_urls.append(text_val)
            state_manager.save()
        await message.answer(
            "✅ Fuente pública añadida correctamente.",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[[InlineKeyboardButton(text="⬅️ Volver al Panel", callback_data="panel:home")]]
            ),
        )
        return
