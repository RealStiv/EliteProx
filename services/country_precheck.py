"""
Módulo: services/country_precheck.py
Filtra candidatos por país objetivo antes de pasar al checker cuando el Owner elige un país concreto.
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

import logging
from typing import Iterable

import aiohttp

from core.models import ProxyCandidate

logger = logging.getLogger("eliteprox.precheck")


def normalize_scrape_country(country: str | None) -> str:
    if not country:
        return "ALL"
    cleaned = country.strip().upper()
    if cleaned in {"ALL", "TODOS", "*"}:
        return "ALL"
    if len(cleaned) == 2 and cleaned.isalpha():
        return cleaned
    return "ALL"


async def resolve_ips_country_batch(
    ips: list[str],
    *,
    timeout_seconds: float = 4.0,
) -> dict[str, str]:
    """
    Consulta en lotes de hasta 100 IPs el código ISO-2 del país mediante ip-api.com/batch
    para filtrar candidatos antes de gastar conexiones de verificación de proxy.
    """
    unique_ips = list(dict.fromkeys(ips))
    mapping: dict[str, str] = {}
    if not unique_ips:
        return mapping

    timeout = aiohttp.ClientTimeout(total=timeout_seconds)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        for i in range(0, len(unique_ips), 100):
            chunk = unique_ips[i : i + 100]
            payload = [{"query": ip, "fields": "status,countryCode,query"} for ip in chunk]
            try:
                async with session.post("http://ip-api.com/batch", json=payload) as resp:
                    if resp.status != 200:
                        continue
                    data = await resp.json(content_type=None)
                    if isinstance(data, list):
                        for row in data:
                            if isinstance(row, dict) and row.get("status") == "success":
                                q_ip = str(row.get("query", "")).strip()
                                cc = str(row.get("countryCode", "")).strip().upper()
                                if q_ip and len(cc) == 2:
                                    mapping[q_ip] = cc
            except Exception as exc:
                logger.debug("Batch GeoIP lookup parcial omitido: %s", exc)
    return mapping


async def filter_candidates_for_scrape_country(
    candidates: Iterable[ProxyCandidate],
    target_country: str,
) -> list[ProxyCandidate]:
    """
    Si target_country == 'ALL', devuelve todos los candidatos.
    Si target_country es un país específico (ej. 'MX', 'US'), filtra por pista de fuente
    o resolución rápida por lotes antes de verificar los proxies.
    """
    target = normalize_scrape_country(target_country)
    items = list(candidates)
    if target == "ALL" or not items:
        return items

    matched: list[ProxyCandidate] = []
    need_lookup: list[ProxyCandidate] = []

    for cand in items:
        if cand.country_hint:
            if cand.country_hint.upper() == target:
                matched.append(cand)
        else:
            need_lookup.append(cand)

    if need_lookup:
        sample_for_lookup = need_lookup[:2500]
        ip_country_map = await resolve_ips_country_batch([c.ip for c in sample_for_lookup])
        for cand in sample_for_lookup:
            if ip_country_map.get(cand.ip) == target:
                matched.append(
                    ProxyCandidate(
                        ip=cand.ip,
                        port=cand.port,
                        protocol=cand.protocol,
                        source=cand.source,
                        country_hint=target,
                    )
                )

    return matched
