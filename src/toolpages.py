"""Araçlar bölümünün ve onunla birlikte gelen sayfaların şablonları.

Araçlar, yeterlilik haritası, sık sorulan sorular ve site içi arama burada üretilir.
Metinler content/tools.toml, content/competency.toml ve content/faq.toml dosyalarındadır.
Tarayıcıda çalışan kod src/assets/js/tools.js (arayüz) ve src/assets/js/calc.js (hesap) içindedir.
"""
from __future__ import annotations

import json
from urllib.parse import quote

from templates import (NAV, PAGE_FUNCS, SEARCH_HOOKS, TAG_KINDS, Ctx, domain_tags, esc, external, fmt_date, fold, icon, inline,
                       json_ld, lookup_table, nice, page_head, page_links, plain, scroll_box, tagged, term_label)

TOOL_SCRIPTS = ["js/tools.js"]


def json_block(data, attr: str) -> str:
    """Betiğin okuyacağı veriyi sayfaya gömer."""
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/json" {attr}>{raw}</script>'


def pick(ctx: Ctx, node: dict) -> dict:
    """İki dilli bir tablodan bu dilin metinlerini seçer: {anahtar: metin}."""
    return {k: ctx.t(v) for k, v in node.items()}


def print_lines(ctx: Ctx) -> str:
    """Yalnızca kâğıtta görünen satır: ad ve danışman elle yazılır, tarihi betik doldurur."""
    lab = ctx.ui["tools"]
    return (f'<p class="print-only print-lines"><span>{nice(ctx.t(lab["print_name"]))}: <i></i></span>'
            f'<span>{nice(ctx.t(lab["print_supervisor"]))}: <i></i></span>'
            f'<span>{nice(ctx.t(lab["print_date"]))}: <i class="print-date" data-print-date></i></span></p>')


def back_link(ctx: Ctx) -> str:
    return f'<a href="{ctx.href("tools")}">{nice(ctx.t(ctx.ui["tools"]["back"]))}</a>'


def notice(ctx: Ctx) -> str:
    return f'<div class="callout">\n<p>{inline(ctx, ctx.t(ctx.content["tools"]["notice"]))}</p>\n</div>'


def ref_list(ctx: Ctx, refs: dict) -> str:
    """Kaynakça: künye ve yayının adresi."""
    go = esc(ctx.t(ctx.ui["tools"]["open_ref"]))
    items = "".join(f'<li>{esc(x["text"])} {external(ctx, x["url"], go + icon("ext"), "ref-link")}</li>' for x in refs["item"])
    return f"""<section class="section" aria-labelledby="h-refs">
<div class="wrap">
<div class="section-head">
<h2 id="h-refs">{nice(ctx.t(refs['title']))}</h2>
<p>{inline(ctx, ctx.t(refs['intro']))}</p>
</div>
<ol class="refs">{items}</ol>
</div>
</section>
"""


def bullet_list(ctx: Ctx, items: list, cls: str) -> str:
    return f'<ul class="{cls}">' + "".join(f"<li>{inline(ctx, x)}</li>" for x in items) + "</ul>"


# ------------------------------------------------------------------ araçlar (ortak sayfa)

def page_tools(ctx: Ctx) -> dict:
    c, t = ctx.content["tools"], ctx.t
    hub = c["hub"]
    cards = []
    for i, tool in enumerate(hub["tool"], start=1):
        cards.append(f"""<li class="card tool-card">
<p class="tool-kind"><span class="tool-no" aria-hidden="true">{i:02d}</span>{nice(t(tool['kind']))}</p>
<h3><a href="{ctx.href(tool['page'])}">{nice(t(tool['title']))}</a></h3>
<p>{inline(ctx, t(tool['text']))}</p>
<p class="tool-tags">{domain_tags(ctx, [tool['domain']], tool['level'])}</p>
<span class="card-cta" aria-hidden="true">{nice(t(hub['open']))}{icon('arrow')}</span>
</li>""")
    body = page_head(ctx, c["head"]) + f"""<section class="section section-tight" aria-labelledby="h-tools">
<div class="wrap">
{notice(ctx)}
<h2 class="sr-only" id="h-tools">{nice(t(c['meta']['title']))}</h2>
<ul class="cards tool-cards">
{chr(10).join(cards)}
</ul>
</div>
</section>

<section class="section" aria-labelledby="h-related">
<div class="wrap">
<div class="section-head">
<h2 id="h-related">{nice(t(hub['related_title']))}</h2>
<p>{inline(ctx, t(hub['related_intro']))}</p>
</div>
{page_links(ctx, hub['related'])}
</div>
</section>
"""
    return {"title": t(c["meta"]["title"]), "desc": t(c["meta"]["description"]), "body": body}


# ------------------------------------------------------------------ örneklem büyüklüğü

FORMULAS = {
    "two": ('<var>n</var><sub>1</sub> ≈ (1 + 1/<var>k</var>) (<var>z</var><sub>α</sub> + <var>z</var><sub>β</sub>)<sup>2</sup> / <var>d</var><sup>2</sup>',
            '<var>d</var> = Δ / σ'),
    "paired": ('<var>n</var> ≈ (<var>z</var><sub>α</sub> + <var>z</var><sub>β</sub>)<sup>2</sup> / <var>d</var><sup>2</sup>',
               '<var>d</var> = Δ / σ<sub>Δ</sub>'),
    "prop": ('<var>n</var><sub>1</sub> = [ <var>z</var><sub>α</sub> √((1 + 1/<var>k</var>) <var>p̄</var> (1 − <var>p̄</var>)) + <var>z</var><sub>β</sub> '
             '√(<var>p</var><sub>1</sub>(1 − <var>p</var><sub>1</sub>) + <var>p</var><sub>2</sub>(1 − <var>p</var><sub>2</sub>)/<var>k</var>) ]<sup>2</sup> '
             '/ (<var>p</var><sub>1</sub> − <var>p</var><sub>2</sub>)<sup>2</sup>',
             '<var>p̄</var> = (<var>p</var><sub>1</sub> + <var>k</var> <var>p</var><sub>2</sub>) / (1 + <var>k</var>)'),
    "one": ('<var>n</var> = <var>z</var><sup>2</sup> <var>p</var> (1 − <var>p</var>) / <var>d</var><sup>2</sup>',
            '<var>n</var>′ = <var>n</var> / (1 + (<var>n</var> − 1) / <var>N</var>)'),
}


