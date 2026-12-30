"""Yöntem notları: dizin sayfası ve her not için bir sayfa.

Dizin sayfasının metinleri content/notes.toml, notlar content/note_<kimlik>.toml dosyalarındadır.
Her not aynı sekiz bölümden oluşur: kısa tanım (summary), kazanımlar (outcomes), neden önemli (why),
temel kavramlar (concepts), KURGU-1 üzerinden örnek (example), sık yapılan hatalar (mistake),
tartışma soruları (questions) ve kaynaklar (source). Sonda sitedeki ilgili sayfalar (related) gelir.

Örneklerdeki sayılar metne elle yazılmaz: uygulama dosyasının veri dosyasından hesaplanır ve
{est}, {int_p}, {poc_z} gibi yer tutuculara konur (learnpages.values).

concepts ve example bölümlerine blok eklenebilir (kind): defs (terim listesi), table, list, kv,
figure (figure = "boundaries": durdurma sınırları) ve precis (PRECIS-2 çarkı ile çizelgesi).
Yeni bir blok türü için BLOCKS sözlüğüne bir işlev eklenir.
"""
from __future__ import annotations

import math
import re

import learnpages as L
from templates import HOME_PANELS, PAGE_FUNCS, SEARCH_HOOKS, Ctx, domain_tags, esc, icon, nice, page_head, plain, source_cards

WPM = 180            # okuma süresi kestirimi: dakikada sözcük
MAX_WORDS = 1650     # dizin sayfası "1.500 sözcük dolayında" der; bunu aşan not siteyi üretmez
SECTIONS = ("why", "concepts", "example", "mistakes", "questions", "sources", "related")
REQUIRED = ("id", "order", "slug", "domain", "level", "short", "title", "summary", "outcomes", "why", "concepts",
            "example", "mistake", "questions", "source", "related")
_NOT_PROSE = {"aria", "url", "slug", "short", "source", "related", "id", "kind", "figure", "art"}
_LINK_TARGET = re.compile(r"\]\([^)]*\)")


# ------------------------------------------------------------------ notlar

def notes(content: dict) -> list[dict]:
    return sorted((v for k, v in content.items() if k.startswith("note_")), key=lambda n: n["order"])


def note_key(note: dict) -> str:
    return "note-" + note["id"]


def extra_pages(content: dict) -> dict:
    """Not sayfalarının adresleri (build.py bunları sayfa listesine ekler)."""
    return {note_key(n): {"tr": f"yontem-notlari/{n['slug']['tr']}/", "en": f"en/method-notes/{n['slug']['en']}/"}
            for n in notes(content)}


def _words(node, lang: str):
    if isinstance(node, str):
        text = L._PLACEHOLDER.sub("0", _LINK_TARGET.sub("]", node))
        yield len(re.findall(r"\w+", text))
    elif isinstance(node, list):
        for x in node:
            yield from _words(x, lang)
    elif isinstance(node, dict):
        if "tr" in node or "en" in node:
            yield from _words(node[lang], lang)
        else:
            for k, v in node.items():
                if k not in _NOT_PROSE:
                    yield from _words(v, lang)


def word_count(note: dict, lang: str) -> int:
    """Notun okunan metnindeki sözcük sayısı (kaynaklar ve bağlantı listesi dışında)."""
    return sum(_words(note, lang))


def minutes(note: dict, lang: str) -> int:
    return max(1, math.ceil(word_count(note, lang) / WPM))


# ------------------------------------------------------------------ şekiller

def _path(points: list) -> str:
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in points)


def boundary_values() -> dict:
    """İki bakışlı tasarımın sınırları ve KURGU-1'de gözlenen değerler (hepsi z ölçeğinde)."""
    d = L.data()
    b = d["bounds"]
    return {"poc": b["pocock"]["z"], "obf": b["obf"]["z"], "fixed": b["fixed"],
            "obs": (L.z_of(d["interim"]["primary"]["p"]), L.z_of(d["res"]["primary"]["p"]))}


