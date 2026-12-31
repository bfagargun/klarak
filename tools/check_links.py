#!/usr/bin/env python3
"""Üretilen sitedeki dış bağlantıları denetler.

    python3 build.py && python3 tools/check_links.py

Yalnızca standart kitaplığı kullanır. Sonuç üç gruptur:
  - çalışıyor
  - uyarı   : site yanıt verdi ama otomatik isteği geri çevirdi ya da zaman aşımına uğradı
              (403, 429, 5xx gibi). Tarayıcıda çoğu zaman açılır; elle bakmak yeterlidir.
  - bozuk   : sayfa bulunamadı (404, 410) ya da alan adı yok. Bu durumda betik hata koduyla biter.
              Elle karar vermeyi kolaylaştırmak için rapora sunucunun yönlendirdiği son adres,
              sunucu adı ve hata sayfasının başlığı da yazılır.
"""
from __future__ import annotations

import concurrent.futures
import os
import re
import socket
import ssl
import sys
import urllib.error
import urllib.request
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36 link-check"
TIMEOUT = 25


def collect(dist: Path) -> dict[str, set[str]]:
    """Adres -> bu adresin geçtiği sayfalar."""
    found: dict[str, set[str]] = {}
    for page in sorted(dist.rglob("*.html")):
        html = page.read_text(encoding="utf-8")
        for url in re.findall(r'<a\b[^>]*\shref="(https?://[^"]+)"', html):
            found.setdefault(unescape(url), set()).add(page.relative_to(dist).as_posix())
    return found


def fetch(url: str, method: str) -> int:
    req = urllib.request.Request(url, method=method, headers={
        "User-Agent": AGENT, "Accept": "text/html,application/xhtml+xml,application/pdf;q=0.9,*/*;q=0.8",
        "Accept-Language": "tr,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return resp.status


def clean(text: str, limit: int) -> str:
    """Dış kaynaktan gelen metni rapora yazılabilir hale getirir: tek satır, denetim karakteri yok, kısa."""
    text = re.sub(r"[\x00-\x1f\x7f-\x9f`|<>\[\]]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def describe(err: urllib.error.HTTPError, url: str) -> str:
    """Bulunamayan sayfa için kısa not: durum kodu, son adres, sunucu ve hata sayfasının başlığı."""
    parts = [str(err.code)]
    final = getattr(err, "url", None) or err.filename or ""
    if final and final != url:
        parts.append(f"son adres: {clean(final, 160)}")
    server = err.headers.get("Server") if err.headers else None
    if server:
        parts.append(f"sunucu: {clean(server, 40)}")
    try:
        body = err.read(16384).decode("utf-8", "replace")
    except Exception:  # not yalnızca bilgi içindir; gövde okunamazsa denetim yine sürer
        body = ""
    title = re.search(r"<title[^>]*>(.*?)</title>", body, re.I | re.S)
    if title and clean(unescape(title.group(1)), 80):
        parts.append(f"sayfa başlığı: {clean(unescape(title.group(1)), 80)}")
    return "; ".join(parts)


def check(url: str) -> tuple[str, str, str]:
    """(adres, durum, açıklama) döndürür; durum: ok | warn | bad"""
    last = ""
    for method in ("HEAD", "GET"):
        try:
            status = fetch(url, method)
            if status < 400:
                return url, "ok", str(status)
            last = str(status)
        except urllib.error.HTTPError as err:
            last = str(err.code)
            if err.code in (404, 410) and method == "GET":
                return url, "bad", describe(err, url)
        except urllib.error.URLError as err:
            reason = err.reason
            if isinstance(reason, socket.gaierror):
                return url, "bad", "alan adı bulunamadı"
            last = f"bağlantı hatası: {reason}"
        except (TimeoutError, socket.timeout):
            last = "zaman aşımı"
        except (ssl.SSLError, ConnectionError, OSError) as err:
            last = f"bağlantı hatası: {err}"
    return url, "warn", last


def main() -> int:
    dist = ROOT / "dist"
    if not dist.exists():
        print("dist/ yok. Önce: python3 build.py", file=sys.stderr)
        return 2
    links = collect(dist)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        results = sorted(pool.map(check, sorted(links)))

    groups = {"ok": [], "warn": [], "bad": []}
    for url, state, note in results:
        groups[state].append((url, note))

    lines = [f"## Dış bağlantı denetimi", "",
             f"{len(results)} bağlantı: {len(groups['ok'])} çalışıyor, {len(groups['warn'])} uyarı, {len(groups['bad'])} bozuk.", ""]
    for state, title in (("bad", "Bozuk"), ("warn", "Uyarı (elle bakın)")):
        if groups[state]:
            lines += [f"### {title}", ""]
            for url, note in groups[state]:
                pages = ", ".join(sorted(links[url]))
                lines.append(f"- {url} ({note}) · geçtiği sayfalar: {pages}")
            lines.append("")
    report = "\n".join(lines)
    print(report)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(report + "\n")
    return 1 if groups["bad"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
