"""
Módulo: storage/mongo_repo.py
Persistencia en MongoDB para proxies vivos, configuración del Owner y preferencias de usuario.
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

import time
from typing import Any

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from core.models import ProxyResult


class MongoProxyRepository:
    """Gestiona colecciones en MongoDB para que ningún dato se pierda en Render."""

    def __init__(self, mongo_uri: str, db_name: str = "eliteprox") -> None:
        self.client: AsyncIOMotorClient = AsyncIOMotorClient(mongo_uri)
        self.db: AsyncIOMotorDatabase = self.client[db_name]
        self.proxies_col = self.db["working_proxies"]
        self.settings_col = self.db["bot_settings"]
        self.user_prefs_col = self.db["user_prefs"]

    async def ensure_indexes(self) -> None:
        """Crea índices únicos y de consulta rápida."""
        await self.proxies_col.create_index(
            [("ip", 1), ("port", 1), ("protocol", 1)],
            unique=True,
        )
        await self.proxies_col.create_index([("latency_ms", 1)])
        await self.proxies_col.create_index([("country", 1)])
        await self.user_prefs_col.create_index([("user_id", 1)], unique=True)

    async def upsert_working_proxies(self, proxies: list[ProxyResult]) -> None:
        """Guarda o actualiza únicamente proxies vivos verificados."""
        if not proxies:
            return
        now = time.time()
        for p in proxies:
            await self.proxies_col.update_one(
                {"ip": p.ip, "port": p.port, "protocol": p.protocol.lower()},
                {
                    "$set": {
                        "ip": p.ip,
                        "port": p.port,
                        "protocol": p.protocol.lower(),
                        "anonymity": p.anonymity.lower(),
                        "latency_ms": p.latency_ms,
                        "country": p.country.upper(),
                        "is_alive": True,
                        "updated_at": now,
                    }
                },
                upsert=True,
            )

    async def delete_dead_proxies(self, dead_keys: list[tuple[str, int, str]]) -> int:
        """Elimina de MongoDB los proxies que dejaron de responder."""
        deleted_total = 0
        for ip, port, protocol in dead_keys:
            res = await self.proxies_col.delete_one(
                {"ip": ip, "port": port, "protocol": protocol.lower()}
            )
            deleted_total += res.deleted_count
        return deleted_total

    async def get_working_proxies(
        self,
        *,
        protocols: list[str] | None = None,
        country: str = "ALL",
        max_latency_ms: int | None = None,
        limit: int | None = None,
    ) -> list[ProxyResult]:
        """Consulta proxies vivos ordenados ascendentemente por latencia."""
        query: dict[str, Any] = {"is_alive": True}
        if protocols:
            query["protocol"] = {"$in": [p.lower() for p in protocols]}
        if country and country.upper() != "ALL":
            query["country"] = country.upper()
        if max_latency_ms is not None:
            query["latency_ms"] = {"$lte": int(max_latency_ms)}

        cursor = self.proxies_col.find(query).sort("latency_ms", 1)
        if limit is not None and limit > 0:
            cursor = cursor.limit(int(limit))

        results: list[ProxyResult] = []
        async for doc in cursor:
            results.append(
                ProxyResult(
                    ip=doc["ip"],
                    port=int(doc["port"]),
                    protocol=doc["protocol"],
                    anonymity=doc.get("anonymity", "elite"),
                    latency_ms=doc.get("latency_ms"),
                    country=doc.get("country", "ALL"),
                    is_alive=True,
                )
            )
        return results

    async def get_country_stock(self) -> list[tuple[str, int]]:
        """Devuelve lista [(pais_iso, cantidad_vivos)] ordenada por stock."""
        pipeline = [
            {"$match": {"is_alive": True, "country": {"$ne": "ALL"}}},
            {"$group": {"_id": "$country", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
        ]
        stock: list[tuple[str, int]] = []
        async for doc in self.proxies_col.aggregate(pipeline):
            code = str(doc.get("_id", "")).upper()
            if len(code) == 2:
                stock.append((code, int(doc["count"])))
        return stock

    async def load_owner_settings(self) -> dict[str, Any] | None:
        doc = await self.settings_col.find_one({"_id": "owner_global_state"})
        if not doc:
            return None
        doc.pop("_id", None)
        return doc

    async def save_owner_settings(self, state_dict: dict[str, Any]) -> None:
        await self.settings_col.update_one(
            {"_id": "owner_global_state"},
            {"$set": state_dict},
            upsert=True,
        )

    async def load_all_user_prefs(self) -> dict[int, dict[str, Any]]:
        result: dict[int, dict[str, Any]] = {}
        async for doc in self.user_prefs_col.find({}):
            uid = doc.get("user_id")
            if isinstance(uid, int):
                clean = dict(doc)
                clean.pop("_id", None)
                clean.pop("user_id", None)
                result[uid] = clean
        return result

    async def save_user_pref(self, user_id: int, pref_dict: dict[str, Any]) -> None:
        await self.user_prefs_col.update_one(
            {"user_id": int(user_id)},
            {"$set": {"user_id": int(user_id), **pref_dict}},
            upsert=True,
        )