def page_samplesize(ctx: Ctx) -> dict:
    c, t = ctx.content["tools"]["samplesize"], ctx.t
    f = c["form"]
    dec = (lambda s: s.replace(".", ",")) if ctx.lang == "tr" else (lambda s: s)

    def field(name: str, label: str, value: str, shown: str, hint: str = "") -> str:
        hint_html = f'<p class="field-hint" id="h-{name}">{nice(t(f[hint]))}</p>' if hint else ""
        described = f"h-{name} e-{name}" if hint else f"e-{name}"
        return (f'<div class="field" data-for="{shown}">\n<label for="f-{name}">{nice(t(f[label]))}</label>\n'
                f'<input type="text" inputmode="decimal" autocomplete="off" id="f-{name}" name="{name}" value="{dec(value)}" '
                f'aria-describedby="{described}">\n{hint_html}<p class="field-error" id="e-{name}" hidden></p>\n</div>')

    picks = []
    for i, sc in enumerate(c["scenario"]):
        on = " checked" if i == 0 else ""
        picks.append(f'<label class="pick"><input type="radio" name="scenario" value="{sc["id"]}"{on}>'
                     f'<span class="pick-body"><span class="pick-title">{nice(t(sc["title"]))}</span>'
                     f'<span class="pick-ex">{nice(t(sc["example"]))}</span></span></label>')
    fields = [
        field("delta", "delta", "5", "two", "delta_hint"),
        field("sd", "sd", "10", "two", "sd_hint"),
        field("pdelta", "delta_paired", "5", "paired", "delta_hint"),
        field("psd", "sd_paired", "10", "paired", "sd_paired_hint"),
        field("p1", "p1", "20", "prop"),
        field("p2", "p2", "30", "prop"),
        field("p", "p", "50", "one", "p_hint"),
        field("prec", "precision", "5", "one", "precision_hint"),
        field("conf", "conf", "95", "one"),
        field("population", "population", "", "one", "population_hint"),
        field("alpha", "alpha", "0.05", "two paired prop", "alpha_hint"),
        field("power", "power", "0.80", "two paired prop", "power_hint"),
        (f'<fieldset class="field field-radio" data-for="two paired prop">\n<legend>{nice(t(f["sides"]))}</legend>\n'
         f'<label><input type="radio" name="sides" value="2" checked> {esc(t(f["two_sided"]))}</label>\n'
         f'<label><input type="radio" name="sides" value="1"> {esc(t(f["one_sided"]))}</label>\n</fieldset>'),
        field("ratio", "ratio", "1", "two prop", "ratio_hint"),
        field("loss", "loss", "10", "two paired prop one", "loss_hint"),
    ]
    guide = "".join(f'<div class="principle"><dt>{nice(t(x["title"]))}</dt><dd>{inline(ctx, t(x["text"]))}</dd></div>'
                    for x in c["inputs"]["item"])
    m = c["method"]
    methods = "".join(f'<div class="method"><p>{inline(ctx, t(m[key]))}</p>'
                      f'<p class="formula">{FORMULAS[key][0]}</p><p class="formula formula-sub">{FORMULAS[key][1]}</p></div>'
                      for key in ("two", "paired", "prop", "one"))
    body = page_head(ctx, c["head"], back_link(ctx)) + f"""<section class="section section-tight" aria-labelledby="h-calc">
<div class="wrap">
{notice(ctx)}
<noscript><p class="callout">{nice(t(f['noscript']))}</p></noscript>
<h2 class="sr-only" id="h-calc">{nice(t(c['meta']['title']))}</h2>
<div class="calc" data-calc>
{json_block(pick(ctx, c['js']), 'data-calc-text')}
<form class="calc-form" novalidate>
<fieldset class="calc-pick">
<legend>{nice(t(f['legend']))}</legend>
<div class="picks">
{chr(10).join(picks)}
</div>
</fieldset>
<fieldset class="calc-fields">
<legend>{nice(t(f['inputs']))}</legend>
<div class="field-grid">
{chr(10).join(fields)}
</div>
</fieldset>
</form>
<section class="calc-out" aria-labelledby="h-out">
<h3 class="sr-only" id="h-out">{nice(t(f['result']))}</h3>
<div data-calc-out aria-live="polite"><p class="calc-wait">{nice(t(c['js']['waiting']))}</p></div>
</section>
</div>
</div>
</section>

<section class="section" aria-labelledby="h-inputs">
<div class="wrap">
<div class="section-head">
<h2 id="h-inputs">{nice(t(c['inputs']['title']))}</h2>
<p>{inline(ctx, t(c['inputs']['intro']))}</p>
</div>
<dl class="principles">{guide}</dl>
</div>
</section>

<section class="section" aria-labelledby="h-method">
<div class="wrap">
<div class="section-head">
<h2 id="h-method">{nice(t(m['title']))}</h2>
<p>{inline(ctx, t(m['intro']))}</p>
</div>
<div class="methods">{methods}</div>
</div>
</section>

<section class="section" aria-labelledby="h-check">
<div class="wrap">
<div class="boxes">
<div class="box"><h2 id="h-check">{nice(t(c['check']['title']))}</h2>{bullet_list(ctx, t(c['check']['items']), 'ticks')}</div>
<div class="box"><h2>{nice(t(c['pitfalls']['title']))}</h2>{bullet_list(ctx, t(c['pitfalls']['items']), 'dots')}</div>
</div>
</div>
</section>

<section class="section" aria-labelledby="h-limits">
<div class="wrap split">
<div class="section-head">
<h2 id="h-limits">{nice(t(c['limits']['title']))}</h2>
<p>{inline(ctx, t(c['limits']['intro']))}</p>
</div>
{bullet_list(ctx, t(c['limits']['items']), 'dots dots-lg')}
</div>
</section>

{ref_list(ctx, c['refs'])}"""
    return {"title": t(c["meta"]["title"]), "desc": t(c["meta"]["description"]), "body": body,
            "scripts": ["js/calc.js"] + TOOL_SCRIPTS}


# ------------------------------------------------------------------ başvuru yolu bulucu