def boundaries_svg(ctx: Ctx, b: dict) -> str:
    """Bir ara analizli tasarımda Pocock ve O'Brien-Fleming sınırları ile gözlenen test istatistiği."""
    t, lang = ctx.t, ctx.lang
    v = boundary_values()
    w, left, right, top, bottom = 760, 70, 640, 54, 318
    h, y_max = bottom + 58, 3.5

    def x(fraction: float) -> float:
        return left + (right - left) * fraction

    def y(z: float) -> float:
        return bottom - (bottom - top) * z / y_max

    def num(z: float) -> str:
        return L.fmt(z, lang, 2)

    aria = L.fill(ctx, t(b["aria"]))
    out = [f'<svg class="chart chart-bounds" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(aria)}">']
    for tick in range(0, 4):
        if tick:
            out.append(f'<path class="c-grid" d="M{left} {y(tick):.1f}H{right}"/>')
        out.append(f'<text class="c-tick-label" x="{left - 10}" y="{y(tick) + 4:.1f}" text-anchor="end">{tick}</text>')
    for fraction, name in ((0.5, b["interim"]), (1.0, b["final"])):
        out.append(f'<path class="c-look" d="M{x(fraction):.1f} {top - 6}V{bottom}"/>'
                   f'<text class="c-note" x="{x(fraction):.1f}" y="{top - 14}" text-anchor="middle">{nice(t(name))}</text>')
    out.append(f'<path class="c-axis" d="M{left} {top - 6}V{bottom}H{right}"/>')
    for fraction in (0.0, 0.5, 1.0):
        label = L.fmt(fraction, lang, 1) if fraction == 0.5 else str(int(fraction))
        out.append(f'<path class="c-tick" d="M{x(fraction):.1f} {bottom}v6"/>'
                   f'<text class="c-tick-label" x="{x(fraction):.1f}" y="{bottom + 22}" text-anchor="middle">{label}</text>')
    out.append(f'<text class="c-axis-title" x="{left}" y="{top - 32}">{nice(t(b["axis_y"]))}</text>'
               f'<text class="c-axis-title" x="{right}" y="{bottom + 46}" text-anchor="end">{nice(t(b["axis_x"]))}</text>')

    # sabit tasarımın sınırı
    out.append(f'<path class="c-plan" d="M{left} {y(v["fixed"]):.1f}H{right}"/>'
               f'<text class="c-note" x="{left + 12}" y="{y(v["fixed"]) - 8:.1f}">{nice(t(b["fixed"]))} {num(v["fixed"])}</text>')
    # sınırlar ve gözlenen değer: çizgi, iki bakışta işaret, ara analizde ad, son analizde yalnızca değer
    for key, cls, strong in (("poc", "c-poc", False), ("obf", "c-obf", False), ("obs", "c-obs", True)):
        z1, z2 = v[key]
        name = t(b[{"poc": "pocock", "obf": "obf", "obs": "observed"}[key]])
        label_cls = "c-label c-label-strong" if strong else "c-end"
        out.append(f'<path class="c-line {cls}" d="{_path([(x(0.5), y(z1)), (x(1.0), y(z2))])}"/>'
                   f'<circle class="c-mark {cls}" cx="{x(0.5):.1f}" cy="{y(z1):.1f}" r="5.5"/>'
                   f'<circle class="c-mark {cls}" cx="{x(1.0):.1f}" cy="{y(z2):.1f}" r="5.5"/>'
                   f'<text class="{label_cls}" x="{x(0.5) - 14:.1f}" y="{y(z1) + 4.5:.1f}" text-anchor="end">{nice(name)} {num(z1)}</text>'
                   f'<text class="{label_cls}" x="{x(1.0) + 14:.1f}" y="{y(z2) + 4.5:.1f}">{num(z2)}</text>')
    out.append("</svg>")
    return "".join(out)


def figure_boundaries(ctx: Ctx, b: dict) -> str:
    aria = L.fill(ctx, ctx.t(b["aria"]))
    return L.figure_wrap(ctx, b, L.scroll_figure(ctx, boundaries_svg(ctx, b), aria))


