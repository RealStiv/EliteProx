"""
Módulo: services/scraper_controller.py
Orquesta scraping de fuentes activas, entradas manuales, filtro previo por país y límite de scraping.
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

import random

from core.models import ProxyCandidate, extract_candidates_from_any_text
from core.public_sources import PublicSourceScraper
from services.country_precheck import filter_candidates_for_scrape_country
from services.state_manager import StateManager


class ScrapingController:
    """Prepara el lote exacto de candidatos a verificar según las reglas del Owner."""

    def __init__(
        self,
        *,
        state_manager: StateManager,
        timeout_seconds: float = 7.0,
        max_concurrent_pages: int = 12,
    ) -> None:
        self.state_manager = state_manager
        self.scraper = PublicSourceScraper(
            timeout_seconds=timeout_seconds,
            max_concurrent_pages=max_concurrent_pages,
        )

    async def collect_candidates(
        self,
        *,
        extra_texts: list[tuple[str, str]] | None = None,
    ) -> tuple[list[ProxyCandidate], int, int]:
        """
        Recolecta candidatos de las fuentes activas + textos/archivos extra,
        filtra por país de scraping si el Owner eligió uno, mezcla y aplica scrape_limit.
        Devuelve (candidatos, fuentes_ok, fuentes_fallidas).
        """
        active_sources = self.state_manager.get_active_sources()
        allowed_protocols = self.state_manager.state.enabled_protocols

        candidates, ok_count, fail_count = await self.scraper.scrape_sources(
            active_sources,
            allowed_protocols=allowed_protocols,
        )

        dedup: dict[tuple[str, int, str], ProxyCandidate] = {
            (c.ip, c.port, c.protocol.lower()): c for c in candidates
        }

        if extra_texts:
            default_proto = allowed_protocols[0] if allowed_protocols else "http"
            for label, raw_text in extra_texts:
                manual_items = extract_candidates_from_any_text(
                    raw_text,
                    default_protocol=default_proto,
                    source_name=label,
                )
                for item in manual_items:
                    if item.protocol.lower() in {p.lower() for p in allowed_protocols}:
                        key = (item.ip, item.port, item.protocol.lower())
                        dedup.setdefault(key, item)

        pool = list(dedup.values())

        target_country = self.state_manager.state.scrape_country
        if target_country and target_country.upper() != "ALL":
            pool = await filter_candidates_for_scrape_country(pool, target_country)

        random.shuffle(pool)

        scrape_limit = self.state_manager.state.scrape_limit
        if scrape_limit is not None and scrape_limit > 0:
            pool = pool[:scrape_limit]

        return pool, ok_count, fail_count