def page_route(ctx: Ctx) -> dict:
    c, t = ctx.content["tools"]["route"], ctx.t
    eth = ctx.content["ethics"]
    lab = c["labels"]
    routes = [{"type": plain(t(r["type"])), "where": plain(t(r["where"])), "note": plain(t(r["note"]))} for r in eth["route"]]
    questions = []
    for q in c["question"]:
        opts = []
        for o in q["option"]:
            opt = {"text": t(o["text"])}
            if "route" in o:
                if not 1 <= o["route"] <= len(routes):
                    raise ValueError(f"tools.toml: route.question '{q['id']}' bilinmeyen bir yola gidiyor: {o['route']}")
                opt["route"] = o["route"] - 1
            else:
                opt["next"] = o["next"]
            opts.append(opt)
        questions.append({"id": q["id"], "text": t(q["text"]), "hint": t(q["hint"]) if "hint" in q else "", "options": opts})
    ids = {q["id"] for q in questions}
    for q in questions:
        for o in q["options"]:
            if "next" in o and o["next"] not in ids:
                raise ValueError(f"tools.toml: route.question '{q['id']}' bilinmeyen bir soruya gidiyor: {o['next']}")
    data = {"questions": questions, "routes": routes, "labels": pick(ctx, lab)}
    rt = eth["routes"]
    table = lookup_table(ctx, t(rt["caption"]), [t(rt["col_type"]), t(rt["col_where"]), t(rt["col_note"])],
                         [[t(r["type"]), t(r["where"]), t(r["note"])] for r in eth["route"]])
    body = page_head(ctx, c["head"], back_link(ctx)) + f"""<section class="section section-tight" aria-labelledby="h-wizard">
<div class="wrap">
{notice(ctx)}
<h2 class="sr-only" id="h-wizard">{nice(t(lab['start']))}</h2>
<div class="wizard" data-wizard>
{json_block(data, 'data-wizard-data')}
<div class="wizard-stage" data-wizard-stage></div>
<div class="wizard-next" data-wizard-next hidden>
<h3 class="mini-head">{nice(t(lab['next_title']))}</h3>
{page_links(ctx, c['next'])}
</div>
</div>
<p class="table-note">{inline(ctx, t(lab['caveat']))}</p>
</div>
</section>

<section class="section" aria-labelledby="h-all">
<div class="wrap">
<div class="section-head">
<h2 id="h-all">{nice(t(lab['all_title']))}</h2>
<p>{inline(ctx, t(lab['all_intro']))}</p>
</div>
{table}
</div>
</section>
"""
    return {"title": t(c["meta"]["title"]), "desc": t(c["meta"]["description"]), "body": body, "scripts": TOOL_SCRIPTS}


# ------------------------------------------------------------------ raporlama kılavuzu bulucu

def page_reporting(ctx: Ctx) -> dict:
    c, t = ctx.content["tools"]["reporting"], ctx.t
    lab, items = c["labels"], c["item"]
    meta = back_link(ctx) + " · " + nice(t(lab["meta"]).format(n=len(items), date=fmt_date(ctx.site["reviewed"], ctx.lang)))
    chips = [f'<button class="chip is-on" type="button" data-filter="all" aria-pressed="true">{nice(t(lab["all"]))}</button>']
    groups = []
    for key, grp in c["groups"].items():
        rows = [x for x in items if x["group"] == key]
        if not rows:
            continue
        chips.append(f'<button class="chip" type="button" data-filter="{key}" aria-pressed="false">{nice(t(grp["short"]))}</button>')
        lis = []
        for x in rows:
            text = fold(" ".join([x["name"], x["full"], plain(t(x["text"])), t(grp["title"]), t(grp["short"])]))
            lis.append(f"""<li class="res" data-text="{esc(text)}">
<h3>{external(ctx, x['url'], esc(x['name']) + icon('ext'), 'res-link')}</h3>
<p class="res-by" lang="en">{esc(x['full'])}</p>
<p class="res-note">{inline(ctx, t(x['text']))}</p>
</li>""")
        groups.append(f"""<section class="res-group" data-group="{key}" aria-labelledby="g-{key}">
<div class="res-group-head">
<h2 id="g-{key}">{nice(t(grp['title']))}</h2>
<p>{inline(ctx, t(grp['note']))}</p>
</div>
<ul class="res-list">
{chr(10).join(lis)}
</ul>
</section>""")
    body = page_head(ctx, c["head"], meta) + f"""<section class="section section-tight">
<div class="wrap">
<div class="toolbar" data-filter-root data-count-one="{esc(t(lab['count_one']))}" data-count="{esc(t(lab['count']))}">
<label class="search" for="rep-q">{icon('search')}<span class="sr-only">{nice(t(lab['search']))}</span>
<input type="search" id="rep-q" data-filter-input placeholder="{esc(t(lab['search']))}" autocomplete="off" spellcheck="false"></label>
<div class="chips" role="group" aria-label="{esc(t(lab['filter']))}">
{chr(10).join(chips)}
</div>
<p class="result-count" data-filter-count aria-live="polite"></p>
</div>
<div class="res-groups" data-filter-items>
{chr(10).join(groups)}
</div>
<p class="empty" data-filter-empty hidden>{nice(t(lab['empty']))}</p>
<p class="page-note">{inline(ctx, t(lab['footnote']))}</p>
</div>
</section>
"""
    return {"title": t(c["meta"]["title"]), "desc": t(c["meta"]["description"]), "body": body}


# ------------------------------------------------------------------ istatistiksel test seçici

