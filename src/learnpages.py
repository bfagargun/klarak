"""Uygulama dosyası: kurgusal KURGU-1 araştırmasının genel sayfası ve altı aşama sayfası.

Metinler content/practice.toml (genel sayfa) ve content/practice_1.toml ... practice_6.toml (aşamalar)
dosyalarındadır. Sayılar metne elle yazılmaz: src/assets/data/kurgu-1-kilitli.csv dosyasından
practicecalc ile hesaplanır ve metindeki {est}, {done_a} gibi yer tutuculara konur. {v:1-002:age}
biçimi kilitli dosyadaki tek bir hücreyi getirir.

Aşama sayfaları "practice-1" ... "practice-6" anahtarlarıyla üretilir (extra_pages). Bir aşamadaki her
belge bir türdür (kind): kv, table, list, text, cols, schedule, excerpt, qa, cases, queries, code,
figure, data. Yeni bir tür eklemek için BLOCKS sözlüğüne bir işlev eklenir.
"""
from __future__ import annotations

import re

import practicecalc as P
import stats as S
from templates import (HOME_PANELS, PAGE_FUNCS, SEARCH_HOOKS, Ctx, domain_tags, esc, icon, nice, inline, page_head, plain,
                       scroll_box, source_cards)

STAGES = 6
MINUS = "\u2212"
ARMS = (("placebo", P.PLACEBO), ("active", P.ACTIVE))     # çizelgelerde sıra: A (plasebo), B (Ürün K)
LOCAL = {"value", "arm", "c", "no", "all", "count"}        # şablonun kendi doldurduğu yer tutucular
_PLACEHOLDER = re.compile(r"\{([a-z][a-z0-9_]*(?::[^{}]+)?)\}")
_DATA: dict = {}
_VALUES: dict[str, dict] = {}


# ------------------------------------------------------------------ veri ve sayılar

