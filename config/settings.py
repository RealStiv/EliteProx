"""
Módulo: config/settings.py
Carga y valida las variables de entorno para EliteProx en Render.
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv

VALID_PROTOCOLS: frozenset[str] = frozenset({"http", "https", "socks4", "socks5"})


@dataclass(frozen=True, slots=True)
class EliteProxSettings:
    bot_token: str
    owner_id: int
    owner_brand: str
    owner_contact_url: str
    mongo_uri: str
    mongo_db_name: str
    redis_url: str
    scrape_timeout_seconds: float
    scrape_max_concurrent_pages: int
    checker_timeout_seconds: float
    checker_max_concurrency: int
    default_max_latency_ms: int
    default_scrape_limit: int | None
    default_export_limit: int | None
    default_protocols: list[str]
    default_country: str
    default_export_format: str
    global_language: str
    auto_check_enabled: bool
    auto_check_interval_minutes: int
    port: int
    log_level: str


def _parse_bool(raw: str | None, default: bool) -> bool:
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on", "si", "sí"}


def _parse_optional_limit(raw: str | None, default: int | None) -> int | None:
    if raw is None or not raw.strip():
        return default
    val = raw.strip().lower()
    if val in {"all", "todos", "none", "0", "-1"}:
        return None
    parsed = int(val)
    return parsed if parsed > 0 else None


def _parse_protocols(raw: str | None) -> list[str]:
    if not raw or not raw.strip():
        return ["http", "https", "socks4", "socks5"]
    items = [p.strip().lower() for p in raw.split(",") if p.strip()]
    filtered = [p for p in items if p in VALID_PROTOCOLS]
    return filtered or ["http", "https", "socks4", "socks5"]


def load_settings() -> EliteProxSettings:
    """Carga configuración desde .env y variables de entorno del sistema."""
    load_dotenv()

    bot_token = os.getenv("BOT_TOKEN", "").strip()
    if not bot_token:
        raise RuntimeError("Falta la variable obligatoria BOT_TOKEN en el entorno.")

    owner_id_raw = os.getenv("OWNER_ID", "").strip()
    if not owner_id_raw or not owner_id_raw.isdigit():
        raise RuntimeError("Falta o es inválida la variable obligatoria OWNER_ID.")

    mongo_uri = os.getenv("MONGO_URI", "").strip()
    if not mongo_uri:
        raise RuntimeError("Falta la variable obligatoria MONGO_URI para MongoDB.")

    redis_url = os.getenv("REDIS_URL", "").strip()
    if not redis_url:
        raise RuntimeError("Falta la variable obligatoria REDIS_URL para RedisLabs.")

    return EliteProxSettings(
        bot_token=bot_token,
        owner_id=int(owner_id_raw),
        owner_brand=os.getenv("OWNER_BRAND", "DevStiv").strip() or "DevStiv",
        owner_contact_url=os.getenv("OWNER_CONTACT_URL", "https://t.me/DevStiv").strip(),
        mongo_uri=mongo_uri,
        mongo_db_name=os.getenv("MONGO_DB_NAME", "eliteprox").strip() or "eliteprox",
        redis_url=redis_url,
        scrape_timeout_seconds=max(1.0, float(os.getenv("SCRAPE_TIMEOUT_SECONDS", "7.0"))),
        scrape_max_concurrent_pages=max(1, int(os.getenv("SCRAPE_MAX_CONCURRENT_PAGES", "12"))),
        checker_timeout_seconds=max(0.5, float(os.getenv("CHECKER_TIMEOUT_SECONDS", "2.5"))),
        checker_max_concurrency=max(1, int(os.getenv("CHECKER_MAX_CONCURRENCY", "50"))),
        default_max_latency_ms=max(50, int(os.getenv("DEFAULT_MAX_LATENCY_MS", "500"))),
        default_scrape_limit=_parse_optional_limit(os.getenv("DEFAULT_SCRAPE_LIMIT"), 3000),
        default_export_limit=_parse_optional_limit(os.getenv("DEFAULT_EXPORT_LIMIT"), 50),
        default_protocols=_parse_protocols(os.getenv("DEFAULT_PROTOCOLS")),
        default_country=(os.getenv("DEFAULT_COUNTRY", "ALL").strip().upper() or "ALL"),
        default_export_format=(os.getenv("DEFAULT_EXPORT_FORMAT", "txt").strip().lower().lstrip(".") or "txt"),
        global_language=(os.getenv("GLOBAL_LANGUAGE", "es").strip().lower() or "es"),
        auto_check_enabled=_parse_bool(os.getenv("AUTO_CHECK_ENABLED"), True),
        auto_check_interval_minutes=max(1, int(os.getenv("AUTO_CHECK_INTERVAL_MINUTES", "15"))),
        port=int(os.getenv("PORT", "10000")),
        log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper() or "INFO",
    )