def page_stattest(ctx: Ctx) -> dict:
    c, t = ctx.content["tools"]["stattest"], ctx.t
    lab, outcomes, designs = c["labels"], c["outcomes"], c["designs"]

    def select(name: str, label: str, options: dict) -> str:
        opts = f'<option value="">{nice(t(lab["any"]))}</option>' + "".join(
            f'<option value="{k}">{nice(t(v))}</option>' for k, v in options.items())
        return (f'<div class="field"><label for="st-{name}">{nice(t(lab[label]))}</label>'
                f'<select id="st-{name}" data-chooser-select="{name}">{opts}</select></div>')

    heads = [t(lab["col_outcome"]), t(lab["col_design"]), t(lab["col_test"])]
    trs = []
    for row in c["row"]:
        if row["outcome"] not in outcomes or row["design"] not in designs:
            raise ValueError(f"tools.toml: stattest.row bilinmeyen tür: {row['outcome']} / {row['design']}")
        note = f'<span class="cell-note">{inline(ctx, t(row["note"]))}</span>' if "note" in row else ""
        trs.append(f'<tr role="row" data-outcome="{row["outcome"]}" data-design="{row["design"]}">'
                   f'<th scope="row" role="rowheader">{nice(t(outcomes[row["outcome"]]))}</th>'
                   f'<td role="cell" data-label="{esc(heads[1])}">{nice(t(designs[row["design"]]))}</td>'
                   f'<td role="cell" data-label="{esc(heads[2])}" class="col-key"><strong class="test-name">{nice(t(row["test"]))}</strong>{note}</td></tr>')
    ths = "".join(f'<th scope="col" role="columnheader">{esc(h)}</th>' for h in heads)
    body = page_head(ctx, c["head"], back_link(ctx)) + f"""<section class="section section-tight" aria-labelledby="h-choose">
<div class="wrap">
{notice(ctx)}
<h2 class="sr-only" id="h-choose">{nice(t(c['meta']['title']))}</h2>
<div class="chooser" data-chooser data-none="{esc(t(lab['none']))}" data-pick="{esc(t(lab['pick']))}" data-result="{esc(t(lab['result']))}">
<form class="chooser-form field-grid">
{select('outcome', 'outcome', outcomes)}
{select('design', 'design', designs)}
</form>
<div class="chooser-out" data-chooser-out aria-live="polite"><p class="calc-wait">{nice(t(lab['pick']))}</p></div>
</div>
</div>
</section>

<section class="section" aria-labelledby="h-table">
<div class="wrap">
<div class="section-head">
<h2 id="h-table">{nice(t(lab['table']))}</h2>
</div>
{scroll_box(t(lab['caption']))}
<table class="lookup" role="table" aria-label="{esc(t(lab['caption']))}" data-chooser-table>
<thead role="rowgroup"><tr role="row">{ths}</tr></thead>
<tbody role="rowgroup">
{chr(10).join(trs)}
</tbody>
</table>
</div>
</div>
</section>

<section class="section" aria-labelledby="h-notes">
<div class="wrap split">
<div class="section-head">
<h2 id="h-notes">{nice(t(c['notes']['title']))}</h2>
</div>
{bullet_list(ctx, t(c['notes']['items']), 'dots dots-lg')}
</div>
</section>

{ref_list(ctx, c['refs'])}"""
    return {"title": t(c["meta"]["title"]), "desc": t(c["meta"]["description"]), "body": body, "scripts": TOOL_SCRIPTS}


# ------------------------------------------------------------------ araştırma planı

def page_plan(ctx: Ctx) -> dict:
    c, t = ctx.content["tools"]["plan"], ctx.t
    lab = c["labels"]
    sections = []
    for sec in c["section"]:
        fields = []
        for fl in sec["field"]:
            hint = f'<p class="field-hint" id="ph-{fl["id"]}">{nice(t(fl["hint"]))}</p>' if "hint" in fl else ""
            described = f' aria-describedby="ph-{fl["id"]}"' if "hint" in fl else ""
            tool = ""
            if "tool" in fl:
                tool = (f'<p class="field-tool no-print"><a href="{ctx.href(fl["tool"])}">'
                        f'{esc(t(ctx.ui["nav"][fl["tool"]]))}{icon("arrow")}</a></p>')
            fields.append(f'<div class="field plan-field">\n<label for="plan-{fl["id"]}">{nice(t(fl["label"]))}</label>\n{hint}'
                          f'<textarea id="plan-{fl["id"]}" name="{fl["id"]}" rows="{fl["rows"]}" data-plan-field{described}></textarea>\n{tool}</div>')
        sections.append(f'<section class="plan-section">\n<h2>{nice(t(sec["title"]))}</h2>\n{chr(10).join(fields)}\n</section>')
    body = page_head(ctx, c["head"], back_link(ctx)) + f"""<section class="section section-tight">
<div class="wrap">
<form class="plan" data-plan data-key="klarak-plan-{ctx.lang}" data-saved="{esc(t(lab['saved']))}" data-confirm="{esc(t(lab['confirm']))}" data-filename="{esc(t(lab['filename']))}" data-date="{esc(t(lab['date']))}" data-title="{esc(t(c['meta']['title']))}">
<div class="tool-bar no-print">
<p class="tool-bar-note">{nice(t(lab['privacy']))}</p>
<div class="tool-bar-actions">
<button type="button" class="btn btn-primary" data-plan-print>{nice(t(lab['print']))}</button>
<button type="button" class="btn btn-ghost" data-plan-download>{nice(t(lab['download']))}</button>
<button type="button" class="btn btn-quiet" data-plan-clear>{nice(t(lab['clear']))}</button>
<span class="tool-bar-state" data-plan-state aria-live="polite"></span>
</div>
</div>
<div class="plan-sheet">
{print_lines(ctx)}
{chr(10).join(sections)}
</div>
</form>
</div>
</section>
"""
    return {"title": t(c["meta"]["title"]), "desc": t(c["meta"]["description"]), "body": body, "scripts": TOOL_SCRIPTS}


# ------------------------------------------------------------------ başvuru denetim listesi

def page_checklist(ctx: Ctx) -> dict:
    c, t = ctx.content["tools"]["checklist"], ctx.t
    eth, lab = ctx.content["ethics"], c["labels"]
    blocks = []
    for prefix, key in (("d", "dossier"), ("c", "check")):
        sec = eth[key]
        lis = "".join(f'<li><label><input type="checkbox" data-check="{prefix}{i}"><span>{inline(ctx, x)}</span></label></li>'
                      for i, x in enumerate(t(sec["items"]), start=1))
        blocks.append(f"""<section class="check-block" aria-labelledby="h-{key}">
<div class="section-head">
<h2 id="h-{key}">{nice(t(sec['title']))}</h2>
<p>{inline(ctx, t(sec['intro']))}</p>
</div>
<ul class="check-list">{lis}</ul>
</section>""")
    body = page_head(ctx, c["head"], back_link(ctx)) + f"""<section class="section section-tight">
<div class="wrap">
<div class="callout">
<p>{inline(ctx, t(lab['note']))}</p>
</div>
<div class="checks" data-checks data-key="klarak-checklist" data-progress="{esc(t(lab['progress']))}">
<div class="tool-bar no-print">
<p class="tool-bar-note">{nice(t(lab['privacy']))}</p>
<div class="tool-bar-actions">
<span class="tool-bar-state check-progress" data-checks-progress aria-live="polite"></span>
<button type="button" class="btn btn-ghost" data-checks-print>{nice(t(lab['print']))}</button>
<button type="button" class="btn btn-quiet" data-checks-reset>{nice(t(lab['reset']))}</button>
</div>
</div>
{chr(10).join(blocks)}
</div>
<p class="page-note">{inline(ctx, t(lab['more']))}</p>
</div>
</section>
"""
    return {"title": t(c["meta"]["title"]), "desc": t(c["meta"]["description"]), "body": body, "scripts": TOOL_SCRIPTS}