def wheel_svg(ctx: Ctx, b: dict, mini: bool = False) -> str:
    """PRECIS-2 çarkı: dokuz kol, merkezden çevreye 1-5 puan; iki tasarım iki çokgen olarak çizilir."""
    t = ctx.t
    domains = b["domain"]
    n = len(domains)
    w, h, cx, cy, radius = (132, 116, 66, 60, 52) if mini else (760, 470, 380, 236, 160)

    def point(i: int, score: float, extra: float = 0.0) -> tuple:
        a = math.radians(-90 + i * 360 / n)
        r = radius * score / 5 + extra
        return cx + r * math.cos(a), cy + r * math.sin(a)

    def polygon(points: list) -> str:
        return " ".join(f"{px:.1f},{py:.1f}" for px, py in points)

    if mini:
        out = [f'<svg class="chart chart-mini chart-wheel" viewBox="0 0 {w} {h}" focusable="false">']
    else:
        out = [f'<svg class="chart chart-wheel" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(t(b["aria"]))}">']
    for score in range(1, 6):
        if mini and score in (2, 4):
            continue
        ring = "c-ring c-ring-outer" if score == 5 else "c-ring"
        out.append(f'<polygon class="{ring}" points="{polygon([point(i, score) for i in range(n)])}"/>')
    for i in range(n):
        px, py = point(i, 5)
        out.append(f'<path class="c-spoke" d="M{cx} {cy}L{px:.1f} {py:.1f}"/>')
    size = 2.4 if mini else 4.5
    for key, cls in (("alt_score", "c-alt"), ("now_score", "c-now")):
        pts = [point(i, d[key]) for i, d in enumerate(domains)]
        out.append(f'<polygon class="c-poly {cls}" points="{polygon(pts)}"/>')
        for px, py in pts:
            if cls == "c-alt":
                out.append(f'<rect class="c-mark {cls}" x="{px - size:.1f}" y="{py - size:.1f}" width="{2 * size}" height="{2 * size}"/>')
            else:
                out.append(f'<circle class="c-mark {cls}" cx="{px:.1f}" cy="{py:.1f}" r="{size + 0.5}"/>')
    if not mini:
        for score in range(1, 6):
            px, py = point(0, score)
            out.append(f'<text class="c-tick-label" x="{px - 11:.1f}" y="{py + 4:.1f}" text-anchor="end">{score}</text>')
        for i, d in enumerate(domains):
            a = math.radians(-90 + i * 360 / n)
            px, py = point(i, 5, 16)
            anchor = "middle" if abs(math.cos(a)) < 0.2 else ("start" if math.cos(a) > 0 else "end")
            dy = -4 if math.sin(a) < -0.9 else (13 if math.sin(a) > 0.9 else 4)
            out.append(f'<text class="c-label" x="{px:.1f}" y="{py + dy:.1f}" text-anchor="{anchor}">{i + 1}. {nice(t(d["name"]))}</text>')
        out.append(f'<circle class="c-mark c-now" cx="30" cy="26" r="5"/><text class="c-end" x="44" y="30.5">{nice(t(b["now"]))}</text>'
                   f'<rect class="c-mark c-alt" x="25.5" y="43.5" width="9" height="9"/><text class="c-end" x="44" y="52.5">{nice(t(b["alt"]))}</text>')
    out.append("</svg>")
    return "".join(out)


def block_precis(ctx: Ctx, b: dict) -> str:
    """Çark ve altında aynı bilgiyi veren çizelge (şekli göremeyen okur için de)."""
    t = ctx.t
    figure = L.figure_wrap(ctx, b, L.scroll_figure(ctx, wheel_svg(ctx, b), t(b["aria"])))
    rows = [[f'{i}. {nice(t(d["name"]))}', L.rich(ctx, t(d["now"])), str(d["now_score"]), L.rich(ctx, t(d["alt"])), str(d["alt_score"])]
            for i, d in enumerate(b["domain"], start=1)]
    table = L.table_html(t(b["title"]), t(b["heads"]), rows, num=(2, 4), cls="dtable-precis")
    return f'{figure}{table}<p class="table-note">{L.rich(ctx, t(b["note"]))}</p>'


