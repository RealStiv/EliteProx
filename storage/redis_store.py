"""
Módulo: storage/redis_store.py
Bloqueos distribuidos de escaneo y estados efímeros en RedisLabs.
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

import redis.asyncio as redis


class RedisRuntimeStore:
    """Gestiona locks de escaneo en segundo plano y entradas pendientes en RedisLabs."""

    def __init__(self, redis_url: str) -> None:
        self.client = redis.from_url(redis_url, decode_responses=True)

    async def acquire_scan_lock(self, ttl_seconds: int = 360) -> bool:
        """Adquiere lock exclusivo para evitar dos escaneos paralelos."""
        acquired = await self.client.set(
            "eliteprox:lock:scan",
            "1",
            nx=True,
            ex=ttl_seconds,
        )
        return bool(acquired)

    async def release_scan_lock(self) -> None:
        """Libera el lock al terminar el escaneo."""
        await self.client.delete("eliteprox:lock:scan")

    async def is_scan_locked(self) -> bool:
        return bool(await self.client.exists("eliteprox:lock:scan"))

    async def set_pending_input(
        self,
        user_id: int,
        action: str,
        ttl_seconds: int = 240,
    ) -> None:
        """Registra qué dato espera el bot del usuario/owner (ej. 'qty_custom')."""
        await self.client.set(
            f"eliteprox:input:{user_id}",
            action,
            ex=ttl_seconds,
        )

    async def get_pending_input(self, user_id: int) -> str | None:
        return await self.client.get(f"eliteprox:input:{user_id}")

    async def pop_pending_input(self, user_id: int) -> str | None:
        key = f"eliteprox:input:{user_id}"
        val = await self.client.get(key)
        if val is not None:
            await self.client.delete(key)
        return val

    async def clear_pending_input(self, user_id: int) -> None:
        await self.client.delete(f"eliteprox:input:{user_id}")
