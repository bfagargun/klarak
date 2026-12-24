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
NAV = ("resources", "glossary", "journey", "about", "contribute")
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
    """https://alan.adi/klarak -> /klarak/ ; https://klarak.org -> /"""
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
    def root(self) -> str:
        if self.root_override is not None:
            return self.root_override
        return "../" * self.pages[self.key][self.lang].count("/")

    def href(self, key: str, lang: str | None = None, anchor: str = "") -> str:
        url = self.root + self.pages[key][lang or self.lang]
        if self.preview:
            url += "index.html"
        elif url == "":
            url = "./"
        return url + (f"#{anchor}" if anchor else "")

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


def inline(ctx: Ctx, text: str) -> str:
    """Metin içi küçük biçimlendirme: **kalın**, *italik*, [metin](adres).

    Adres olarak page:kaynaklar-anahtarı ya da term:terim-kimliği de yazılabilir:
    [kaynak rehberi](page:resources)   [randomizasyon](term:randomizasyon)
    """
    s = esc(text, quote=False)
    s = re.sub(r"(?<=\w)'(?=\w)", "\u2019", s)

    def link(m: re.Match) -> str:
        label, target = m.group(1), html.unescape(m.group(2))
        if target.startswith("page:"):
            key, _, anchor = target[5:].partition("#")
            return f'<a href="{ctx.href(key, anchor=anchor)}">{label}</a>'
        if target.startswith("term:"):
            return f'<a href="{ctx.href("glossary", anchor=ctx.term_anchor(target[5:]))}">{label}</a>'
        return external(ctx, target, label)

    s = _LINK.sub(link, s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", s)
    return s


def nice(text: str) -> str:
    """Kaçışlanmış düz metin; sözcük içindeki kesme işareti tipografik olur (Investigator\u2019s)."""
    return re.sub(r"(?<=\w)'(?=\w)", "\u2019", esc(text, quote=False))


def plain(text: str) -> str:
    """Biçimlendirme işaretlerini atar (açıklama etiketleri ve arama verisi için)."""
    s = _LINK.sub(r"\1", text)
    return re.sub(r"\*+([^*]+)\*+", r"\1", s)


def external(ctx: Ctx, url: str, label_html: str, cls: str = "") -> str:
    hint = esc(ctx.t(ctx.ui["a11y"]["external"]))
    c = f' class="{cls}"' if cls else ""
    return (f'<a{c} href="{esc(url)}" target="_blank" rel="noopener">{label_html}'
            f'<span class="sr-only"> ({hint})</span></a>')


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
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#F3F6F7" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0A131B" media="(prefers-color-scheme: dark)">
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
    for key in NAV:
        cur = ' aria-current="page"' if key == ctx.key else ""
        items.append(f'<li><a href="{ctx.href(key)}"{cur}>{esc(t(ui["nav"][key]))}</a></li>')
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
<a class="brand" href="{ctx.href('home')}" aria-label="{esc(ctx.site['name'])}, {esc(t(ui['nav']['home']))}">{logo()}<span class="brand-name">{esc(ctx.site['name'])}</span></a>
<nav class="site-nav" id="site-nav" aria-label="{esc(t(ui['a11y']['nav']))}">
<ul>
{chr(10).join(items)}
</ul>
</nav>
<div class="header-tools">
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
    links = [f'<li><a href="{ctx.href("home")}">{esc(t(ui["nav"]["home"]))}</a></li>']
    links += [f'<li><a href="{ctx.href(k)}">{esc(t(ui["nav"][k]))}</a></li>' for k in NAV]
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
    year = site["reviewed"][:4]
    return f"""<footer class="site-footer">
<div class="wrap footer-grid">
<div class="footer-brand">
<p class="footer-logo">{logo()}<span class="brand-name">{esc(site['name'])}</span></p>
<p class="footer-exp">{esc(t(site['expansion']))}</p>
<p class="footer-note">{inline(ctx, t(f['note']))}</p>
</div>
<nav class="footer-col" aria-label="{esc(t(f['site_heading']))}">
<h2>{esc(t(f['site_heading']))}</h2>
<ul>
{chr(10).join(links)}
</ul>
</nav>
<div class="footer-col">
<h2>{esc(t(f['lang_heading']))}</h2>
<ul>
{chr(10).join(langs)}{repo}
</ul>
</div>
</div>
<div class="wrap footer-bottom">
<p>&copy; {year} {esc(site['name'])}</p>
<p>{esc(t(f['privacy']))}</p>
<p>{esc(t(f['reviewed_label']))} <time datetime="{site['reviewed']}">{fmt_date(site['reviewed'], ctx.lang)}</time></p>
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
<p class="eyebrow">{esc(t(h['eyebrow']))}</p>
<h1>{inline(ctx, t(h['title']))}</h1>
<p class="lead">{inline(ctx, t(h['lead']))}</p>{meta}
</div>
</section>
"""


def json_ld(data: dict) -> str:
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/ld+json">{raw}</script>\n'


def render_page(ctx: Ctx) -> str:
    page = PAGE_FUNCS[ctx.key](ctx)
    site_name = ctx.site["name"]
    title = page["title"] if ctx.key == "home" else f'{page["title"]} | {site_name}'
    return (head(ctx, title, page["desc"], page.get("head", ""))
            + f'<body class="page-{ctx.key}">\n'
            + f'<a class="skip" href="#main">{esc(ctx.t(ctx.ui["a11y"]["skip"]))}</a>\n'
            + lang_hint(ctx)
            + header(ctx)
            + f'<main id="main">\n{page["body"]}</main>\n'
            + footer(ctx)
            + f'<script src="{ctx.asset("js/site.js")}" defer></script>\n</body>\n</html>\n')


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
           f'<title id="fig1-t">{esc(t(fig["label"]))}</title><desc id="fig1-d">{esc(desc)}</desc>',
           f'<text class="f-head" x="8" y="26">{esc(t(fig["head_left"]))}</text>',
           f'<text class="f-head" x="{w - 8}" y="26" text-anchor="end">{esc(t(fig["head_right"]))}</text>',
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
               f'<text class="f-label f-label-strong" x="8" y="{pooled_y + 5}">{esc(t(fig["pooled"]))}</text>'
               f'<path class="f-diamond" d="M{cx - half} {pooled_y}L{cx} {pooled_y - 10}L{cx + half} {pooled_y}L{cx} {pooled_y + 10}Z"/></g>')
    out.append(f'<path class="f-axis" d="M200 {axis_y}H{w - 8}"/>')
    for x in (200, null_x, 324, 386, 448, 510):
        out.append(f'<path class="f-axis" d="M{x} {axis_y}v5"/>')
    out.append(f'<text class="f-tick" x="{null_x}" y="{axis_y + 22}" text-anchor="middle">{esc(t(fig["axis_null"]))}</text>')
    out.append(f'<text class="f-tick" x="{w - 8}" y="{axis_y + 22}" text-anchor="end">{esc(t(fig["axis_right"]))} \u2192</text>')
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

    stats = [(len(resources), t(c["stats"]["resources"])), (len(terms), t(c["stats"]["terms"])), (2, t(c["stats"]["languages"]))]
    stats_html = "".join(f'<div><dt>{esc(label)}</dt><dd>{num}</dd></div>' for num, label in stats)

    cards = []
    for card in c["cards"]:
        key = card["key"]
        if key == "resources":
            art = '<ul class="art art-list">' + "".join(f"<li>{esc(x)}</li>" for x in card["art"]) + "</ul>"
        elif key == "glossary":
            a, b = (card["art"][0], card["art"][1]) if ctx.lang == "tr" else (card["art"][1], card["art"][0])
            art = (f'<p class="art art-pair"><span>{esc(a)}</span><span class="art-swap" aria-hidden="true">\u21c4</span>'
                   f'<span lang="{ctx.other}">{esc(b)}</span></p>')
        else:
            steps = t(card["art_steps"])
            art = '<ol class="art art-steps">' + "".join(f"<li>{esc(x)}</li>" for x in steps) + "</ol>"
        cards.append(f"""<li class="card card-{key}">
<div class="card-art" aria-hidden="true">{art}</div>
<h3><a href="{ctx.href(key)}">{esc(t(card['title']))}</a></h3>
<p>{inline(ctx, t(card['text']))}</p>
<p class="card-cta" aria-hidden="true">{esc(t(card['cta']))} {icon('arrow')}</p>
</li>""")

    # Günün terimi: betik çalışmazsa ilk terim görünür.
    tod = c["term"]
    pool = [{"a": (x["id"] if ctx.lang == "tr" else slugify(x["en"])),
             "t": html.unescape(nice(term_label(x, ctx.lang))), "o": html.unescape(nice(term_label(x, ctx.other))),
             "d": inline(ctx, x["def"][ctx.lang])} for x in terms]
    first = terms[0]
    first_anchor = first["id"] if ctx.lang == "tr" else slugify(first["en"])
    pool_json = json.dumps(pool, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    principles = "".join(f'<div class="principle"><dt>{esc(t(p["title"]))}</dt><dd>{inline(ctx, t(p["text"]))}</dd></div>'
                         for p in c["principle"])

    rm = c["roadmap"]
    phases = rm["phases"]
    thead = "".join(f'<th scope="col" role="columnheader"><span class="ph-name">{esc(t(p["name"]))}</span><span class="ph-status ph-{i + 1}">{esc(t(p["status"]))}</span></th>'
                    for i, p in enumerate(phases))
    rows = []
    for row in rm["row"]:
        cells = []
        for i, p in enumerate(phases, start=1):
            if row["phase"] == i:
                cells.append(f'<td role="cell" class="mark mark-{i}" data-label="{esc(t(p["name"]))} \u00b7 {esc(t(p["status"]))}">'
                             f'<span aria-hidden="true">X</span><span class="sr-only">{esc(t(p["status"]))}</span></td>')
            else:
                cells.append('<td role="cell" class="mark"></td>')
        label = esc(t(row["label"]))
        if row.get("page"):
            label = f'<a href="{ctx.href(row["page"])}">{label}</a>'
        rows.append(f'<tr role="row"><th scope="row" role="rowheader">{label}</th>{"".join(cells)}</tr>')

    cta = c["cta"]
    body = f"""<section class="hero">
<div class="wrap hero-grid">
<div class="hero-copy">
<p class="eyebrow">{esc(t(site['expansion']))}</p>
<h1>{esc(t(hero['title_a']))} <em>{esc(t(hero['title_em']))}</em></h1>
<p class="lead">{inline(ctx, t(hero['lead']))}</p>
<p class="actions"><a class="btn btn-primary" href="{ctx.href('resources')}">{esc(t(hero['cta_primary']))} {icon('arrow')}</a>
<a class="btn btn-ghost" href="{ctx.href('glossary')}">{esc(t(hero['cta_secondary']))}</a></p>
<dl class="stats">{stats_html}</dl>
</div>
<figure class="figure hero-figure">
<div class="figure-frame">{forest_svg(ctx, fig)}</div>
<figcaption><span class="fig-label">{esc(t(fig['label']))}.</span> {esc(t(fig['caption']))} <span class="fig-note">{esc(t(fig['note']))}</span></figcaption>
</figure>
</div>
</section>

<section class="section" aria-labelledby="h-now">
<div class="wrap">
<div class="section-head">
<h2 id="h-now">{esc(t(c['sections']['heading']))}</h2>
<p>{inline(ctx, t(c['sections']['intro']))}</p>
</div>
<ul class="cards">
{chr(10).join(cards)}
</ul>
</div>
</section>

<section class="section section-tod" aria-labelledby="h-tod">
<div class="wrap tod-grid">
<div class="section-head">
<h2 id="h-tod">{esc(t(tod['heading']))}</h2>
<p>{inline(ctx, t(tod['intro']))}</p>
</div>
<div class="tod" data-glossary="{ctx.href('glossary')}">
<div class="tod-body">{term_card_inner(ctx, first)}</div>
<p class="tod-actions"><a class="btn btn-ghost tod-open" href="{ctx.href('glossary', anchor=first_anchor)}">{esc(t(tod['open']))} {icon('arrow')}</a>
<button class="btn btn-quiet tod-shuffle" type="button" hidden>{icon('shuffle')} {esc(t(tod['shuffle']))}</button></p>
<script type="application/json" id="tod-data">{pool_json}</script>
</div>
</div>
</section>

<section class="section" aria-labelledby="h-principles">
<div class="wrap">
<div class="section-head">
<h2 id="h-principles">{esc(t(c['principles']['heading']))}</h2>
<p>{inline(ctx, t(c['principles']['intro']))}</p>
</div>
<dl class="principles">{principles}</dl>
</div>
</section>

<section class="section" aria-labelledby="h-roadmap">
<div class="wrap roadmap-grid">
<div class="section-head">
<h2 id="h-roadmap">{esc(t(rm['heading']))}</h2>
<p>{inline(ctx, t(rm['intro']))}</p>
</div>
<div class="table-scroll">
<table class="schedule" role="table" aria-label="{esc(t(rm['caption']))}">
<thead role="rowgroup"><tr role="row"><th scope="col" role="columnheader" class="col-section">{esc(t(rm['col_section']))}</th>{thead}</tr></thead>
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
<h2 id="h-cta">{esc(t(cta['title']))}</h2>
<p>{inline(ctx, t(cta['text']))}</p>
</div>
<a class="btn btn-invert" href="{ctx.href('contribute')}">{esc(t(cta['button']))} {icon('arrow')}</a>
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
    meta = esc(t(lab["meta"]).format(n=len(items), k=len(cats), date=checked))

    chips = [f'<button class="chip is-on" type="button" data-filter="all" aria-pressed="true">{esc(t(lab["all"]))}</button>']
    groups = []
    for cat_key, cat in cats.items():
        rows = [r for r in items if r["cat"] == cat_key]
        if not rows:
            continue
        chips.append(f'<button class="chip" type="button" data-filter="{cat_key}" aria-pressed="false">{esc(t(cat["short"]))}</button>')
        lis = []
        for r in rows:
            title = t(r["title"]) if isinstance(r["title"], dict) else r["title"]
            by = " \u00b7 ".join(x for x in (r.get("org", ""), str(r.get("year", ""))) if x)
            tags = "".join(f'<span class="tag">{x.upper()}</span>' for x in r.get("langs", []))
            if r.get("access"):
                tags += f'<span class="tag tag-soft">{esc(t(r["access"]))}</span>'
            note = t(r["note"])
            text = fold(" ".join([title, r.get("org", ""), plain(note), t(cat["title"])]))
            lis.append(f"""<li class="res" data-text="{esc(text)}">
<h3>{external(ctx, r['url'], esc(title) + icon('ext'), 'res-link')}</h3>
<p class="res-by">{esc(by)}</p>
<p class="res-note">{inline(ctx, note)}</p>
<p class="res-tags">{tags}</p>
</li>""")
        groups.append(f"""<section class="res-group" data-group="{cat_key}" aria-labelledby="g-{cat_key}">
<div class="res-group-head">
<h2 id="g-{cat_key}">{esc(t(cat['title']))}</h2>
<p>{inline(ctx, t(cat['note']))}</p>
</div>
<ul class="res-list">
{chr(10).join(lis)}
</ul>
</section>""")

    body = page_head(ctx, c["head"], meta) + f"""<section class="section section-tight">
<div class="wrap">
<div class="toolbar" data-filter-root data-count-one="{esc(t(lab['count_one']))}" data-count="{esc(t(lab['count']))}">
<label class="search" for="res-q">{icon('search')}<span class="sr-only">{esc(t(lab['search']))}</span>
<input type="search" id="res-q" data-filter-input placeholder="{esc(t(lab['search']))}" autocomplete="off" spellcheck="false"></label>
<div class="chips" role="group" aria-label="{esc(t(lab['filter']))}">
{chr(10).join(chips)}
</div>
<p class="result-count" data-filter-count aria-live="polite"></p>
</div>
<div class="res-groups" data-filter-items>
{chr(10).join(groups)}
</div>
<p class="empty" data-filter-empty hidden>{esc(t(lab['empty']))}</p>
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

    chips = [f'<button class="chip is-on" type="button" data-filter="all" aria-pressed="true">{esc(t(lab["all"]))}</button>']
    chips += [f'<button class="chip" type="button" data-filter="{k}" aria-pressed="false">{esc(t(g))}</button>' for k, g in groups.items()]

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
        aka_html = f'<span class="aka">{esc(t(lab["aka"]))} {esc(", ".join(aka))}</span>' if aka else ""
        see = term.get("see", [])
        see_html = ""
        if see:
            links = ", ".join(f'<a href="#{by_id[s]["id"] if lang == "tr" else slugify(by_id[s]["en"])}">{esc(by_id[s][lang])}</a>' for s in see)
            see_html = f'<span class="see">{esc(t(lab["see"]))} {links}</span>'
        text = fold(" ".join([term_label(term, "tr"), term_label(term, "en"), *term.get("aka_tr", []), *term.get("aka_en", []),
                              plain(term["def"][lang])]))
        blocks.append(f"""<div class="term" id="{anchor}" data-group="{term['group']}" data-text="{esc(text)}">
<dt><span class="term-name">{nice(term_label(term, lang))}</span>
<span class="term-other" lang="{other}"><span class="tag">{other.upper()}</span> {nice(term_label(term, other))}</span></dt>
<dd><p>{inline(ctx, term['def'][lang])}</p>
<p class="term-meta"><span class="tag tag-soft">{esc(t(groups[term['group']]))}</span>{aka_html}{see_html}
<a class="term-anchor" href="#{anchor}" aria-label="{esc(t(lab['permalink']).format(term=term[lang]))}">#</a></p></dd>
</div>""")
        ld_terms.append({"@type": "DefinedTerm", "name": term_label(term, lang), "description": plain(term["def"][lang]),
                         "url": f"{ctx.abs()}#{anchor}"})
    blocks.append("</dl>\n</section>")

    az = "".join(f'<li><a href="#{lid}">{letter}</a></li>' for letter, lid in letters)
    meta = esc(t(lab["meta"]).format(n=len(terms), k=len(groups)))
    body = page_head(ctx, c["head"], meta) + f"""<section class="section section-tight">
<div class="wrap">
<div class="toolbar" data-filter-root data-count-one="{esc(t(lab['count_one']))}" data-count="{esc(t(lab['count']))}">
<label class="search" for="glo-q">{icon('search')}<span class="sr-only">{esc(t(lab['search']))}</span>
<input type="search" id="glo-q" data-filter-input placeholder="{esc(t(lab['search']))}" autocomplete="off" spellcheck="false"></label>
<div class="chips" role="group" aria-label="{esc(t(lab['filter']))}">
{chr(10).join(chips)}
</div>
<p class="result-count" data-filter-count aria-live="polite"></p>
</div>
<nav class="az" aria-label="{esc(t(lab['letters']))}"><ul>{az}</ul></nav>
<div class="glossary" data-filter-items>
{chr(10).join(blocks)}
</div>
<p class="empty" data-filter-empty hidden>{esc(t(lab['empty']))}</p>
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
    n_sem = 12
    if compact:
        w, left, right, top, row_h, half, dia, sfx = 360, 10, 10, 66, 50, 7, 8, "-c"
    else:
        w, left, right, top, row_h, half, dia, sfx = 860, 232, 16, 58, 40, 9, 9, ""
    col = (w - left - right) / n_sem
    h = top + (len(bars) - 1) * row_h + 30 if compact else top + len(bars) * row_h + 26
    grid_top, grid_bottom = 34, h - (8 if compact else 20)
    cls = "gantt gantt-compact" if compact else "gantt gantt-wide"
    out = [f'<svg class="{cls}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="fig2-t{sfx} fig2-d{sfx}">',
           f'<title id="fig2-t{sfx}">{esc(t(fig["label"]))}</title><desc id="fig2-d{sfx}">{esc(t(fig["caption"]))}</desc>',
           f'<defs><pattern id="hatch{sfx}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
           '<path class="g-hatch" d="M0 0v6"/></pattern></defs>']
    if not compact:
        out.append(f'<text class="g-head" x="8" y="22">{esc(t(fig["axis"]))}</text>')
    for s in range(n_sem):
        x = left + s * col
        out.append(f'<path class="g-grid" d="M{x:.1f} {grid_top}V{grid_bottom}"/>')
        out.append(f'<text class="g-sem" x="{x + col / 2:.1f}" y="22" text-anchor="middle">{s + 1}</text>')
    out.append(f'<path class="g-grid" d="M{w - right} {grid_top}V{grid_bottom}"/>')
    out.append(f'<path class="g-rule" d="M{left if compact else 8} {grid_top}H{w - right}"/>')
    for i, bar in enumerate(bars):
        y = top + i * row_h
        if compact:
            out.append(f'<text class="g-label" x="{left + 4}" y="{y - 15}">{esc(t(bar["label"]))}</text>')
        else:
            out.append(f'<text class="g-label" x="8" y="{y + 5}">{esc(t(bar["label"]))}</text>')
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


def page_journey(ctx: Ctx) -> dict:
    c, t = ctx.content["journey"], ctx.t
    fig = c["figure"]
    legend = "".join(f'<li class="lg lg-{k}"><span class="lg-swatch" aria-hidden="true"></span>{esc(t(v))}</li>' for k, v in fig["legend"].items())
    stages = []
    for i, st in enumerate(c["stage"], start=1):
        facts = "".join(f"<li>{inline(ctx, x)}</li>" for x in t(st["facts"]))
        tips = "".join(f"<li>{inline(ctx, x)}</li>" for x in t(st["tips"]))
        stages.append(f"""<li class="stage" id="{st['id'] if ctx.lang == 'tr' else st['id_en']}">
<div class="stage-mark"><span class="stage-num" aria-hidden="true">{i}</span></div>
<div class="stage-body">
<p class="stage-when">{esc(t(st['when']))}</p>
<h3>{esc(t(st['title']))}</h3>
<p>{inline(ctx, t(st['text']))}</p>
<div class="stage-cols">
<div><h4>{esc(t(c['labels']['facts']))}</h4><ul class="ticks">{facts}</ul></div>
<div><h4>{esc(t(c['labels']['tips']))}</h4><ul class="dots">{tips}</ul></div>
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
<figcaption><span class="fig-label">{esc(t(fig['label']))}.</span> {esc(t(fig['caption']))}</figcaption>
</figure>
</div>
</section>

<section class="section" aria-labelledby="h-stages">
<div class="wrap narrow-head">
<div class="section-head">
<h2 id="h-stages">{esc(t(c['labels']['stages']))}</h2>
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
<h2 id="h-clinical">{esc(t(box['title']))}</h2>
<p>{inline(ctx, t(box['intro']))}</p>
</div>
<ol class="checklist">{box_items}</ol>
</div>
<div class="sources">
<h2>{esc(t(src['title']))}</h2>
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
<h2 id="h-name">{esc(t(nm['title']))}</h2>
<div class="name-parts" role="img" aria-label="{esc(t(nm['aria']))}">{parts}</div>
<p>{inline(ctx, t(nm['text']))}</p>
</aside>""" if name_parts else ""
    who = "".join(f"<li>{inline(ctx, x)}</li>" for x in t(c["who"]["items"]))
    how = "".join(f'<div class="principle"><dt>{esc(t(x["title"]))}</dt><dd>{inline(ctx, t(x["text"]))}</dd></div>' for x in c["how_item"])
    nots = "".join(f"<li>{inline(ctx, x)}</li>" for x in t(c["not"]["items"]))
    body = page_head(ctx, c["head"]) + f"""<section class="section section-tight">
<div class="wrap prose-grid{'' if name_parts else ' prose-solo'}">
<div class="prose">
<h2>{esc(t(c['why']['title']))}</h2>
{why}
</div>
{name_card}
</div>
</section>

<section class="section" aria-labelledby="h-who">
<div class="wrap split">
<div class="section-head">
<h2 id="h-who">{esc(t(c['who']['title']))}</h2>
<p>{inline(ctx, t(c['who']['intro']))}</p>
</div>
<ul class="dots dots-lg">{who}</ul>
</div>
</section>

<section class="section" aria-labelledby="h-how">
<div class="wrap">
<div class="section-head">
<h2 id="h-how">{esc(t(c['how']['title']))}</h2>
<p>{inline(ctx, t(c['how']['intro']))}</p>
</div>
<dl class="principles">{how}</dl>
</div>
</section>

<section class="section" aria-labelledby="h-not">
<div class="wrap split">
<div class="section-head">
<h2 id="h-not">{esc(t(c['not']['title']))}</h2>
<p>{inline(ctx, t(c['not']['intro']))}</p>
</div>
<ul class="dots dots-lg">{nots}</ul>
</div>
</section>

<section class="section" aria-labelledby="h-privacy">
<div class="wrap">
<div class="panel panel-quiet">
<div class="section-head">
<h2 id="h-privacy">{esc(t(c['privacy']['title']))}</h2>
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
    kinds = "".join(f'<li class="kind"><h3>{esc(t(k["title"]))}</h3><p>{inline(ctx, t(k["text"]))}</p></li>' for k in c["kind"])
    crit = "".join(f"<li>{inline(ctx, x)}</li>" for x in t(c["criteria"]["items"]))
    ch = c["channel"]
    if contact.get("form_url"):
        channel = (f'<h2 id="h-send">{esc(t(ch["form_title"]))}</h2><p>{inline(ctx, t(ch["form_text"]))}</p>'
                   f'<p class="actions">{external(ctx, contact["form_url"], esc(t(ch["form_button"])) + " " + icon("arrow"), "btn btn-primary")}</p>')
    elif contact.get("email"):
        mail = esc(contact["email"])
        f = ch["fields"]
        options = "".join(f'<option>{esc(t(k["title"]))}</option>' for k in c["kind"])
        channel = f"""<h2 id="h-send">{esc(t(ch['mail_title']))}</h2>
<p>{inline(ctx, t(ch['mail_text']))} <a href="mailto:{mail}">{mail}</a></p>
<form class="form" id="suggest" data-mail="{mail}" data-subject="{esc(ctx.site['name'])}">
<p><label for="s-kind">{esc(t(f['kind']))}</label><select id="s-kind" name="kind">{options}</select></p>
<p><label for="s-title">{esc(t(f['title']))}</label><input id="s-title" name="title" type="text" required></p>
<p><label for="s-link">{esc(t(f['link']))}</label><input id="s-link" name="link" type="url" placeholder="https://"></p>
<p><label for="s-note">{esc(t(f['note']))}</label><textarea id="s-note" name="note" rows="5" required></textarea></p>
<p><label for="s-name">{esc(t(f['name']))}</label><input id="s-name" name="name" type="text" autocomplete="name"></p>
<p class="actions"><button class="btn btn-primary" type="submit">{esc(t(ch['mail_button']))} {icon('arrow')}</button></p>
<p class="form-hint">{esc(t(ch['mail_hint']))}</p>
</form>"""
    else:
        channel = (f'<p class="status"><span class="status-dot" aria-hidden="true"></span>{esc(t(ch["soon_status"]))}</p>'
                   f'<h2 id="h-send">{esc(t(ch["soon_title"]))}</h2><p>{inline(ctx, t(ch["soon_text"]))}</p>')
    body = page_head(ctx, c["head"]) + f"""<section class="section section-tight" aria-labelledby="h-kinds">
<div class="wrap">
<h2 class="sr-only" id="h-kinds">{esc(t(c['kinds_title']))}</h2>
<ol class="kinds">{kinds}</ol>
</div>
</section>

<section class="section">
<div class="wrap split split-even">
<div class="panel" aria-labelledby="h-send">
{channel}
</div>
<div class="criteria">
<h2>{esc(t(c['criteria']['title']))}</h2>
<ul class="ticks ticks-lg">{crit}</ul>
</div>
</div>
</section>
"""
    return {"title": t(c["meta"]["title"]), "desc": t(c["meta"]["description"]), "body": body}


def og_text(site: dict, content: dict) -> dict:
    """Paylaşım görsellerine (og-tr.png, og-en.png) yazılan metinler."""
    hero = content["home"]["hero"]
    return {lang: {"name": site["name"], "expansion": site["expansion"][lang],
                   "title": hero["title_a"][lang], "em": hero["title_em"][lang]} for lang in ("tr", "en")}


PAGE_FUNCS = {
    "home": page_home,
    "resources": page_resources,
    "glossary": page_glossary,
    "journey": page_journey,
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
            + f'<header class="site-header"><div class="wrap header-row"><a class="brand" href="{ctx.root}">{logo()}'
            + f'<span class="brand-name">{esc(ctx.site["name"])}</span></a></div></header>\n'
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
            out.append(f"    <lastmod>{site['reviewed']}</lastmod>")
            for alt in langs:
                out.append(f'    <xhtml:link rel="alternate" hreflang="{alt}" href="{base}{paths[alt]}"/>')
            out.append("  </url>")
    out.append("</urlset>")
    return "\n".join(out) + "\n"


def robots(site: dict) -> str:
    if site.get("indexable"):
        return f"User-agent: *\nAllow: /\n\nSitemap: {site['url'].rstrip('/')}/sitemap.xml\n"
    return "User-agent: *\nDisallow: /\n"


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