def boundaries_mini(ctx: Ctx, note: dict) -> str:
    v = boundary_values()
    w, h, left, right, top, bottom = 220, 116, 18, 202, 14, 100

    def x(fraction: float) -> float:
        return left + (right - left) * fraction

    def y(z: float) -> float:
        return bottom - (bottom - top) * (z - 1.3) / (3.5 - 1.3)

    out = [f'<svg class="chart chart-mini chart-bounds" viewBox="0 0 {w} {h}" focusable="false">',
           f'<path class="c-look" d="M{x(0.5):.1f} {top - 4}V{bottom}M{x(1.0):.1f} {top - 4}V{bottom}"/>',
           f'<path class="c-axis" d="M{left} {bottom}H{right + 8}"/>',
           f'<path class="c-plan" d="M{left} {y(v["fixed"]):.1f}H{right + 8}"/>']
    for key, cls in (("poc", "c-poc"), ("obf", "c-obf"), ("obs", "c-obs")):
        z1, z2 = v[key]
        out.append(f'<path class="c-line {cls}" d="{_path([(x(0.5), y(z1)), (x(1.0), y(z2))])}"/>'
                   f'<circle class="c-mark {cls}" cx="{x(0.5):.1f}" cy="{y(z1):.1f}" r="4"/>'
                   f'<circle class="c-mark {cls}" cx="{x(1.0):.1f}" cy="{y(z2):.1f}" r="4"/>')
    out.append("</svg>")
    return "".join(out)


def strategies_mini(ctx: Ctx, note: dict) -> str:
    """Estimand notunun kart resmi: aynı veride üç kestirim ve kestirilemeyen bir soru."""
    res = L.data()["res"]
    rows = (None, res["primary"], res["last_on"], res["per_protocol"])
    w, h, left, right = 220, 116, 22, 184

    def x(value: float) -> float:
        return left + (right - left) * (value + 10.0) / 10.0

    out = [f'<svg class="chart chart-mini chart-strategies" viewBox="0 0 {w} {h}" focusable="false">',
           f'<path class="c-zero" d="M{x(0):.1f} 10V{h - 10}"/>']
    for i, e in enumerate(rows):
        yy = 24 + i * 23
        if e is None:
            out.append(f'<path class="c-plan" d="M{x(-8.5):.1f} {yy}H{x(-1.5):.1f}"/>'
                       f'<rect class="c-box-open" x="{x(-5) - 5:.1f}" y="{yy - 5}" width="10" height="10"/>')
        else:
            key = " c-key" if i == 1 else ""
            out.append(f'<path class="c-ci" d="M{x(e["lo"]):.1f} {yy}H{x(e["hi"]):.1f}M{x(e["lo"]):.1f} {yy - 4}v8M{x(e["hi"]):.1f} {yy - 4}v8"/>'
                       f'<rect class="c-box{key}" x="{x(e["est"]) - 5:.1f}" y="{yy - 5}" width="10" height="10"/>')
    out.append("</svg>")
    return "".join(out)


def wheel_mini(ctx: Ctx, note: dict) -> str:
    block = next(b for b in note["example"]["block"] if b["kind"] == "precis")
    return wheel_svg(ctx, block, mini=True)


FIGURES = {"boundaries": figure_boundaries}
ARTS = {"strategies": strategies_mini, "boundaries": boundaries_mini, "wheel": wheel_mini}


# ------------------------------------------------------------------ bloklar

def block_defs(ctx: Ctx, b: dict) -> str:
    items = "".join(f'<div><dt>{nice(ctx.t(x["term"]))}</dt><dd>{L.rich(ctx, ctx.t(x["text"]))}</dd></div>' for x in b["item"])
    return f'<dl class="defs">{items}</dl>'


def block_table(ctx: Ctx, b: dict) -> str:
    note = f'<p class="table-note">{L.rich(ctx, ctx.t(b["note"]))}</p>' if "note" in b else ""
    return L.block_table(ctx, b) + note


def block_figure(ctx: Ctx, b: dict) -> str:
    return FIGURES[b["figure"]](ctx, b)


BLOCKS = {"defs": block_defs, "table": block_table, "list": L.block_list, "kv": L.block_kv,
          "figure": block_figure, "precis": block_precis}


