"""
Módulo: bot/user_protocol_store.py
Preferencias individuales de cada usuario (protocolos, país, cantidad, formato e idioma)
persistidas en MongoDB sin alterar la configuración del motor del Owner.
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from core.exporter import normalize_extension

ALL_PROXY_PROTOCOLS: tuple[str, ...] = ("http", "https", "socks4", "socks5")


@dataclass(slots=True)
class UserPreferenceRecord:
    protocols: list[str] = field(default_factory=lambda: ["http", "https", "socks4", "socks5"])
    country: str = "ALL"
    export_limit: int | None = 50
    export_format: str = "txt"
    manual_lang: str | None = None


class UserPreferencesManager:
    """Gestiona preferencias de descarga e idioma por usuario sincronizadas con MongoDB."""

    def __init__(
        self,
        *,
        mongo_repo: Any = None,
        default_export_limit: int | None = 50,
        default_export_format: str = "txt",
    ) -> None:
        self.mongo_repo = mongo_repo
        self.default_export_limit = default_export_limit
        self.default_export_format = default_export_format
        self.records: dict[int, UserPreferenceRecord] = {}

    async def load_from_mongo(self) -> None:
        if self.mongo_repo is None:
            return
        all_docs = await self.mongo_repo.load_all_user_prefs()
        for uid, data in all_docs.items():
            protos = [
                p.lower()
                for p in data.get("protocols", [])
                if isinstance(p, str) and p.lower() in ALL_PROXY_PROTOCOLS
            ]
            limit_raw = data.get("export_limit", self.default_export_limit)
            limit = int(limit_raw) if isinstance(limit_raw, int) and limit_raw > 0 else None
            self.records[uid] = UserPreferenceRecord(
                protocols=protos or list(ALL_PROXY_PROTOCOLS),
                country=str(data.get("country", "ALL")).upper() or "ALL",
                export_limit=limit,
                export_format=normalize_extension(
                    data.get("export_format"), default=self.default_export_format
                ),
                manual_lang=data.get("manual_lang") if isinstance(data.get("manual_lang"), str) else None,
            )

    def get(self, user_id: int) -> UserPreferenceRecord:
        if user_id not in self.records:
            self.records[user_id] = UserPreferenceRecord(
                protocols=list(ALL_PROXY_PROTOCOLS),
                country="ALL",
                export_limit=self.default_export_limit,
                export_format=self.default_export_format,
                manual_lang=None,
            )
        return self.records[user_id]

    async def _persist(self, user_id: int) -> None:
        if self.mongo_repo is not None:
            await self.mongo_repo.save_user_pref(user_id, asdict(self.get(user_id)))

    async def toggle_protocol(self, user_id: int, protocol: str) -> list[str]:
        rec = self.get(user_id)
        proto = protocol.strip().lower()
        if proto not in ALL_PROXY_PROTOCOLS:
            return list(rec.protocols)
        if proto in rec.protocols:
            if len(rec.protocols) > 1:
                rec.protocols.remove(proto)
        else:
            rec.protocols.append(proto)
        await self._persist(user_id)
        return list(rec.protocols)

    async def apply_protocol_preset(self, user_id: int, preset: str) -> list[str]:
        rec = self.get(user_id)
        key = preset.strip().lower()
        if key == "http_all":
            rec.protocols = ["http", "https"]
        elif key == "socks_all":
            rec.protocols = ["socks4", "socks5"]
        else:
            rec.protocols = list(ALL_PROXY_PROTOCOLS)
        await self._persist(user_id)
        return list(rec.protocols)

    async def set_country(self, user_id: int, country_code: str) -> str:
        rec = self.get(user_id)
        cleaned = country_code.strip().upper()
        rec.country = cleaned if (len(cleaned) == 2 and cleaned.isalpha()) else "ALL"
        await self._persist(user_id)
        return rec.country

    async def set_export_limit(self, user_id: int, limit: int | None) -> int | None:
        rec = self.get(user_id)
        rec.export_limit = int(limit) if (limit is not None and limit > 0) else None
        await self._persist(user_id)
        return rec.export_limit

    async def set_export_format(self, user_id: int, ext: str) -> str:
        rec = self.get(user_id)
        rec.export_format = normalize_extension(ext, default="txt")
        await self._persist(user_id)
        return rec.export_format

    async def set_manual_lang(self, user_id: int, lang_code: str | None) -> str | None:
        rec = self.get(user_id)
        rec.manual_lang = lang_code.strip().lower() if lang_code else None
        await self._persist(user_id)
        return rec.manual_lang