# ------------------------------------------------------------------ yeterlilik haritası

def domain_anchor(ctx: Ctx, d: dict) -> str:
    return ("alan-" if ctx.lang == "tr" else "domain-") + str(d["id"])


# Etiketli içerik türlerinin açıldığı sayfa ve o sayfada süzgeç bulunup bulunmadığı.
KIND_PAGES = {"resources": ("resources", True), "terms": ("glossary", True), "steps": ("guide", False),
              "tools": ("tools", False), "notes": ("notes", False), "stages": ("practice", False)}


def kind_href(ctx: Ctx, kind: str, param: str, value: int) -> str:
    """Türün sayfası; süzgeci olan listelerde (kaynaklar, sözlük) o alana ya da düzeye süzülmüş açılır."""
    page, filtered = KIND_PAGES[kind]
    return ctx.href(page, query=f"{param}={value}" if filtered else "")


def kind_count(ctx: Ctx, kind: str, n: int) -> str:
    lab = ctx.ui["tags"]["kinds"][kind]
    return ctx.t(lab["one"]) if n == 1 else ctx.t(lab["many"]).format(n=n)


def coverage(content: dict) -> tuple[dict, dict]:
    """Etiketli içeriğin sayıları: ({alan: {tür: n}}, {düzey: {tür: n}})."""
    by_domain = {d["id"]: {k: 0 for k in TAG_KINDS} for d in content["competency"]["domain"]}
    by_level = {x["value"]: {k: 0 for k in TAG_KINDS} for x in content["competency"]["level"] if x["value"] > 0}
    for kind, rows in tagged(content).items():
        for domains, level, _item in rows:
            by_level[level][kind] += 1
            for d in domains:
                by_domain[d][kind] += 1
    return by_domain, by_level


def coverage_table(ctx: Ctx, caption: str, first_head: str, rows: list, param: str) -> str:
    """Sayı çizelgesi. rows: [(değer, satır başlığı HTML, {tür: n})]. Her sütunda çubuk, o sütunun en büyük değerine göre çizilir."""
    c, t = ctx.content["competency"]["coverage"], ctx.t
    kinds = ctx.ui["tags"]["kinds"]
    top = {k: max(r[2][k] for r in rows) or 1 for k in TAG_KINDS}
    top_total = max(sum(r[2].values()) for r in rows) or 1
    heads = "".join(f'<th scope="col">{nice(t(kinds[k]["name"]))}</th>' for k in TAG_KINDS)
    trs = []
    for value, head, counts in rows:
        cells = []
        for k in TAG_KINDS:
            n = counts[k]
            label = esc(kind_count(ctx, k, n))
            if n:
                num = f'<a href="{kind_href(ctx, k, param, value)}" aria-label="{label}">{n}</a>'
                bar = f'<span class="cov-bar" aria-hidden="true"><i style="width:{max(6, round(100 * n / top[k]))}%"></i></span>'
            else:
                num, bar = f'<span class="cov-zero" aria-label="{label}">0</span>', '<span class="cov-bar" aria-hidden="true"></span>'
            cells.append(f'<td data-label="{esc(t(kinds[k]["name"]))}">{num}{bar}</td>')
        total = sum(counts.values())
        cells.append(f'<td class="cov-total" data-label="{esc(t(c["col_total"]))}">{total}'
                     f'<span class="cov-bar" aria-hidden="true"><i style="width:{max(6, round(100 * total / top_total))}%"></i></span></td>')
        trs.append(f'<tr><th scope="row">{head}</th>{"".join(cells)}</tr>')
    return f"""{scroll_box(caption, "cov-scroll")}
<table class="cov">
<caption class="sr-only">{esc(caption)}</caption>
<thead><tr><th scope="col">{esc(first_head)}</th>{heads}<th scope="col">{nice(t(c['col_total']))}</th></tr></thead>
<tbody>
{chr(10).join(trs)}
</tbody>
</table>
</div>"""


def validate_coverage(content: dict) -> list[str]:
    """competency.toml [coverage] notlarındaki iddialar sayılarla uyuşmalı."""
    by_domain, _ = coverage(content)
    totals = {d: sum(v.values()) for d, v in by_domain.items()}
    whole = sum(totals.values())
    errors = []
    if not 0.40 <= totals[1] / whole <= 0.60:
        errors.append(f"competency.toml [coverage]: 1. alanın payı %{100 * totals[1] / whole:.0f}; 'yaklaşık yarısı' sözü güncellenmeli")
    lowest = sorted(totals, key=lambda d: totals[d])[:2]
    if sorted(lowest) != [5, 7]:
        errors.append(f"competency.toml [coverage]: en az içeriği olan iki alan {sorted(lowest)}; notta 5 ve 7 yazıyor")
    return errors


