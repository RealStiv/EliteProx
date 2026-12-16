"""
Módulo: core/models.py
Modelos de datos y parsers universales para candidatos y proxies ELITE verificados.
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass, field

_PROXY_PATTERN = re.compile(
    r"(?:(?P<proto>https?|socks4|socks5)://)?"
    r"(?P<ip>(?:\d{1,3}\.){3}\d{1,3})"
    r"[:\s,\t;|]+(?P<port>\d{2,5})",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class ProxyCandidate:
    ip: str
    port: int
    protocol: str = "http"
    source: str = "unknown"
    country_hint: str | None = None


@dataclass(slots=True)
class ProxyResult:
    ip: str
    port: int
    protocol: str
    anonymity: str = "elite"
    latency_ms: int | None = None
    country: str = "ALL"
    is_alive: bool = True

    @property
    def endpoint(self) -> str:
        return f"{self.ip}:{self.port}"

    @property
    def uri(self) -> str:
        return f"{self.protocol.lower()}://{self.ip}:{self.port}"


@dataclass(slots=True)
class ScanStats:
    brand: str = "EliteProx"
    watermark: str = "DevStiv"
    total_scraped: int = 0
    total_checked: int = 0
    total_alive: int = 0
    total_elite: int = 0
    sources_ok: int = 0
    sources_failed: int = 0
    extra_notes: list[str] = field(default_factory=list)


def is_public_ipv4(ip_str: str) -> bool:
    """Verifica que la IP sea IPv4 pública válida (descarta privadas/reservadas)."""
    try:
        addr = ipaddress.IPv4Address(ip_str.strip())
    except ValueError:
        return False
    return not (
        addr.is_private
        or addr.is_loopback
        or addr.is_reserved
        or addr.is_multicast
        or addr.is_unspecified
        or addr.is_link_local
    )


def extract_candidates_from_any_text(
    raw_text: str,
    *,
    default_protocol: str = "http",
    source_name: str = "manual",
) -> list[ProxyCandidate]:
    """
    Extrae cualquier proxy ip:puerto (con o sin protocolo) desde texto libre,
    JSON, CSV, HTML o cualquier formato documental.
    """
    if not raw_text:
        return []

    fallback_proto = default_protocol.strip().lower()
    if fallback_proto not in {"http", "https", "socks4", "socks5"}:
        fallback_proto = "http"

    found: list[ProxyCandidate] = []
    seen: set[tuple[str, int, str]] = set()

    for match in _PROXY_PATTERN.finditer(raw_text):
        ip = match.group("ip")
        port_raw = match.group("port")
        proto_raw = match.group("proto")

        try:
            port = int(port_raw)
        except ValueError:
            continue

        if not (1 <= port <= 65535):
            continue
        if not is_public_ipv4(ip):
            continue

        proto = proto_raw.lower() if proto_raw else fallback_proto
        key = (ip, port, proto)
        if key in seen:
            continue
        seen.add(key)
        found.append(
            ProxyCandidate(
                ip=ip,
                port=port,
                protocol=proto,
                source=source_name,
            )
        )
    return found
