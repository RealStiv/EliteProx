"""
Módulo: bot/i18n.py
Multilenguaje automático (Telegram language_code), idioma global del Owner y traductor con botones.
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

SUPPORTED_LANGUAGES: tuple[tuple[str, str], ...] = (
    ("es", "🇪🇸 Español"),
    ("en", "🇺🇸 English"),
    ("pt", "🇧🇷 Português"),
    ("fr", "🇫🇷 Français"),
    ("de", "🇩🇪 Deutsch"),
    ("ru", "🇷🇺 Русский"),
    ("zh", "🇨🇳 中文"),
    ("ar", "🇸🇦 العربية"),
)

SUPPORTED_LANG_CODES: frozenset[str] = frozenset(code for code, _ in SUPPORTED_LANGUAGES)


def detect_telegram_language(raw_code: str | None, fallback: str = "es") -> str:
    """Normaliza el código de idioma de Telegram (ej. 'es-MX' -> 'es')."""
    clean_fallback = fallback.strip().lower() if fallback else "es"
    if clean_fallback not in SUPPORTED_LANG_CODES:
        clean_fallback = "es"
    if not raw_code:
        return clean_fallback
    base = raw_code.strip().lower().split("-")[0].split("_")[0]
    return base if base in SUPPORTED_LANG_CODES else clean_fallback


def resolve_effective_language(
    *,
    manual_user_lang: str | None,
    telegram_lang_code: str | None,
    global_bot_lang: str,
) -> str:
    """
    Prioridad:
    1) Idioma manual elegido en el traductor con botones.
    2) Auto-detección de Telegram con fallback al Idioma Global del bot fijado por el Owner.
    """
    if manual_user_lang and manual_user_lang.strip().lower() in SUPPORTED_LANG_CODES:
        return manual_user_lang.strip().lower()
    return detect_telegram_language(telegram_lang_code, fallback=global_bot_lang)


TRANSLATIONS: dict[str, dict[str, str]] = {
    "es": {
        "owner_subtitle": "Panel de Control (Owner)",
        "btn_download": "📥 Descargar ({qty})",
        "btn_qty": "🔢 Cantidad: {qty}",
        "btn_scrape_qty": "🎯 Cant. Scraping: {qty}",
        "btn_scrape_country": "🎯 Scrape País: {country}",
        "btn_country": "🌍 País: {country}",
        "btn_protocols": "🔌 Protocolos",
        "btn_format": "📁 Formato: {fmt}",
        "btn_lang": "🌐 Idioma: {lang}",
        "btn_global_lang": "🌍 Idioma Global",
        "btn_owner": "👤 Contactar Owner",
        "btn_scan": "🚀 Scrapear (2do Plano)",
        "btn_purge": "🧹 Purgar Muertos",
        "btn_sources": "🌐 Fuentes ({count})",
        "btn_latency": "⚡ Latencia: {ms}ms",
        "btn_back": "⬅️ Volver",
        "owner_only_alert": "⛔ Acción exclusiva del Owner (DevStiv).",
        "empty_pool_alert": "⚠️ No hay proxies élite vivos que coincidan con tu filtro actual.",
    },
    "en": {
        "owner_subtitle": "Control Panel (Owner)",
        "btn_download": "📥 Download ({qty})",
        "btn_qty": "🔢 Quantity: {qty}",
        "btn_scrape_qty": "🎯 Scrape Qty: {qty}",
        "btn_scrape_country": "🎯 Scrape Country: {country}",
        "btn_country": "🌍 Country: {country}",
        "btn_protocols": "🔌 Protocols",
        "btn_format": "📁 Format: {fmt}",
        "btn_lang": "🌐 Language: {lang}",
        "btn_global_lang": "🌍 Global Lang",
        "btn_owner": "👤 Contact Owner",
        "btn_scan": "🚀 Scrape (Background)",
        "btn_purge": "🧹 Purge Dead",
        "btn_sources": "🌐 Sources ({count})",
        "btn_latency": "⚡ Latency: {ms}ms",
        "btn_back": "⬅️ Back",
        "owner_only_alert": "⛔ Owner-only action (DevStiv).",
        "empty_pool_alert": "⚠️ No live elite proxies match your current filter.",
    },
    "pt": {
        "owner_subtitle": "Painel de Controle (Owner)",
        "btn_download": "📥 Baixar ({qty})",
        "btn_qty": "🔢 Quantidade: {qty}",
        "btn_scrape_qty": "🎯 Qtd. Scraping: {qty}",
        "btn_scrape_country": "🎯 País Scraping: {country}",
        "btn_country": "🌍 País: {country}",
        "btn_protocols": "🔌 Protocolos",
        "btn_format": "📁 Formato: {fmt}",
        "btn_lang": "🌐 Idioma: {lang}",
        "btn_global_lang": "🌍 Idioma Global",
        "btn_owner": "👤 Contatar Owner",
        "btn_scan": "🚀 Scrapear (2º Plano)",
        "btn_purge": "🧹 Limpar Mortos",
        "btn_sources": "🌐 Fontes ({count})",
        "btn_latency": "⚡ Latência: {ms}ms",
        "btn_back": "⬅️ Voltar",
        "owner_only_alert": "⛔ Ação exclusiva do Owner (DevStiv).",
        "empty_pool_alert": "⚠️ Nenhum proxy elite ativo corresponde ao filtro atual.",
    },
    "fr": {
        "owner_subtitle": "Panneau de Contrôle (Owner)",
        "btn_download": "📥 Télécharger ({qty})",
        "btn_qty": "🔢 Quantité : {qty}",
        "btn_scrape_qty": "🎯 Qté Scraping : {qty}",
        "btn_scrape_country": "🎯 Pays Scraping : {country}",
        "btn_country": "🌍 Pays : {country}",
        "btn_protocols": "🔌 Protocoles",
        "btn_format": "📁 Format : {fmt}",
        "btn_lang": "🌐 Langue : {lang}",
        "btn_global_lang": "🌍 Langue Globale",
        "btn_owner": "👤 Contacter Owner",
        "btn_scan": "🚀 Scraper (Arrière-plan)",
        "btn_purge": "🧹 Purger Morts",
        "btn_sources": "🌐 Sources ({count})",
        "btn_latency": "⚡ Latence : {ms}ms",
        "btn_back": "⬅️ Retour",
        "owner_only_alert": "⛔ Action réservée au Owner (DevStiv).",
        "empty_pool_alert": "⚠️ Aucun proxy élite actif ne correspond à votre filtre.",
    },
    "de": {
        "owner_subtitle": "Kontrollpanel (Owner)",
        "btn_download": "📥 Herunterladen ({qty})",
        "btn_qty": "🔢 Menge: {qty}",
        "btn_scrape_qty": "🎯 Scrape-Menge: {qty}",
        "btn_scrape_country": "🎯 Scrape-Land: {country}",
        "btn_country": "🌍 Land: {country}",
        "btn_protocols": "🔌 Protokolle",
        "btn_format": "📁 Format: {fmt}",
        "btn_lang": "🌐 Sprache: {lang}",
        "btn_global_lang": "🌍 Globale Sprache",
        "btn_owner": "👤 Owner Kontaktieren",
        "btn_scan": "🚀 Scrapen (Hintergrund)",
        "btn_purge": "🧹 Tote Bereinigen",
        "btn_sources": "🌐 Quellen ({count})",
        "btn_latency": "⚡ Latenz: {ms}ms",
        "btn_back": "⬅️ Zurück",
        "owner_only_alert": "⛔ Nur für den Owner (DevStiv).",
        "empty_pool_alert": "⚠️ Keine aktiven Elite-Proxys für diesen Filter gefunden.",
    },
    "ru": {
        "owner_subtitle": "Панель управления (Owner)",
        "btn_download": "📥 Скачать ({qty})",
        "btn_qty": "🔢 Кол-во: {qty}",
        "btn_scrape_qty": "🎯 Лимит парсинга: {qty}",
        "btn_scrape_country": "🎯 Страна парсинга: {country}",
        "btn_country": "🌍 Страна: {country}",
        "btn_protocols": "🔌 Протоколы",
        "btn_format": "📁 Формат: {fmt}",
        "btn_lang": "🌐 Язык: {lang}",
        "btn_global_lang": "🌍 Глобальный язык",
        "btn_owner": "👤 Связаться с Owner",
        "btn_scan": "🚀 Парсинг (в фоне)",
        "btn_purge": "🧹 Удалить мёртвые",
        "btn_sources": "🌐 Источники ({count})",
        "btn_latency": "⚡ Пинг: {ms}ms",
        "btn_back": "⬅️ Назад",
        "owner_only_alert": "⛔ Только для владельца (DevStiv).",
        "empty_pool_alert": "⚠️ Нет активных элитных прокси по выбранному фильтру.",
    },
    "zh": {
        "owner_subtitle": "控制面板 (Owner)",
        "btn_download": "📥 下载 ({qty})",
        "btn_qty": "🔢 数量: {qty}",
        "btn_scrape_qty": "🎯 抓取上限: {qty}",
        "btn_scrape_country": "🎯 抓取国家: {country}",
        "btn_country": "🌍 国家: {country}",
        "btn_protocols": "🔌 协议",
        "btn_format": "📁 格式: {fmt}",
        "btn_lang": "🌐 语言: {lang}",
        "btn_global_lang": "🌍 全局语言",
        "btn_owner": "👤 联系 Owner",
        "btn_scan": "🚀 后台抓取",
        "btn_purge": "🧹 清理失效",
        "btn_sources": "🌐 源列表 ({count})",
        "btn_latency": "⚡ 延迟: {ms}ms",
        "btn_back": "⬅️ 返回",
        "owner_only_alert": "⛔ 仅限 Owner (DevStiv) 操作。",
        "empty_pool_alert": "⚠️ 当前筛选条件下暂无可用的高匿代理。",
    },
    "ar": {
        "owner_subtitle": "لوحة التحكم (Owner)",
        "btn_download": "📥 تحميل ({qty})",
        "btn_qty": "🔢 الكمية: {qty}",
        "btn_scrape_qty": "🎯 حد الفحص: {qty}",
        "btn_scrape_country": "🎯 دولة الفحص: {country}",
        "btn_country": "🌍 الدولة: {country}",
        "btn_protocols": "🔌 البروتوكولات",
        "btn_format": "📁 الصيغة: {fmt}",
        "btn_lang": "🌐 اللغة: {lang}",
        "btn_global_lang": "🌍 اللغة العامة",
        "btn_owner": "👤 تواصل مع Owner",
        "btn_scan": "🚀 فحص بالخلفية",
        "btn_purge": "🧹 حذف المعطلة",
        "btn_sources": "🌐 المصادر ({count})",
        "btn_latency": "⚡ السرعة: {ms}ms",
        "btn_back": "⬅️ رجوع",
        "owner_only_alert": "⛔ هذا الإجراء مخصص للمالك (DevStiv) فقط.",
        "empty_pool_alert": "⚠️ لا توجد بروكسيات نخبة نشطة تطابق اختيارك الحالي.",
    },
}


def t(lang: str, key: str, **kwargs: object) -> str:
    code = lang.strip().lower() if lang else "es"
    catalog = TRANSLATIONS.get(code, TRANSLATIONS["es"])
    template = catalog.get(key, TRANSLATIONS["es"].get(key, key))
    return template.format(**kwargs) if kwargs else template