def page_competency(ctx: Ctx) -> dict:
    c, t, lang = ctx.content["competency"], ctx.t, ctx.lang
    lab, levels, domains, src = c["labels"], c["level"], c["domain"], c["source"]
    how = "".join(f"<li>{inline(ctx, x)}</li>" for x in t(lab["how"]))
    level_rows = "".join(
        f'<div class="level"><dt><span class="level-no" aria-hidden="true">{lv["value"]}</span>{nice(t(lv["name"]))}</dt>'
        f'<dd>{nice(t(lv["text"]))}</dd></div>' for lv in levels)
    target_opts = f'<option value="">{nice(t(lab["target_none"]))}</option>' + "".join(
        f'<option value="{lv["value"]}">{nice(t(lv["name"]))}</option>' for lv in levels if lv["value"] > 0)
    scale = "".join(f"<span>{nice(t(lv['name']))}</span>" for lv in levels if lv["value"] > 0)
    by_domain, by_level = coverage(ctx.content)
    cov = c["coverage"]
    # Dar ekranda satır başlığı alanın kısa adıyla yazılır; tam ad geniş ekranda görünür.
    domain_rows = [(d["id"], f'<a href="#{domain_anchor(ctx, d)}"><span class="cov-no" aria-hidden="true">{d["id"]}</span>'
                             f'<span class="cov-full">{nice(d[lang])}</span><span class="cov-short">{nice(t(d["short"]))}</span></a>',
                    by_domain[d["id"]]) for d in domains]
    level_rows_cov = [(lv["value"], esc(t(lv["name"])), by_level[lv["value"]]) for lv in levels if lv["value"] > 0]
    cov_how = "".join(f"<p>{inline(ctx, x)}</p>" for x in t(cov["how"]))
    cov_gap = "".join(f"<p>{inline(ctx, x)}</p>" for x in t(cov["gap"]))
    items, rows = [], []
    for d in domains:
        n, name = d["id"], d[lang]
        for key in d["links"]:
            if key not in ctx.pages:
                raise ValueError(f"competency.toml: {n}. alan bilinmeyen bir sayfaya bağlanıyor: {key}")
        hidden = f'<span class="sr-only">: {esc(name)}</span>'
        original = f'\n<p class="comp-en" lang="en">{esc(d["en"])}</p>' if lang == "tr" else ""
        radios = "".join(
            f'<label class="lvl"><input type="radio" name="now-{n}" value="{lv["value"]}"><span>{nice(t(lv["name"]))}</span></label>'
            for lv in levels)
        links = " \u00b7 ".join(f'<a href="{ctx.href(k)}">{nice(t(ctx.ui["nav"][k]))}</a>' for k in d["links"])
        counted = " \u00b7 ".join(f'<a href="{kind_href(ctx, k, "d", n)}">{esc(kind_count(ctx, k, by_domain[n][k]))}</a>'
                                   for k in TAG_KINDS if by_domain[n][k])
        items.append(f"""<li class="comp-domain" id="{domain_anchor(ctx, d)}" data-domain="{n}">
<div class="comp-head">
<span class="comp-no" aria-hidden="true">{n}</span>
<div>
<h3>{esc(name)}</h3>{original}
</div>
</div>
<p class="comp-text">{inline(ctx, t(d['text']))}</p>
<fieldset class="comp-now">
<legend>{nice(t(lab['now']))}{hidden}</legend>
<div class="lvls">{radios}</div>
</fieldset>
<div class="comp-plan">
<div class="field">
<label for="target-{n}">{nice(t(lab['target']))}{hidden}</label>
<select id="target-{n}" name="target-{n}">{target_opts}</select>
</div>
<div class="field">
<label for="step-{n}">{nice(t(lab['step']))}{hidden}</label>
<textarea id="step-{n}" name="step-{n}" rows="2" placeholder="{esc(t(lab['step_hint']))}"></textarea>
</div>
</div>
<div class="comp-links no-print">
<p><span>{nice(t(lab['on_site']))}</span> {links}</p>
<p><span>{nice(t(lab['tagged']))}</span> {counted}</p>
</div>
</li>""")
        rows.append(f'<li class="profile-row" data-profile="{n}"><span class="profile-name"><span class="profile-no" aria-hidden="true">{n}</span>{esc(name)}</span>'
                    '<span class="profile-track" aria-hidden="true"><span class="profile-now" data-level="0"></span>'
                    '<span class="profile-target" hidden></span></span>'
                    f'<span class="profile-state">{nice(t(lab["profile_none"]))}</span></li>')
    print_rows = "".join(f'<tr data-print-row="{d["id"]}"><th scope="row">{d["id"]}. {esc(d[lang])}</th><td></td><td></td><td></td></tr>'
                         for d in domains)
    print_table = f"""<div class="print-only comp-print">
<h2>{nice(t(lab['print_title']))}</h2>
<table class="print-table">
<thead><tr><th scope="col">{nice(t(lab['print_domain']))}</th><th scope="col">{nice(t(lab['profile_legend_now']))}</th><th scope="col">{nice(t(lab['profile_legend_target']))}</th><th scope="col">{nice(t(lab['step']))}</th></tr></thead>
<tbody>{print_rows}</tbody>
</table>
<p class="print-note">{nice(t(lab['print_note']))}</p>
</div>"""
    texts = {"levels": [t(lv["name"]) for lv in sorted(levels, key=lambda x: x["value"])],
             "now": t(lab["profile_legend_now"]), "target": t(lab["profile_legend_target"]), "none": t(lab["profile_none"]),
             "empty": t(lab["profile_empty"]), "summary": t(lab["summary"]), "confirm": t(lab["confirm"])}
    body = page_head(ctx, c["head"]) + f"""<section class="section section-tight" aria-labelledby="h-how">
<div class="wrap">
<div class="callout">
<p>{inline(ctx, t(c['notice']))}</p>
</div>
<noscript><p class="callout">{nice(t(lab['noscript']))}</p></noscript>
<div class="split split-even comp-intro">
<div>
<h2 class="mini-head" id="h-how">{nice(t(lab['how_title']))}</h2>
<ol class="checklist checklist-1">{how}</ol>
</div>
<div>
<h2 class="mini-head">{nice(t(lab['levels_title']))}</h2>
<dl class="levels">{level_rows}</dl>
</div>
</div>
</div>
</section>

<section class="section" aria-labelledby="h-domains">
<div class="wrap">
<div class="section-head">
<h2 id="h-domains">{nice(t(lab['domains_title']))}</h2>
<p>{inline(ctx, t(lab['domains_intro']))}</p>
</div>
<form class="comp" data-comp data-key="klarak-competency">
{json_block(texts, 'data-comp-text')}
<div class="tool-bar no-print">
<p class="tool-bar-note">{nice(t(lab['privacy']))}</p>
<div class="tool-bar-actions">
<button type="button" class="btn btn-ghost" data-comp-print>{nice(t(lab['print']))}</button>
<button type="button" class="btn btn-quiet" data-comp-reset>{nice(t(lab['reset']))}</button>
</div>
</div>
{print_lines(ctx)}
<div class="comp-grid">
<ol class="comp-domains">
{chr(10).join(items)}
</ol>
<aside class="comp-profile" aria-labelledby="h-profile">
<h3 class="mini-head" id="h-profile">{nice(t(lab['profile_title']))}</h3>
<p class="profile-scale" aria-hidden="true">{scale}</p>
<ol class="profile">{''.join(rows)}</ol>
<ul class="legend profile-legend">
<li class="lg"><span class="lg-swatch" aria-hidden="true"></span>{nice(t(lab['profile_legend_now']))}</li>
<li class="lg lg-point"><span class="lg-swatch" aria-hidden="true"></span>{nice(t(lab['profile_legend_target']))}</li>
</ul>
<p class="comp-summary" data-comp-summary aria-live="polite">{nice(t(lab['profile_empty']))}</p>
</aside>
</div>
{print_table}
</form>
</div>
</section>

<section class="section no-print" aria-labelledby="h-coverage">
<div class="wrap">
<div class="section-head">
<h2 id="h-coverage">{nice(t(cov['title']))}</h2>
<p>{inline(ctx, t(cov['intro']))}</p>
</div>
<h3 class="mini-head">{nice(t(cov['by_domain']))}</h3>
{coverage_table(ctx, t(cov['by_domain']), t(cov['col_domain']), domain_rows, 'd')}
<h3 class="mini-head cov-next">{nice(t(cov['by_level']))}</h3>
{coverage_table(ctx, t(cov['by_level']), t(cov['col_level']), level_rows_cov, 'l')}
<div class="cov-split">
<div class="cov-text">
<h3 class="mini-head">{nice(t(cov['gap_title']))}</h3>
{cov_gap}
</div>
<div class="cov-text">
<h3 class="mini-head">{nice(t(cov['how_title']))}</h3>
{cov_how}
</div>
</div>
</div>
</section>

<section class="section" aria-labelledby="h-source">
<div class="wrap">
<div class="sources sources-wide">
<h2 id="h-source">{nice(t(src['title']))}</h2>
<p>{inline(ctx, t(src['text']))}</p>
<p class="cite" lang="en">{nice(src['cite'])} {external(ctx, src['url'], esc(t(src['url_label'])) + icon('ext'), 'ref-link')}</p>
<p>{inline(ctx, t(src['licence']))}</p>
</div>
</div>
</section>
"""
    return {"title": t(c["meta"]["title"]), "desc": t(c["meta"]["description"]), "body": body, "scripts": TOOL_SCRIPTS}


