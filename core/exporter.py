"""
Módulo: core/exporter.py
Exporta proxies ELITE verificados a cualquier formato (.txt, .json, .csv, .yaml, .xml, .md, .html, .zip o extensión libre).
Bot: EliteProx
Owner: DevStiv
"""

from __future__ import annotations

import csv
import io
import json
import re
import zipfile
from typing import Iterable

from core.models import ProxyResult


def normalize_extension(ext: str | None, default: str = "txt") -> str:
    if not ext:
        return default
    cleaned = re.sub(r"[^a-zA-Z0-9]", "", ext.strip().lower())
    return cleaned[:12] if cleaned else default


class ProxyExporter:
    """Genera archivos descargables listos para enviar por Telegram."""

    def export(
        self,
        proxies: Iterable[ProxyResult],
        *,
        ext: str = "txt",
        country: str = "ALL",
        include_protocol_prefix: bool = False,
    ) -> tuple[str, bytes, str]:
        """
        Devuelve (nombre_archivo, contenido_bytes, mime_type).
        """
        items = list(proxies)
        clean_ext = normalize_extension(ext, default="txt")
        country_slug = country.strip().lower() or "all"
        base_name = f"eliteprox_proxies_{country_slug}"

        if clean_ext == "zip":
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
                _, txt_bytes, _ = self.export(
                    items,
                    ext="txt",
                    country=country,
                    include_protocol_prefix=include_protocol_prefix,
                )
                _, json_bytes, _ = self.export(items, ext="json", country=country)
                _, csv_bytes, _ = self.export(items, ext="csv", country=country)
                zf.writestr(f"{base_name}.txt", txt_bytes)
                zf.writestr(f"{base_name}.json", json_bytes)
                zf.writestr(f"{base_name}.csv", csv_bytes)
            return f"{base_name}.zip", buf.getvalue(), "application/zip"

        if clean_ext == "json":
            payload = {
                "brand": "EliteProx",
                "owner": "DevStiv",
                "count": len(items),
                "country": country.upper(),
                "proxies": [
                    {
                        "ip": p.ip,
                        "port": p.port,
                        "protocol": p.protocol,
                        "anonymity": p.anonymity,
                        "latency_ms": p.latency_ms,
                        "country": p.country,
                        "uri": p.uri,
                    }
                    for p in items
                ],
            }
            return (
                f"{base_name}.json",
                json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8"),
                "application/json",
            )

        if clean_ext == "csv":
            out = io.StringIO()
            writer = csv.writer(out)
            writer.writerow(["ip", "port", "protocol", "anonymity", "latency_ms", "country", "uri"])
            for p in items:
                writer.writerow([p.ip, p.port, p.protocol, p.anonymity, p.latency_ms or "", p.country, p.uri])
            return f"{base_name}.csv", out.getvalue().encode("utf-8"), "text/csv"

        if clean_ext in {"yaml", "yml"}:
            lines = [
                "brand: EliteProx",
                "owner: DevStiv",
                f"count: {len(items)}",
                "proxies:",
            ]
            for p in items:
                lines.extend(
                    [
                        f"  - ip: {p.ip}",
                        f"    port: {p.port}",
                        f"    protocol: {p.protocol}",
                        f"    anonymity: {p.anonymity}",
                        f"    latency_ms: {p.latency_ms or 0}",
                        f"    country: {p.country}",
                    ]
                )
            return f"{base_name}.{clean_ext}", "\n".join(lines).encode("utf-8"), "application/x-yaml"

        if clean_ext == "xml":
            xml_lines = [
                '<?xml version="1.0" encoding="UTF-8"?>',
                f'<eliteprox owner="DevStiv" count="{len(items)}">',
            ]
            for p in items:
                xml_lines.append(
                    f'  <proxy ip="{p.ip}" port="{p.port}" protocol="{p.protocol}" '
                    f'anonymity="{p.anonymity}" latency_ms="{p.latency_ms or 0}" country="{p.country}" />'
                )
            xml_lines.append("</eliteprox>")
            return f"{base_name}.xml", "\n".join(xml_lines).encode("utf-8"), "application/xml"

        if clean_ext == "md":
            md_lines = [
                "# EliteProx — Lote Verificado",
                f"- **Owner:** DevStiv | **Total:** {len(items)} | **País:** {country.upper()}",
                "",
                "| # | Proxy | Protocolo | Latencia | País | Anonimato |",
                "| :--- | :--- | :--- | :--- | :--- | :--- |",
            ]
            for idx, p in enumerate(items, start=1):
                md_lines.append(
                    f"| {idx} | `{p.endpoint}` | `{p.protocol.upper()}` | `{p.latency_ms} ms` | `{p.country}` | `ELITE` |"
                )
            return f"{base_name}.md", "\n".join(md_lines).encode("utf-8"), "text/markdown"

        if clean_ext == "html":
            rows_html = "\n".join(
                f"<tr><td>{i}</td><td>{p.endpoint}</td><td>{p.protocol.upper()}</td>"
                f"<td>{p.latency_ms} ms</td><td>{p.country}</td><td>ELITE</td></tr>"
                for i, p in enumerate(items, start=1)
            )
            html_doc = (
                "<!DOCTYPE html><html><head><meta charset='utf-8'><title>EliteProx</title>"
                "<style>body{font-family:sans-serif;background:#0f172a;color:#e2e8f0;padding:24px}"
                "table{border-collapse:collapse;width:100%}th,td{border:1px solid #334155;padding:8px;text-align:left}"
                "th{background:#1e293b}</style></head><body>"
                f"<h2>EliteProx — Owner: DevStiv ({len(items)} ELITE)</h2>"
                "<table><thead><tr><th>#</th><th>Proxy</th><th>Protocolo</th><th>Latencia</th><th>País</th><th>Nivel</th></tr></thead>"
                f"<tbody>{rows_html}</tbody></table></body></html>"
            )
            return f"{base_name}.html", html_doc.encode("utf-8"), "text/html"

        plain_lines = [p.uri if include_protocol_prefix else p.endpoint for p in items]
        return f"{base_name}.{clean_ext}", "\n".join(plain_lines).encode("utf-8"), "text/plain"
