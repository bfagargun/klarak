"""Sayfa şablonları.

HTML burada üretilir. Metinler content/*.toml dosyalarından, site adı ve adresi
site.toml dosyasından gelir. Bu dosyada sayfada görünen metin yoktur.
"""
from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass

esc = html.escape

MONTHS = {
    "tr": ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"],
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
}
# Menü: tek başına bir sayfa ya da (grup anahtarı, sayfalar) çifti.
# Grup adları content/ui.toml içindeki [nav_group], alt menüdeki kısa açıklamalar [nav_desc] bölümündedir.
NAV = (
    ("guides", ("guide", "ethics", "practice", "notes", "faq")),
    ("toolbox", ("tools", "samplesize", "route", "reporting", "stattest", "plan", "checklist", "competency")),
    "resources",
    "glossary",
    ("programme", ("program", "journey", "masters")),
    ("site", ("about", "contribute")),
)
# Başka bölümlerin site içi aramaya kayıt eklemesi için: işlev(ctx, add). Bkz. toolpages.search_entries.
SEARCH_HOOKS: list = []
# Adresi içerikten türeyen sayfalar (ör. "practice-3"): anahtarın ön eki menüdeki üst sayfayı gösterir.
PARENTS = {"practice": "practice", "note": "notes"}
TR_ALPHA = "abcçdefgğhıijklmnoöpqrsştuüvwxyz"
FOLD = str.maketrans({"ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u", "â": "a", "î": "i", "û": "u", "é": "e"})


# ------------------------------------------------------------------ yardımcılar

def tr_lower(s: str) -> str:
    return s.replace("I", "ı").replace("İ", "i").lower()


def tr_upper(s: str) -> str:
    return s.replace("i", "İ").replace("ı", "I").upper()


def fold(s: str) -> str:
    """Aramada kullanılan sade biçim: küçük harf, Türkçe harfler sadeleştirilmiş."""
    return tr_lower(s).translate(FOLD)


def sort_key(s: str, lang: str):
    if lang == "tr":
        return [TR_ALPHA.index(c) + 1 if c in TR_ALPHA else 0 for c in tr_lower(s) if c.isalnum() or c == " "]
    return [c for c in s.lower() if c.isalnum() or c == " "]


def first_letter(s: str, lang: str) -> str:
    for ch in s:
        if ch.isalpha():
            return tr_upper(ch) if lang == "tr" else ch.upper()
    return "#"


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", fold(s)).strip("-")


def fmt_date(iso: str, lang: str) -> str:
    y, m, d = iso.split("-")
    return f"{int(d)} {MONTHS[lang][int(m) - 1]} {y}"


def base_path(url: str) -> str:
    """https://alan.adi/yol -> /yol/ ; https://alan.adi -> /"""
    path = re.sub(r"^https?://[^/]+", "", url.rstrip("/"))
    return (path + "/") if path else "/"


@dataclass
class Ctx:
    lang: str
    key: str
    site: dict
    content: dict
    pages: dict
    versions: dict
    preview: bool = False
    root_override: str | None = None

    @property
    def other(self) -> str:
        return "en" if self.lang == "tr" else "tr"

    @property
    def ui(self) -> dict:
        return self.content["ui"]

    def t(self, node):
        """İki dilli düğümden bu sayfanın dilini seçer."""
        if isinstance(node, dict) and ("tr" in node or "en" in node):
            return node[self.lang]
        return node

    @property
    def nav_key(self) -> str:
        """Menüde işaretlenecek sayfa: alt sayfalarda üst sayfanın anahtarı."""
        prefix, dash, _ = self.key.partition("-")
        return PARENTS.get(prefix, self.key) if dash else self.key

    @property
    def root(self) -> str:
        if self.root_override is not None:
            return self.root_override
        return "../" * self.pages[self.key][self.lang].count("/")

    def href(self, key: str, lang: str | None = None, anchor: str = "", query: str = "") -> str:
        url = self.root + self.pages[key][lang or self.lang]
        if self.preview:
            url += "index.html"
        elif url == "":
            url = "./"
        return url + (f"?{query}" if query else "") + (f"#{anchor}" if anchor else "")

    def asset(self, path: str) -> str:
        ver = self.versions.get(path)
        return f"{self.root}assets/{path}" + (f"?v={ver}" if ver and not self.preview else "")

    def abs(self, key: str | None = None, lang: str | None = None) -> str:
        return self.site["url"].rstrip("/") + "/" + self.pages[key or self.key][lang or self.lang]

    def abs_asset(self, path: str) -> str:
        return self.site["url"].rstrip("/") + "/assets/" + path

    def term_anchor(self, term_id: str) -> str:
        for term in self.content["glossary"]["term"]:
            if term["id"] == term_id:
                return term["id"] if self.lang == "tr" else slugify(term["en"])
        raise KeyError(f"sözlükte '{term_id}' yok")


_LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
# Tipografik kesme işareti: sözcük içinde (Türkiye'de, researcher's) ve çoğul iyelikte (members' calendars).
_APOS = re.compile(r"(?<=\w)'(?=\w)|(?<=s)'(?=[\s.,;:)]|$)")


