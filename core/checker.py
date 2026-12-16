"""
Módulo: core/checker.py
Verificador asíncrono de baja latencia (HTTP/S, SOCKS4/5, ELITE y País ISO).
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

import asyncio
import json
import time
from typing import Awaitable, Callable, Iterable

import aiohttp
from aiohttp_socks import ProxyConnector

from core.models import ProxyCandidate, ProxyResult

PROXY_LEAK_HEADERS: frozenset[str] = frozenset(
    {
        "via",
        "x-forwarded-for",
        "x-forwarded-host",
        "x-forwarded-proto",
        "forwarded",
        "x-real-ip",
        "client-ip",
        "proxy-connection",
    }
)


class EliteProxyChecker:
    """Verifica proxies en paralelo filtrando anonimato ELITE y latencias bajas."""

    def __init__(
        self,
        *,
        judge_url: str = "http://ip-api.com/json/?fields=status,countryCode,query",
        timeout_seconds: float = 2.5,
        max_concurrency: int = 50,
    ) -> None:
        self.judge_url = judge_url
        self.timeout = aiohttp.ClientTimeout(total=timeout_seconds)
        self.semaphore = asyncio.Semaphore(max_concurrency)
        self.origin_ip: str | None = None

    async def detect_origin_ip(self) -> str | None:
        """Obtiene la IP pública real del servidor en Render para detectar fugas."""
        try:
            async with aiohttp.ClientSession(timeout=self.timeout) as session:
                async with session.get(self.judge_url) as resp:
                    if resp.status == 200:
                        data = await resp.json(content_type=None)
                        ip = str(data.get("query", "")).strip()
                        if ip:
                            self.origin_ip = ip
                            return ip
        except Exception:
            pass
        return self.origin_ip

    @staticmethod
    def _build_proxy_url(candidate: ProxyCandidate) -> str:
        proto = candidate.protocol.strip().lower()
        scheme = "http" if proto in {"http", "https"} else proto
        return f"{scheme}://{candidate.ip}:{candidate.port}"

    async def check_one(self, candidate: ProxyCandidate) -> ProxyResult | None:
        """Prueba un candidato, mide su latencia real y valida anonimato ELITE."""
        proxy_url = self._build_proxy_url(candidate)

        async with self.semaphore:
            started = time.perf_counter()
            try:
                connector = ProxyConnector.from_url(proxy_url, ssl=False)
                async with aiohttp.ClientSession(
                    connector=connector,
                    timeout=self.timeout,
                ) as session:
                    async with session.get(self.judge_url) as response:
                        if response.status != 200:
                            return None

                        raw_text = await response.text()
                        latency_ms = max(
                            1, int(round((time.perf_counter() - started) * 1000))
                        )

                        lower_headers = {k.lower() for k in response.headers.keys()}
                        if lower_headers & PROXY_LEAK_HEADERS:
                            return None

                        payload = json.loads(raw_text)
                        if payload.get("status") != "success":
                            return None

                        visible_ip = str(payload.get("query", "")).strip()
                        if not visible_ip:
                            return None

                        if self.origin_ip and visible_ip == self.origin_ip:
                            return None

                        country_code = (
                            str(payload.get("countryCode", "")).strip().upper()
                            or (candidate.country_hint or "ALL")
                        )
                        if len(country_code) != 2 or not country_code.isalpha():
                            country_code = "ALL"

                        return ProxyResult(
                            ip=candidate.ip,
                            port=candidate.port,
                            protocol=candidate.protocol.lower(),
                            anonymity="elite",
                            latency_ms=latency_ms,
                            country=country_code,
                            is_alive=True,
                        )
            except Exception:
                return None

    async def check_batch(
        self,
        candidates: Iterable[ProxyCandidate],
        *,
        on_progress: Callable[[int, int, int], Awaitable[None]] | None = None,
    ) -> list[ProxyResult]:
        """Verifica un lote en paralelo, reportando progreso opcionalmente."""
        items = list(candidates)
        total = len(items)
        if total == 0:
            return []

        if self.origin_ip is None:
            await self.detect_origin_ip()

        tasks = [asyncio.create_task(self.check_one(c)) for c in items]
        alive: list[ProxyResult] = []
        checked = 0
        step = max(25, total // 10)

        for fut in asyncio.as_completed(tasks):
            res = await fut
            checked += 1
            if res is not None:
                alive.append(res)
            if on_progress is not None and (checked % step == 0 or checked == total):
                await on_progress(checked, total, len(alive))

        alive.sort(key=lambda p: p.latency_ms if p.latency_ms is not None else 999_999)
        return alive
