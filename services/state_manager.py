"""
Módulo: services/state_manager.py
Estado operativo del Owner (DevStiv) sincronizado con MongoDB.
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

import asyncio
from dataclasses import asdict, dataclass, field
from typing import Any

from config.settings import EliteProxSettings, VALID_PROTOCOLS
from config.sources_catalog import DEFAULT_PUBLIC_SOURCES, PublicSourceSpec


@dataclass(slots=True)
class OwnerManagedState:
    global_language: str = "es"
    enabled_protocols: list[str] = field(
        default_factory=lambda: ["http", "https", "socks4", "socks5"]
    )
    max_latency_ms: int = 500
    scrape_limit: int | None = 3000
    scrape_country: str = "ALL"
    export_limit: int | None = 50
    export_format: str = "txt"
    auto_check_enabled: bool = True
    auto_check_interval_minutes: int = 15
    disabled_source_ids: list[str] = field(default_factory=list)
    extra_source_urls: list[str] = field(default_factory=list)
    last_purged_count: int = 0


class StateManager:
    """Mantiene en memoria el estado del Owner y lo persiste asíncronamente en MongoDB."""

    def __init__(self, settings: EliteProxSettings, mongo_repo: Any = None) -> None:
        self.mongo_repo = mongo_repo
        self.state = OwnerManagedState(
            global_language=settings.global_language,
            enabled_protocols=list(settings.default_protocols),
            max_latency_ms=settings.default_max_latency_ms,
            scrape_limit=settings.default_scrape_limit,
            scrape_country=settings.default_country,
            export_limit=settings.default_export_limit,
            export_format=settings.default_export_format,
            auto_check_enabled=settings.auto_check_enabled,
            auto_check_interval_minutes=settings.auto_check_interval_minutes,
        )

    async def load_from_mongo(self) -> None:
        """Restaura la configuración persistida en MongoDB al arrancar Render."""
        if self.mongo_repo is None:
            return
        saved = await self.mongo_repo.load_owner_settings()
        if not saved:
            await self.save_async()
            return

        if isinstance(saved.get("global_language"), str):
            self.state.global_language = saved["global_language"]
        if isinstance(saved.get("enabled_protocols"), list):
            valid = [p for p in saved["enabled_protocols"] if p in VALID_PROTOCOLS]
            if valid:
                self.state.enabled_protocols = valid
        if isinstance(saved.get("max_latency_ms"), int):
            self.state.max_latency_ms = max(50, saved["max_latency_ms"])
        if "scrape_limit" in saved:
            val = saved["scrape_limit"]
            self.state.scrape_limit = int(val) if isinstance(val, int) and val > 0 else None
        if isinstance(saved.get("scrape_country"), str):
            self.state.scrape_country = saved["scrape_country"].upper() or "ALL"
        if "export_limit" in saved:
            val = saved["export_limit"]
            self.state.export_limit = int(val) if isinstance(val, int) and val > 0 else None
        if isinstance(saved.get("export_format"), str):
            self.state.export_format = saved["export_format"].lower().lstrip(".") or "txt"
        if isinstance(saved.get("auto_check_enabled"), bool):
            self.state.auto_check_enabled = saved["auto_check_enabled"]
        if isinstance(saved.get("auto_check_interval_minutes"), int):
            self.state.auto_check_interval_minutes = max(1, saved["auto_check_interval_minutes"])
        if isinstance(saved.get("disabled_source_ids"), list):
            self.state.disabled_source_ids = [str(x) for x in saved["disabled_source_ids"]]
        if isinstance(saved.get("extra_source_urls"), list):
            self.state.extra_source_urls = [str(x) for x in saved["extra_source_urls"]]
        if isinstance(saved.get("last_purged_count"), int):
            self.state.last_purged_count = max(0, saved["last_purged_count"])

    async def save_async(self) -> None:
        if self.mongo_repo is not None:
            await self.mongo_repo.save_owner_settings(asdict(self.state))

    def save(self) -> None:
        """Programa guardado en segundo plano en MongoDB sin bloquear."""
        if self.mongo_repo is not None:
            try:
                loop = asyncio.get_running_loop()
                loop.create_task(self.save_async())
            except RuntimeError:
                pass

    def get_active_sources(self) -> list[PublicSourceSpec]:
        """Combina las 55 fuentes base activas con las URLs públicas agregadas por el Owner."""
        disabled = set(self.state.disabled_source_ids)
        active = [s for s in DEFAULT_PUBLIC_SOURCES if s.source_id not in disabled]
        for idx, url in enumerate(self.state.extra_source_urls, start=1):
            active.append(
                PublicSourceSpec(
                    source_id=f"custom_url_{idx}",
                    name=f"Custom URL #{idx}",
                    url=url,
                    default_protocol="mixed",
                    kind="raw",
                )
            )
        return active

    def toggle_protocol(self, protocol: str) -> list[str]:
        proto = protocol.strip().lower()
        if proto not in VALID_PROTOCOLS:
            return list(self.state.enabled_protocols)
        if proto in self.state.enabled_protocols:
            if len(self.state.enabled_protocols) > 1:
                self.state.enabled_protocols.remove(proto)
        else:
            self.state.enabled_protocols.append(proto)
        self.save()
        return list(self.state.enabled_protocols)
