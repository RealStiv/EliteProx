"""
Módulo: main.py
Punto de entrada principal de EliteProx para Render + MongoDB + RedisLabs.
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

import asyncio
import logging

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand

from bot.country_slash_commands import country_slash_router
from bot.handlers import router as main_router
from bot.user_protocol_store import UserPreferencesManager
from config.settings import load_settings
from core.checker import EliteProxyChecker
from core.filters import ProxyFilter, ProxyFilterCriteria
from core.models import ProxyCandidate
from services.background_scanner import BackgroundScanRunner
from services.scraper_controller import ScrapingController
from services.state_manager import StateManager
from storage.mongo_repo import MongoProxyRepository
from storage.redis_store import RedisRuntimeStore


async def start_render_health_server(port: int) -> web.AppRunner:
    """Servidor HTTP ligero para healthchecks de Render."""
    app = web.Application()

    async def health_handler(_request: web.Request) -> web.Response:
        return web.json_response(
            {"status": "ok", "bot": "EliteProx", "owner": "DevStiv"}
        )

    app.router.add_get("/", health_handler)
    app.router.add_get("/health", health_handler)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host="0.0.0.0", port=port)
    await site.start()
    return runner


async def auto_check_worker(
    *,
    state_manager: StateManager,
    mongo_repo: MongoProxyRepository,
    checker: EliteProxyChecker,
    proxy_filter: ProxyFilter,
    logger: logging.Logger,
) -> None:
    """Verifica periódicamente los proxies vivos guardados en MongoDB y purga los muertos."""
    while True:
        interval_min = max(1, state_manager.state.auto_check_interval_minutes)
        await asyncio.sleep(interval_min * 60)

        if not state_manager.state.auto_check_enabled:
            continue

        try:
            saved = await mongo_repo.get_working_proxies()
            if not saved:
                continue

            candidates = [
                ProxyCandidate(
                    ip=p.ip,
                    port=p.port,
                    protocol=p.protocol,
                    source="mongodb_autocheck",
                )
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
            await state_manager.save_async()

            logger.info(
                "Auto-Check completado | Vivos: %s | Purgados: %s",
                len(survivors),
                removed,
            )
        except Exception as exc:
            logger.warning("Error transitorio en Auto-Check: %s", exc)


async def main() -> None:
    settings = load_settings()
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    logger = logging.getLogger("eliteprox")

    # 1. Conectar MongoDB y RedisLabs
    mongo_repo = MongoProxyRepository(
        mongo_uri=settings.mongo_uri,
        db_name=settings.mongo_db_name,
    )
    await mongo_repo.ensure_indexes()

    redis_store = RedisRuntimeStore(redis_url=settings.redis_url)
    await redis_store.client.ping()

    # 2. Restaurar estado persistente del Owner y preferencias de usuarios
    state_manager = StateManager(settings=settings, mongo_repo=mongo_repo)
    await state_manager.load_from_mongo()

    user_prefs = UserPreferencesManager(
        mongo_repo=mongo_repo,
        default_export_limit=settings.default_export_limit,
        default_export_format=settings.default_export_format,
    )
    await user_prefs.load_from_mongo()

    # 3. Inicializar motor de scraping, checker y filtro ELITE
    scraping_controller = ScrapingController(
        state_manager=state_manager,
        timeout_seconds=settings.scrape_timeout_seconds,
        max_concurrent_pages=settings.scrape_max_concurrent_pages,
    )
    checker = EliteProxyChecker(
        timeout_seconds=settings.checker_timeout_seconds,
        max_concurrency=settings.checker_max_concurrency,
    )
    proxy_filter = ProxyFilter()

    # 4. Inicializar Bot y Dispatcher (aiogram v3)
    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    scan_runner = BackgroundScanRunner(
        bot=bot,
        owner_id=settings.owner_id,
        scraper_controller=scraping_controller,
        checker=checker,
        proxy_filter=proxy_filter,
        mongo_repo=mongo_repo,
        redis_store=redis_store,
    )

    # Inyección de dependencias en todos los handlers
    dp["settings"] = settings
    dp["owner_id"] = settings.owner_id
    dp["mongo_repo"] = mongo_repo
    dp["redis_store"] = redis_store
    dp["state_manager"] = state_manager
    dp["user_prefs"] = user_prefs
    dp["scan_runner"] = scan_runner
    dp["checker"] = checker
    dp["proxy_filter"] = proxy_filter

    dp.include_router(country_slash_router)
    dp.include_router(main_router)

    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Abrir panel principal de EliteProx"),
            BotCommand(command="pais", description="Elegir país (ej. /pais MX o /mx)"),
            BotCommand(command="all", description="Seleccionar todos los países"),
        ]
    )

    # 5. Arrancar Healthcheck de Render y Auto-Check en segundo plano
    health_runner = await start_render_health_server(settings.port)
    autocheck_task = asyncio.create_task(
        auto_check_worker(
            state_manager=state_manager,
            mongo_repo=mongo_repo,
            checker=checker,
            proxy_filter=proxy_filter,
            logger=logger,
        )
    )

    logger.info("EliteProx iniciado correctamente | Owner: %s", settings.owner_brand)
    try:
        await dp.start_polling(bot)
    finally:
        autocheck_task.cancel()
        await health_runner.cleanup()
        await redis_store.client.aclose()
        mongo_repo.client.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