def data() -> dict:
    """Veri dosyaları ve onlardan hesaplanan sonuçlar (bir üretimde bir kez okunur)."""
    if not _DATA:
        locked_text = P.read_csv(P.LOCKED)
        locked = P.typed(locked_text)
        raw = P.read_csv(P.RAW)
        _DATA.update(locked=locked, locked_text=locked_text, raw=raw, res=P.analyse(locked),
                     by_id={r["id"]: r for r in locked}, diff=P.differences(raw, locked_text),
                     deviations=P.deviations(locked), checks=P.edit_checks(raw),
                     # yöntem notlarındaki örnek: gönüllülerin ilk yarısıyla tek ara analiz ve iki durdurma sınırı
                     interim=P.interim(locked, len(locked) // 2), bounds=S.two_look_boundaries())
    return _DATA


def z_of(p: float) -> float:
    """İki yönlü bir p değerinin normal dağılımdaki karşılığı (durdurma sınırlarıyla aynı ölçekte)."""
    return S.norm_ppf(1.0 - p / 2.0)


def fmt(x: float, lang: str, digits: int = 1) -> str:
    """Sayıyı dilin ondalık ayracıyla yazar; eksi işareti tire değil, gerçek eksidir."""
    r = round(x, digits)
    s = f"{abs(r):.{digits}f}"
    if lang == "tr":
        s = s.replace(".", ",")
    return (MINUS if r < 0 else "") + s


def fmt_p(p: float, lang: str) -> str:
    return ("<" + fmt(0.001, lang, 3)) if p < 0.001 else fmt(p, lang, 3)


def count_pct(k: int, n: int, lang: str) -> str:
    share = fmt(100.0 * k / n, lang)
    return f"{k} (%{share})" if lang == "tr" else f"{k} ({share}%)"


def mean_sd(s: dict, lang: str) -> str:
    return f'{fmt(s["mean"], lang)} ({fmt(s["sd"], lang)})'


def stages(content: dict) -> list[dict]:
    return [content[f"practice_{i}"] for i in range(1, STAGES + 1)]


def queries(content: dict) -> list[dict]:
    return content["practice_5"]["query"]


def values(content: dict, lang: str) -> dict:
    """Metindeki yer tutucuların değerleri, istenen dilde."""
    if lang in _VALUES:
        return _VALUES[lang]
    d = data()
    res = d["res"]
    a, p = res["arms"]["active"], res["arms"]["placebo"]
    flow = content["practice_6"]["flow"]
    qs = queries(content)
    rec = res["recruitment"]
    left = a["left_total"] + p["left_total"]
    v: dict[str, object] = {
        "n": res["n"], "n_a": a["n"], "n_p": p["n"],
        "done_a": a["analysed"], "done_p": p["analysed"], "done": a["analysed"] + p["analysed"],
        "n_primary": res["primary"]["n"],
        "left_a": a["left_total"], "left_p": p["left_total"], "left": left,
        "left_pct": fmt(100.0 * left / res["n"], lang),
        "rescue_a": a["left"]["rescue"], "rescue_p": p["left"]["rescue"],
        "rescue": a["left"]["rescue"] + p["left"]["rescue"],
        "chg_a": fmt(a["change"]["mean"], lang), "chg_p": fmt(p["change"]["mean"], lang),
        "sigma": fmt(res["primary"]["sigma"], lang),
        "dizzy_a": a["dizzy"], "dizzy_p": p["dizzy"], "ae_any_a": a["ae_any"], "ae_any_p": p["ae_any"],
        "sae_a": a["sae"], "sae_p": p["sae"],
        "rec_planned": rec["planned_days"], "rec_last": rec["last_day"], "rec_at_planned": rec["at_planned"],
        "rec_pct": round(100.0 * rec["at_planned"] / res["n"]),
        "low_adherence_ids": ", ".join(x["id"] for x in d["deviations"] if x["kind"] == "adherence"),
        "n_raw": len(d["raw"]), "n_queries": len(qs),
        "n_query_fixes": sum(1 for q in qs if q["changes"]),
        "n_query_confirmed": sum(1 for q in qs if not q["changes"]),
        "screened": flow["screened"],
        "excluded": flow["not_eligible"] + flow["declined"] + flow["other"],
    }
    for prefix, key in (("", "primary"), ("bocf_", "bocf"), ("pp_", "per_protocol"), ("raw_", "unadjusted"),
                        ("w4_", "week4"), ("dbp_", "dbp"), ("wot_", "last_on")):
        e = res[key]
        v[prefix + "est"], v[prefix + "lo"], v[prefix + "hi"] = (fmt(e[k], lang) for k in ("est", "lo", "hi"))
        v[prefix + "p"] = fmt_p(e["p"], lang)
        v[prefix + "n"] = e["n"]
    v["n"] = res["n"]                               # yukarıdaki döngü birincil analiz için "n" yazar
    v["est_abs"] = fmt(abs(res["primary"]["est"]), lang)
    v["hi_abs"] = fmt(abs(res["primary"]["hi"]), lang)

    # Yöntem notlarının örnekleri (content/note_*.toml)
    comp = res["composite"]
    v["wot_out"] = res["n"] - res["last_on"]["n"]
    v["comp_a"], v["comp_p"] = fmt(100 * comp["p1"], lang), fmt(100 * comp["p2"], lang)
    v["comp_diff"], v["comp_lo"], v["comp_hi"] = (fmt(100 * comp[k], lang) for k in ("est", "lo", "hi"))
    it, bounds = d["interim"], d["bounds"]
    ip = it["primary"]
    v["int_count"], v["int_n"] = it["count"], ip["n"]
    v["int_est"], v["int_lo"], v["int_hi"] = (fmt(ip[k], lang) for k in ("est", "lo", "hi"))
    v["int_p"] = fmt_p(ip["p"], lang)
    v["int_z"], v["fin_z"] = fmt(z_of(ip["p"]), lang, 2), fmt(z_of(res["primary"]["p"]), lang, 2)
    v["int_day"], v["int_randomised"] = it["ready_day"], it["randomised_by_then"]
    v["int_saved"] = res["n"] - it["randomised_by_then"]
    # Sınırların karşılığı olan p değerleri ders kitaplarındaki gibi dört basamakla yazılır (0,0294; 0,0052; 0,0480).
    v["poc_z"], v["poc_p"] = fmt(bounds["pocock"]["z"][0], lang, 2), fmt(bounds["pocock"]["p"][0], lang, 4)
    v["obf_z1"], v["obf_z2"] = (fmt(z, lang, 2) for z in bounds["obf"]["z"])
    v["obf_p1"], v["obf_p2"] = (fmt(q, lang, 4) for q in bounds["obf"]["p"])
    v["naive_alpha"] = fmt(100 * S.two_look_alpha(1.96, 1.96, 0.5), lang)
    _VALUES[lang] = {k: str(x) for k, x in v.items()}
    return _VALUES[lang]


def cell(token: str) -> str:
    """{v:GÖNÜLLÜ:alan}: kilitli dosyadaki değer. "gap" alanı 8. hafta ziyareti ile randomizasyon arasındaki gündür."""
    _, rid, field = token.split(":")
    row = data()["by_id"][rid]
    value = row["day_8"] - row["rand_day"] if field == "gap" else row[field]
    if value is None or value == "":
        raise KeyError(f"uygulama dosyası: {rid} için '{field}' boş")
    return str(value)


def fill(ctx: Ctx, text: str) -> str:
    vals = values(ctx.content, ctx.lang)

    def sub(m: re.Match) -> str:
        key = m.group(1)
        if key.startswith("v:"):
            return cell(key)
        if key not in vals:
            raise KeyError(f"uygulama dosyası: bilinmeyen yer tutucu {{{key}}}")
        return vals[key]

    return _PLACEHOLDER.sub(sub, text)


def rich(ctx: Ctx, text: str) -> str:
    """Yer tutucuları doldurur, sonra metin içi biçimlendirmeyi uygular."""
    return inline(ctx, fill(ctx, text))


def paras(ctx: Ctx, items: list) -> str:
    return "".join(f"<p>{rich(ctx, x)}</p>" for x in items)


def extra_pages(content: dict) -> dict:
    """Aşama sayfalarının adresleri (build.py bunları sayfa listesine ekler)."""
    return {f"practice-{st['n']}": {"tr": f"uygulama-dosyasi/{st['id']}/", "en": f"en/practice-dossier/{st['id_en']}/"}
            for st in stages(content)}


# ------------------------------------------------------------------ ortak parçalar

def learn_head(ctx: Ctx) -> str:
    """Uygulama dosyası ve yöntem notlarının ek biçim dosyası (yalnızca bu sayfalarda yüklenir)."""
    return f'<link rel="stylesheet" href="{ctx.asset("css/learn.css")}">\n'


def table_html(caption: str, heads: list, rows: list, num: tuple = (), highlight: int | None = None, cls: str = "") -> str:
    """Çizelge. Hücreler hazır HTML olarak gelir. Dar ekranda her satır bir karta dönüşür (data-label)."""
    ths = []
    for i, h in enumerate(heads):
        c = ' class="is-num"' if i in num else ""
        ths.append(f'<th scope="col" role="columnheader"{c}>{nice(h)}</th>')
    trs = []
    for ri, row in enumerate(rows, start=1):
        cells = []
        for i, value in enumerate(row[1:], start=1):
            c = ' class="is-num"' if i in num else ""
            cells.append(f'<td role="cell" data-label="{esc(heads[i])}"{c}>{value}</td>')
        mark = ' class="is-key"' if highlight == ri else ""
        trs.append(f'<tr role="row"{mark}><th scope="row" role="rowheader">{row[0]}</th>{"".join(cells)}</tr>')
    return (f'{scroll_box(caption)}<table class="lookup dtable {cls}" role="table" aria-label="{esc(caption)}">\n'
            f'<thead role="rowgroup"><tr role="row">{"".join(ths)}</tr></thead>\n'
            f'<tbody role="rowgroup">\n{chr(10).join(trs)}\n</tbody>\n</table></div>')


def downloads(ctx: Ctx, which: tuple = ("raw", "locked"), short: bool = False) -> str:
    """Veri dosyası indirme düğmeleri. short: düğmede dosyanın adı yerine yalnızca "İndir" yazar (kart başlığı zaten adı verir)."""
    c = ctx.content["practice"]
    d, lab = c["data"], c["labels"]
    files = {"raw": (P.RAW, d["raw_title"], len(data()["raw"])), "locked": (P.LOCKED, d["locked_title"], len(data()["locked"]))}
    out = []
    for key in which:
        name, title, n = files[key]
        rows = ctx.t(lab["rows"]).replace("{count}", str(n))
        text = ctx.t(lab["download"]) if short else f'{ctx.t(lab["download"])}: {ctx.t(title)}'
        out.append(f'<a class="btn btn-ghost dl" href="{ctx.asset("data/" + name)}" download="{name}">'
                   f'<span><b>{nice(text)}</b><span class="dl-meta">{name} · {nice(rows)}</span></span>{icon("arrow")}</a>')
    return f'<p class="dl-row">{"".join(out)}</p>'


def fold_html(ctx: Ctx, title: str, inner: str) -> str:
    return (f'<details class="doc-fold"><summary><span>{nice(title)}</span>{icon("chevron")}</summary>'
            f'<div class="doc-fold-body">{inner}</div></details>')


def scroll_figure(ctx: Ctx, svg: str, aria: str) -> str:
    """Geniş şekiller dar ekranda yana kayar; kaydırılan bölge klavyeyle de odaklanabilir."""
    return f'<div class="fig-scroll" tabindex="0" role="group" aria-label="{esc(aria)}">{svg}</div>'


def figure_wrap(ctx: Ctx, doc: dict, inner: str) -> str:
    cap = ""
    if "caption" in doc:
        cap = (f'<figcaption><span class="fig-label">{nice(ctx.t(doc["label"]))}.</span> '
               f'{rich(ctx, ctx.t(doc["caption"]))}</figcaption>')
    return f'<figure class="figure dfig"><div class="figure-frame">{inner}</div>{cap}</figure>'


# ------------------------------------------------------------------ şekiller

def design_svg(ctx: Ctx) -> str:
    """Tasarım şeması: tarama, randomizasyon, iki kol, izlem ve ziyaretler."""
    c, t = ctx.content["practice"], ctx.t
    f, lab = c["design"], c["labels"]
    res = data()["res"]
    w, h, x0, unit = 760, 262, 44, 56.0

    def x(week: float) -> float:
        return x0 + (week + 2) * unit

    out = [f'<svg class="chart chart-design" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(fill(ctx, t(f["aria"])))}">']
    out.append(f'<text class="c-axis-title" x="{x0}" y="18">{nice(t(f["week"]))}</text>')
    for wk in (-2, 0, 2, 4, 8, 10):
        label = (MINUS if wk < 0 else "") + str(abs(wk))
        out.append(f'<path class="c-tick" d="M{x(wk):.1f} 26v8"/>'
                   f'<text class="c-tick-label" x="{x(wk):.1f}" y="50" text-anchor="middle">{label}</text>')
    out.append(f'<path class="c-axis" d="M{x(-2):.1f} 30H{x(10):.1f}"/>')
    out.append(f'<path class="c-ref" d="M{x(8):.1f} 58V214"/>'
               f'<text class="c-note" x="{x(8) + 8:.1f}" y="74">{nice(t(f["primary"]))}</text>')
    # tarama
    out.append(f'<rect class="c-screen" x="{x(-2):.1f}" y="96" width="{x(0) - x(-2) - 22:.1f}" height="74" rx="8"/>'
               f'<text class="c-label" x="{x(-2) + 12:.1f}" y="128">{nice(t(f["screening"]))}</text>'
               f'<text class="c-sub" x="{x(-2) + 12:.1f}" y="147">{nice(t(f["screening_sub"]))}</text>')
    # randomizasyon
    out.append(f'<circle class="c-rand" cx="{x(0):.1f}" cy="133" r="15"/>'
               f'<text class="c-rand-t" x="{x(0):.1f}" y="138.5" text-anchor="middle">R</text>'
               f'<text class="c-sub" x="{x(0):.1f}" y="190" text-anchor="middle">{nice(t(f["randomisation"]))}</text>'
               f'<text class="c-sub" x="{x(0):.1f}" y="206" text-anchor="middle">n = {res["n"]}</text>')
    # kollar
    for row, (name, _) in enumerate((("active", P.ACTIVE), ("placebo", P.PLACEBO))):
        y = 104 + row * 44
        cls = "c-active" if name == "active" else "c-placebo"
        label = f'{t(lab["arm_" + name])} (n = {res["arms"][name]["n"]})'
        out.append(f'<path class="c-link" d="M{x(0) + 15:.1f} 133C{x(0) + 30:.1f} 133 {x(0) + 24:.1f} {y + 7} {x(0) + 40:.1f} {y + 7}"/>'
                   f'<rect class="{cls}" x="{x(0) + 40:.1f}" y="{y}" width="{x(8) - x(0) - 40:.1f}" height="14" rx="7"/>'
                   f'<text class="c-label" x="{x(0) + 44:.1f}" y="{y - 7}">{nice(label)}</text>'
                   f'<path class="c-follow" d="M{x(8) + 4:.1f} {y + 7}H{x(10):.1f}"/>')
    out.append(f'<text class="c-sub" x="{x(4):.1f}" y="190" text-anchor="middle">{nice(t(f["treatment"]))}</text>'
               f'<text class="c-sub" x="{x(9):.1f}" y="190" text-anchor="middle">{nice(t(f["followup"]))}</text>')
    # ziyaretler
    for wk, kind in ((-2, "visit"), (0, "visit"), (2, "phone"), (4, "visit"), (8, "visit"), (10, "phone")):
        out.append(f'<circle class="c-{kind}" cx="{x(wk):.1f}" cy="228" r="6"/>')
    out.append(f'<circle class="c-visit" cx="{x0 + 6}" cy="252" r="5"/><text class="c-sub" x="{x0 + 18}" y="256">{nice(t(f["visit"]))}</text>'
               f'<circle class="c-phone" cx="{x0 + 196}" cy="252" r="5"/><text class="c-sub" x="{x0 + 208}" y="256">{nice(t(f["phone"]))}</text>')
    out.append("</svg>")
    return "".join(out)


def figure_design(ctx: Ctx, doc: dict) -> str:
    f = ctx.content["practice"]["design"]
    merged = dict(doc, label=f["label"], caption={k: f["caption"][k] + " " + f["note"][k] for k in ("tr", "en")})
    return figure_wrap(ctx, merged, scroll_figure(ctx, design_svg(ctx), fill(ctx, ctx.t(f["aria"]))))


def figure_recruitment(ctx: Ctx, doc: dict) -> str:
    """Birikimli alım: plan (kesikli), toplam ve merkezler."""
    t = ctx.t
    rec = data()["res"]["recruitment"]
    n, planned = len(rec["days"]), rec["planned_days"]
    w, h, left, right, top, bottom = 760, 392, 58, 624, 44, 332
    x_max, y_max = 240, 150

    def x(day: float) -> float:
        return left + (right - left) * day / x_max

    def y(count: float) -> float:
        return bottom - (bottom - top) * count / y_max

    def steps(days: list) -> str:
        d = [f"M{x(0):.1f} {y(0):.1f}"]
        for i, day in enumerate(days, start=1):
            d.append(f"H{x(day):.1f}V{y(i):.1f}")
        return "".join(d)

    aria = fill(ctx, t(doc["aria"]))
    out = [f'<svg class="chart chart-recruit" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(aria)}">']
    for count in (0, 50, 100, 150):
        out.append(f'<path class="c-grid" d="M{left} {y(count):.1f}H{right}"/>'
                   f'<text class="c-tick-label" x="{left - 10}" y="{y(count) + 4:.1f}" text-anchor="end">{count}</text>')
    for day in range(0, x_max + 1, 30):
        out.append(f'<path class="c-tick" d="M{x(day):.1f} {bottom}v6"/>'
                   f'<text class="c-tick-label" x="{x(day):.1f}" y="{bottom + 22}" text-anchor="middle">{day}</text>')
    out.append(f'<path class="c-axis" d="M{left} {bottom}H{right}"/>')
    out.append(f'<text class="c-axis-title" x="{(left + right) / 2:.0f}" y="{h - 12}" text-anchor="middle">{nice(t(doc["axis_x"]))}</text>'
               f'<text class="c-axis-title" x="{left - 44}" y="16">{nice(t(doc["axis_y"]))}</text>')
    out.append(f'<path class="c-ref" d="M{x(planned):.1f} {top}V{bottom}"/>'
               f'<text class="c-note" x="{x(planned) + 8:.1f}" y="{bottom - 12}">{nice(t(doc["planned_end"]))}</text>')
    out.append(f'<path class="c-plan" d="M{x(0):.1f} {y(0):.1f}L{x(planned):.1f} {y(n):.1f}"/>'
               f'<text class="c-note" x="{x(planned * 0.52):.1f}" y="{y(n * 0.52) - 12:.1f}" text-anchor="end">{nice(t(doc["plan"]))}</text>')
    for c, days in rec["by_centre"].items():
        out.append(f'<path class="c-line c-line-centre" d="{steps(days)}H{x(rec["last_day"]):.1f}"/>'
                   f'<text class="c-end" x="{x(rec["last_day"]) + 10:.1f}" y="{y(len(days)) + 4:.1f}">{nice(t(doc["centre"]))} {c}: {len(days)}</text>')
    out.append(f'<path class="c-line c-line-total" d="{steps(rec["days"])}"/>'
               f'<circle class="c-dot-total" cx="{x(rec["last_day"]):.1f}" cy="{y(n):.1f}" r="4.5"/>'
               f'<text class="c-end c-end-strong" x="{x(rec["last_day"]) + 10:.1f}" y="{y(n) + 4:.1f}">{nice(t(doc["total"]))}: {n}</text>')
    out.append("</svg>")
    return figure_wrap(ctx, doc, scroll_figure(ctx, "".join(out), aria))


def figure_flow(ctx: Ctx, doc: dict) -> str:
    """Gönüllü akış şeması (CONSORT). Metin olarak yazılır: ekran okuyucu okur, dar ekranda da sığar."""
    t = ctx.t
    lab = ctx.content["practice"]["labels"]
    res, flow = data()["res"], ctx.content["practice_6"]["flow"]
    excluded = flow["not_eligible"] + flow["declined"] + flow["other"]

    def n(count: int) -> str:
        return f'<span class="cs-n">n = {count}</span>'

    reasons = "".join(f'<li>{nice(t(doc[k]))} {n(flow[k])}</li>' for k in ("not_eligible", "declined", "other"))
    arms = []
    for name, _ in ARMS:
        a = res["arms"][name]
        left = "".join(f'<li>{nice(t(doc[k]))} {n(a["left"][k])}</li>' for k in P.REASONS if a["left"][k])
        alloc = t(doc["allocated"]).replace("{arm}", t(lab["arm_" + name]))
        arms.append(f'<div class="cs-arm cs-{name}">'
                    f'<div class="cs-box cs-alloc"><p>{nice(alloc)} {n(a["n"])}</p></div>'
                    f'<div class="cs-box"><p>{nice(t(doc["left"]))} {n(a["left_total"])}</p><ul>{left}</ul></div>'
                    f'<div class="cs-box cs-final"><p>{nice(t(doc["analysed"]))} {n(a["analysed"])}</p></div></div>')
    inner = (f'<div class="consort" role="group" aria-label="{esc(fill(ctx, t(doc["aria"])))}">'
             f'<div class="cs-top"><div class="cs-box"><p>{nice(t(doc["assessed"]))} {n(flow["screened"])}</p></div>'
             f'<div class="cs-box cs-side"><p>{nice(t(doc["excluded"]))} {n(excluded)}</p><ul>{reasons}</ul></div></div>'
             f'<div class="cs-box cs-rand"><p>{nice(t(doc["randomised"]))} {n(res["n"])}</p></div>'
             f'<div class="cs-arms">{"".join(arms)}</div></div>')
    return figure_wrap(ctx, doc, inner)


def figure_change(ctx: Ctx, doc: dict) -> str:
    """Her gönüllünün değişimi nokta olarak; kolun ortalaması ve güven aralığıyla."""
    t = ctx.t
    lab = ctx.content["practice"]["labels"]
    rows = [r for r in data()["locked"] if r["sbp_8"] is not None]
    changes = {name: sorted(r["sbp_8"] - r["sbp_0"] for r in rows if r["arm"] == code) for name, code in ARMS}
    lo = min(min(v) for v in changes.values())
    hi = max(max(v) for v in changes.values())
    x_min, x_max = 5 * (lo // 5) - 5, 5 * (-(-hi // 5)) + 5
    w, h, left, right = 760, 330, 132, 736
    centres = {"placebo": 92, "active": 214}

    def x(value: float) -> float:
        return left + (right - left) * (value - x_min) / (x_max - x_min)

    aria = fill(ctx, t(doc["aria"]))
    out = [f'<svg class="chart chart-change" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(aria)}">']
    for tick in range(x_min, x_max + 1, 5):
        if tick % 10 == 0:
            label = (MINUS if tick < 0 else "") + str(abs(tick))
            out.append(f'<path class="c-grid" d="M{x(tick):.1f} 22V{h - 52}"/>'
                       f'<text class="c-tick-label" x="{x(tick):.1f}" y="{h - 32}" text-anchor="middle">{label}</text>')
    out.append(f'<path class="c-zero" d="M{x(0):.1f} 14V{h - 52}"/>')
    out.append(f'<text class="c-axis-title" x="{(left + right) / 2:.0f}" y="{h - 8}" text-anchor="middle">{nice(t(doc["axis"]))}</text>')
    for name, _ in ARMS:
        cy, vals = centres[name], changes[name]
        cls = "c-active" if name == "active" else "c-placebo"
        stack: dict[int, int] = {}
        dots = []
        for v in vals:
            k = stack.get(v, 0)
            stack[v] = k + 1
            off = ((k + 1) // 2) * 7.4 * (1 if k % 2 else -1)
            dots.append(f'<circle cx="{x(v):.1f}" cy="{cy + off:.1f}" r="3.1"/>')
        m, m_lo, m_hi = S.mean_ci(vals)
        out.append(f'<text class="c-label" x="{left - 14}" y="{cy - 2}" text-anchor="end">{nice(t(lab["arm_" + name]))}</text>'
                   f'<text class="c-sub" x="{left - 14}" y="{cy + 16}" text-anchor="end">n = {len(vals)}</text>'
                   f'<g class="c-dots {cls}">{"".join(dots)}</g>'
                   f'<path class="c-mean" d="M{x(m):.1f} {cy - 40}V{cy + 40}"/>'
                   f'<path class="c-ci" d="M{x(m_lo):.1f} {cy + 50}H{x(m_hi):.1f}M{x(m_lo):.1f} {cy + 45}v10M{x(m_hi):.1f} {cy + 45}v10"/>'
                   f'<text class="c-note" x="{x(m_lo) - 8:.1f}" y="{cy + 54}" text-anchor="end">{nice(t(doc["mean"]))} {fmt(m, ctx.lang)}</text>')
    out.append("</svg>")
    return figure_wrap(ctx, doc, scroll_figure(ctx, "".join(out), aria))


FOREST = (("primary", "primary"), ("bocf", "bocf"), ("pp", "per_protocol"), ("raw", "unadjusted"))


def figure_forest(ctx: Ctx, doc: dict) -> str:
    """Dört analizin kestirimleri: her satırda önce analizin adı, altında kestirim ve güven aralığı."""
    t, lang = ctx.t, ctx.lang
    lab = ctx.content["practice"]["labels"]
    res = data()["res"]
    w, left, right, top, step = 760, 28, 520, 34, 62
    x_min, x_max = -10.0, 2.0
    axis_y = top + len(FOREST) * step + 6
    h = axis_y + 58

    def x(value: float) -> float:
        return left + (right - left) * (value - x_min) / (x_max - x_min)

    aria = fill(ctx, t(doc["aria"]))
    out = [f'<svg class="chart chart-forest" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(aria)}">']
    out.append(f'<path class="c-zero" d="M{x(0):.1f} {top - 14}V{axis_y}"/>'
               f'<path class="c-ref" d="M{x(-5):.1f} {top - 14}V{axis_y}"/>')
    table_rows = []
    for i, (key, source) in enumerate(FOREST):
        e = res[source]
        y = top + i * step
        ci = f'{fmt(e["est"], lang)} ({fmt(e["lo"], lang)} {t(lab["to"])} {fmt(e["hi"], lang)})'
        strong = " c-label-strong" if i == 0 else ""
        out.append(f'<text class="c-label{strong}" x="{left}" y="{y + 4}">{nice(t(doc["rows"][key]))}</text>'
                   f'<path class="c-ci" d="M{x(e["lo"]):.1f} {y + 30}H{x(e["hi"]):.1f}M{x(e["lo"]):.1f} {y + 25}v10M{x(e["hi"]):.1f} {y + 25}v10"/>'
                   f'<rect class="c-box" x="{x(e["est"]) - 6:.1f}" y="{y + 24}" width="12" height="12"/>'
                   f'<text class="c-value" x="{right + 24}" y="{y + 34.5}">{nice(ci)}</text>')
        table_rows.append([esc(t(doc["rows"][key])), str(e["n"]), esc(ci), esc(fmt_p(e["p"], lang))])
    out.append(f'<path class="c-axis" d="M{x(x_min):.1f} {axis_y}H{x(x_max):.1f}"/>')
    for tick in range(int(x_min), int(x_max) + 1, 2):
        label = (MINUS if tick < 0 else "") + str(abs(tick))
        out.append(f'<path class="c-tick" d="M{x(tick):.1f} {axis_y}v6"/>'
                   f'<text class="c-tick-label" x="{x(tick):.1f}" y="{axis_y + 22}" text-anchor="middle">{label}</text>')
    out.append(f'<text class="c-note" x="{x(-5):.1f}" y="{top - 20}" text-anchor="middle">{nice(t(doc["target"]))}</text>'
               f'<text class="c-note" x="{x(0):.1f}" y="{top - 20}" text-anchor="middle">{nice(t(doc["zero"]))}</text>'
               f'<text class="c-axis-title" x="{x(x_min):.1f}" y="{axis_y + 46}">\u2190 {nice(t(doc["favours"]))}</text>'
               f'<text class="c-axis-title" x="{x(x_max):.1f}" y="{axis_y + 46}" text-anchor="end">{nice(t(doc["axis"]))}</text>')
    out.append("</svg>")
    table = table_html(t(doc["title"]), t(doc["heads"]), table_rows, num=(1, 2, 3))
    return figure_wrap(ctx, doc, scroll_figure(ctx, "".join(out), aria)) + table


FIGURES = {"design": figure_design, "recruitment": figure_recruitment, "flow": figure_flow,
           "change": figure_change, "forest": figure_forest}


# ------------------------------------------------------------------ veri dosyasından üretilen çizelgeler

def data_centres(ctx: Ctx, doc: dict) -> str:
    t, lang = ctx.t, ctx.lang
    d = data()
    rec = d["res"]["recruitment"]

    def row(label: str, days: list, completed: int) -> list:
        months = (days[-1] - days[0] + 1) / 30.4
        return [esc(label), str(days[0]), str(days[-1]), str(len(days)), fmt(len(days) / months, lang), str(completed)]

    rows = [row(f'{t(doc["centre"])} {c}', days, sum(1 for r in d["locked"] if r["centre"] == c and r["completed"]))
            for c, days in rec["by_centre"].items()]
    rows.append(row(t(doc["total"]), rec["days"], sum(1 for r in d["locked"] if r["completed"])))
    return table_html(t(doc["title"]), t(doc["heads"]), rows, num=(1, 2, 3, 4, 5), highlight=len(rows))


def data_deviations(ctx: Ctx, doc: dict) -> str:
    t = ctx.t
    centre = ctx.content["practice"]["labels"]["centre"]
    rows = []
    for x in data()["deviations"]:
        detail = t(doc["rules"][x["kind"] + "_detail"]).replace("{value}", str(x["value"]))
        rows.append([esc(x["id"]), f'{nice(t(centre))} {x["centre"]}', esc(t(doc["rules"][x["kind"]])), esc(detail)])
    return table_html(t(doc["title"]), t(doc["heads"]), rows, cls="dtable-id")


def data_safety(ctx: Ctx, doc: dict) -> str:
    t, lang = ctx.t, ctx.lang
    res = data()["res"]
    arms = [res["arms"][name] for name, _ in ARMS]
    spec = (("n", lambda a: str(a["n"])),
            ("ae_any", lambda a: count_pct(a["ae_any"], a["n"], lang)),
            ("ae_events", lambda a: str(a["ae_events"])),
            ("dizzy", lambda a: count_pct(a["dizzy"], a["n"], lang)),
            ("sae", lambda a: count_pct(a["sae"], a["n"], lang)),
            ("ae_left", lambda a: str(a["left"]["ae"])),
            ("rescue", lambda a: str(a["left"]["rescue"])))
    rows = [[esc(t(doc["rows"][key]))] + [esc(f(a)) for a in arms] for key, f in spec]
    return table_html(t(doc["title"]), t(doc["heads"]), rows, num=(1, 2))


def data_withdrawals(ctx: Ctx, doc: dict) -> str:
    t = ctx.t
    gone = [r for r in data()["locked"] if not r["completed"]]
    gone.sort(key=lambda r: (P.REASONS.index(r["reason"]), r["id"]))
    rows = []
    for r in gone:
        week4 = str(r["sbp_4"]) if r["sbp_4"] is not None else f'<span class="muted">{nice(t(doc["missing"]))}</span>'
        rows.append([esc(r["id"]), esc(r["arm"]), esc(t(doc["reasons"][r["reason"]])), str(r["sbp_0"]), week4])
    return table_html(t(doc["title"]), t(doc["heads"]), rows, num=(3, 4), cls="dtable-id")


def data_baseline(ctx: Ctx, doc: dict) -> str:
    t, lang = ctx.t, ctx.lang
    d = data()
    arms = [d["res"]["arms"][name] for name, _ in ARMS]
    lab = doc["rows"]
    rows = [[esc(t(lab["n"]))] + [str(a["n"]) for a in arms],
            [esc(t(lab["age"]))] + [mean_sd(a["age"], lang) for a in arms],
            [esc(t(lab["female"]))] + [esc(count_pct(a["female"], a["n"], lang)) for a in arms],
            [esc(t(lab["sbp"]))] + [mean_sd(a["sbp_0"], lang) for a in arms],
            [esc(t(lab["dbp"]))] + [mean_sd(a["dbp_0"], lang) for a in arms]]
    for c in d["res"]["centres"]:
        rows.append([esc(t(lab["centre"]).replace("{c}", str(c)))] +
                    [str(sum(1 for r in d["locked"] if r["centre"] == c and r["arm"] == code)) for _, code in ARMS])
    return table_html(t(doc["title"]), t(doc["heads"]), rows, num=(1, 2))


def data_primary(ctx: Ctx, doc: dict) -> str:
    t, lang = ctx.t, ctx.lang
    d = data()
    lab = ctx.content["practice"]["labels"]
    rows = []
    for name, code in ARMS:
        a = d["res"]["arms"][name]
        base = [r["sbp_0"] for r in d["locked"] if r["arm"] == code and r["sbp_8"] is not None]
        rows.append([esc(t(lab["arm_" + name])), str(a["analysed"]),
                     f'{fmt(S.mean(base), lang)} ({fmt(S.sd(base), lang)})', mean_sd(a["sbp_8"], lang), mean_sd(a["change"], lang)])
    return (table_html(t(doc["title"]), t(doc["heads"]), rows, num=(1, 2, 3, 4))
            + f'<p class="result">{rich(ctx, t(doc["result"]))}</p>')


def data_secondary(ctx: Ctx, doc: dict) -> str:
    t, lang = ctx.t, ctx.lang
    res = data()["res"]
    a, p = res["arms"]["active"], res["arms"]["placebo"]
    to = t(ctx.content["practice"]["labels"]["to"])
    lab = doc["rows"]

    def ci(e: dict, scale: float = 1.0) -> str:
        return f'{fmt(scale * e["est"], lang)} ({fmt(scale * e["lo"], lang)} {to} {fmt(scale * e["hi"], lang)})'

    def share(k: int, n: int) -> str:
        return f"{k}/{n} (%{fmt(100.0 * k / n, lang)})" if lang == "tr" else f"{k}/{n} ({fmt(100.0 * k / n, lang)}%)"

    rows = [[nice(t(lab["dbp"])), fmt(p["dbp_change"]["mean"], lang), fmt(a["dbp_change"]["mean"], lang), esc(ci(res["dbp"]))],
            [nice(t(lab["week4"])), fmt(p["change_4"]["mean"], lang), fmt(a["change_4"]["mean"], lang), esc(ci(res["week4"]))],
            [nice(t(lab["responder"])), esc(share(p["responders"], p["analysed"])), esc(share(a["responders"], a["analysed"])),
             esc(f'{ci(res["responder"], 100.0)} {t(lab["points"])}')]]
    return table_html(t(doc["title"]), t(doc["heads"]), rows, num=(1, 2, 3))


TABLES = {"centres": data_centres, "deviations": data_deviations, "safety_blind": data_safety, "safety": data_safety,
          "withdrawals": data_withdrawals, "baseline": data_baseline, "primary": data_primary, "secondary": data_secondary}


# ------------------------------------------------------------------ belge türleri

def block_kv(ctx: Ctx, doc: dict) -> str:
    rows = "".join(f'<div><dt>{nice(ctx.t(r["k"]))}</dt><dd>{rich(ctx, ctx.t(r["v"]))}</dd></div>' for r in doc["rows"])
    return f'<dl class="kv">{rows}</dl>'


def block_table(ctx: Ctx, doc: dict) -> str:
    heads = ctx.t(doc["heads"])
    rows = [[rich(ctx, cell_text) for cell_text in ctx.t(r)] for r in doc["row"]]
    num: tuple = ()
    if doc.get("numeric"):
        num = tuple(range(1, len(heads)))
    elif doc.get("numeric_last"):
        num = (len(heads) - 1,)
    return table_html(ctx.t(doc["title"]), heads, rows, num=num, highlight=doc.get("highlight"))


def block_list(ctx: Ctx, doc: dict) -> str:
    tag = "ol" if doc.get("ordered") else "ul"
    items = "".join(f"<li>{rich(ctx, x)}</li>" for x in ctx.t(doc["items"]))
    extra = downloads(ctx, ("raw",)) if doc.get("download") else ""
    return f'<{tag} class="doc-list">{items}</{tag}>{extra}'


def block_text(ctx: Ctx, doc: dict) -> str:
    return ""


def block_cols(ctx: Ctx, doc: dict) -> str:
    cols = []
    for col in doc["col"]:
        cls = "ticks" if col["mark"] == "tick" else "crosses"
        items = "".join(f"<li>{rich(ctx, x)}</li>" for x in ctx.t(col["items"]))
        cols.append(f'<div><h4>{nice(ctx.t(col["title"]))}</h4><ul class="{cls}">{items}</ul></div>')
    return f'<div class="stage-cols doc-cols">{"".join(cols)}</div>'


def block_schedule(ctx: Ctx, doc: dict) -> str:
    t = ctx.t
    cols, sub = t(doc["cols"]), t(doc["sub"])
    ths = "".join(f'<th scope="col">{nice(c)}<span>{nice(s)}</span></th>' for c, s in zip(cols, sub))
    mark = f'<span aria-hidden="true">\u25cf</span><span class="sr-only">{nice(t(doc["mark"]))}</span>'
    trs = []
    for r in doc["row"]:
        tds = "".join(f'<td class="on">{mark}</td>' if m else "<td></td>" for m in r["marks"])
        trs.append(f'<tr><th scope="row">{nice(t(r["label"]))}</th>{tds}</tr>')
    return (f'{scroll_box(t(doc["title"]), "sched-scroll")}'
            f'<table class="sched"><thead><tr><th scope="col">{nice(t(doc["first"]))}</th>{ths}</tr></thead>'
            f'<tbody>{"".join(trs)}</tbody></table></div>')


def block_excerpt(ctx: Ctx, doc: dict) -> str:
    lines = "".join(f"<li>{rich(ctx, x)}</li>" for x in ctx.t(doc["lines"]))
    return f'<div class="excerpt"><p class="excerpt-label">{nice(ctx.t(doc["label"]))}</p><ol>{lines}</ol></div>'


def block_qa(ctx: Ctx, doc: dict) -> str:
    t = ctx.t
    q_lab, a_lab = esc(t(doc["q_label"])), esc(t(doc["a_label"]))
    items = "".join(f'<li><p class="qa-q"><span class="qa-who">{q_lab}</span>{rich(ctx, t(x["q"]))}</p>'
                    f'<p class="qa-a"><span class="qa-who">{a_lab}</span>{rich(ctx, t(x["a"]))}</p></li>' for x in doc["item"])
    return f'<ol class="qa">{items}</ol>'


def block_cases(ctx: Ctx, doc: dict) -> str:
    items = "".join(f'<article class="case"><h4>{nice(ctx.t(x["title"]))}</h4><p>{rich(ctx, ctx.t(x["text"]))}</p></article>'
                    for x in doc["case"])
    return f'<div class="cases">{items}</div>'


def block_queries(ctx: Ctx, doc: dict) -> str:
    t = ctx.t
    rows = []
    for q in queries(ctx.content):
        fixes = []
        for ch in q["changes"]:
            field = t(doc["record"]) if ch["field"].startswith("(") else ch["field"]
            raw = ch["raw"] if ch["raw"] != "" else t(doc["blank"])
            fixes.append(f'<span class="fix"><code>{nice(field)}</code> {nice(raw)} \u2192 {nice(ch["fixed"])}</span>')
        fix = "".join(fixes) if fixes else f'<span class="muted">{nice(t(doc["none"]))}</span>'
        rows.append([esc(q["id"]), esc(q["rule"]), rich(ctx, t(q["text"])), rich(ctx, t(q["answer"])), fix])
    return table_html(t(doc["title"]), t(doc["heads"]), rows, cls="dtable-id")


def block_code(ctx: Ctx, doc: dict) -> str:
    extra = downloads(ctx, ("locked",)) if doc.get("download") else ""
    return f'{extra}<pre class="code" tabindex="0"><code>{nice(doc["code"].strip())}</code></pre>'


def block_figure(ctx: Ctx, doc: dict) -> str:
    return FIGURES[doc["figure"]](ctx, doc)


def block_data(ctx: Ctx, doc: dict) -> str:
    return TABLES[doc["table"]](ctx, doc)


BLOCKS = {"kv": block_kv, "table": block_table, "list": block_list, "text": block_text, "cols": block_cols,
          "schedule": block_schedule, "excerpt": block_excerpt, "qa": block_qa, "cases": block_cases,
          "queries": block_queries, "code": block_code, "figure": block_figure, "data": block_data}


def doc_anchor(doc: dict) -> str:
    return "d-" + doc["id"]


def render_doc(ctx: Ctx, stage: dict, doc: dict, index: int) -> str:
    t = ctx.t
    lab = ctx.content["practice"]["labels"]
    intro = f'<p class="doc-intro">{rich(ctx, t(doc["intro"]))}</p>' if "intro" in doc else ""
    text = f'<div class="doc-text">{paras(ctx, t(doc["text"]))}</div>' if "text" in doc else ""
    body = BLOCKS[doc["kind"]](ctx, doc)
    note = f'<p class="table-note">{rich(ctx, t(doc["note"]))}</p>' if "note" in doc else ""
    fold = ""
    if "fold" in doc:
        title = t(doc["fold_title"]) if "fold_title" in doc else t(lab["fold_hint"])
        fold = fold_html(ctx, title, paras(ctx, t(doc["fold"])))
    if doc.get("folded"):
        body = fold_html(ctx, fill(ctx, t(doc["summary"])), body)
    return (f'<article class="doc doc-k-{doc["kind"]}" id="{doc_anchor(doc)}">\n'
            f'<header class="doc-head"><p class="doc-no">{nice(t(lab["doc"]))} {stage["n"]}.{index}</p>'
            f'<h3>{nice(t(doc["title"]))}</h3></header>\n'
            f'<div class="doc-body">{intro}{text}{body}{note}{fold}</div>\n</article>')


# ------------------------------------------------------------------ sayfalar

def stage_nav(ctx: Ctx, current: int | None) -> str:
    lab = ctx.content["practice"]["labels"]
    items = []
    for st in stages(ctx.content):
        cur = ' aria-current="step"' if st["n"] == current else ""
        items.append(f'<li><a href="{ctx.href("practice-" + str(st["n"]))}"{cur}><span class="steps-no" aria-hidden="true">{st["n"]}</span>'
                     f'<span class="steps-name">{nice(ctx.t(st["short"]))}</span></a></li>')
    return (f'<nav class="steps" aria-label="{esc(ctx.t(lab["stages_nav"]))}"><ol>{"".join(items)}</ol></nav>')


def page_practice(ctx: Ctx) -> dict:
    c, t = ctx.content["practice"], ctx.t
    lab, d = c["labels"], c["data"]
    study = "".join(f'<div><dt>{nice(t(r["k"]))}</dt><dd>{rich(ctx, t(r["v"]))}</dd></div>' for r in c["study"]["rows"])

    cards = []
    for st in stages(ctx.content):
        key = "practice-" + str(st["n"])
        docs = "".join(f"<li>{nice(t(x['title']))}</li>" for x in st["doc"])
        cards.append(f"""<li class="dstage">
<p class="dstage-no"><span aria-hidden="true">{st['n']}</span><span class="sr-only">{nice(t(lab['stage']))} {st['n']}</span></p>
<div class="dstage-body">
<h3><a href="{ctx.href(key)}">{nice(t(st['title']))}</a></h3>
<p>{rich(ctx, t(st['lead']))}</p>
<ul class="dstage-docs">{docs}</ul>
<p class="dstage-foot">{domain_tags(ctx, st['domains'])}<span class="card-cta">{nice(t(lab['open_stage']))}{icon('arrow')}</span></p>
</div>
</li>""")

    roles = "".join(f'<li class="role"><h3>{nice(t(r["name"]))}</h3><p>{rich(ctx, t(r["text"]))}</p>'
                    f'<p class="role-tags">{domain_tags(ctx, r["domains"])}</p></li>' for r in c["role"])
    how = "".join(f"<li>{rich(ctx, x)}</li>" for x in t(c["how"]["steps"]))
    variables = [[f'<code>{nice(v["name"])}</code>', esc(t(v["type"])), rich(ctx, t(v["text"]))] for v in d["var"]]
    dictionary = table_html(t(d["dict_caption"]), [t(d["col_var"]), t(d["col_type"]), t(d["col_text"])], variables, cls="dtable-id")
    objectives = []
    for g in c["objectives"]["group"]:
        items = "".join(f"<li>{rich(ctx, x)}</li>" for x in t(g["items"]))
        objectives.append(f'<li class="objective"><p class="objective-tag">{domain_tags(ctx, [g["domain"]])}</p><ul class="ticks">{items}</ul></li>')
    limits = "".join(f"<li>{rich(ctx, x)}</li>" for x in t(c["limits"]["items"]))
    design = figure_design(ctx, {})
    anchor = {"study": "arastirma", "stages": "asamalar", "roles": "roller", "how": "oturum", "data": "veri",
              "objectives": "hedefler", "limits": "sinirlar"}
    if ctx.lang == "en":
        anchor = {"study": "study", "stages": "stages", "roles": "roles", "how": "session", "data": "data",
                  "objectives": "objectives", "limits": "limits"}
    status = f'<span class="tag">{nice(t(lab["status"]))}</span>'
    tiles = "".join(f'<div class="tile"><dt>{nice(t(c["tiles"][k]))}</dt><dd>{v}</dd></div>' for k, v in counts(ctx.content).items())
    jump = "".join(f'<a href="#{anchor[k]}">{nice(t(c["jump"][k]))}</a>' for k in anchor)
    body = page_head(ctx, c["head"], status) + f"""<section class="section section-tight" id="{anchor['study']}" aria-labelledby="h-study">
<div class="wrap">
<div class="callout callout-fiction">
<p>{rich(ctx, t(c['notice']))}</p>
</div>
<nav class="jump" aria-label="{esc(t(c['jump']['label']))}"><span class="jump-label" aria-hidden="true">{nice(t(c['jump']['label']))}</span>{jump}</nav>
<div class="section-head">
<h2 id="h-study">{nice(t(c['study']['title']))}</h2>
<p>{rich(ctx, t(c['study']['intro']))}</p>
</div>
<div class="glance">
<dl class="kv kv-wide">{study}</dl>
<div class="glance-side">
{design}
<dl class="tiles">{tiles}</dl>
</div>
</div>
</div>
</section>

<section class="section" id="{anchor['stages']}" aria-labelledby="h-stages">
<div class="wrap">
<div class="section-head">
<h2 id="h-stages">{nice(t(c['stages']['title']))}</h2>
<p>{rich(ctx, t(c['stages']['intro']))}</p>
</div>
<ol class="dstages">
{chr(10).join(cards)}
</ol>
</div>
</section>

<section class="section" id="{anchor['roles']}" aria-labelledby="h-roles">
<div class="wrap">
<div class="section-head">
<h2 id="h-roles">{nice(t(c['roles']['title']))}</h2>
<p>{rich(ctx, t(c['roles']['intro']))}</p>
</div>
<ul class="roles">{roles}<li class="role role-note"><p>{rich(ctx, t(c['roles']['small']))}</p></li></ul>
</div>
</section>

<section class="section" id="{anchor['how']}" aria-labelledby="h-how">
<div class="wrap">
<div class="section-head">
<h2 id="h-how">{nice(t(c['how']['title']))}</h2>
<p>{rich(ctx, t(c['how']['intro']))}</p>
</div>
<ol class="how-steps">{how}</ol>
</div>
</section>

<section class="section" id="{anchor['data']}" aria-labelledby="h-data">
<div class="wrap">
<div class="section-head">
<h2 id="h-data">{nice(t(d['title']))}</h2>
<p>{rich(ctx, t(d['intro']))}</p>
</div>
<div class="datafiles">
<div class="datafile"><h3>{nice(t(d['raw_title']))}</h3><p>{rich(ctx, t(d['raw_text']))}</p>{downloads(ctx, ('raw',), short=True)}</div>
<div class="datafile"><h3>{nice(t(d['locked_title']))}</h3><p>{rich(ctx, t(d['locked_text']))}</p>{downloads(ctx, ('locked',), short=True)}</div>
</div>
<p class="table-note">{rich(ctx, t(d['format']))}</p>
<h3 class="sub-head">{nice(t(d['dict_title']))}</h3>
{dictionary}
<h3 class="sub-head">{nice(t(d['model_title']))}</h3>
<p class="prose">{rich(ctx, t(d['model']))}</p>
</div>
</section>

<section class="section" id="{anchor['objectives']}" aria-labelledby="h-objectives">
<div class="wrap">
<div class="section-head">
<p class="section-tag"><span class="tag">{nice(t(c['objectives']['tag']))}</span></p>
<h2 id="h-objectives">{nice(t(c['objectives']['title']))}</h2>
<p>{rich(ctx, t(c['objectives']['intro']))}</p>
</div>
<ul class="objectives">{''.join(objectives)}</ul>
</div>
</section>

<section class="section" id="{anchor['limits']}" aria-labelledby="h-limits">
<div class="wrap">
<div class="section-head">
<h2 id="h-limits">{nice(t(c['limits']['title']))}</h2>
</div>
<ul class="doc-list limits">{limits}</ul>
<div class="section-head section-head-sub">
<h2 id="h-sources">{nice(t(c['sources']['title']))}</h2>
<p>{rich(ctx, t(c['sources']['intro']))}</p>
</div>
{source_cards(ctx, c['sources']['link'])}
</div>
</section>
"""
    return {"title": t(c["meta"]["title"]), "desc": t(c["meta"]["description"]), "body": body, "head": learn_head(ctx)}


def page_stage(ctx: Ctx) -> dict:
    c, t = ctx.content["practice"], ctx.t
    lab = c["labels"]
    n = int(ctx.key.split("-")[1])
    st = ctx.content[f"practice_{n}"]
    roles = {r["id"]: r for r in c["role"]}
    of = t(lab["stage_of"]).replace("{no}", str(n)).replace("{all}", str(STAGES))
    head = {"eyebrow": f'{t(c["head"]["eyebrow"])} · {of}', "title": t(st["title"]), "lead": fill(ctx, t(st["lead"]))}
    meta = f'<span class="tag">{nice(t(lab["status"]))}</span> {domain_tags(ctx, st["domains"], st["level"])}'

    toc = "".join(f'<li><a href="#{doc_anchor(x)}"><span class="doc-toc-no">{n}.{i}</span>{nice(t(x["title"]))}</a></li>'
                  for i, x in enumerate(st["doc"], start=1))
    docs = "\n".join(render_doc(ctx, st, x, i) for i, x in enumerate(st["doc"], start=1))
    tasks = "".join(f'<li class="role"><h3>{nice(t(roles[x["role"]]["name"]))}</h3><p>{rich(ctx, t(x["text"]))}</p></li>'
                    for x in st["task"])
    output = "".join(f"<li>{rich(ctx, x)}</li>" for x in t(st["output"]))
    questions = "".join(f"<li>{rich(ctx, x)}</li>" for x in t(st["questions"]))
    related = "".join(f"<li>{rich(ctx, x)}</li>" for x in t(st["related"]))

    pager = []
    if n > 1:
        prev = ctx.content[f"practice_{n - 1}"]
        pager.append(f'<a class="pager-prev" href="{ctx.href("practice-" + str(n - 1))}"><span>{nice(t(lab["prev"]))}</span>'
                     f'<b>{n - 1}. {nice(t(prev["title"]))}</b></a>')
    else:
        pager.append(f'<a class="pager-prev" href="{ctx.href("practice")}"><span>{nice(t(lab["back"]))}</span>'
                     f'<b>{nice(t(c["meta"]["title"]))}</b></a>')
    if n < STAGES:
        nxt = ctx.content[f"practice_{n + 1}"]
        pager.append(f'<a class="pager-next" href="{ctx.href("practice-" + str(n + 1))}"><span>{nice(t(lab["next"]))}</span>'
                     f'<b>{n + 1}. {nice(t(nxt["title"]))}</b></a>')
    else:
        pager.append(f'<a class="pager-next" href="{ctx.href("practice")}"><span>{nice(t(lab["back"]))}</span>'
                     f'<b>{nice(t(c["meta"]["title"]))}</b></a>')

    body = page_head(ctx, head, meta) + f"""<section class="section section-tight stage-top" aria-labelledby="h-story">
<div class="wrap">
{stage_nav(ctx, n)}
<p class="stage-tools"><button class="btn btn-ghost btn-sm" type="button" data-print>{nice(t(lab['print']))}</button></p>
<div class="callout callout-fiction">
<p>{rich(ctx, t(c['notice_short']))} <a href="{ctx.href('practice')}">{nice(t(lab['overview']))}</a></p>
</div>
<div class="story">
<div class="story-text">
<h2 id="h-story">{nice(t(lab['story']))}</h2>
{paras(ctx, t(st['story']))}
</div>
<aside class="story-side" aria-labelledby="h-output">
<h2 class="mini-head" id="h-output">{nice(t(lab['output']))}</h2>
<ul class="ticks">{output}</ul>
</aside>
</div>
</div>
</section>

<section class="section" aria-labelledby="h-docs">
<div class="wrap">
<div class="section-head">
<h2 id="h-docs">{nice(t(lab['docs']))}</h2>
<p>{nice(t(lab['docs_intro']))}</p>
</div>
<ol class="doc-toc">{toc}</ol>
<div class="docs">
{docs}
</div>
</div>
</section>

<section class="section" aria-labelledby="h-tasks">
<div class="wrap">
<div class="section-head">
<h2 id="h-tasks">{nice(t(lab['tasks']))}</h2>
<p>{nice(t(lab['tasks_intro']))}</p>
</div>
<ul class="roles roles-tasks">{tasks}</ul>
</div>
</section>

<section class="section" aria-labelledby="h-questions">
<div class="wrap">
<div class="section-head">
<h2 id="h-questions">{nice(t(lab['questions']))}</h2>
<p>{nice(t(lab['questions_intro']))}</p>
</div>
<ol class="questions">{questions}</ol>
</div>
</section>

<section class="section" aria-labelledby="h-related">
<div class="wrap">
<div class="section-head">
<h2 id="h-related">{nice(t(lab['related']))}</h2>
</div>
<ul class="related">{related}</ul>
<nav class="pager" aria-label="{esc(t(lab['pager']))}">{''.join(pager)}</nav>
</div>
</section>
"""
    title = f'{t(st["title"])} ({t(c["meta"]["title"])}, {of})'
    return {"title": title, "desc": plain(fill(ctx, t(st["lead"]))), "body": body, "body_class": "page-practice-stage",
            "head": learn_head(ctx)}


def counts(content: dict) -> dict:
    """Dosyanın sayıları: genel sayfadaki kutular ve ana sayfadaki panel aynı sayıları kullanır."""
    sts = stages(content)
    res = data()["res"]
    return {"volunteers": res["n"], "centres": len(res["centres"]), "stages": len(sts),
            "docs": sum(len(st["doc"]) for st in sts), "roles": len(content["practice"]["role"]),
            "questions": sum(len(st["questions"]["tr"]) for st in sts)}


def home_panel(ctx: Ctx) -> str:
    """Ana sayfadaki "Uygulayarak öğrenin" bölümünün uygulama dosyası paneli."""
    c, t = ctx.content["practice"], ctx.t
    h, n = c["home"], counts(ctx.content)
    steps = "".join(f'<li><a href="{ctx.href("practice-" + str(st["n"]))}"><span class="feature-no" aria-hidden="true">{st["n"]}</span>'
                    f'{nice(t(st["short"]))}</a></li>' for st in stages(ctx.content))
    tiles = "".join(f'<div><dt>{nice(t(c["tiles"][k]))}</dt><dd>{n[k]}</dd></div>' for k in h["tiles"])
    return f"""<article class="feature feature-practice">
<p class="feature-kind"><span>{nice(t(h['kind']))}</span><span class="tag">{nice(t(c['labels']['status']))}</span></p>
<h3><a href="{ctx.href('practice')}">{nice(t(h['title']))}</a></h3>
<p>{rich(ctx, t(h['text']))}</p>
<ol class="feature-steps" aria-label="{esc(t(h['stages']))}">{steps}</ol>
<dl class="feature-tiles">{tiles}</dl>
<p class="feature-cta"><a class="btn btn-ghost" href="{ctx.href('practice')}">{nice(t(h['cta']))} {icon('arrow')}</a></p>
</article>"""


def search_hook(ctx: Ctx, add) -> None:
    """Site içi aramaya aşamaları ve belgeleri ekler."""
    t = ctx.t
    for st in stages(ctx.content):
        key = "practice-" + str(st["n"])
        add("practice", t(st["title"]), fill(ctx, t(st["lead"])), ctx.href(key), "KURGU-1")
        for doc in st["doc"]:
            text = fill(ctx, t(doc["intro"])) if "intro" in doc else t(st["title"])
            add("practice", t(doc["title"]), text, ctx.href(key, anchor=doc_anchor(doc)), t(st["short"]))


# ------------------------------------------------------------------ denetim

def _strings(node, path=""):
    if isinstance(node, str):
        yield path, node
    elif isinstance(node, dict):
        for k, v in node.items():
            yield from _strings(v, f"{path}.{k}" if path else k)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _strings(v, f"{path}[{i}]")


def validate(content: dict) -> list[str]:
    """İçeriğin veri dosyasıyla tutarlılığı. Hata iletilerinin listesini döndürür."""
    errors: list[str] = []
    d = data()
    known = set(values(content, "tr"))
    for name in ["practice"] + [f"practice_{i}" for i in range(1, STAGES + 1)]:
        for path, text in _strings(content[name], name):
            if path.endswith(".code"):
                continue
            for m in _PLACEHOLDER.finditer(text):
                key = m.group(1)
                if key.startswith("v:"):
                    try:
                        cell(key)
                    except (KeyError, ValueError) as err:
                        errors.append(f"{path}: {{{key}}} çözülemedi ({err})")
                elif key not in known and key not in LOCAL:
                    errors.append(f"{path}: bilinmeyen yer tutucu {{{key}}}")

    for i, st in enumerate(stages(content), start=1):
        if st["n"] != i:
            errors.append(f"practice_{i}: n = {i} olmalı")
        ids = [x["id"] for x in st["doc"]]
        if len(set(ids)) != len(ids):
            errors.append(f"practice_{i}: belge kimlikleri yineleniyor")
        for x in st["doc"]:
            if x["kind"] not in BLOCKS:
                errors.append(f"practice_{i}: bilinmeyen belge türü '{x['kind']}'")
        roles = {r["id"] for r in content["practice"]["role"]}
        for task in st["task"]:
            if task["role"] not in roles:
                errors.append(f"practice_{i}: bilinmeyen rol '{task['role']}'")

    # Sorgu kütüğü, ham ve kilitli dosya arasındaki farkların tümünü ve yalnızca onları içermeli
    listed = sorted((q["id"], ch["field"], ch["raw"], ch["fixed"]) for q in queries(content) for ch in q["changes"])
    if listed != d["diff"]:
        errors.append(f"practice_5: sorgu kütüğü veri dosyalarıyla uyuşmuyor.\n      kütük: {listed}\n      dosya: {d['diff']}")
    flagged = {rid for _, rid in d["checks"]}
    asked = {q["id"] for q in queries(content)}
    if flagged != asked:
        errors.append(f"practice_5: denetim kurallarına takılan gönüllüler ({sorted(flagged)}) ile sorgular ({sorted(asked)}) aynı değil")
    for q in queries(content):
        if (q["rule"], q["id"]) not in d["checks"]:
            errors.append(f"practice_5: {q['id']} için {q['rule']} kuralı ham dosyada tetiklenmiyor")

    flow = content["practice_6"]["flow"]
    if flow["screened"] - flow["not_eligible"] - flow["declined"] - flow["other"] != d["res"]["n"]:
        errors.append("practice_6: [flow] sayıları randomize edilen gönüllü sayısını vermiyor")

    cases = [x["id"] for doc in content["practice_4"]["doc"] if doc["kind"] == "cases" for x in doc["case"]]
    with_sae = sorted(r["id"] for r in d["locked"] if r["sae"])
    if sorted(cases) != with_sae:
        errors.append(f"practice_4: ciddi advers olay anlatıları ({sorted(cases)}) veri dosyasıyla ({with_sae}) uyuşmuyor")
    return errors


PAGE_FUNCS.update({"practice": page_practice, "practice-*": page_stage})
SEARCH_HOOKS.append(search_hook)
HOME_PANELS.append(home_panel)