def inline(ctx: Ctx, text: str) -> str:
    """Metin içi küçük biçimlendirme: **kalın**, *italik*, `kod`, [metin](adres).

    Adres olarak page:kaynaklar-anahtarı ya da term:terim-kimliği de yazılabilir:
    [kaynak rehberi](page:resources)   [randomizasyon](term:randomizasyon)
    """
    s = esc(text, quote=False)
    s = _APOS.sub("\u2019", s)

    def link(m: re.Match) -> str:
        label, target = m.group(1), html.unescape(m.group(2))
        if target.startswith("page:"):
            key, _, anchor = target[5:].partition("#")
            return f'<a href="{ctx.href(key, anchor=anchor)}">{label}</a>'
        if target.startswith("term:"):
            return f'<a href="{ctx.href("glossary", anchor=ctx.term_anchor(target[5:]))}">{label}</a>'
        return external(ctx, target, label)

    s = _LINK.sub(link, s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", s)
    return s


def nice(text: str) -> str:
    """Kaçışlanmış düz metin; sözcük içindeki kesme işareti tipografik olur (Investigator\u2019s)."""
    return _APOS.sub("\u2019", esc(text, quote=False))


def plain(text: str) -> str:
    """Biçimlendirme işaretlerini atar (açıklama etiketleri ve arama verisi için)."""
    s = _LINK.sub(r"\1", text).replace("`", "")
    return re.sub(r"\*+([^*]+)\*+", r"\1", s)


def external(ctx: Ctx, url: str, label_html: str, cls: str = "") -> str:
    hint = esc(ctx.t(ctx.ui["a11y"]["external"]))
    c = f' class="{cls}"' if cls else ""
    return (f'<a{c} href="{esc(url)}" target="_blank" rel="noopener">{label_html}'
            f'<span class="sr-only"> ({hint})</span></a>')


def domain_tags(ctx: Ctx, domains, level: int | None = None) -> str:
    """Yeterlilik alanı (ve isteğe bağlı düzey) etiketleri; alan etiketi yeterlilik haritasına gider."""
    comp, lab = ctx.content["competency"], ctx.ui["tags"]
    by_id = {d["id"]: d for d in comp["domain"]}
    out = []
    for n in domains:
        d = by_id[n]
        anchor = ("alan-" if ctx.lang == "tr" else "domain-") + str(n)
        out.append(f'<a class="dtag" href="{ctx.href("competency", anchor=anchor)}" title="{esc(d[ctx.lang])}">'
                   f'<span class="sr-only">{nice(ctx.t(lab["domain"]))} </span><span class="dtag-no">{n}</span>'
                   f'{esc(ctx.t(d["short"]))}</a>')
    if level:
        name = next(x["name"] for x in comp["level"] if x["value"] == level)
        out.append(f'<span class="dtag dtag-level"><span class="sr-only">{nice(ctx.t(lab["level"]))}: </span>{nice(ctx.t(name))}</span>')
    return f'<span class="dtags">{"".join(out)}</span>'


# Ana sayfadaki "Uygulayarak öğrenin" bölümünün panelleri. Uygulama dosyası ve yöntem notları
# (src/learnpages.py, src/notepages.py) buraya birer işlev ekler; işlev ctx alır, panelin HTML'ini döndürür.
HOME_PANELS: list = []


# Etiketlenen içerik türleri, sayfadaki sırayla. Her tür content/ui.toml [tags.kinds] içinde adlandırılır.
TAG_KINDS = ("resources", "terms", "steps", "tools", "notes", "stages")


def tagged(content: dict) -> dict:
    """Etiketli içerik: {tür: [(alanlar, düzey, öğe), ...]}.

    Kaynak, terim, rehber adımı, araç ve yöntem notu tek bir alana bağlanır;
    uygulama dosyasının bir aşaması birden çok alana bağlanabilir.
    """
    return {
        "resources": [([x["domain"]], x["level"], x) for x in content["resources"]["resource"]],
        "terms": [([x["domain"]], x["level"], x) for x in content["glossary"]["term"]],
        "steps": [([x["domain"]], x["level"], x) for x in content["guide"]["step"]],
        "tools": [([x["domain"]], x["level"], x) for x in content["tools"]["hub"]["tool"]],
        "notes": [([v["domain"]], v["level"], v) for k, v in sorted(content.items()) if k.startswith("note_")],
        "stages": [(v["domains"], v["level"], v) for k, v in sorted(content.items())
                   if k.startswith("practice_") and "domains" in v],
    }


def validate_tags(content: dict) -> list[str]:
    """Her etiketli öğenin alanı 1-8, düzeyi 1-3 arasında olmalı."""
    errors = []
    names = {"resources": "resources.toml [[resource]]", "terms": "glossary.toml [[term]]", "steps": "guide.toml [[step]]",
             "tools": "tools.toml [[hub.tool]]", "notes": "note_*.toml", "stages": "practice_*.toml"}
    domains = {d["id"] for d in content["competency"]["domain"]}
    levels = {x["value"] for x in content["competency"]["level"] if x["value"] > 0}
    checks = {
        "resources": [(x.get("domain"), x.get("level"), str(x.get("title"))[:40]) for x in content["resources"]["resource"]],
        "terms": [(x.get("domain"), x.get("level"), x.get("id")) for x in content["glossary"]["term"]],
        "steps": [(x.get("domain"), x.get("level"), x.get("id")) for x in content["guide"]["step"]],
        "tools": [(x.get("domain"), x.get("level"), x.get("page")) for x in content["tools"]["hub"]["tool"]],
    }
    for kind, rows in checks.items():
        for domain, level, label in rows:
            if domain not in domains:
                errors.append(f"{names[kind]}: '{label}' için domain 1-8 arasında olmalı (bulunan: {domain!r})")
            if level not in levels:
                errors.append(f"{names[kind]}: '{label}' için level 1-3 arasında olmalı (bulunan: {level!r})")
    return errors


def facet_controls(ctx: Ctx, items: list, ident: str) -> str:
    """Yeterlilik alanı ve düzey süzgeçleri. Seçeneklerde o alandaki ya da düzeydeki öğe sayısı yazar;
    hiç öğesi olmayan seçenek kapalı gelir, böylece boşluk da görünür."""
    comp, lab, t = ctx.content["competency"], ctx.ui["tags"], ctx.t
    d_opts = [f'<option value="">{nice(t(lab["all_domains"]))}</option>']
    for d in comp["domain"]:
        n = sum(1 for x in items if x["domain"] == d["id"])
        d_opts.append(f'<option value="{d["id"]}"{"" if n else " disabled"}>{d["id"]} \u00b7 {esc(t(d["short"]))} ({n})</option>')
    l_opts = [f'<option value="">{nice(t(lab["all_levels"]))}</option>']
    for lv in comp["level"]:
        if lv["value"] > 0:
            n = sum(1 for x in items if x["level"] == lv["value"])
            l_opts.append(f'<option value="{lv["value"]}"{"" if n else " disabled"}>{nice(t(lv["name"]))} ({n})</option>')
    anchor = "h-coverage"
    return f"""<div class="facets" role="group" aria-label="{esc(t(lab['facets']))}">
<label class="facet" for="{ident}-d"><span class="facet-label">{nice(t(lab['domain']))}</span>
<span class="facet-box"><select id="{ident}-d" data-facet="domain" data-param="d">{''.join(d_opts)}</select></span></label>
<label class="facet" for="{ident}-l"><span class="facet-label">{nice(t(lab['level']))}</span>
<span class="facet-box"><select id="{ident}-l" data-facet="level" data-param="l">{''.join(l_opts)}</select></span></label>
<button class="facet-clear" type="button" data-facet-clear hidden>{nice(t(lab['clear']))}</button>
<a class="facet-help" href="{ctx.href('competency', anchor=anchor)}">{nice(t(lab['help']))}</a>
</div>"""


# ------------------------------------------------------------------ simgeler

def icon(name: str) -> str:
    paths = {
        "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
        "ext": '<path d="M9 7h8v8M17 7 7 17"/>',
        "search": '<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/>',
        "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2.5M12 19v2.5M2.5 12H5M19 12h2.5M5.3 5.3l1.8 1.8M16.9 16.9l1.8 1.8M5.3 18.7l1.8-1.8M16.9 7.1l1.8-1.8"/>',
        "moon": '<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z"/>',
        "menu": '<path d="M4 7h16M4 12h16M4 17h16"/>',
        "close": '<path d="M6 6l12 12M18 6 6 18"/>',
        "chevron": '<path d="m6 9 6 6 6-6"/>',
        "shuffle": '<path d="M4 7h3.5c3 0 4.5 10 8 10H20M4 17h3.5c1.2 0 2.1-1.4 3-3.2M13.5 10.200c.9-1.8 1.800-3.200 3-3.200H20M17.500 4.500 20 7l-2.500 2.500M17.500 14.500 20 17l-2.500 2.500"/>',
    }
    return (f'<svg class="icon icon-{name}" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" '
            f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{paths[name]}</svg>')


# Logo: tek gövdeden ayrılan iki paralel kol (randomizasyon ve iki çalışma kolu).
# Sitenin adından bağımsızdır; ad değişse de aynı kalır. tools/make_images.py aynı ölçüleri kullanır.
LOGO_STEM = "M6 16h6.5"
LOGO_ARM_A = "M12.5 16c4.2 0 3.3-6 7.5-6h6"
LOGO_ARM_B = "M12.5 16c4.2 0 3.3 6 7.5 6h6"


def logo(cls: str = "logo") -> str:
    return (f'<svg class="{cls}" viewBox="0 0 32 32" width="32" height="32" aria-hidden="true" focusable="false">'
            '<rect class="logo-bg" width="32" height="32" rx="8"/>'
            f'<path class="logo-arm-a" d="{LOGO_ARM_A}"/>'
            f'<path class="logo-arm-b" d="{LOGO_ARM_B}"/>'
            f'<path class="logo-stem" d="{LOGO_STEM}"/></svg>')


def lockup(ctx: Ctx) -> str:
    """Logo: işaret, tek parça yazılan ad ve altında adın açılımı (üst bilgi ve alt bilgi aynı kalıbı kullanır)."""
    site = ctx.site
    # İki satırın arasındaki boşluk ekran okuyucular içindir: ad ile açılım tek sözcük gibi okunmasın.
    return (f'{logo()}<span class="brand-text"><span class="brand-name">{esc(site["name"])}</span> '
            f'<span class="brand-sub">{nice(ctx.t(site["expansion"]))}</span></span>')


# ------------------------------------------------------------------ çatı

def head(ctx: Ctx, title: str, desc: str, extra: str = "") -> str:
    site = ctx.site
    name = esc(site["name"])
    robots = "" if site.get("indexable") else '<meta name="robots" content="noindex, nofollow">\n'
    locale = {"tr": "tr_TR", "en": "en_US"}
    og_img = ctx.abs_asset(f"img/og-{ctx.lang}.png")
    theme_boot = ("(function(){var d=document.documentElement;d.classList.add('js');"
                  "try{var t=localStorage.getItem('site-theme');"
                  "if(t==='dark'||t==='light')d.setAttribute('data-theme',t)}catch(e){}})();")
    return f"""<!DOCTYPE html>
<html lang="{ctx.lang}" data-root="{ctx.root}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{robots}<link rel="canonical" href="{ctx.abs()}">
<link rel="alternate" hreflang="tr" href="{ctx.abs(lang='tr')}">
<link rel="alternate" hreflang="en" href="{ctx.abs(lang='en')}">
<link rel="alternate" hreflang="x-default" href="{ctx.abs(lang='tr')}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{name}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{ctx.abs()}">
<meta property="og:image" content="{og_img}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="{locale[ctx.lang]}">
<meta property="og:locale:alternate" content="{locale[ctx.other]}">
<meta name="twitter:card" content="summary_large_image">
<meta name="color-scheme" content="only light">
<meta name="theme-color" content="#F3F6F7">
<link rel="icon" href="{ctx.asset('img/favicon.svg')}" type="image/svg+xml">
<link rel="icon" href="{ctx.asset('img/icon-32.png')}" type="image/png" sizes="32x32">
<link rel="apple-touch-icon" href="{ctx.asset('img/apple-touch-icon.png')}">
<link rel="manifest" href="{ctx.root}site.webmanifest">
<link rel="preload" href="{ctx.root}assets/fonts/ibm-plex-sans-latin-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{ctx.root}assets/fonts/newsreader-display-latin-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{ctx.asset('css/site.css')}">
<script>{theme_boot}</script>
{extra}</head>
"""


def header(ctx: Ctx) -> str:
    ui, t = ctx.ui, ctx.t
    items = []
    for entry in NAV:
        if isinstance(entry, str):
            cur = ' aria-current="page"' if entry == ctx.key else ""
            items.append(f'<li><a class="nav-link" href="{ctx.href(entry)}"{cur}>{nice(t(ui["nav"][entry]))}</a></li>')
            continue
        group, keys = entry
        subs = []
        for key in keys:
            cur = ' aria-current="page"' if key == ctx.key else (' aria-current="true"' if key == ctx.nav_key else "")
            subs.append(f'<li><a href="{ctx.href(key)}"{cur}><span class="nav-sub-title">{nice(t(ui["nav"][key]))}</span>'
                        f'<span class="nav-sub-desc">{nice(t(ui["nav_desc"][key]))}</span></a></li>')
        on = " is-current" if ctx.nav_key in keys else ""
        wide = " nav-sub-wide" if len(keys) > 4 else ""
        items.append(f'<li class="nav-group{on}"><button class="nav-btn" type="button" aria-expanded="false" aria-controls="nav-{group}">'
                     f'{esc(t(ui["nav_group"][group]))}{icon("chevron")}</button>\n'
                     f'<ul class="nav-sub{wide}" id="nav-{group}">\n{chr(10).join(subs)}\n</ul></li>')
    names = {"tr": "Türkçe", "en": "English"}
    langs = []
    for code in ("tr", "en"):
        if code == ctx.lang:
            langs.append(f'<span class="lang-on" aria-current="true"><abbr title="{names[code]}">{code.upper()}</abbr></span>')
        else:
            langs.append(f'<a class="lang-off" href="{ctx.href(ctx.key, lang=code)}" lang="{code}" hreflang="{code}">'
                         f'<abbr title="{names[code]}">{code.upper()}</abbr></a>')
    return f"""<header class="site-header">
<div class="wrap header-row">
<a class="brand" href="{ctx.href('home')}" aria-label="{esc(ctx.site['name'])} {esc(t(ctx.site['expansion']))}, {esc(t(ui['nav']['home']))}">{lockup(ctx)}</a>
<nav class="site-nav" id="site-nav" aria-label="{esc(t(ui['a11y']['nav']))}">
<ul class="nav-list">
{chr(10).join(items)}
</ul>
<div class="nav-extra">
<button class="theme-toggle theme-row" type="button" data-label-dark="{esc(t(ui['a11y']['theme_dark']))}" data-label-light="{esc(t(ui['a11y']['theme_light']))}">{icon('moon')}{icon('sun')}<span class="theme-row-label">{esc(t(ui['a11y']['theme_dark']))}</span></button>
</div>
</nav>
<div class="header-tools">
<a class="tool-btn search-link" href="{ctx.href('search')}" aria-label="{esc(t(ui['nav']['search']))}"{' aria-current="page"' if ctx.key == 'search' else ''}>{icon('search')}</a>
<div class="lang" role="group" aria-label="{esc(t(ui['a11y']['lang']))}">{''.join(langs)}</div>
<button class="tool-btn theme-toggle" type="button" data-label-dark="{esc(t(ui['a11y']['theme_dark']))}" data-label-light="{esc(t(ui['a11y']['theme_light']))}" aria-label="{esc(t(ui['a11y']['theme_dark']))}">{icon('moon')}{icon('sun')}</button>
<button class="tool-btn nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav" data-label-open="{esc(t(ui['a11y']['menu_open']))}" data-label-close="{esc(t(ui['a11y']['menu_close']))}" aria-label="{esc(t(ui['a11y']['menu_open']))}">{icon('menu')}{icon('close')}</button>
</div>
</div>
</header>
"""


def footer(ctx: Ctx) -> str:
    ui, t, site = ctx.ui, ctx.t, ctx.site
    f = ui["footer"]

    def col(heading: str, keys) -> str:
        links = "".join(f'<li><a href="{ctx.href(k)}">{nice(t(ui["nav"][k]))}</a></li>' for k in keys)
        return f'<div class="footer-col">\n<h2>{esc(heading)}</h2>\n<ul>\n{links}\n</ul>\n</div>'

    singles = ["home"] + [e for e in NAV if isinstance(e, str)]
    cols = [col(t(ui["nav_group"][e[0]]), e[1]) for e in NAV if not isinstance(e, str)]
    cols.insert(1, col(t(f["site_heading"]), singles))
    names = {"tr": "Türkçe", "en": "English"}
    langs = []
    for code in ("tr", "en"):
        if code == ctx.lang:
            langs.append(f'<li><span aria-current="true">{names[code]}</span></li>')
        else:
            langs.append(f'<li><a href="{ctx.href(ctx.key, lang=code)}" lang="{code}" hreflang="{code}">{names[code]}</a></li>')
    repo = ""
    if site.get("show_repo") and site.get("repo"):
        repo = f'<li>{external(ctx, "https://github.com/" + site["repo"], esc(t(f["source"])))}</li>'
    year = site["updated"][:4]
    return f"""<footer class="site-footer">
<div class="wrap footer-grid">
<div class="footer-brand">
<p class="footer-logo">{lockup(ctx)}</p>
<p class="footer-note">{inline(ctx, t(f['note']))}</p>
</div>
<nav class="footer-nav" aria-label="{esc(t(f['nav_label']))}">
{chr(10).join(cols)}
<div class="footer-col">
<h2>{nice(t(f['lang_heading']))}</h2>
<ul>
{chr(10).join(langs)}{repo}
</ul>
</div>
</nav>
</div>
<div class="wrap footer-bottom">
<p>&copy; {year} {esc(site['name'])}<span class="print-only print-url"> · {esc(site['url'].split('//', 1)[-1])}</span></p>
<p>{nice(t(f['privacy']))}</p>
<p>{nice(t(f['updated_label']))} <time datetime="{site['updated']}">{fmt_date(site['updated'], ctx.lang)}</time></p>
</div>
</footer>
"""


def lang_hint(ctx: Ctx) -> str:
    """Tarayıcı dili sayfanın dilinden farklıysa betik bu şeridi gösterir."""
    h = ctx.ui["lang_hint"]
    o = ctx.other
    return (f'<aside class="lang-hint" hidden data-for="{o}" lang="{o}" aria-label="{esc(ctx.ui["a11y"]["lang"][o])}">'
            f'<div class="wrap"><p>{esc(h["text"][o])} <a href="{ctx.href(ctx.key, lang=o)}" hreflang="{o}">{esc(h["action"][o])}</a></p>'
            f'<button type="button" class="lang-hint-close" aria-label="{esc(h["dismiss"][o])}">{icon("close")}</button></div></aside>\n')


def page_head(ctx: Ctx, h: dict, meta_html: str = "") -> str:
    t = ctx.t
    meta = f'\n<p class="page-meta">{meta_html}</p>' if meta_html else ""
    return f"""<section class="page-head">
<div class="wrap">
<p class="eyebrow">{nice(t(h['eyebrow']))}</p>
<h1>{inline(ctx, t(h['title']))}</h1>
<p class="lead">{inline(ctx, t(h['lead']))}</p>{meta}
</div>
</section>
"""


def json_ld(data: dict) -> str:
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/ld+json">{raw}</script>\n'


def render_page(ctx: Ctx) -> str:
    func = PAGE_FUNCS.get(ctx.key) or PAGE_FUNCS[ctx.key.partition("-")[0] + "-*"]
    page = func(ctx)
    site_name = ctx.site["name"]
    title = page["title"] if ctx.key == "home" else f'{page["title"]} | {site_name}'
    body_class = f'page-{ctx.key}' + (f' {page["body_class"]}' if "body_class" in page else "")
    return (head(ctx, title, page["desc"], page.get("head", ""))
            + f'<body class="{body_class}">\n'
            + f'<a class="skip" href="#main">{nice(ctx.t(ctx.ui["a11y"]["skip"]))}</a>\n'
            + lang_hint(ctx)
            + header(ctx)
            + f'<main id="main">\n{page["body"]}</main>\n'
            + footer(ctx)
            + "".join(f'<script src="{ctx.asset(path)}" defer></script>\n' for path in ["js/site.js"] + page.get("scripts", []))
            + "</body>\n</html>\n")


# ------------------------------------------------------------------ ana sayfa

FOREST_ROWS = [  # (güven aralığı alt ucu, nokta kestirimi, üst ucu, kare boyu)
    (292, 350, 418, 11), (318, 372, 432, 15), (282, 338, 404, 9),
    (330, 388, 444, 13), (300, 356, 414, 12), (310, 378, 458, 9),
]


def forest_svg(ctx: Ctx, fig: dict) -> str:
    t = ctx.t
    w, null_x, top, step = 560, 262, 62, 42
    n = len(FOREST_ROWS)
    pooled_y = top + n * step + 10
    axis_y = pooled_y + 34
    h = axis_y + 44
    desc = f'{t(fig["caption"])} {t(fig["note"])}'
    out = [f'<svg class="forest" viewBox="0 0 {w} {h}" role="img" aria-labelledby="fig1-t fig1-d">',
           f'<title id="fig1-t">{nice(t(fig["label"]))}</title><desc id="fig1-d">{esc(desc)}</desc>',
           f'<text class="f-head" x="8" y="26">{nice(t(fig["head_left"]))}</text>',
           f'<text class="f-head" x="{w - 8}" y="26" text-anchor="end">{nice(t(fig["head_right"]))}</text>',
           f'<path class="f-rule" d="M8 38H{w - 8}"/>',
           f'<path class="f-null" d="M{null_x} 46V{axis_y}"/>']
    for i, (lo, est, hi, size) in enumerate(FOREST_ROWS):
        y = top + i * step
        label = esc(t(fig["rows"][i]))
        out.append(f'<g class="f-row" style="--i:{i}">'
                   f'<text class="f-label" x="8" y="{y + 5}">{label}</text>'
                   f'<path class="f-ci" d="M{lo} {y}H{hi}" pathLength="1"/>'
                   f'<path class="f-cap" d="M{lo} {y - 4}v8M{hi} {y - 4}v8"/>'
                   f'<rect class="f-box" x="{est - size / 2}" y="{y - size / 2}" width="{size}" height="{size}"/></g>')
    cx, half = 366, 26
    out.append(f'<path class="f-rule f-rule-soft" d="M8 {pooled_y - 22}H{w - 8}"/>')
    out.append(f'<g class="f-pooled" style="--i:{n}">'
               f'<text class="f-label f-label-strong" x="8" y="{pooled_y + 5}">{nice(t(fig["pooled"]))}</text>'
               f'<path class="f-diamond" d="M{cx - half} {pooled_y}L{cx} {pooled_y - 10}L{cx + half} {pooled_y}L{cx} {pooled_y + 10}Z"/></g>')
    out.append(f'<path class="f-axis" d="M200 {axis_y}H{w - 8}"/>')
    for x in (200, null_x, 324, 386, 448, 510):
        out.append(f'<path class="f-axis" d="M{x} {axis_y}v5"/>')
    out.append(f'<text class="f-tick" x="{null_x}" y="{axis_y + 22}" text-anchor="middle">{nice(t(fig["axis_null"]))}</text>')
    out.append(f'<text class="f-tick" x="{w - 8}" y="{axis_y + 22}" text-anchor="end">{nice(t(fig["axis_right"]))} \u2192</text>')
    out.append("</svg>")
    return "".join(out)


def term_card_inner(ctx: Ctx, term: dict) -> str:
    """Günün terimi kutusunun içi. Aynı yapıyı site.js de üretir."""
    lang, other = ctx.lang, ctx.other
    return (f'<p class="tod-term">{nice(term_label(term, lang))}</p>'
            f'<p class="tod-other" lang="{other}"><span class="tag">{other.upper()}</span> {nice(term_label(term, other))}</p>'
            f'<p class="tod-def">{inline(ctx, term["def"][lang])}</p>')


def page_home(ctx: Ctx) -> dict:
    c, t, site = ctx.content["home"], ctx.t, ctx.site
    terms = ctx.content["glossary"]["term"]
    resources = ctx.content["resources"]["resource"]
    hero, fig = c["hero"], c["figure"]

    tool_count = len(ctx.content["tools"]["hub"]["tool"])
    stats = [(len(resources), t(c["stats"]["resources"])), (len(terms), t(c["stats"]["terms"])),
             (tool_count, t(c["stats"]["tools"])), (2, t(c["stats"]["languages"]))]
    stats_html = "".join(f'<div><dt>{esc(label)}</dt><dd>{num}</dd></div>' for num, label in stats)

    def card_art(card: dict) -> str:
        """Kartın üstündeki küçük çizim. Türü home.toml içindeki art_kind belirler."""
        kind, items = card["art_kind"], t(card["art"])
        if kind == "pair":  # sözlük: bir terimin iki dildeki adı
            a, b = (items[0], items[1]) if ctx.lang == "tr" else (items[1], items[0])
            return (f'<p class="art art-pair"><span>{nice(a)}</span><span class="art-swap" aria-hidden="true">\u21c4</span>'
                    f'<span lang="{ctx.other}">{esc(b)}</span></p>')
        if kind == "levels":
            return '<p class="art art-levels">' + "".join(f"<span>{nice(x)}</span>" for x in items) + "</p>"
        tag = "ol" if kind == "steps" else "ul"
        return f'<{tag} class="art art-{kind}">' + "".join(f"<li>{esc(x)}</li>" for x in items) + f"</{tag}>"

    cards = []
    for card in c["cards"]:
        key = card["key"]
        cards.append(f"""<li class="card card-{key}">
<div class="card-art" aria-hidden="true">{card_art(card)}</div>
<h3><a href="{ctx.href(key)}">{nice(t(card['title']))}</a></h3>
<p>{inline(ctx, t(card['text']))}</p>
<p class="card-cta" aria-hidden="true">{nice(t(card['cta']))} {icon('arrow')}</p>
</li>""")

    # Yeterlilik haritası bölümü: sekiz alanın adı content/competency.toml içinden gelir.
    comp = c["competency"]
    anchor_prefix = "alan-" if ctx.lang == "tr" else "domain-"
    domain_items = "".join(
        f'<li><a href="{ctx.href("competency", anchor=anchor_prefix + str(d["id"]))}">'
        f'<span class="domain-no" aria-hidden="true">{d["id"]}</span><span>{esc(d[ctx.lang])}</span></a></li>'
        for d in ctx.content["competency"]["domain"])

    who = c["who"]
    prog = ctx.content["program"]
    people = "".join(person_card(ctx, p, prog["people"], compact=True) for p in prog["person"])

    # Günün terimi: betik çalışmazsa ilk terim görünür.
    tod = c["term"]
    pool = [{"a": (x["id"] if ctx.lang == "tr" else slugify(x["en"])),
             "t": html.unescape(nice(term_label(x, ctx.lang))), "o": html.unescape(nice(term_label(x, ctx.other))),
             "d": inline(ctx, x["def"][ctx.lang])} for x in terms]
    first = terms[0]
    first_anchor = first["id"] if ctx.lang == "tr" else slugify(first["en"])
    pool_json = json.dumps(pool, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    principles = "".join(f'<div class="principle"><dt>{nice(t(p["title"]))}</dt><dd>{inline(ctx, t(p["text"]))}</dd></div>'
                         for p in c["principle"])

    rm = c["roadmap"]
    phases = rm["phases"]
    thead = "".join(f'<th scope="col" role="columnheader"><span class="ph-name">{nice(t(p["name"]))}</span><span class="ph-status ph-{i + 1}">{nice(t(p["status"]))}</span></th>'
                    for i, p in enumerate(phases))
    rows = []
    for row in rm["row"]:
        cells = []
        for i, p in enumerate(phases, start=1):
            if row["phase"] == i:
                cells.append(f'<td role="cell" class="mark mark-{i}" data-label="{esc(t(p["name"]))} \u00b7 {esc(t(p["status"]))}">'
                             f'<span aria-hidden="true">X</span><span class="sr-only">{nice(t(p["status"]))}</span></td>')
            else:
                cells.append('<td role="cell" class="mark"></td>')
        label = nice(t(row["label"]))
        if row.get("page"):
            label = f'<a href="{ctx.href(row["page"])}">{label}</a>'
        rows.append(f'<tr role="row"><th scope="row" role="rowheader">{label}</th>{"".join(cells)}</tr>')

    panels = "".join(fn(ctx) for fn in HOME_PANELS)
    learn_html = ""
    if panels:
        learn = c["learn"]
        learn_html = f"""<section class="section section-learn" aria-labelledby="h-learn">
<div class="wrap">
<div class="section-head">
<p class="section-tag"><span class="tag tag-soft">{nice(t(learn['tag']))}</span></p>
<h2 id="h-learn">{nice(t(learn['heading']))}</h2>
<p>{inline(ctx, t(learn['intro']))}</p>
</div>
<div class="features">
{panels}
</div>
</div>
</section>

"""

    cta = c["cta"]
    body = f"""<section class="hero">
<div class="wrap hero-grid">
<div class="hero-copy">
<p class="eyebrow eyebrow-brand"><span>{nice(t(site['expansion']))}</span></p>
<h1>{nice(t(hero['title_a']))} <em>{nice(t(hero['title_em']))}</em></h1>
<p class="lead">{inline(ctx, t(hero['lead']))}</p>
<p class="actions"><a class="btn btn-primary" href="{ctx.href(hero['cta_primary_page'])}">{nice(t(hero['cta_primary']))} {icon('arrow')}</a>
<a class="btn btn-ghost" href="{ctx.href(hero['cta_secondary_page'])}">{nice(t(hero['cta_secondary']))}</a></p>
<dl class="stats">{stats_html}</dl>
</div>
<figure class="figure hero-figure">
<div class="figure-frame">{forest_svg(ctx, fig)}</div>
<figcaption><span class="fig-label">{nice(t(fig['label']))}.</span> {nice(t(fig['caption']))} <span class="fig-note">{nice(t(fig['note']))}</span></figcaption>
</figure>
</div>
</section>

<section class="section" aria-labelledby="h-now">
<div class="wrap">
<div class="section-head">
<h2 id="h-now">{nice(t(c['sections']['heading']))}</h2>
<p>{inline(ctx, t(c['sections']['intro']))}</p>
</div>
<ul class="cards">
{chr(10).join(cards)}
</ul>
</div>
</section>

{learn_html}<section class="section section-comp" aria-labelledby="h-comp">
<div class="wrap split">
<div class="section-head">
<p class="section-tag"><span class="tag tag-soft">{nice(t(comp['tag']))}</span></p>
<h2 id="h-comp">{nice(t(comp['heading']))}</h2>
<p>{inline(ctx, t(comp['text']))}</p>
<p class="actions who-actions"><a class="btn btn-ghost" href="{ctx.href('competency')}">{nice(t(comp['cta']))} {icon('arrow')}</a></p>
</div>
<div>
<p class="mini-head">{nice(t(comp['list_title']))}</p>
<ol class="domain-list">{domain_items}</ol>
<p class="domain-source">{inline(ctx, t(comp['source']))}</p>
</div>
</div>
</section>

<section class="section" aria-labelledby="h-who">
<div class="wrap split">
<div class="section-head">
<h2 id="h-who">{nice(t(who['heading']))}</h2>
<p>{inline(ctx, t(who['text']))}</p>
<p class="actions who-actions"><a class="btn btn-ghost" href="{ctx.href('program')}">{nice(t(who['cta']))} {icon('arrow')}</a></p>
</div>
<div>
<p class="mini-head">{nice(t(prog['people']['title']))}</p>
<ul class="people people-stack">{people}</ul>
</div>
</div>
</section>

<section class="section section-tod" aria-labelledby="h-tod">
<div class="wrap tod-grid">
<div class="section-head">
<h2 id="h-tod">{nice(t(tod['heading']))}</h2>
<p>{inline(ctx, t(tod['intro']))}</p>
</div>
<div class="tod" data-glossary="{ctx.href('glossary')}">
<div class="tod-body">{term_card_inner(ctx, first)}</div>
<p class="tod-actions"><a class="btn btn-ghost tod-open" href="{ctx.href('glossary', anchor=first_anchor)}">{nice(t(tod['open']))} {icon('arrow')}</a>
<button class="btn btn-quiet tod-shuffle" type="button" hidden>{icon('shuffle')} {esc(t(tod['shuffle']))}</button></p>
<script type="application/json" id="tod-data">{pool_json}</script>
</div>
</div>
</section>

<section class="section" aria-labelledby="h-principles">
<div class="wrap">
<div class="section-head">
<h2 id="h-principles">{nice(t(c['principles']['heading']))}</h2>
<p>{inline(ctx, t(c['principles']['intro']))}</p>
</div>
<dl class="principles">{principles}</dl>
</div>
</section>

<section class="section" aria-labelledby="h-roadmap">
<div class="wrap roadmap-grid">
<div class="section-head">
<h2 id="h-roadmap">{nice(t(rm['heading']))}</h2>
<p>{inline(ctx, t(rm['intro']))}</p>
</div>
{scroll_box(t(rm['caption']))}
<table class="schedule" role="table" aria-label="{esc(t(rm['caption']))}">
<thead role="rowgroup"><tr role="row"><th scope="col" role="columnheader" class="col-section">{nice(t(rm['col_section']))}</th>{thead}</tr></thead>
<tbody role="rowgroup">
{chr(10).join(rows)}
</tbody>
</table>
</div>
</div>
</section>

<section class="section section-cta" aria-labelledby="h-cta">
<div class="wrap">
<div class="cta">
<div>
<h2 id="h-cta">{nice(t(cta['title']))}</h2>
<p>{inline(ctx, t(cta['text']))}</p>
</div>
<a class="btn btn-invert" href="{ctx.href('contribute')}">{nice(t(cta['button']))} {icon('arrow')}</a>
</div>
</div>
</section>
"""
    ld = json_ld({"@context": "https://schema.org", "@type": "WebSite", "name": site["name"],
                  "alternateName": t(site["expansion"]), "url": ctx.abs(), "inLanguage": ["tr", "en"],
                  "description": t(site["description"])})
    return {"title": f'{site["name"]} | {t(site["expansion"])}', "desc": t(site["description"]), "body": body, "head": ld}


# ------------------------------------------------------------------ kaynaklar

def page_resources(ctx: Ctx) -> dict:
    c, t = ctx.content["resources"], ctx.t
    lab = c["labels"]
    cats = c["categories"]
    items = c["resource"]
    checked = fmt_date(ctx.site["reviewed"], ctx.lang)
    meta = nice(t(lab["meta"]).format(n=len(items), k=len(cats), date=checked))

    chips = [f'<button class="chip is-on" type="button" data-filter="all" aria-pressed="true">{nice(t(lab["all"]))}</button>']
    groups = []
    for cat_key, cat in cats.items():
        rows = [r for r in items if r["cat"] == cat_key]
        if not rows:
            continue
        chips.append(f'<button class="chip" type="button" data-filter="{cat_key}" aria-pressed="false">{nice(t(cat["short"]))}</button>')
        lis = []
        for r in rows:
            title = t(r["title"]) if isinstance(r["title"], dict) else r["title"]
            by = " \u00b7 ".join(x for x in (r.get("org", ""), str(r.get("year", ""))) if x)
            tags = "".join(f'<span class="tag">{x.upper()}</span>' for x in r.get("langs", []))
            if r.get("access"):
                tags += f'<span class="tag tag-soft">{nice(t(r["access"]))}</span>'
            note = t(r["note"])
            text = fold(" ".join([title, r.get("org", ""), plain(note), t(cat["title"])]))
            lis.append(f"""<li class="res" data-text="{esc(text)}" data-domain="{r['domain']}" data-level="{r['level']}">
<h3>{external(ctx, r['url'], esc(title) + icon('ext'), 'res-link')}</h3>
<p class="res-by">{esc(by)}</p>
<p class="res-note">{inline(ctx, note)}</p>
<p class="res-tags">{tags}{domain_tags(ctx, [r['domain']], r['level'])}</p>
</li>""")
        groups.append(f"""<section class="res-group" data-group="{cat_key}" aria-labelledby="g-{cat_key}">
<div class="res-group-head">
<h2 id="g-{cat_key}">{nice(t(cat['title']))}</h2>
<p>{inline(ctx, t(cat['note']))}</p>
</div>
<ul class="res-list">
{chr(10).join(lis)}
</ul>
</section>""")

    body = page_head(ctx, c["head"], meta) + f"""<section class="section section-tight">
<div class="wrap">
<div class="toolbar" data-filter-root data-count-one="{esc(t(lab['count_one']))}" data-count="{esc(t(lab['count']))}">
<label class="search" for="res-q">{icon('search')}<span class="sr-only">{nice(t(lab['search']))}</span>
<input type="search" id="res-q" data-filter-input placeholder="{esc(t(lab['search']))}" autocomplete="off" spellcheck="false"></label>
<div class="chips" role="group" aria-label="{esc(t(lab['filter']))}">
{chr(10).join(chips)}
</div>
{facet_controls(ctx, items, 'res')}
<p class="result-count" data-filter-count aria-live="polite"></p>
</div>
<div class="res-groups" data-filter-items>
{chr(10).join(groups)}
</div>
<p class="empty" data-filter-empty hidden>{nice(t(lab['empty']))}</p>
<p class="page-note">{inline(ctx, t(c['footnote']))}</p>
</div>
</section>
"""
    return {"title": t(c["meta"]["title"]), "desc": t(c["meta"]["description"]), "body": body}


# ------------------------------------------------------------------ sözlük

def term_label(term: dict, lang: str) -> str:
    name = term[lang]
    abbr = term.get(f"abbr_{lang}")
    return f"{name} ({abbr})" if abbr else name


def page_glossary(ctx: Ctx) -> dict:
    c, t, lang, other = ctx.content["glossary"], ctx.t, ctx.lang, ctx.other
    lab, groups = c["labels"], c["groups"]
    terms = sorted(c["term"], key=lambda x: sort_key(x[lang], lang))
    by_id = {x["id"]: x for x in c["term"]}

    chips = [f'<button class="chip is-on" type="button" data-filter="all" aria-pressed="true">{nice(t(lab["all"]))}</button>']
    chips += [f'<button class="chip" type="button" data-filter="{k}" aria-pressed="false">{nice(t(g))}</button>' for k, g in groups.items()]

    letters, blocks, current, ld_terms = [], [], None, []
    for term in terms:
        letter = first_letter(term[lang], lang)
        if letter != current:
            if current is not None:
                blocks.append("</dl>\n</section>")
            current = letter
            lid = "harf-" + slugify(letter) + ("-" + str(ord(letter)) if not letter.isascii() else "")
            letters.append((letter, lid))
            blocks.append(f'<section class="letter" data-letter aria-labelledby="{lid}">\n<h2 class="letter-head" id="{lid}">{letter}</h2>\n<dl class="terms">')
        anchor = term["id"] if lang == "tr" else slugify(term["en"])
        aka = term.get(f"aka_{lang}", [])
        aka_html = f'<span class="aka">{nice(t(lab["aka"]))} {esc(", ".join(aka))}</span>' if aka else ""
        see = term.get("see", [])
        see_html = ""
        if see:
            links = ", ".join(f'<a href="#{by_id[s]["id"] if lang == "tr" else slugify(by_id[s]["en"])}">{nice(by_id[s][lang])}</a>' for s in see)
            see_html = f'<span class="see">{nice(t(lab["see"]))} {links}</span>'
        text = fold(" ".join([term_label(term, "tr"), term_label(term, "en"), *term.get("aka_tr", []), *term.get("aka_en", []),
                              plain(term["def"][lang])]))
        blocks.append(f"""<div class="term" id="{anchor}" data-group="{term['group']}" data-text="{esc(text)}" data-domain="{term['domain']}" data-level="{term['level']}">
<dt><span class="term-name">{nice(term_label(term, lang))}</span>
<span class="term-other" lang="{other}"><span class="tag">{other.upper()}</span> {nice(term_label(term, other))}</span></dt>
<dd><p>{inline(ctx, term['def'][lang])}</p>
<p class="term-meta"><span class="tag tag-soft">{nice(t(groups[term['group']]))}</span>{domain_tags(ctx, [term['domain']], term['level'])}{aka_html}{see_html}
<a class="term-anchor" href="#{anchor}" aria-label="{esc(t(lab['permalink']).format(term=term[lang]))}">#</a></p></dd>
</div>""")
        ld_terms.append({"@type": "DefinedTerm", "name": term_label(term, lang), "description": plain(term["def"][lang]),
                         "url": f"{ctx.abs()}#{anchor}"})
    blocks.append("</dl>\n</section>")

    az = "".join(f'<li><a href="#{lid}">{letter}</a></li>' for letter, lid in letters)
    meta = nice(t(lab["meta"]).format(n=len(terms), k=len(groups)))
    body = page_head(ctx, c["head"], meta) + f"""<section class="section section-tight">
<div class="wrap">
<div class="toolbar" data-filter-root data-count-one="{esc(t(lab['count_one']))}" data-count="{esc(t(lab['count']))}">
<label class="search" for="glo-q">{icon('search')}<span class="sr-only">{nice(t(lab['search']))}</span>
<input type="search" id="glo-q" data-filter-input placeholder="{esc(t(lab['search']))}" autocomplete="off" spellcheck="false"></label>
<div class="chips" role="group" aria-label="{esc(t(lab['filter']))}">
{chr(10).join(chips)}
</div>
{facet_controls(ctx, c['term'], 'glo')}
<p class="result-count" data-filter-count aria-live="polite"></p>
</div>
<nav class="az" aria-label="{esc(t(lab['letters']))}"><ul>{az}</ul></nav>
<div class="glossary" data-filter-items>
{chr(10).join(blocks)}
</div>
<p class="empty" data-filter-empty hidden>{nice(t(lab['empty']))}</p>
<p class="page-note">{inline(ctx, t(c['footnote']))}</p>
</div>
</section>
"""
    ld = json_ld({"@context": "https://schema.org", "@type": "DefinedTermSet", "name": t(c["meta"]["title"]),
                  "inLanguage": lang, "url": ctx.abs(), "hasDefinedTerm": ld_terms})
    return {"title": t(c["meta"]["title"]), "desc": t(c["meta"]["description"]), "body": body, "head": ld}


# ------------------------------------------------------------------ doktora yolu

def gantt_svg(ctx: Ctx, fig: dict, compact: bool = False) -> str:
    """Yarıyıllara göre zaman çizelgesi. Süreler content/journey.toml içindeki bars listesinden gelir.

    compact=True dar ekran sürümüdür: etiket çubuğun üstünde durur, böylece çizelge yana kaydırmadan sığar.
    """
    t = ctx.t
    bars = fig["bars"]
    n_sem = fig.get("semesters", 12)
    if compact:
        w, left, right, top, row_h, half, dia, sfx = 360, 10, 10, 66, 50, 7, 8, "-c"
    else:
        w, left, right, top, row_h, half, dia, sfx = 860, 232, 16, 58, 40, 9, 9, ""
    col = (w - left - right) / n_sem
    h = top + (len(bars) - 1) * row_h + 30 if compact else top + len(bars) * row_h + 26
    grid_top, grid_bottom = 34, h - (8 if compact else 20)
    cls = "gantt gantt-compact" if compact else "gantt gantt-wide"
    out = [f'<svg class="{cls}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="fig2-t{sfx} fig2-d{sfx}">',
           f'<title id="fig2-t{sfx}">{nice(t(fig["label"]))}</title><desc id="fig2-d{sfx}">{nice(t(fig["caption"]))}</desc>',
           f'<defs><pattern id="hatch{sfx}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
           '<path class="g-hatch" d="M0 0v6"/></pattern></defs>']
    if not compact:
        out.append(f'<text class="g-head" x="8" y="22">{nice(t(fig["axis"]))}</text>')
    for s in range(n_sem):
        x = left + s * col
        out.append(f'<path class="g-grid" d="M{x:.1f} {grid_top}V{grid_bottom}"/>')
        out.append(f'<text class="g-sem" x="{x + col / 2:.1f}" y="22" text-anchor="middle">{s + 1}</text>')
    out.append(f'<path class="g-grid" d="M{w - right} {grid_top}V{grid_bottom}"/>')
    out.append(f'<path class="g-rule" d="M{left if compact else 8} {grid_top}H{w - right}"/>')
    for i, bar in enumerate(bars):
        y = top + i * row_h
        if compact:
            out.append(f'<text class="g-label" x="{left + 4}" y="{y - 15}">{nice(t(bar["label"]))}</text>')
        else:
            out.append(f'<text class="g-label" x="8" y="{y + 5}">{nice(t(bar["label"]))}</text>')
        x1 = left + (bar["start"] - 1) * col
        x2 = left + bar["end"] * col
        bar_cls = "g-bar g-bar-b" if bar.get("accent") else "g-bar"
        if bar.get("point"):
            cx = x2
            out.append(f'<path class="g-diamond" d="M{cx - dia:.1f} {y}L{cx:.1f} {y - dia}L{cx + dia:.1f} {y}L{cx:.1f} {y + dia}Z"/>')
            if bar.get("max"):
                xm = left + bar["max"] * col
                if compact:      # son elmas sağ kenardan taşmasın
                    xm -= dia
                out.append(f'<path class="g-reach" d="M{cx + dia + 3:.1f} {y}H{xm - dia - 3:.1f}"/>')
                out.append(f'<path class="g-diamond g-diamond-open" d="M{xm - dia:.1f} {y}L{xm:.1f} {y - dia}L{xm + dia:.1f} {y}L{xm:.1f} {y + dia}Z"/>')
        else:
            out.append(f'<rect class="{bar_cls}" x="{x1 + 3:.1f}" y="{y - half}" width="{x2 - x1 - 6:.1f}" height="{half * 2}" rx="4"/>')
            if bar.get("max"):
                xm = left + bar["max"] * col
                out.append(f'<rect class="g-max" style="fill:url(#hatch{sfx})" x="{x2 + 1:.1f}" y="{y - half}" width="{xm - x2 - 4:.1f}" height="{half * 2}" rx="4"/>')
        if i < len(bars) - 1:
            ry = y + (half + 9 if compact else row_h / 2)
            out.append(f'<path class="g-row" d="M{left if compact else 8} {ry}H{w - right}"/>')
    out.append("</svg>")
    return "".join(out)


def page_journey(ctx: Ctx, source: str = "journey") -> dict:
    """Doktora yolu ve aynı kalıbı kullanan yüksek lisans yolu (source = içerik dosyasının adı)."""
    c, t = ctx.content[source], ctx.t
    fig = c["figure"]
    legend = "".join(f'<li class="lg lg-{k}"><span class="lg-swatch" aria-hidden="true"></span>{nice(t(v))}</li>' for k, v in fig["legend"].items())
    stages = []
    for i, st in enumerate(c["stage"], start=1):
        facts = "".join(f"<li>{inline(ctx, x)}</li>" for x in t(st["facts"]))
        tips = "".join(f"<li>{inline(ctx, x)}</li>" for x in t(st["tips"]))
        stages.append(f"""<li class="stage" id="{st['id'] if ctx.lang == 'tr' else st['id_en']}">
<div class="stage-mark"><span class="stage-num" aria-hidden="true">{i}</span></div>
<div class="stage-body">
<p class="stage-when">{nice(t(st['when']))}</p>
<h3>{nice(t(st['title']))}</h3>
<p>{inline(ctx, t(st['text']))}</p>
<div class="stage-cols">
<div><h4>{nice(t(c['labels']['facts']))}</h4><ul class="ticks">{facts}</ul></div>
<div><h4>{nice(t(c['labels']['tips']))}</h4><ul class="dots">{tips}</ul></div>
</div>
</div>
</li>""")
    box = c["clinical"]
    box_items = "".join(f"<li>{inline(ctx, x)}</li>" for x in t(box["items"]))
    src = c["source"]
    body = page_head(ctx, c["head"]) + f"""<section class="section section-tight">
<div class="wrap">
<div class="callout">
<p>{inline(ctx, t(c['notice']))}</p>
</div>
<figure class="figure figure-wide">
<div class="figure-frame">{gantt_svg(ctx, fig)}{gantt_svg(ctx, fig, compact=True)}</div>
<ul class="legend">{legend}</ul>
<figcaption><span class="fig-label">{nice(t(fig['label']))}.</span> {nice(t(fig['caption']))}</figcaption>
</figure>
</div>
</section>

<section class="section" aria-labelledby="h-stages">
<div class="wrap narrow-head">
<div class="section-head">
<h2 id="h-stages">{nice(t(c['labels']['stages']))}</h2>
<p>{inline(ctx, t(c['labels']['stages_intro']))}</p>
</div>
<ol class="stages">
{chr(10).join(stages)}
</ol>
</div>
</section>

<section class="section" aria-labelledby="h-clinical">
<div class="wrap">
<div class="panel">
<div class="section-head">
<h2 id="h-clinical">{nice(t(box['title']))}</h2>
<p>{inline(ctx, t(box['intro']))}</p>
</div>
<ol class="checklist">{box_items}</ol>
</div>
<div class="sources">
<h2>{nice(t(src['title']))}</h2>
<p>{inline(ctx, t(src['text']))}</p>
</div>
</div>
</section>
"""
    return {"title": t(c["meta"]["title"]), "desc": t(c["meta"]["description"]), "body": body}


# ------------------------------------------------------------------ hakkında

def page_about(ctx: Ctx) -> dict:
    c, t = ctx.content["about"], ctx.t
    why = "".join(f"<p>{inline(ctx, p)}</p>" for p in t(c["why"]["paragraphs"]))
    nm = c["name"]
    name_parts = ctx.site.get("name_part", [])
    def np_word(p: dict) -> str:
        word, syll = p["tr"], p["syll"]
        if tr_lower(word).startswith(tr_lower(syll)):
            return f'<b>{esc(word[:len(syll)])}</b>{esc(word[len(syll):])}'
        return esc(word)

    parts = "".join(f'<div class="np"><span class="np-syll" aria-hidden="true">{esc(p["syll"])}</span>'
                    f'<span class="np-word" lang="tr">{np_word(p)}</span>'
                    + (f'<span class="np-gloss">{esc(p["en"])}</span>' if ctx.lang == "en" else "") + "</div>"
                    for p in name_parts)
    name_card = f"""<aside class="name-card" aria-labelledby="h-name">
<h2 id="h-name">{nice(t(nm['title']))}</h2>
<div class="name-parts" role="img" aria-label="{esc(t(nm['aria']))}">{parts}</div>
<p>{inline(ctx, t(nm['text']))}</p>
</aside>""" if name_parts else ""
    who = "".join(f"<li>{inline(ctx, x)}</li>" for x in t(c["who"]["items"]))
    how = "".join(f'<div class="principle"><dt>{nice(t(x["title"]))}</dt><dd>{inline(ctx, t(x["text"]))}</dd></div>' for x in c["how_item"])
    nots = "".join(f"<li>{inline(ctx, x)}</li>" for x in t(c["not"]["items"]))
    body = page_head(ctx, c["head"]) + f"""<section class="section section-tight">
<div class="wrap prose-grid{'' if name_parts else ' prose-solo'}">
<div class="prose">
<h2>{nice(t(c['why']['title']))}</h2>
{why}
</div>
{name_card}
</div>
</section>

<section class="section" aria-labelledby="h-who">
<div class="wrap split">
<div class="section-head">
<h2 id="h-who">{nice(t(c['who']['title']))}</h2>
<p>{inline(ctx, t(c['who']['intro']))}</p>
</div>
<ul class="dots dots-lg">{who}</ul>
</div>
</section>

<section class="section" aria-labelledby="h-how">
<div class="wrap">
<div class="section-head">
<h2 id="h-how">{nice(t(c['how']['title']))}</h2>
<p>{inline(ctx, t(c['how']['intro']))}</p>
</div>
<dl class="principles">{how}</dl>
</div>
</section>

<section class="section" aria-labelledby="h-not">
<div class="wrap split">
<div class="section-head">
<h2 id="h-not">{nice(t(c['not']['title']))}</h2>
<p>{inline(ctx, t(c['not']['intro']))}</p>
</div>
<ul class="dots dots-lg">{nots}</ul>
</div>
</section>

<section class="section" aria-labelledby="h-privacy">
<div class="wrap">
<div class="panel panel-quiet">
<div class="section-head">
<h2 id="h-privacy">{nice(t(c['privacy']['title']))}</h2>
<p>{inline(ctx, t(c['privacy']['text']))}</p>
</div>
</div>
</div>
</section>
"""
    return {"title": t(c["meta"]["title"]), "desc": t(c["meta"]["description"]), "body": body}


# ------------------------------------------------------------------ katkı

def page_contribute(ctx: Ctx) -> dict:
    c, t = ctx.content["contribute"], ctx.t
    contact = ctx.site.get("contact", {})
    kinds = "".join(f'<li class="kind"><h3>{nice(t(k["title"]))}</h3><p>{inline(ctx, t(k["text"]))}</p></li>' for k in c["kind"])
    crit = "".join(f"<li>{inline(ctx, x)}</li>" for x in t(c["criteria"]["items"]))
    ch = c["channel"]
    if contact.get("form_url"):
        channel = (f'<h2 id="h-send">{nice(t(ch["form_title"]))}</h2><p>{inline(ctx, t(ch["form_text"]))}</p>'
                   f'<p class="actions">{external(ctx, contact["form_url"], esc(t(ch["form_button"])) + " " + icon("arrow"), "btn btn-primary")}</p>')
    elif contact.get("email"):
        mail = esc(contact["email"])
        f = ch["fields"]
        options = "".join(f'<option>{nice(t(k["title"]))}</option>' for k in c["kind"])
        channel = f"""<h2 id="h-send">{nice(t(ch['mail_title']))}</h2>
<p>{inline(ctx, t(ch['mail_text']))} <a href="mailto:{mail}">{mail}</a></p>
<form class="form" id="suggest" data-mail="{mail}" data-subject="{esc(ctx.site['name'])}">
<p><label for="s-kind">{nice(t(f['kind']))}</label><select id="s-kind" name="kind">{options}</select></p>
<p><label for="s-title">{nice(t(f['title']))}</label><input id="s-title" name="title" type="text" required></p>
<p><label for="s-link">{nice(t(f['link']))}</label><input id="s-link" name="link" type="url" placeholder="https://"></p>
<p><label for="s-note">{nice(t(f['note']))}</label><textarea id="s-note" name="note" rows="5" required></textarea></p>
<p><label for="s-name">{nice(t(f['name']))}</label><input id="s-name" name="name" type="text" autocomplete="name"></p>
<p class="actions"><button class="btn btn-primary" type="submit">{nice(t(ch['mail_button']))} {icon('arrow')}</button></p>
<p class="form-hint">{nice(t(ch['mail_hint']))}</p>
</form>"""
    else:
        channel = (f'<p class="status"><span class="status-dot" aria-hidden="true"></span>{nice(t(ch["soon_status"]))}</p>'
                   f'<h2 id="h-send">{nice(t(ch["soon_title"]))}</h2><p>{inline(ctx, t(ch["soon_text"]))}</p>')
    body = page_head(ctx, c["head"]) + f"""<section class="section section-tight" aria-labelledby="h-kinds">
<div class="wrap">
<h2 class="sr-only" id="h-kinds">{nice(t(c['kinds_title']))}</h2>
<ol class="kinds">{kinds}</ol>
</div>
</section>

<section class="section">
<div class="wrap split split-even">
<div class="panel" aria-labelledby="h-send">
{channel}
</div>
<div class="criteria">
<h2>{nice(t(c['criteria']['title']))}</h2>
<ul class="ticks ticks-lg">{crit}</ul>
</div>
</div>
</section>
"""
    return {"title": t(c["meta"]["title"]), "desc": t(c["meta"]["description"]), "body": body}


# ------------------------------------------------------------------ ortak parçalar

def page_links(ctx: Ctx, links: list) -> str:
    """Sitedeki başka sayfalara giden kısa kartlar."""
    t = ctx.t
    return '<ul class="links">' + "".join(
        f'<li><a href="{ctx.href(x["page"])}"><span class="links-title">{nice(t(x["title"]))}{icon("arrow")}</span>'
        f'<span class="links-text">{nice(t(x["text"]))}</span></a></li>' for x in links) + "</ul>"


def source_cards(ctx: Ctx, links: list, cols: int = 3) -> str:
    """Dış kaynak kartları: başlık yayımlayan kurumun sayfasına gider."""
    t = ctx.t
    return f'<ul class="res-list res-list-{cols}">' + "".join(
        f'<li class="res"><h3>{external(ctx, x["url"], nice(t(x["title"])) + icon("ext"), "res-link")}</h3>'
        f'<p class="res-note">{inline(ctx, t(x["text"]))}</p></li>' for x in links) + "</ul>"


def scroll_box(label: str, extra: str = "") -> str:
    """Yatay kayabilen çizelgenin açılış etiketi (kapanışı </div>).

    Taşan bir kutuya klavyeyle ulaşılabilmelidir; bu yüzden kutu odaklanabilir ve adlandırılmış gelir.
    site.js, taşmayan kutulardan bu özellikleri kaldırır; böylece gereksiz klavye durağı kalmaz.
    """
    cls = ("table-scroll " + extra).strip()
    return f'<div class="{cls}" data-scroll="{esc(label)}" tabindex="0" role="group" aria-label="{esc(label)}">'


def lookup_table(ctx: Ctx, caption: str, heads: list, rows: list) -> str:
    """Üç sütunlu başvuru çizelgesi. Dar ekranda her satır bir kart olur; roller bu yüzden açıkça yazılır."""
    ths = "".join(f'<th scope="col" role="columnheader">{esc(h)}</th>' for h in heads)
    trs = []
    for row in rows:
        cells = []
        for i, cell in enumerate(row[1:], start=1):
            cls = ' class="col-key"' if i == 1 else ""
            cells.append(f'<td role="cell" data-label="{esc(heads[i])}"{cls}>{inline(ctx, cell)}</td>')
        trs.append(f'<tr role="row"><th scope="row" role="rowheader">{inline(ctx, row[0])}</th>{"".join(cells)}</tr>')
    return f"""{scroll_box(caption)}
<table class="lookup" role="table" aria-label="{esc(caption)}">
<thead role="rowgroup"><tr role="row">{ths}</tr></thead>
<tbody role="rowgroup">
{chr(10).join(trs)}
</tbody>
</table>
</div>"""


def person_card(ctx: Ctx, p: dict, labels: dict, compact: bool = False) -> str:
    """Kişi kartı. Fotoğraf yoksa ad ve soyadın baş harfleri gösterilir."""
    t = ctx.t
    if p.get("photo"):
        avatar = f'<img class="person-avatar" src="{ctx.asset(p["photo"])}" alt="" width="160" height="160" loading="lazy" decoding="async">'
    else:
        avatar = f'<span class="person-avatar" aria-hidden="true">{esc(p["initials"])}</span>'
    name, unit = esc(p["name"]), esc(t(p["unit"]))
    if compact:
        return (f'<li class="person person-compact">{avatar}<div class="person-body">'
                f'<p class="person-name">{name}</p><p class="person-unit">{unit}</p></div></li>')
    areas = (f'<p class="person-areas"><span>{nice(t(labels["areas"]))}</span> {esc(t(p["areas"]))}</p>' if p.get("areas") else "")
    bio = f'<p class="person-bio">{inline(ctx, t(p["bio"]))}</p>' if p.get("bio") else ""
    link = (f'<p class="person-link">{external(ctx, p["url"], esc(t(labels["profile"])) + icon("ext"))}</p>' if p.get("url") else "")
    return f"""<li class="person">
{avatar}
<div class="person-body">
<h3>{name}</h3>
<p class="person-unit">{unit}</p>
{areas}{bio}{link}
</div>
</li>"""


# ------------------------------------------------------------------ araştırmacı rehberi

def page_guide(ctx: Ctx) -> dict:
    c, t = ctx.content["guide"], ctx.t
    lab, fig = c["labels"], c["figure"]

    def ident(node: dict) -> str:
        return node["id"] if ctx.lang == "tr" else node["id_en"]

    flow, sections, n = [], [], 0
    for pi, ph in enumerate(c["phase"], start=1):
        first = n + 1
        links, stages = [], []
        for st in (x for x in c["step"] if x["phase"] == pi):
            n += 1
            links.append(f'<li><a href="#{ident(st)}"><span class="flow-num" aria-hidden="true">{n}</span>{nice(t(st["short"]))}</a></li>')
            do = "".join(f"<li>{inline(ctx, x)}</li>" for x in t(st["do"]))
            avoid = "".join(f"<li>{inline(ctx, x)}</li>" for x in t(st["avoid"]))
            stages.append(f"""<li class="stage" id="{ident(st)}">
<div class="stage-mark"><span class="stage-num" aria-hidden="true">{n}</span></div>
<div class="stage-body">
<h3>{nice(t(st['title']))}</h3>
<p class="stage-tags">{domain_tags(ctx, [st['domain']], st['level'])}</p>
<p>{inline(ctx, t(st['text']))}</p>
<div class="stage-cols">
<div><h4>{nice(t(lab['do']))}</h4><ul class="ticks">{do}</ul></div>
<div><h4>{nice(t(lab['avoid']))}</h4><ul class="crosses">{avoid}</ul></div>
</div>
</div>
</li>""")
        tag = f'{esc(t(lab["phase"]))} {pi}'
        flow.append(f'<li class="flow-phase flow-{pi}"><p class="flow-name"><span>{tag}</span>{nice(t(ph["name"]))}</p>'
                    f'<ol start="{first}">{"".join(links)}</ol></li>')
        sections.append(f"""<section class="section phase" id="{ident(ph)}" aria-labelledby="h-{ident(ph)}">
<div class="wrap narrow-head">
<div class="section-head">
<p class="phase-tag phase-tag-{pi}">{tag}</p>
<h2 id="h-{ident(ph)}">{nice(t(ph['name']))}</h2>
<p>{inline(ctx, t(ph['text']))}</p>
</div>
<ol class="stages{'' if pi == len(c['phase']) else ' stages-run'}" start="{first}">
{chr(10).join(stages)}
</ol>
</div>
</section>""")

    tb = c["table"]
    table = lookup_table(ctx, t(tb["caption"]), [t(tb["col_question"]), t(tb["col_design"]), t(tb["col_report"])],
                         [[t(r["question"]), t(r["design"]), t(r["report"])] for r in tb["row"]])
    nxt = c["next"]
    body = page_head(ctx, c["head"]) + f"""<section class="section section-tight">
<div class="wrap">
<div class="callout">
<p>{inline(ctx, t(c['notice']))}</p>
</div>
<figure class="figure figure-wide">
<div class="figure-frame">
<nav class="flow" aria-label="{esc(t(fig['nav']))}">
<ol class="flow-list">
{chr(10).join(flow)}
</ol>
</nav>
</div>
<figcaption><span class="fig-label">{nice(t(fig['label']))}.</span> {nice(t(fig['caption']))}</figcaption>
</figure>
</div>
</section>

{chr(10).join(sections)}

<section class="section" id="{ident(tb)}" aria-labelledby="h-table">
<div class="wrap">
<div class="section-head">
<h2 id="h-table">{nice(t(tb['title']))}</h2>
<p>{inline(ctx, t(tb['intro']))}</p>
</div>
{table}
<p class="table-note">{inline(ctx, t(tb['note']))}</p>
</div>
</section>

<section class="section" aria-labelledby="h-next">
<div class="wrap">
<div class="section-head">
<h2 id="h-next">{nice(t(nxt['title']))}</h2>
<p>{inline(ctx, t(nxt['intro']))}</p>
</div>
{page_links(ctx, nxt['link'])}
</div>
</section>
"""
    return {"title": t(c["meta"]["title"]), "desc": t(c["meta"]["description"]), "body": body}


# ------------------------------------------------------------------ etik kurul

def page_ethics(ctx: Ctx) -> dict:
    c, t = ctx.content["ethics"], ctx.t
    nums, role, routes, proc, con, chk, src = (c[k] for k in ("numbers", "role", "routes", "process", "consent", "check", "sources"))

    num_items = "".join(f'<div class="num"><dt>{nice(t(x["text"]))}</dt><dd><span class="num-value">{esc(x["value"])}</span> '
                        f'<span class="num-unit">{nice(t(x["unit"]))}</span></dd></div>' for x in nums["item"])
    role_text = "".join(f"<p>{inline(ctx, p)}</p>" for p in t(role["paragraphs"]))
    points = "".join(f'<div class="principle"><dt>{nice(t(p["title"]))}</dt><dd>{inline(ctx, t(p["text"]))}</dd></div>' for p in role["point"])
    table = lookup_table(ctx, t(routes["caption"]), [t(routes["col_type"]), t(routes["col_where"]), t(routes["col_note"])],
                         [[t(r["type"]), t(r["where"]), t(r["note"])] for r in c["route"]])
    review = "".join(f"<li>{inline(ctx, x)}</li>" for x in t(c["review"]["items"]))
    dossier = "".join(f"<li>{inline(ctx, x)}</li>" for x in t(c["dossier"]["items"]))

    steps = []
    for i, st in enumerate(c["step"], start=1):
        facts = "".join(f"<li>{inline(ctx, x)}</li>" for x in t(st["facts"]))
        tips = "".join(f"<li>{inline(ctx, x)}</li>" for x in t(st["tips"]))
        steps.append(f"""<li class="stage" id="{st['id'] if ctx.lang == 'tr' else st['id_en']}">
<div class="stage-mark"><span class="stage-num" aria-hidden="true">{i}</span></div>
<div class="stage-body">
<p class="stage-when">{nice(t(st['when']))}</p>
<h3>{nice(t(st['title']))}</h3>
<p>{inline(ctx, t(st['text']))}</p>
<div class="stage-cols">
<div><h4>{nice(t(proc['facts']))}</h4><ul class="ticks">{facts}</ul></div>
<div><h4>{nice(t(proc['tips']))}</h4><ul class="dots">{tips}</ul></div>
</div>
</div>
</li>""")

    elements = "".join(f"<li>{inline(ctx, x)}</li>" for x in t(con["elements"]))
    rules = "".join(f"<li>{inline(ctx, x)}</li>" for x in t(con["rules"]))
    checks = "".join(f"<li>{inline(ctx, x)}</li>" for x in t(chk["items"]))

    body = page_head(ctx, c["head"]) + f"""<section class="section section-tight" aria-labelledby="h-nums">
<div class="wrap">
<div class="callout">
<p>{inline(ctx, t(c['notice']))}</p>
</div>
<h2 class="mini-head" id="h-nums">{nice(t(nums['title']))}</h2>
<dl class="nums">{num_items}</dl>
<p class="table-note">{inline(ctx, t(nums['note']))}</p>
</div>
</section>

<section class="section" aria-labelledby="h-role">
<div class="wrap">
<div class="prose prose-wide">
<h2 id="h-role">{nice(t(role['title']))}</h2>
{role_text}
</div>
<dl class="principles principles-3">{points}</dl>
</div>
</section>

<section class="section" aria-labelledby="h-routes">
<div class="wrap">
<div class="section-head">
<h2 id="h-routes">{nice(t(routes['title']))}</h2>
<p>{inline(ctx, t(routes['intro']))}</p>
</div>
{table}
<p class="table-note">{inline(ctx, t(routes['footnote']))}</p>
</div>
</section>

<section class="section" aria-labelledby="h-review">
<div class="wrap split">
<div class="section-head">
<h2 id="h-review">{nice(t(c['review']['title']))}</h2>
<p>{inline(ctx, t(c['review']['intro']))}</p>
</div>
<ul class="dots dots-lg">{review}</ul>
</div>
</section>

<section class="section" aria-labelledby="h-dossier">
<div class="wrap">
<div class="panel">
<div class="section-head">
<h2 id="h-dossier">{nice(t(c['dossier']['title']))}</h2>
<p>{inline(ctx, t(c['dossier']['intro']))}</p>
</div>
<ol class="checklist">{dossier}</ol>
</div>
</div>
</section>

<section class="section" aria-labelledby="h-process">
<div class="wrap narrow-head">
<div class="section-head">
<h2 id="h-process">{nice(t(proc['title']))}</h2>
<p>{inline(ctx, t(proc['intro']))}</p>
</div>
<ol class="stages">
{chr(10).join(steps)}
</ol>
</div>
</section>

<section class="section" aria-labelledby="h-consent">
<div class="wrap">
<div class="section-head">
<h2 id="h-consent">{nice(t(con['title']))}</h2>
<p>{inline(ctx, t(con['intro']))}</p>
</div>
<div class="boxes">
<div class="box"><h3>{nice(t(con['elements_title']))}</h3><ul class="ticks">{elements}</ul></div>
<div class="box"><h3>{nice(t(con['rules_title']))}</h3><ul class="dots">{rules}</ul></div>
</div>
</div>
</section>

<section class="section" aria-labelledby="h-check">
<div class="wrap">
<div class="panel">
<div class="section-head">
<h2 id="h-check">{nice(t(chk['title']))}</h2>
<p>{inline(ctx, t(chk['intro']))}</p>
</div>
<ol class="checklist">{checks}</ol>
</div>
</div>
</section>

<section class="section" aria-labelledby="h-sources">
<div class="wrap">
<div class="section-head">
<h2 id="h-sources">{nice(t(src['title']))}</h2>
<p>{inline(ctx, t(src['intro']))}</p>
</div>
{source_cards(ctx, src['link'])}
</div>
</section>
"""
    return {"title": t(c["meta"]["title"]), "desc": t(c["meta"]["description"]), "body": body}


# ------------------------------------------------------------------ program

def page_program(ctx: Ctx) -> dict:
    c, t = ctx.content["program"], ctx.t
    pr, pe, rel, off = c["programs"], c["people"], c["relation"], c["official"]
    progs = []
    for p in c["program"]:
        facts = "".join(f"<li>{inline(ctx, x)}</li>" for x in t(p["facts"]))
        progs.append(f"""<li class="prog">
<p class="prog-level">{nice(t(p['level']))}</p>
<h3>{nice(t(p['name']))}</h3>
<p>{inline(ctx, t(p['text']))}</p>
<h4>{nice(t(pr['facts_label']))}</h4>
<ul class="ticks">{facts}</ul>
</li>""")
    people = "".join(person_card(ctx, p, pe) for p in c["person"])
    rel_text = "".join(f"<p>{inline(ctx, x)}</p>" for x in t(rel["text"]))
    body = page_head(ctx, c["head"]) + f"""<section class="section section-tight" aria-labelledby="h-programs">
<div class="wrap">
<div class="callout">
<p>{inline(ctx, t(c['notice']))}</p>
</div>
<div class="section-head">
<h2 id="h-programs">{nice(t(pr['title']))}</h2>
<p>{inline(ctx, t(pr['intro']))}</p>
</div>
<ul class="progs">
{chr(10).join(progs)}
</ul>
</div>
</section>

<section class="section" aria-labelledby="h-people">
<div class="wrap">
<div class="section-head">
<h2 id="h-people">{nice(t(pe['title']))}</h2>
<p>{inline(ctx, t(pe['intro']))}</p>
</div>
<ul class="people">
{people}
</ul>
</div>
</section>

<section class="section" aria-labelledby="h-relation">
<div class="wrap">
<div class="prose prose-wide">
<h2 id="h-relation">{nice(t(rel['title']))}</h2>
{rel_text}
</div>
{page_links(ctx, rel['link'])}
</div>
</section>

<section class="section" aria-labelledby="h-official">
<div class="wrap">
<div class="section-head">
<h2 id="h-official">{nice(t(off['title']))}</h2>
</div>
{source_cards(ctx, off['link'], cols=2)}
</div>
</section>
"""
    return {"title": t(c["meta"]["title"]), "desc": t(c["meta"]["description"]), "body": body}


def og_text(site: dict, content: dict) -> dict:
    """Paylaşım görsellerine (og-tr.png, og-en.png) yazılan metinler."""
    hero, ui = content["home"]["hero"], content["ui"]
    sections = (ui["nav_group"]["guides"], ui["nav_group"]["toolbox"], ui["nav"]["resources"], ui["nav"]["glossary"])
    # Adres görsele yalnızca site kendi alan adının kökünde yayımlanıyorsa yazılır; bir alt yoldaki geçici adres yazılmaz.
    host = re.sub(r"^https?://", "", site["url"]).rstrip("/")
    host = "" if "/" in host else host
    return {lang: {"name": site["name"], "expansion": site["expansion"][lang],
                   "title": hero["title_a"][lang], "em": hero["title_em"][lang],
                   "sections": [label[lang] for label in sections], "host": host} for lang in ("tr", "en")}


PAGE_FUNCS = {
    "home": page_home,
    "guide": page_guide,
    "ethics": page_ethics,
    "journey": page_journey,
    "masters": lambda ctx: page_journey(ctx, "masters"),
    "resources": page_resources,
    "glossary": page_glossary,
    "program": page_program,
    "about": page_about,
    "contribute": page_contribute,
}


# ------------------------------------------------------------------ diğer dosyalar

def render_404(ctx: Ctx) -> str:
    """Bulunamayan sayfa. Hangi adreste açılacağı bilinmediği için bağlantılar site köküne göredir."""
    nf = ctx.ui["notfound"]
    blocks = []
    for lang in ("tr", "en"):
        home = ctx.root + ctx.pages["home"][lang]
        blocks.append(f'<div lang="{lang}"><h1>{esc(nf["title"][lang])}</h1><p class="lead">{esc(nf["text"][lang])}</p>'
                      f'<p class="actions"><a class="btn btn-primary" href="{home}">{esc(nf["home"][lang])} {icon("arrow")}</a></p></div>')
    title = f'{nf["title"]["tr"]} | {ctx.site["name"]}'
    doc = head(ctx, title, nf["text"]["tr"])
    doc = re.sub(r'<link rel="(canonical|alternate)"[^>]*>\n', "", doc)
    doc = re.sub(r'<meta property="og:url"[^>]*>\n', "", doc)
    if "noindex" not in doc:
        doc = doc.replace('<meta name="description"', '<meta name="robots" content="noindex">\n<meta name="description"', 1)
    return (doc + '<body class="page-404">\n'
            + f'<header class="site-header"><div class="wrap header-row"><a class="brand" href="{ctx.root}">{lockup(ctx)}</a></div></header>\n'
            + '<main id="main"><section class="page-head notfound"><div class="wrap"><p class="eyebrow">404</p>'
            + "".join(blocks) + "</div></section></main>\n"
            + f'<script src="{ctx.asset("js/site.js")}" defer></script>\n</body>\n</html>\n')


def sitemap(site: dict, pages: dict, langs) -> str:
    base = site["url"].rstrip("/") + "/"
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for paths in pages.values():
        for lang in langs:
            out.append("  <url>")
            out.append(f"    <loc>{base}{paths[lang]}</loc>")
            out.append(f"    <lastmod>{site['updated']}</lastmod>")
            for alt in langs:
                out.append(f'    <xhtml:link rel="alternate" hreflang="{alt}" href="{base}{paths[alt]}"/>')
            out.append("  </url>")
    out.append("</urlset>")
    return "\n".join(out) + "\n"


def robots(site: dict) -> str:
    """robots.txt. Yalnızca alan adının kökünde okunur; site bir alt klasördeyken etkisi yoktur.

    Site aramaya kapalıyken tarama engellenmez: sayfalar "noindex" etiketi taşır ve arama
    motorları bu etiketi ancak sayfayı tarayabilirse görür. Tarama engellenirse adres, başka
    bir yerden bağlantı verildiğinde içeriği okunmadan dizine girebilir.
    """
    if site.get("indexable"):
        return f"User-agent: *\nAllow: /\n\nSitemap: {site['url'].rstrip('/')}/sitemap.xml\n"
    return ("# Bu site arama motorlarina kapalidir: her sayfa noindex etiketi tasir.\n"
            "# Tarama engellenmez, cunku engellenirse arama motorlari bu etiketi goremez.\n"
            "User-agent: *\nDisallow:\n")


def manifest(site: dict) -> dict:
    return {
        "name": f'{site["name"]} \u00b7 {site["expansion"]["tr"]}',
        "short_name": site["name"],
        "start_url": "./",
        "display": "browser",
        "background_color": "#F3F6F7",
        "theme_color": "#0B1A26",
        "icons": [
            {"src": "assets/img/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "assets/img/icon-512.png", "sizes": "512x512", "type": "image/png"},
        ],
    }