def blocks(ctx: Ctx, part: dict) -> str:
    return "\n".join(f'<div class="note-block note-block-{b["kind"]}">{BLOCKS[b["kind"]](ctx, b)}</div>'
                     for b in part.get("block", []))


# ------------------------------------------------------------------ sayfalar

def note_meta(ctx: Ctx, note: dict) -> str:
    lab = ctx.content["notes"]["labels"]
    return ctx.t(lab["minutes"]).replace("{count}", str(minutes(note, ctx.lang)))


def note_card(ctx: Ctx, note: dict, index: int) -> str:
    t = ctx.t
    lab = ctx.content["notes"]["labels"]
    art = ARTS[note["art"]](ctx, note) if note.get("art") in ARTS else f'<span class="note-card-no">{index}</span>'
    no = t(lab["note_no"]).replace("{no}", str(index))
    return f"""<li class="card note-card">
<div class="card-art" aria-hidden="true">{art}</div>
<p class="note-card-meta"><span>{nice(no)}</span><span>{nice(note_meta(ctx, note))}</span></p>
<h3><a href="{ctx.href(note_key(note))}">{nice(t(note['title']))}</a></h3>
<p>{L.rich(ctx, t(note['summary']))}</p>
<p class="note-card-tags">{domain_tags(ctx, [note['domain']], note['level'])}</p>
<p class="card-cta" aria-hidden="true">{nice(t(lab['open']))} {icon('arrow')}</p>
</li>"""


def page_notes(ctx: Ctx) -> dict:
    c, t = ctx.content["notes"], ctx.t
    lab = c["labels"]
    all_notes = notes(ctx.content)
    count = t(lab["count"]).replace("{count}", str(len(all_notes)))
    meta = f'<span class="tag">{nice(t(lab["status"]))}</span> <span class="note-meta">{nice(count)} · {nice(t(lab["version"]))}</span>'
    cards = "\n".join(note_card(ctx, n, i) for i, n in enumerate(all_notes, start=1))
    steps = "".join(f'<li><h3>{nice(t(s["title"]))}</h3><p>{L.rich(ctx, t(s["text"]))}</p></li>' for s in c["process"]["step"])
    parts = "".join(f'<li><h3>{nice(t(p["name"]))}</h3><p>{L.rich(ctx, t(p["text"]))}</p></li>' for p in c["template"]["part"])
    topics = "".join(f'<li class="topic"><h3>{nice(t(x["title"]))}</h3><p>{L.rich(ctx, t(x["text"]))}</p>'
                     f'<p class="topic-tags">{domain_tags(ctx, [x["domain"]])}</p></li>' for x in c["topics"]["item"])

    body = page_head(ctx, c["head"], meta) + f"""<section class="section section-tight" aria-labelledby="h-list">
<div class="wrap">
<div class="callout callout-fiction">
<p>{L.rich(ctx, t(c['notice']['long']))}</p>
</div>
<div class="section-head">
<h2 id="h-list">{nice(t(c['list']['title']))}</h2>
<p>{L.rich(ctx, t(c['list']['intro']))}</p>
</div>
<ul class="cards note-cards">
{cards}
</ul>
</div>
</section>

<section class="section" aria-labelledby="h-process">
<div class="wrap">
<div class="section-head">
<h2 id="h-process">{nice(t(c['process']['title']))}</h2>
<p>{L.rich(ctx, t(c['process']['intro']))}</p>
</div>
<ol class="how-steps how-steps-titled">{steps}</ol>
</div>
</section>

<section class="section" aria-labelledby="h-template">
<div class="wrap">
<div class="section-head">
<h2 id="h-template">{nice(t(c['template']['title']))}</h2>
<p>{L.rich(ctx, t(c['template']['intro']))}</p>
</div>
<ol class="tparts">{parts}</ol>
</div>
</section>

<section class="section" aria-labelledby="h-topics">
<div class="wrap">
<div class="section-head">
<h2 id="h-topics">{nice(t(c['topics']['title']))}</h2>
<p>{L.rich(ctx, t(c['topics']['intro']))}</p>
</div>
<ul class="topics">{topics}</ul>
</div>
</section>
"""
    return {"title": t(c["meta"]["title"]), "desc": t(c["meta"]["description"]), "body": body, "head": L.learn_head(ctx)}


