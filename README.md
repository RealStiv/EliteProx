# EliteProx (Owner: DevStiv)

Bot de Telegram de alto rendimiento construido en Python (`aiogram` v3 + `aiohttp` + `aiohttp-socks`) para scrapear, verificar y exportar proxies **ELITE** de baja latencia a nivel global.

## Arquitectura de Producción

- **Render (`Web Service` / `Background Worker`):** Ejecuta `main.py` junto con un servidor HTTP ligero (`/health`) para mantener el servicio saludable 24/7.
- **MongoDB (`motor` asíncrono):** Persiste el pool de proxies vivos (`working_proxies` con índice único por `ip + port + protocol`), la configuración global del Owner (`bot_settings`) y las preferencias por usuario (`user_prefs`).
- **RedisLabs (`redis.asyncio`):** Controla bloqueos de escaneo (`scan_lock`) para evitar colisiones, estados temporales de escritura y paginación sin bloquear la interfaz.

## Roles y Funcionalidades

1. **Owner (`DevStiv`):**
   - Scraping en segundo plano sin congelar el bot (`55` fuentes públicas + URLs personalizadas + archivos/texto subidos).
   - Control de cantidad de scraping (`scrape_limit`) y país objetivo de scraping (`scrape_country` o `ALL`).
   - Purga manual de proxies muertos y **Auto-Chequeo** periódico en segundo plano.
   - Gestión de protocolos del motor, latencia máxima (`ms`), formato de exportación e **Idioma Global** del bot.
2. **Usuarios:**
   - Descarga instantánea de los mejores proxies élite verificados ordenados por menor latencia.
   - Filtros propios por **Cantidad**, **País** (`ALL`, botones paginados por todo el mundo, búsqueda por nombre/código ISO o comandos directos como `/mx`, `/us`, `/bo`), **Protocolos** (`HTTP`, `HTTPS`, `SOCKS4`, `SOCKS5`) y **Formato** (`.txt`, `.json`, `.csv`, `.yaml`, `.xml`, `.md`, `.html`, `.zip` o cualquier extensión personalizada).
   - Detección automática del idioma de Telegram + **Traductor interactivo con botones**.

## Despliegue Rápido en Render

1. Sube este proyecto a tu repositorio de GitHub.
2. Crea un servicio en **Render** con `Build Command`: `pip install -r requirements.txt` y `Start Command`: `python main.py`.
3. Configura en **Environment** todas las variables definidas en `.env.example`.
# EliteProx