# ------------------------------------------------------------------ sık sorulan sorular

def faq_anchor(ctx: Ctx, item: dict) -> str:
    return item["id"] if ctx.lang == "tr" else item["id_en"]


def page_faq(ctx: Ctx) -> dict:
    c, t = ctx.content["faq"], ctx.t
    lab, items = c["labels"], c["item"]
    for lang_key in ("id", "id_en"):
        seen = [x[lang_key] for x in items]
        for dup in {i for i in seen if seen.count(i) > 1}:
            raise ValueError(f"faq.toml: '{dup}' kimliği iki soruda kullanılmış")
    for x in items:
        if x["group"] not in c["groups"]:
            raise ValueError(f"faq.toml: '{x['id']}' için bilinmeyen başlık '{x['group']}'")
    used = {k: g for k, g in c["groups"].items() if any(x["group"] == k for x in items)}
    meta = nice(t(lab["meta"]).format(n=len(items), k=len(used)))
    chips = [f'<button class="chip is-on" type="button" data-filter="all" aria-pressed="true">{nice(t(lab["all"]))}</button>']
    groups, ld = [], []
    for key, grp in used.items():
        chips.append(f'<button class="chip" type="button" data-filter="{key}" aria-pressed="false">{nice(t(grp["short"]))}</button>')
        rows = []
        for x in (i for i in items if i["group"] == key):
            q, a = t(x["q"]), t(x["a"])
            text = fold(" ".join([q, plain(a), t(grp["title"])]))
            rows.append(f"""<details class="faq" id="{faq_anchor(ctx, x)}" data-text="{esc(text)}">
<summary><h3>{inline(ctx, q)}</h3>{icon('chevron')}</summary>
<div class="faq-a"><p>{inline(ctx, a)}</p></div>
</details>""")
            ld.append({"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": plain(a)}})
        groups.append(f"""<section class="res-group faq-group" data-group="{key}" aria-labelledby="g-{key}">
<div class="res-group-head">
<h2 id="g-{key}">{nice(t(grp['title']))}</h2>
</div>
<div class="faq-list">
{chr(10).join(rows)}
</div>
</section>""")
    body = page_head(ctx, c["head"], meta) + f"""<section class="section section-tight">
<div class="wrap">
<div class="toolbar" data-filter-root data-count-one="{esc(t(lab['count_one']))}" data-count="{esc(t(lab['count']))}">
<label class="search" for="faq-q">{icon('search')}<span class="sr-only">{nice(t(lab['search']))}</span>
<input type="search" id="faq-q" data-filter-input placeholder="{esc(t(lab['search']))}" autocomplete="off" spellcheck="false"></label>
<div class="chips" role="group" aria-label="{esc(t(lab['filter']))}">
{chr(10).join(chips)}
</div>
<p class="result-count" data-filter-count aria-live="polite"></p>
</div>
<div class="res-groups" data-filter-items>
{chr(10).join(groups)}
</div>
<p class="empty" data-filter-empty hidden>{nice(t(lab['empty']))}</p>
<p class="page-note">{inline(ctx, t(lab['footnote']))}</p>
</div>
</section>
"""
    head = json_ld({"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": ctx.lang, "url": ctx.abs(), "mainEntity": ld})
    return {"title": t(c["meta"]["title"]), "desc": t(c["meta"]["description"]), "body": body, "head": head}


# ------------------------------------------------------------------ site içi arama

