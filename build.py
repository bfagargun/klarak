#!/usr/bin/env python3
"""Siteyi üretir.

    python3 build.py              # dist/ klasörünü üretir (yayınlanan budur)
    python3 build.py --preview    # bağlantılar .../index.html ile biter (dosyadan açmak için)
    python3 build.py --serve      # üretir ve http://localhost:8000 adresinde sunar

Yalnızca Python 3.11+ standart kitaplığını kullanır; kurulacak paket yoktur.
Metinler content/*.toml dosyalarındadır, görünüm src/ klasöründedir.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import tomllib
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
import templates as T  # noqa: E402
import toolpages  # noqa: E402,F401  (araç sayfalarını T.PAGE_FUNCS içine kaydeder)
import learnpages  # noqa: E402  (uygulama dosyası; aşama sayfalarının adresleri içerikten türer)
import notepages  # noqa: E402  (yöntem notları; her notun adresi içerikten türer)

LANGS = ("tr", "en")

# Sayfa anahtarı -> her dildeki adres (site köküne göre, sonda / ile)
PAGES = {
    "home": {"tr": "", "en": "en/"},
    "guide": {"tr": "rehber/", "en": "en/guide/"},
    "ethics": {"tr": "etik-kurul/", "en": "en/ethics-committee/"},
    "journey": {"tr": "doktora-yolu/", "en": "en/phd-journey/"},
    "masters": {"tr": "yuksek-lisans-yolu/", "en": "en/masters-journey/"},
    "practice": {"tr": "uygulama-dosyasi/", "en": "en/practice-dossier/"},
    "notes": {"tr": "yontem-notlari/", "en": "en/method-notes/"},
    "faq": {"tr": "sss/", "en": "en/faq/"},
    "tools": {"tr": "araclar/", "en": "en/tools/"},
    "samplesize": {"tr": "araclar/orneklem-buyuklugu/", "en": "en/tools/sample-size/"},
    "route": {"tr": "araclar/basvuru-yolu/", "en": "en/tools/application-route/"},
    "reporting": {"tr": "araclar/raporlama-kilavuzu/", "en": "en/tools/reporting-guideline/"},
    "stattest": {"tr": "araclar/istatistiksel-test/", "en": "en/tools/statistical-test/"},
    "plan": {"tr": "araclar/arastirma-plani/", "en": "en/tools/research-plan/"},
    "checklist": {"tr": "araclar/basvuru-denetim-listesi/", "en": "en/tools/application-checklist/"},
    "competency": {"tr": "yeterlilik-haritasi/", "en": "en/competency-map/"},
    "search": {"tr": "ara/", "en": "en/search/"},
    "resources": {"tr": "kaynaklar/", "en": "en/resources/"},
    "glossary": {"tr": "sozluk/", "en": "en/glossary/"},
    "program": {"tr": "program/", "en": "en/programme/"},
    "about": {"tr": "hakkinda/", "en": "en/about/"},
    "contribute": {"tr": "katki/", "en": "en/contribute/"},
}

FORBIDDEN = {"\u2014": "uzun tire", "\u2013": "kısa tire"}  # yazım kuralı: tire kullanılmaz


class BuildError(Exception):
    pass


# ---------------------------------------------------------------- içerik

def load_toml(path: Path) -> dict:
    with path.open("rb") as fh:
        return tomllib.load(fh)


def walk_strings(node, path=""):
    if isinstance(node, str):
        yield path, node
    elif isinstance(node, dict):
        for k, v in node.items():
            yield from walk_strings(v, f"{path}.{k}" if path else k)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk_strings(v, f"{path}[{i}]")


def check_bilingual(node, path, errors):
    """Türkçesi olan her metnin İngilizcesi de (ve tersi) olmalı."""
    if isinstance(node, dict):
        if "tr" in node or "en" in node:
            for lang in LANGS:
                val = node.get(lang)
                if val is None or (isinstance(val, str) and not val.strip()):
                    errors.append(f"{path}: '{lang}' metni eksik")
        for k, v in node.items():
            check_bilingual(v, f"{path}.{k}" if path else k, errors)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            check_bilingual(v, f"{path}[{i}]", errors)


def fill(node, site: dict, lang: str | None = None):
    """Metinlerdeki yer tutucuları doldurur: {name}, {expansion}, {expansion_tr}, {expansion_en}.

    Böylece sitenin adı yalnızca site.toml içinde yazılır.
    """
    if isinstance(node, str):
        exp = site["expansion"]
        return (node.replace("{name}", site["name"])
                    .replace("{expansion_tr}", exp["tr"]).replace("{expansion_en}", exp["en"])
                    .replace("{expansion}", exp[lang or "tr"]))
    if isinstance(node, dict):
        return {k: fill(v, site, k if k in LANGS else lang) for k, v in node.items()}
    if isinstance(node, list):
        return [fill(v, site, lang) for v in node]
    return node


def image_stamp(site: dict, content: dict) -> str:
    """Paylaşım görsellerinin hangi metinle üretildiğini gösteren kısa özet."""
    raw = json.dumps(T.og_text(site, content), ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def validate(site: dict, content: dict) -> None:
    errors: list[str] = []
    for name, data in {"site": site, **content}.items():
        check_bilingual(data, name, errors)
        for path, text in walk_strings(data, name):
            for ch, label in FORBIDDEN.items():
                if ch in text:
                    errors.append(f"{path}: {label} ({ch}) kullanılmış, '-' ya da virgül kullanın")
            # Metin içi bağlantının adresi ilk ")" işaretinde biter ve kesme işareti tipografik olur:
            # adreste parantez ya da kesme işareti varsa yüzde kodlamasıyla yazılmalı (%28, %29, %27).
            for m in T._LINK.finditer(text):
                if "(" in m.group(2) or "'" in m.group(2):
                    errors.append(f"{path}: bağlantı adresinde parantez ya da kesme işareti var, %28 %29 %27 olarak yazın ({m.group(2)[:70]})")

    terms = content["glossary"]["term"]
    seen: dict[str, str] = {}
    for term in terms:
        if term["id"] in seen:
            errors.append(f"glossary: '{term['id']}' kimliği iki kez kullanılmış")
        seen[term["id"]] = term["tr"]
        if term["group"] not in content["glossary"]["groups"]:
            errors.append(f"glossary: '{term['id']}' için bilinmeyen grup '{term['group']}'")
    en_slugs = [T.slugify(t["en"]) for t in terms]
    for slug in {s for s in en_slugs if en_slugs.count(s) > 1}:
        errors.append(f"glossary: İngilizce adres '{slug}' iki terimde aynı")
    ids = set(seen)
    for term in terms:
        for ref in term.get("see", []):
            if ref not in ids:
                errors.append(f"glossary: '{term['id']}' içindeki 'see' başvurusu bulunamadı: {ref}")

    cats = content["resources"]["categories"]
    urls: dict[str, str] = {}
    for res in content["resources"]["resource"]:
        if res["cat"] not in cats:
            errors.append(f"resources: '{res['title']}' için bilinmeyen başlık '{res['cat']}'")
        if not res["url"].startswith("https://"):
            errors.append(f"resources: '{res['title']}' adresi https:// ile başlamalı")
        if res["url"] in urls:
            errors.append(f"resources: aynı adres iki kez var: {res['url']}")
        urls[res["url"]] = res["title"]

    try:
        errors += T.validate_tags(content)
        errors += toolpages.validate_coverage(content)
        errors += learnpages.validate(content)
        errors += notepages.validate(content)
    except (KeyError, ValueError) as err:
        errors.append(f"uygulama dosyası: {err}")

    if errors:
        raise BuildError("İçerik hataları:\n  - " + "\n  - ".join(errors))


def all_pages(content: dict) -> dict:
    """Sabit sayfalar ve adresi içerikten türeyen sayfalar (uygulama dosyasının aşamaları)."""
    return {**PAGES, **learnpages.extra_pages(content), **notepages.extra_pages(content)}


def load_all() -> tuple[dict, dict]:
    site = load_toml(ROOT / "site.toml")
    site = fill(site, site)
    content = {p.stem: fill(load_toml(p), site) for p in sorted((ROOT / "content").glob("*.toml"))}
    return site, content


# ---------------------------------------------------------------- çıktı

def asset_versions(assets: Path) -> dict[str, str]:
    out = {}
    for path in sorted(assets.rglob("*")):
        if path.is_file():
            out[path.relative_to(assets).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()[:10]
    return out


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def build(out: Path, preview: bool = False) -> list[Path]:
    site, content = load_all()
    validate(site, content)
    stamp_file = ROOT / "tools" / "images.stamp"
    if not stamp_file.exists() or stamp_file.read_text(encoding="utf-8").strip() != image_stamp(site, content):
        raise BuildError("Site adı ya da ana sayfa başlığı değişmiş; paylaşım görselleri eski kaldı.\n"
                         "  Önce şunu çalıştırın: python3 tools/make_images.py")

    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    shutil.copytree(ROOT / "src" / "assets", out / "assets")
    versions = asset_versions(out / "assets")

    pages = all_pages(content)
    written = []
    for key, paths in pages.items():
        for lang in LANGS:
            ctx = T.Ctx(lang=lang, key=key, site=site, content=content, pages=pages,
                        versions=versions, preview=preview)
            target = out / paths[lang] / "index.html"
            write(target, T.render_page(ctx))
            written.append(target)

    base_path = T.base_path(site["url"])
    ctx404 = T.Ctx(lang="tr", key="home", site=site, content=content, pages=pages,
                   versions=versions, preview=preview, root_override=base_path)
    write(out / "404.html", T.render_404(ctx404))
    written.append(out / "404.html")

    write(out / "sitemap.xml", T.sitemap(site, pages, LANGS))
    write(out / "robots.txt", T.robots(site))
    write(out / "site.webmanifest", json.dumps(T.manifest(site), ensure_ascii=False, indent=2) + "\n")
    write(out / ".nojekyll", "")
    return written


# ---------------------------------------------------------------- denetim

class _Collector(HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.links: list[str] = []
        self.stack: list[str] = []
        self.problems: list[str] = []
        self.in_svg = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        for attr in ("href", "src"):
            if attr in a and a[attr] is not None:
                self.links.append(a[attr])
        if tag == "svg":
            self.in_svg += 1
        if tag not in self.VOID and not self.in_svg:
            self.stack.append(tag)
        elif self.in_svg and tag == "svg":
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        for attr in ("href", "src"):
            if attr in a and a[attr] is not None:
                self.links.append(a[attr])

    def handle_endtag(self, tag):
        if tag == "svg":
            self.in_svg -= 1
        elif self.in_svg:
            return
        if tag in self.VOID:
            return
        if not self.stack or self.stack[-1] != tag:
            self.problems.append(f"</{tag}> beklenmiyordu (açık olan: {self.stack[-1] if self.stack else 'yok'})")
            if tag in self.stack:
                while self.stack and self.stack.pop() != tag:
                    pass
        else:
            self.stack.pop()


def check_output(out: Path, pages: list[Path]) -> list[str]:
    """Üretilen sayfalarda bozuk iç bağlantı, yinelenen kimlik ve kapanmamış etiket arar."""
    problems: list[str] = []
    parsed: dict[Path, _Collector] = {}
    for page in pages:
        col = _Collector()
        col.feed(page.read_text(encoding="utf-8"))
        if col.stack:
            col.problems.append(f"kapanmamış etiketler: {col.stack}")
        dupes = {i for i in col.ids if col.ids.count(i) > 1}
        if dupes:
            col.problems.append(f"yinelenen id: {sorted(dupes)}")
        parsed[page] = col
        problems += [f"{page.relative_to(out)}: {p}" for p in col.problems]

    for page, col in parsed.items():
        if page.name == "404.html":
            continue  # 404 sayfası kök yoluna göre mutlak bağlantı kullanır
        for link in col.links:
            if re.match(r"^(https?:|mailto:|data:|#$)", link):
                continue
            target, _, anchor = link.partition("#")
            target = target.split("?")[0]
            dest = page if target == "" else (page.parent / target).resolve()
            if dest.is_dir():
                dest = dest / "index.html"
            if not dest.exists():
                problems.append(f"{page.relative_to(out)}: bozuk bağlantı {link}")
                continue
            if anchor and dest.suffix == ".html":
                if dest not in parsed:
                    c = _Collector()
                    c.feed(dest.read_text(encoding="utf-8"))
                    parsed_ids = c.ids
                else:
                    parsed_ids = parsed[dest].ids
                if anchor not in parsed_ids:
                    problems.append(f"{page.relative_to(out)}: hedefte #{anchor} yok ({link})")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description="Siteyi üretir")
    ap.add_argument("--out", default="dist", help="çıktı klasörü (varsayılan: dist)")
    ap.add_argument("--preview", action="store_true", help="bağlantıları index.html ile bitir")
    ap.add_argument("--serve", action="store_true", help="üretip yerelde sun")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()

    out = (ROOT / args.out).resolve()
    try:
        pages = build(out, preview=args.preview)
    except BuildError as err:
        print(err, file=sys.stderr)
        return 1
    problems = check_output(out, pages)
    if problems:
        print("Çıktı hataları:\n  - " + "\n  - ".join(problems), file=sys.stderr)
        return 1
    shown = out.relative_to(ROOT) if out.is_relative_to(ROOT) else out
    print(f"Tamam: {len(pages)} sayfa -> {shown}/")

    if args.serve:
        import functools
        import http.server
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(out))
        print(f"http://localhost:{args.port}  (durdurmak için Ctrl+C)")
        with http.server.ThreadingHTTPServer(("127.0.0.1", args.port), handler) as srv:
            try:
                srv.serve_forever()
            except KeyboardInterrupt:
                pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