def page_note(ctx: Ctx) -> dict:
    c, t = ctx.content["notes"], ctx.t
    lab = c["labels"]
    all_notes = notes(ctx.content)
    index = next(i for i, x in enumerate(all_notes) if note_key(x) == ctx.key)
    n = all_notes[index]
    of = t(lab["of"]).replace("{no}", str(index + 1)).replace("{all}", str(len(all_notes)))
    head = {"eyebrow": f'{t(lab["kind"])} · {of}', "title": t(n["title"]), "lead": L.fill(ctx, t(n["summary"]))}
    meta = (f'<span class="tag">{nice(t(lab["status"]))}</span> {domain_tags(ctx, [n["domain"]], n["level"])} '
            f'<span class="note-meta">{nice(note_meta(ctx, n))} · {nice(t(lab["version"]))}</span>')

    outcomes = "".join(f"<li>{L.rich(ctx, x)}</li>" for x in t(n["outcomes"]))
    mistakes = "".join(f'<li><h3>{nice(t(m["title"]))}</h3><p>{L.rich(ctx, t(m["text"]))}</p></li>' for m in n["mistake"])
    questions = "".join(f"<li>{L.rich(ctx, x)}</li>" for x in t(n["questions"]["items"]))
    related = "".join(f"<li>{L.rich(ctx, x)}</li>" for x in t(n["related"]["items"]))
    inner = {
        "why": f'<div class="note-prose">{L.paras(ctx, t(n["why"]["text"]))}</div>',
        "concepts": f'<div class="note-prose">{L.paras(ctx, t(n["concepts"]["text"]))}</div>{blocks(ctx, n["concepts"])}',
        "example": f'<div class="note-prose">{L.paras(ctx, t(n["example"]["text"]))}</div>{blocks(ctx, n["example"])}',
        "mistakes": f'<ol class="mistakes">{mistakes}</ol>',
        "questions": f'<ol class="questions">{questions}</ol>',
        "sources": source_cards(ctx, n["source"], cols=3 if len(n["source"]) % 3 == 0 else 2),
        "related": f'<ul class="related">{related}</ul>',
    }
    sections, toc = [], []
    for no, sid in enumerate(SECTIONS, start=1):
        label = esc(t(lab[sid]))
        toc.append(f'<li><a href="#h-{sid}"><span class="note-toc-no" aria-hidden="true">{no}</span>{label}</a></li>')
        sections.append(f'<section class="note-sec note-sec-{sid}" id="h-{sid}" aria-labelledby="t-{sid}">\n'
                        f'<h2 id="t-{sid}"><span class="note-sec-no" aria-hidden="true">{no}</span>{label}</h2>\n'
                        f'{inner[sid]}\n</section>')

    pager = []
    if index > 0:
        prev = all_notes[index - 1]
        pager.append(f'<a class="pager-prev" href="{ctx.href(note_key(prev))}"><span>{nice(t(lab["prev"]))}</span>'
                     f'<b>{nice(t(prev["short"]))}</b></a>')
    else:
        pager.append(f'<a class="pager-prev" href="{ctx.href("notes")}"><span>{nice(t(lab["back"]))}</span>'
                     f'<b>{nice(t(lab["back_title"]))}</b></a>')
    if index < len(all_notes) - 1:
        nxt = all_notes[index + 1]
        pager.append(f'<a class="pager-next" href="{ctx.href(note_key(nxt))}"><span>{nice(t(lab["next"]))}</span>'
                     f'<b>{nice(t(nxt["short"]))}</b></a>')
    else:
        pager.append(f'<a class="pager-next" href="{ctx.href("notes")}"><span>{nice(t(lab["back"]))}</span>'
                     f'<b>{nice(t(lab["back_title"]))}</b></a>')

    body = page_head(ctx, head, meta) + f"""<section class="section section-tight note-page">
<div class="wrap">
<div class="callout callout-fiction">
<p>{L.rich(ctx, t(c['notice']['short']))} <a href="{ctx.href('notes')}">{nice(t(lab['back']))}</a></p>
</div>
<div class="note-layout">
<aside class="note-side">
<nav class="note-toc" aria-label="{esc(t(lab['toc']))}" data-spy>
<p class="mini-head" aria-hidden="true">{nice(t(lab['toc']))}</p>
<ol>{''.join(toc)}</ol>
</nav>
<p class="note-side-link"><span>{nice(t(lab['example_of']))}</span><a href="{ctx.href('practice')}">{nice(t(lab['dossier']))}{icon('arrow')}</a></p>
<p class="stage-tools"><button class="btn btn-ghost btn-sm" type="button" data-print>{nice(t(lab['print']))}</button></p>
</aside>
<article class="note">
<section class="note-outcomes" aria-labelledby="h-outcomes">
<h2 class="mini-head" id="h-outcomes">{nice(t(lab['outcomes']))}</h2>
<ul class="ticks">{outcomes}</ul>
</section>
{chr(10).join(sections)}
</article>
</div>
<nav class="pager" aria-label="{esc(t(lab['pager']))}">{''.join(pager)}</nav>
</div>
</section>
"""
    title = f'{t(n["title"])} ({t(lab["kind"])})'
    return {"title": title, "desc": plain(L.fill(ctx, t(n["summary"]))), "body": body, "body_class": "page-method-note",
            "head": L.learn_head(ctx)}


