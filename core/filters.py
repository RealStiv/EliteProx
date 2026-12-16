"""
Módulo: core/filters.py
Filtra proxies verificados por anonimato ELITE, latencia máxima, país y protocolos.
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from core.models import ProxyResult


@dataclass(frozen=True, slots=True)
class ProxyFilterCriteria:
    require_elite: bool = True
    max_latency_ms: int = 500
    allowed_protocols: tuple[str, ...] = ("http", "https", "socks4", "socks5")
    country: str = "ALL"
    limit: int | None = None


class ProxyFilter:
    """Aplica criterios estrictos y ordena de menor a mayor latencia."""

    def apply(
        self,
        proxies: Iterable[ProxyResult],
        *,
        criteria: ProxyFilterCriteria,
    ) -> list[ProxyResult]:
        allowed_protos = {p.strip().lower() for p in criteria.allowed_protocols if p.strip()}
        target_country = criteria.country.strip().upper() or "ALL"

        filtered: list[ProxyResult] = []
        for p in proxies:
            if not p.is_alive:
                continue
            if criteria.require_elite and p.anonymity.strip().lower() != "elite":
                continue
            if allowed_protos and p.protocol.strip().lower() not in allowed_protos:
                continue
            if p.latency_ms is None or p.latency_ms > criteria.max_latency_ms:
                continue
            if target_country != "ALL" and p.country.strip().upper() != target_country:
                continue
            filtered.append(p)

        filtered.sort(key=lambda item: item.latency_ms if item.latency_ms is not None else 999_999)
        if criteria.limit is not None and criteria.limit > 0:
            return filtered[: criteria.limit]
        return filtered
