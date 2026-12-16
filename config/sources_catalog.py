"""
Módulo: config/sources_catalog.py
Catálogo de 55 fuentes públicas de proxies (HTTP, HTTPS, SOCKS4, SOCKS5, APIs y HTML).
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PublicSourceSpec:
    source_id: str
    name: str
    url: str
    default_protocol: str  # "http", "https", "socks4", "socks5", "mixed"
    kind: str = "raw"      # "raw", "json_api", "html"


DEFAULT_PUBLIC_SOURCES: tuple[PublicSourceSpec, ...] = (
    # --- TheSpeedX ---
    PublicSourceSpec("thespeedx_http", "TheSpeedX HTTP", "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt", "http"),
    PublicSourceSpec("thespeedx_socks4", "TheSpeedX SOCKS4", "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks4.txt", "socks4"),
    PublicSourceSpec("thespeedx_socks5", "TheSpeedX SOCKS5", "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks5.txt", "socks5"),
    # --- Monosans ---
    PublicSourceSpec("monosans_http", "Monosans HTTP", "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt", "http"),
    PublicSourceSpec("monosans_socks4", "Monosans SOCKS4", "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks4.txt", "socks4"),
    PublicSourceSpec("monosans_socks5", "Monosans SOCKS5", "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks5.txt", "socks5"),
    PublicSourceSpec("monosans_anon_http", "Monosans Anon HTTP", "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies_anonymous/http.txt", "http"),
    PublicSourceSpec("monosans_anon_socks4", "Monosans Anon SOCKS4", "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies_anonymous/socks4.txt", "socks4"),
    PublicSourceSpec("monosans_anon_socks5", "Monosans Anon SOCKS5", "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies_anonymous/socks5.txt", "socks5"),
    # --- ProxyScrape API ---
    PublicSourceSpec("proxyscrape_http", "ProxyScrape HTTP", "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&timeout=5000&country=all&ssl=all&anonymity=elite", "http"),
    PublicSourceSpec("proxyscrape_socks4", "ProxyScrape SOCKS4", "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=socks4&timeout=5000&country=all", "socks4"),
    PublicSourceSpec("proxyscrape_socks5", "ProxyScrape SOCKS5", "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=socks5&timeout=5000&country=all", "socks5"),
    # --- GeoNode JSON API ---
    PublicSourceSpec("geonode_elite", "GeoNode Elite API", "https://proxylist.geonode.com/api/proxy-list?limit=500&page=1&sort_by=lastChecked&sort_type=desc&anonymityLevel=elite", "mixed", kind="json_api"),
    # --- Clarketm & ShiftyTR ---
    PublicSourceSpec("clarketm_http", "Clarketm HTTP", "https://raw.githubusercontent.com/clarketm/proxy-list/master/proxy-list-raw.txt", "http"),
    PublicSourceSpec("shiftytr_http", "ShiftyTR HTTP", "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/http.txt", "http"),
    PublicSourceSpec("shiftytr_https", "ShiftyTR HTTPS", "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/https.txt", "https"),
    PublicSourceSpec("shiftytr_socks4", "ShiftyTR SOCKS4", "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/socks4.txt", "socks4"),
    PublicSourceSpec("shiftytr_socks5", "ShiftyTR SOCKS5", "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/socks5.txt", "socks5"),
    # --- Hookzof & JetKai ---
    PublicSourceSpec("hookzof_socks5", "Hookzof SOCKS5", "https://raw.githubusercontent.com/hookzof/socks5_list/master/proxy.txt", "socks5"),
    PublicSourceSpec("jetkai_http", "JetKai HTTP", "https://raw.githubusercontent.com/jetkai/proxy-list/main/online-proxies/txt/proxies-http.txt", "http"),
    PublicSourceSpec("jetkai_https", "JetKai HTTPS", "https://raw.githubusercontent.com/jetkai/proxy-list/main/online-proxies/txt/proxies-https.txt", "https"),
    PublicSourceSpec("jetkai_socks4", "JetKai SOCKS4", "https://raw.githubusercontent.com/jetkai/proxy-list/main/online-proxies/txt/proxies-socks4.txt", "socks4"),
    PublicSourceSpec("jetkai_socks5", "JetKai SOCKS5", "https://raw.githubusercontent.com/jetkai/proxy-list/main/online-proxies/txt/proxies-socks5.txt", "socks5"),
    # --- Roosterkid ---
    PublicSourceSpec("roosterkid_https", "Roosterkid HTTPS", "https://raw.githubusercontent.com/roosterkid/openproxylist/main/HTTPS_RAW.txt", "https"),
    PublicSourceSpec("roosterkid_socks4", "Roosterkid SOCKS4", "https://raw.githubusercontent.com/roosterkid/openproxylist/main/SOCKS4_RAW.txt", "socks4"),
    PublicSourceSpec("roosterkid_socks5", "Roosterkid SOCKS5", "https://raw.githubusercontent.com/roosterkid/openproxylist/main/SOCKS5_RAW.txt", "socks5"),
    # --- Sunny9577 ---
    PublicSourceSpec("sunny9577_http", "Sunny9577 HTTP", "https://raw.githubusercontent.com/sunny9577/proxy-scraper/master/generated/http_proxies.txt", "http"),
    PublicSourceSpec("sunny9577_socks4", "Sunny9577 SOCKS4", "https://raw.githubusercontent.com/sunny9577/proxy-scraper/master/generated/socks4_proxies.txt", "socks4"),
    PublicSourceSpec("sunny9577_socks5", "Sunny9577 SOCKS5", "https://raw.githubusercontent.com/sunny9577/proxy-scraper/master/generated/socks5_proxies.txt", "socks5"),
    # --- MuRongPIG ---
    PublicSourceSpec("murongpig_http", "MuRongPIG HTTP", "https://raw.githubusercontent.com/MuRongPIG/Proxy-Master/main/http.txt", "http"),
    PublicSourceSpec("murongpig_socks4", "MuRongPIG SOCKS4", "https://raw.githubusercontent.com/MuRongPIG/Proxy-Master/main/socks4.txt", "socks4"),
    PublicSourceSpec("murongpig_socks5", "MuRongPIG SOCKS5", "https://raw.githubusercontent.com/MuRongPIG/Proxy-Master/main/socks5.txt", "socks5"),
    # --- mmpx12 ---
    PublicSourceSpec("mmpx12_http", "mmpx12 HTTP", "https://raw.githubusercontent.com/mmpx12/proxy-list/master/http.txt", "http"),
    PublicSourceSpec("mmpx12_https", "mmpx12 HTTPS", "https://raw.githubusercontent.com/mmpx12/proxy-list/master/https.txt", "https"),
    PublicSourceSpec("mmpx12_socks4", "mmpx12 SOCKS4", "https://raw.githubusercontent.com/mmpx12/proxy-list/master/socks4.txt", "socks4"),
    PublicSourceSpec("mmpx12_socks5", "mmpx12 SOCKS5", "https://raw.githubusercontent.com/mmpx12/proxy-list/master/socks5.txt", "socks5"),
    # --- Zaeem20 ---
    PublicSourceSpec("zaeem20_http", "Zaeem20 HTTP", "https://raw.githubusercontent.com/Zaeem20/FREE_PROXIES_LIST/master/http.txt", "http"),
    PublicSourceSpec("zaeem20_https", "Zaeem20 HTTPS", "https://raw.githubusercontent.com/Zaeem20/FREE_PROXIES_LIST/master/https.txt", "https"),
    PublicSourceSpec("zaeem20_socks4", "Zaeem20 SOCKS4", "https://raw.githubusercontent.com/Zaeem20/FREE_PROXIES_LIST/master/socks4.txt", "socks4"),
    PublicSourceSpec("zaeem20_socks5", "Zaeem20 SOCKS5", "https://raw.githubusercontent.com/Zaeem20/FREE_PROXIES_LIST/master/socks5.txt", "socks5"),
    # --- Proxifly ---
    PublicSourceSpec("proxifly_http", "Proxifly HTTP", "https://cdn.jsdelivr.net/gh/proxifly/free-proxy-list@main/proxies/protocols/http/data.txt", "http"),
    PublicSourceSpec("proxifly_socks4", "Proxifly SOCKS4", "https://cdn.jsdelivr.net/gh/proxifly/free-proxy-list@main/proxies/protocols/socks4/data.txt", "socks4"),
    PublicSourceSpec("proxifly_socks5", "Proxifly SOCKS5", "https://cdn.jsdelivr.net/gh/proxifly/free-proxy-list@main/proxies/protocols/socks5/data.txt", "socks5"),
    # --- Oficialputuid ---
    PublicSourceSpec("oficialputuid_http", "Oficialputuid HTTP", "https://raw.githubusercontent.com/officialputuid/KangProxy/KangProxy/http/http.txt", "http"),
    PublicSourceSpec("oficialputuid_https", "Oficialputuid HTTPS", "https://raw.githubusercontent.com/officialputuid/KangProxy/KangProxy/https/https.txt", "https"),
    PublicSourceSpec("oficialputuid_socks4", "Oficialputuid SOCKS4", "https://raw.githubusercontent.com/officialputuid/KangProxy/KangProxy/socks4/socks4.txt", "socks4"),
    PublicSourceSpec("oficialputuid_socks5", "Oficialputuid SOCKS5", "https://raw.githubusercontent.com/officialputuid/KangProxy/KangProxy/socks5/socks5.txt", "socks5"),
    # --- vakhov ---
    PublicSourceSpec("vakhov_http", "Vakhov HTTP", "https://raw.githubusercontent.com/vakhov/fresh-proxy-list/master/http.txt", "http"),
    PublicSourceSpec("vakhov_https", "Vakhov HTTPS", "https://raw.githubusercontent.com/vakhov/fresh-proxy-list/master/https.txt", "https"),
    PublicSourceSpec("vakhov_socks4", "Vakhov SOCKS4", "https://raw.githubusercontent.com/vakhov/fresh-proxy-list/master/socks4.txt", "socks4"),
    PublicSourceSpec("vakhov_socks5", "Vakhov SOCKS5", "https://raw.githubusercontent.com/vakhov/fresh-proxy-list/master/socks5.txt", "socks5"),
    # --- Páginas HTML públicas ---
    PublicSourceSpec("free_proxy_list_net", "Free-Proxy-List.net", "https://free-proxy-list.net/", "http", kind="html"),
    PublicSourceSpec("sslproxies_org", "SSLProxies.org", "https://www.sslproxies.org/", "https", kind="html"),
    PublicSourceSpec("us_proxy_org", "US-Proxy.org", "https://www.us-proxy.org/", "http", kind="html"),
    PublicSourceSpec("socks_proxy_net", "Socks-Proxy.net", "https://www.socks-proxy.net/", "socks4", kind="html"),
)