def search_hook(ctx: Ctx, add) -> None:
    """Site içi aramaya notları ve notlarda tanımlanan terimleri ekler."""
    t = ctx.t
    kind = t(ctx.content["notes"]["labels"]["kind"])
    for n in notes(ctx.content):
        key = note_key(n)
        add("notes", t(n["title"]), L.fill(ctx, t(n["summary"])), ctx.href(key), f'{kind} {t(n["short"])}')
        for b in n["concepts"].get("block", []):
            if b["kind"] == "defs":
                for item in b["item"]:
                    add("notes", f'{t(item["term"])} ({t(n["short"])})', L.fill(ctx, t(item["text"])),
                        ctx.href(key, anchor="h-concepts"), kind)


# ------------------------------------------------------------------ denetim

def validate(content: dict) -> list[str]:
    """Notların yapısı, yer tutucuları ve örneklerin anlatımı ile veri arasındaki tutarlılık."""
    errors: list[str] = []
    known = set(L.values(content, "tr"))
    domains = {d["id"] for d in content["competency"]["domain"]}
    seen = set()
    for n in notes(content):
        name = "note_" + str(n.get("id", "?"))
        missing = [k for k in REQUIRED if k not in n]
        if missing:
            errors.append(f"{name}: eksik alanlar: {', '.join(missing)}")
            continue
        if n["id"] in seen:
            errors.append(f"{name}: kimlik yineleniyor")
        seen.add(n["id"])
        if n["domain"] not in domains or n["level"] not in (1, 2, 3):
            errors.append(f"{name}: yeterlilik alanı 1-8, düzey 1-3 olmalı")
        if n.get("art") and n["art"] not in ARTS:
            errors.append(f"{name}: bilinmeyen kart resmi '{n['art']}'")
        for lang in ("tr", "en"):
            if len(n["outcomes"][lang]) != 3:
                errors.append(f"{name}: {lang} için üç kazanım yazılmalı")
            words = word_count(n, lang)
            if words > MAX_WORDS:
                errors.append(f"{name}: {lang} metni {words} sözcük; sınır {MAX_WORDS}")
        if len(n["source"]) < 3:
            errors.append(f"{name}: en az üç kaynak gerekli")
        for part in ("concepts", "example"):
            for b in n[part].get("block", []):
                if b["kind"] not in BLOCKS:
                    errors.append(f"{name}: bilinmeyen blok türü '{b['kind']}'")
                elif b["kind"] == "figure" and b.get("figure") not in FIGURES:
                    errors.append(f"{name}: bilinmeyen şekil '{b.get('figure')}'")
                elif b["kind"] == "precis":
                    scores = [d[k] for d in b["domain"] for k in ("now_score", "alt_score")]
                    if len(b["domain"]) != 9 or any(s not in (1, 2, 3, 4, 5) for s in scores):
                        errors.append(f"{name}: PRECIS-2 çarkı dokuz alan ve 1-5 arası puan ister")
                    # şeklin sözlü anlatımı: KURGU-1 her alanda 1-3, pragmatik biçimi 4-5 puan alır
                    elif max(d["now_score"] for d in b["domain"]) > 3 or min(d["alt_score"] for d in b["domain"]) < 4:
                        errors.append(f"{name}: çarkın anlatımı (1-3 ve 4-5) puanlarla uyuşmuyor")
        for path, text in L._strings(n, name):
            for m in L._PLACEHOLDER.finditer(text):
                if m.group(1) not in known and m.group(1) not in L.LOCAL:
                    errors.append(f"{path}: bilinmeyen yer tutucu {{{m.group(1)}}}")
    for path, text in L._strings(content["notes"], "notes"):
        for m in L._PLACEHOLDER.finditer(text):
            if m.group(1) not in known and m.group(1) not in L.LOCAL:
                errors.append(f"{path}: bilinmeyen yer tutucu {{{m.group(1)}}}")

    # Uyarlanabilir tasarım notundaki anlatım: ara analizde Pocock sınırı aşılır, O'Brien-Fleming sınırı aşılmaz;
    # son analizde O'Brien-Fleming sınırı aşılır. Veri değişir de bu bozulursa metin yeniden yazılmalıdır.
    d = L.data()
    p_int, p_fin, bounds = d["interim"]["primary"]["p"], d["res"]["primary"]["p"], d["bounds"]
    if not (bounds["obf"]["p"][0] < p_int < bounds["pocock"]["p"][0] and p_fin < bounds["obf"]["p"][1]):
        errors.append("note_adaptive: ara analiz örneğinin anlatımı veriyle uyuşmuyor (Pocock aşılır, O'Brien-Fleming aşılmaz)")
    if d["interim"]["randomised_by_then"] >= d["res"]["n"]:
        errors.append("note_adaptive: ara analiz verisi tamamlandığında alım bitmiş; 'en çok ... gönüllü' cümlesi geçersiz")
    # Estimand notu: tedavi sürerken stratejisinin örneği, 8. hafta ölçümü olmayanların bir bölümünü geri kazanmalı
    if not d["res"]["primary"]["n"] < d["res"]["last_on"]["n"] < d["res"]["n"]:
        errors.append("note_estimand: 'tedavi sürerken' örneğindeki gönüllü sayıları anlatımla uyuşmuyor")
    return errors