def shorten(text: str, limit: int = 170) -> str:
    """Arama sonucunda görünen kısa özet: sözcük ortasından kesilmez."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(",;:.") + "\u2026"


def page_meta(ctx: Ctx, key: str) -> tuple[str, str]:
    """Bir sayfanın adı ve kısa açıklaması (arama dizini ve sayfa listesi için)."""
    if key == "home":
        return ctx.t(ctx.ui["nav"]["home"]), ctx.t(ctx.site["description"])
    c = ctx.content
    meta = (c[key] if key in c else c["tools"][key])["meta"]
    return ctx.t(meta["title"]), ctx.t(meta["description"])


def search_entries(ctx: Ctx) -> list[dict]:
    """Aramanın dizini: sayfalar ve sayfaların içindeki adımlar, terimler, kaynaklar, sorular.

    Her kayıt: k (tür), t (başlık), x (özet), u (adres), isteğe bağlı a (başlıkta geçmeyen ek sözcükler).
    """
    c, t, lang = ctx.content, ctx.t, ctx.lang
    other = ctx.other
    tool_pages = {"tools"} | {x["page"] for x in c["tools"]["hub"]["tool"]}
    out: list[dict] = []

    def add(kind: str, title: str, text: str, url: str, extra: str = "") -> None:
        entry = {"k": kind, "t": plain(title), "x": shorten(plain(text)), "u": url}
        if extra:
            entry["a"] = extra
        out.append(entry)

    def ident(node: dict) -> str:
        return node["id"] if lang == "tr" else node["id_en"]

    for key in ctx.pages:
        if key != "search" and key in ctx.ui["nav"]:
            title, desc = page_meta(ctx, key)
            add("tool" if key in tool_pages else "page", title, desc, ctx.href(key), t(ctx.ui["nav"][key]))
    for st in c["guide"]["step"]:
        add("guide", t(st["title"]), t(st["text"]), ctx.href("guide", anchor=ident(st)), t(st["short"]))
    for key in ("routes", "review", "dossier", "consent", "check"):
        sec = c["ethics"][key]
        add("ethics", t(sec["title"]), t(sec["intro"]) if "intro" in sec else "", ctx.href("ethics", anchor="h-" + key))
    for st in c["ethics"]["step"]:
        add("ethics", t(st["title"]), t(st["text"]), ctx.href("ethics", anchor=ident(st)))
    for src in ("journey", "masters"):
        for st in c[src]["stage"]:
            add(src, t(st["title"]), t(st["text"]), ctx.href(src, anchor=ident(st)))
    for term in c["glossary"]["term"]:
        extra = " ".join([term_label(term, other), *term.get("aka_tr", []), *term.get("aka_en", [])])
        add("glossary", term_label(term, lang), term["def"][lang], ctx.href("glossary", anchor=ctx.term_anchor(term["id"])), extra)
    for r in c["resources"]["resource"]:
        title = t(r["title"])
        add("resources", title, t(r["note"]), ctx.href("resources") + "?q=" + quote(title), r.get("org", ""))
    for x in c["tools"]["reporting"]["item"]:
        add("reporting", x["name"], t(x["text"]), ctx.href("reporting") + "?q=" + quote(x["name"]), x["full"])
    for x in c["faq"]["item"]:
        add("faq", t(x["q"]), t(x["a"]), ctx.href("faq", anchor=faq_anchor(ctx, x)))
    for d in c["competency"]["domain"]:
        add("competency", d[lang], t(d["text"]), ctx.href("competency", anchor=domain_anchor(ctx, d)), d[other])
    for person in c["program"]["person"]:
        add("program", person["name"], t(person["unit"]), ctx.href("program", anchor="h-people"))
    for hook in SEARCH_HOOKS:
        hook(ctx, add)
    return out


def page_search(ctx: Ctx) -> dict:
    c, t, ui = ctx.content["search"], ctx.t, ctx.ui
    lab = c["labels"]
    entries = search_entries(ctx)
    kinds = {"page": t(lab["kind_page"]), "tool": t(lab["kind_tool"])}
    for e in entries:
        if e["k"] not in kinds:
            kinds[e["k"]] = t(ui["nav"][e["k"]])
    texts = {"count": t(lab["count"]), "count_one": t(lab["count_one"]), "more": t(lab["more"]), "none": t(lab["none"]), "kinds": kinds}

    def column(heading: str, keys) -> str:
        lis = []
        for key in keys:
            desc = t(ui["nav_desc"][key]) if key in ui["nav_desc"] else shorten(page_meta(ctx, key)[1], 90)
            lis.append(f'<li><a href="{ctx.href(key)}"><span class="map-title">{nice(t(ui["nav"][key]))}</span>'
                       f'<span class="map-text">{nice(desc)}</span></a></li>')
        return f'<div class="map-col">\n<h3 class="mini-head">{esc(heading)}</h3>\n<ul>{"".join(lis)}</ul>\n</div>'

    cols = [column(t(ui["footer"]["site_heading"]), ["home"] + [e for e in NAV if isinstance(e, str)])]
    cols += [column(t(ui["nav_group"][e[0]]), e[1]) for e in NAV if not isinstance(e, str)]
    body = page_head(ctx, c["head"]) + f"""<section class="section section-tight" aria-labelledby="h-search">
<div class="wrap">
<noscript><p class="callout">{nice(t(lab['noscript']))}</p></noscript>
<div class="site-search" data-search>
{json_block(texts, 'data-search-text')}
{json_block(entries, 'data-search-index')}
<form class="search-form" role="search" action="{ctx.href('search')}" method="get">
<label class="search search-lg" for="site-q">{icon('search')}<span class="sr-only">{nice(t(lab['search']))}</span>
<input type="search" id="site-q" name="q" data-search-input placeholder="{esc(t(lab['placeholder']))}" autocomplete="off" spellcheck="false" enterkeyhint="search"></label>
</form>
<p class="result-count" data-search-count aria-live="polite"></p>
<h2 class="sr-only" id="h-search">{nice(t(lab['results']))}</h2>
<ol class="search-results" data-search-results aria-labelledby="h-search"></ol>
</div>
</div>
</section>

<section class="section" aria-labelledby="h-all" data-search-all>
<div class="wrap">
<div class="section-head">
<h2 id="h-all">{nice(t(lab['all_title']))}</h2>
<p>{inline(ctx, t(lab['all_intro']))}</p>
</div>
<div class="map">
{chr(10).join(cols)}
</div>
</div>
</section>
"""
    return {"title": t(c["meta"]["title"]), "desc": t(c["meta"]["description"]), "body": body, "scripts": TOOL_SCRIPTS}


PAGE_FUNCS.update({
    "competency": page_competency,
    "faq": page_faq,
    "search": page_search,
    "tools": page_tools,
    "samplesize": page_samplesize,
    "route": page_route,
    "reporting": page_reporting,
    "stattest": page_stattest,
    "plan": page_plan,
    "checklist": page_checklist,
})
