"""
Módulo: core/public_sources.py
Scraper asíncrono de fuentes públicas (listas raw, APIs JSON y páginas HTML).
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Iterable

import aiohttp

from config.sources_catalog import PublicSourceSpec
from core.models import ProxyCandidate, extract_candidates_from_any_text, is_public_ipv4

logger = logging.getLogger("eliteprox.scraper")


class PublicSourceScraper:
    """Descarga y parsea múltiples fuentes públicas en paralelo."""

    def __init__(
        self,
        *,
        timeout_seconds: float = 7.0,
        max_concurrent_pages: int = 12,
    ) -> None:
        self.timeout = aiohttp.ClientTimeout(total=timeout_seconds)
        self.semaphore = asyncio.Semaphore(max_concurrent_pages)
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/128.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/json,text/plain,*/*",
        }

    async def _fetch_one_source(
        self,
        session: aiohttp.ClientSession,
        spec: PublicSourceSpec,
    ) -> tuple[bool, list[ProxyCandidate]]:
        async with self.semaphore:
            try:
                async with session.get(spec.url) as response:
                    if response.status != 200:
                        return False, []
                    body = await response.text(errors="ignore")
            except Exception as exc:
                logger.debug("Fuente fallida (%s): %s", spec.source_id, exc)
                return False, []

        if spec.kind == "json_api":
            parsed = self._parse_json_api(body, spec)
            if parsed:
                return True, parsed

        fallback = "http" if spec.default_protocol == "mixed" else spec.default_protocol
        candidates = extract_candidates_from_any_text(
            body,
            default_protocol=fallback,
            source_name=spec.source_id,
        )
        return True, candidates

    @staticmethod
    def _parse_json_api(body: str, spec: PublicSourceSpec) -> list[ProxyCandidate]:
        try:
            payload = json.loads(body)
        except Exception:
            return []

        rows = payload.get("data") if isinstance(payload, dict) else payload
        if not isinstance(rows, list):
            return []

        results: list[ProxyCandidate] = []
        for item in rows:
            if not isinstance(item, dict):
                continue
            ip = str(item.get("ip", "")).strip()
            port_raw = item.get("port")
            if not ip or port_raw is None or not is_public_ipv4(ip):
                continue
            try:
                port = int(port_raw)
            except (TypeError, ValueError):
                continue
            if not (1 <= port <= 65535):
                continue

            protocols_raw = item.get("protocols")
            proto = "http"
            if isinstance(protocols_raw, list) and protocols_raw:
                first = str(protocols_raw[0]).strip().lower()
                if first in {"http", "https", "socks4", "socks5"}:
                    proto = first
            elif isinstance(item.get("protocol"), str):
                first = item["protocol"].strip().lower()
                if first in {"http", "https", "socks4", "socks5"}:
                    proto = first

            country_raw = str(item.get("country", "")).strip().upper()
            country_hint = country_raw if len(country_raw) == 2 and country_raw.isalpha() else None

            results.append(
                ProxyCandidate(
                    ip=ip,
                    port=port,
                    protocol=proto,
                    source=spec.source_id,
                    country_hint=country_hint,
                )
            )
        return results

    async def scrape_sources(
        self,
        sources: Iterable[PublicSourceSpec],
        *,
        allowed_protocols: Iterable[str] | None = None,
    ) -> tuple[list[ProxyCandidate], int, int]:
        """
        Consulta todas las fuentes activas y devuelve:
        (candidatos_deduplicados, fuentes_ok, fuentes_fallidas).
        """
        source_list = list(sources)
        if not source_list:
            return [], 0, 0

        allowed_set = (
            {p.strip().lower() for p in allowed_protocols if p.strip()}
            if allowed_protocols
            else {"http", "https", "socks4", "socks5"}
        )

        filtered_sources = [
            s
            for s in source_list
            if s.default_protocol == "mixed" or s.default_protocol.lower() in allowed_set
        ]

        ok_count = 0
        fail_count = 0
        dedup: dict[tuple[str, int, str], ProxyCandidate] = {}

        async with aiohttp.ClientSession(timeout=self.timeout, headers=self.headers) as session:
            tasks = [
                asyncio.create_task(self._fetch_one_source(session, spec))
                for spec in filtered_sources
            ]
            outcomes = await asyncio.gather(*tasks)

        for is_ok, items in outcomes:
            if is_ok:
                ok_count += 1
            else:
                fail_count += 1
            for cand in items:
                if cand.protocol.lower() not in allowed_set:
                    continue
                key = (cand.ip, cand.port, cand.protocol.lower())
                if key not in dedup:
                    dedup[key] = cand

        return list(dedup.values()), ok_count, fail_count
