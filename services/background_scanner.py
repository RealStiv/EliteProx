"""
Módulo: services/background_scanner.py
Ejecuta scraping + verificación en segundo plano sin congelar el bot en Render.
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

import asyncio
import time

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from core.checker import EliteProxyChecker
from core.filters import ProxyFilter, ProxyFilterCriteria
from core.models import ScanStats
from services.scraper_controller import ScrapingController
from storage.mongo_repo import MongoProxyRepository
from storage.redis_store import RedisRuntimeStore


class BackgroundScanRunner:
    """Lanza escaneos en segundo plano protegidos por lock en RedisLabs."""

    def __init__(
        self,
        *,
        bot: Bot,
        owner_id: int,
        scraper_controller: ScrapingController,
        checker: EliteProxyChecker,
        proxy_filter: ProxyFilter,
        mongo_repo: MongoProxyRepository,
        redis_store: RedisRuntimeStore,
    ) -> None:
        self.bot = bot
        self.owner_id = owner_id
        self.scraper_controller = scraper_controller
        self.checker = checker
        self.proxy_filter = proxy_filter
        self.mongo_repo = mongo_repo
        self.redis_store = redis_store
        self._active_task: asyncio.Task[None] | None = None

    @property
    def is_running(self) -> bool:
        return self._active_task is not None and not self._active_task.done()

    async def trigger_background_scan(
        self,
        *,
        chat_id: int,
        status_message_id: int,
        criteria: ProxyFilterCriteria,
        extra_texts: list[tuple[str, str]] | None = None,
    ) -> bool:
        """Adquiere lock en RedisLabs y arranca la tarea asíncrona sin bloquear."""
        if self.is_running:
            return False

        locked = await self.redis_store.acquire_scan_lock(ttl_seconds=360)
        if not locked:
            return False

        self._active_task = asyncio.create_task(
            self._run_worker(
                chat_id=chat_id,
                status_message_id=status_message_id,
                criteria=criteria,
                extra_texts=extra_texts,
            )
        )
        return True

    async def _safe_edit_progress(
        self,
        chat_id: int,
        message_id: int,
        text: str,
        reply_markup: InlineKeyboardMarkup | None = None,
    ) -> None:
        try:
            await self.bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id,
                text=text,
                parse_mode="HTML",
                reply_markup=reply_markup,
            )
        except TelegramRetryAfter as exc:
            await asyncio.sleep(float(exc.retry_after))
        except TelegramBadRequest:
            pass

    async def _run_worker(
        self,
        *,
        chat_id: int,
        status_message_id: int,
        criteria: ProxyFilterCriteria,
        extra_texts: list[tuple[str, str]] | None,
    ) -> None:
        started = time.perf_counter()
        stats = ScanStats(brand="EliteProx", watermark="DevStiv")
        last_ui_update = 0.0

        try:
            await self._safe_edit_progress(
                chat_id,
                status_message_id,
                (
                    "💠 <b>EliteProx</b> · <i>Segundo Plano Activo</i>\n\n"
                    "> <b>Fase 1/3:</b> Scrapeando fuentes públicas activas...\n"
                    f"> <b>País Objetivo:</b> <code>{criteria.country}</code>\n"
                    "> <b>Estado:</b> Interfaz libre para seguir operando.\n\n"
                    "<i>Owner: DevStiv</i>"
                ),
            )

            candidates, ok_src, fail_src = await self.scraper_controller.collect_candidates(
                extra_texts=extra_texts
            )
            stats.sources_ok = ok_src
            stats.sources_failed = fail_src
            stats.total_scraped = len(candidates)
            stats.total_checked = len(candidates)

            if not candidates:
                await self._safe_edit_progress(
                    chat_id,
                    status_message_id,
                    (
                        "💠 <b>EliteProx</b> · <i>Sin Candidatos</i>\n\n"
                        f"> <b>Fuentes OK:</b> <code>{ok_src}</code> · <b>País:</b> <code>{criteria.country}</code>\n"
                        "> <b>Resultado:</b> No se encontraron candidatos para los filtros actuales.\n\n"
                        "<i>Owner: DevStiv</i>"
                    ),
                    reply_markup=InlineKeyboardMarkup(
                        inline_keyboard=[
                            [InlineKeyboardButton(text="⬅️ Volver al Panel", callback_data="panel:home")]
                        ]
                    ),
                )
                return

            async def _on_check_progress(checked: int, total: int, alive_so_far: int) -> None:
                nonlocal last_ui_update
                now = time.monotonic()
                if now - last_ui_update < 3.5 and checked < total:
                    return
                last_ui_update = now
                pct = int((checked / max(1, total)) * 100)
                await self._safe_edit_progress(
                    chat_id,
                    status_message_id,
                    (
                        "💠 <b>EliteProx</b> · <i>Segundo Plano Activo</i>\n\n"
                        f"> <b>Fase 2/3:</b> Verificando <code>{checked:,}/{total:,}</code> ({pct}%)...\n"
                        f"> <b>Vivos detectados:</b> <code>{alive_so_far}</code> · Máx. <code>{criteria.max_latency_ms} ms</code>\n"
                        "> <b>Estado:</b> Bot 100% operativo.\n\n"
                        "<i>Owner: DevStiv</i>"
                    ),
                )

            alive_list = await self.checker.check_batch(
                candidates,
                on_progress=_on_check_progress,
            )
            stats.total_alive = len(alive_list)

            valid_elite = self.proxy_filter.apply(alive_list, criteria=criteria)
            stats.total_elite = len(valid_elite)

            await self._safe_edit_progress(
                chat_id,
                status_message_id,
                (
                    "💠 <b>EliteProx</b> · <i>Segundo Plano Activo</i>\n\n"
                    f"> <b>Fase 3/3:</b> Guardando <code>{len(valid_elite)}</code> proxies élite en MongoDB...\n\n"
                    "<i>Owner: DevStiv</i>"
                ),
            )

            await self.mongo_repo.upsert_working_proxies(valid_elite)
            total_saved = await self.mongo_repo.get_working_proxies()
            elapsed = round(time.perf_counter() - started, 1)

            best_ms = (
                f"{total_saved[0].latency_ms} ms"
                if total_saved and total_saved[0].latency_ms is not None
                else "N/A"
            )

            done_kb = InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text="📥 Descargar Lote",
                            callback_data="pool:download",
                        ),
                        InlineKeyboardButton(
                            text="⬅️ Panel Owner",
                            callback_data="panel:home",
                        ),
                    ]
                ]
            )

            await self._safe_edit_progress(
                chat_id,
                status_message_id,
                (
                    "💠 <b>EliteProx</b> · <i>Scraping Completado</i>\n\n"
                    f"> <b>Analizados:</b> <code>{stats.total_checked:,}</code> ({elapsed}s)\n"
                    f"> <b>Descartados:</b> <code>{stats.total_checked - stats.total_elite:,}</code>\n"
                    f"> <b>Nuevos válidos:</b> <code>+{stats.total_elite} ELITE</code>\n"
                    f"> <b>Total Guardados (MongoDB):</b> <code>{len(total_saved)}</code> (Mejor: <code>{best_ms}</code>)\n\n"
                    "<i>Owner: DevStiv</i>"
                ),
                reply_markup=done_kb,
            )
        except Exception as exc:
            await self._safe_edit_progress(
                chat_id,
                status_message_id,
                (
                    "💠 <b>EliteProx</b> · <i>Error en Segundo Plano</i>\n\n"
                    f"> <b>Detalle:</b> <code>{type(exc).__name__}: {exc}</code>\n\n"
                    "<i>Owner: DevStiv</i>"
                ),
                reply_markup=InlineKeyboardMarkup(
                    inline_keyboard=[
                        [InlineKeyboardButton(text="⬅️ Volver", callback_data="panel:home")]
                    ]
                ),
            )
        finally:
            await self.redis_store.release_scan_lock()