PAGE_FUNCS.update({"notes": page_notes, "note-*": page_note})
SEARCH_HOOKS.append(search_hook)


def home_panel(ctx: Ctx) -> str:
    """Ana sayfadaki "Uygulayarak öğrenin" bölümünün yöntem notları paneli."""
    c, t = ctx.content["notes"], ctx.t
    h, lab = c["home"], c["labels"]
    items = []
    for i, note in enumerate(notes(ctx.content), start=1):
        items.append(f'<li><a href="{ctx.href(note_key(note))}"><span class="feature-no" aria-hidden="true">{i}</span>'
                     f'<span class="feature-note"><span class="feature-note-title">{nice(t(note["short"]))}</span>'
                     f'<span class="feature-note-meta">{nice(note_meta(ctx, note))}</span></span></a></li>')
    return f"""<article class="feature feature-notes">
<p class="feature-kind"><span>{nice(t(h['kind']))}</span><span class="tag">{nice(t(lab['status']))}</span></p>
<h3><a href="{ctx.href('notes')}">{nice(t(h['title']))}</a></h3>
<p>{L.rich(ctx, t(h['text']))}</p>
<ol class="feature-list" aria-label="{esc(t(h['list']))}">{''.join(items)}</ol>
<p class="feature-cta"><a class="btn btn-ghost" href="{ctx.href('notes')}">{nice(t(h['cta']))} {icon('arrow')}</a></p>
</article>"""


HOME_PANELS.append(home_panel)
