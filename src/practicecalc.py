"""KURGU-1 veri dosyasından uygulama dosyasının sayılarını hesaplar.

Site üretilirken src/assets/data/kurgu-1-kilitli.csv okunur; akış şemasındaki, çizelgelerdeki ve
metindeki bütün sayılar buradan gelir. Böylece sayfa ile indirilen dosya birbirini tutar.
"""
from __future__ import annotations

import csv
from pathlib import Path

import stats as S

DATA = Path(__file__).resolve().parent / "assets" / "data"
LOCKED = "kurgu-1-kilitli.csv"
RAW = "kurgu-1-ham.csv"
ACTIVE, PLACEBO = "B", "A"
INT_FIELDS = ("centre", "age", "rand_day", "sbp_0", "dbp_0", "sbp_4", "sbp_8", "dbp_8", "day_8",
              "completed", "adherence", "ae_n", "dizzy", "sae", "pp")
REASONS = ("rescue", "ae", "consent", "lost")
PLANNED_DAYS = 180          # protokoldeki alım planı: 144 gönüllü, 180 gün


def read_csv(name: str) -> list[dict]:
    with (DATA / name).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def typed(rows: list[dict]) -> list[dict]:
    """Sayı alanlarını tam sayıya çevirir; boş hücre None olur."""
    out = []
    for r in rows:
        row = dict(r)
        for key in INT_FIELDS:
            if key in row:
                row[key] = int(row[key]) if row[key] != "" else None
        out.append(row)
    return out


def _ancova(rows: list[dict], outcome: str, baseline: str) -> dict:
    """Sonuç ~ kol + başlangıç değeri + merkez. Kol katsayısı: Ürün K eksi plasebo."""
    x = [[1.0, 1.0 if r["arm"] == ACTIVE else 0.0, float(r[baseline]),
          1.0 if r["centre"] == 2 else 0.0, 1.0 if r["centre"] == 3 else 0.0] for r in rows]
    return S.effect(S.ols(x, [float(r[outcome]) for r in rows]), 1)


def _summary(values: list[float]) -> dict:
    return {"n": len(values), "mean": S.mean(values), "sd": S.sd(values)}


def analyse(rows: list[dict]) -> dict:
    """Kilitli veri tabanından akış, başlangıç özellikleri, etkililik ve güvenlilik sonuçları."""
    arms = {"placebo": [r for r in rows if r["arm"] == PLACEBO], "active": [r for r in rows if r["arm"] == ACTIVE]}
    res: dict = {"n": len(rows), "arms": {}}
    for name, grp in arms.items():
        done = [r for r in grp if r["sbp_8"] is not None]
        res["arms"][name] = {
            "n": len(grp),
            "completed": sum(1 for r in grp if r["completed"]),
            "analysed": len(done),
            "left": {k: sum(1 for r in grp if r["reason"] == k) for k in REASONS},
            "left_total": sum(1 for r in grp if not r["completed"]),
            "age": _summary([r["age"] for r in grp]),
            "female": sum(1 for r in grp if r["sex"] == "F"),
            "sbp_0": _summary([r["sbp_0"] for r in grp]),
            "dbp_0": _summary([r["dbp_0"] for r in grp]),
            "sbp_8": _summary([r["sbp_8"] for r in done]),
            "change": _summary([r["sbp_8"] - r["sbp_0"] for r in done]),
            "change_4": _summary([r["sbp_4"] - r["sbp_0"] for r in grp if r["sbp_4"] is not None]),
            "dbp_change": _summary([r["dbp_8"] - r["dbp_0"] for r in done]),
            "responders": sum(1 for r in done if r["sbp_8"] < 140),
            "adherence": _summary([r["adherence"] for r in grp if r["adherence"] is not None]),
            "ae_any": sum(1 for r in grp if r["ae_n"]),
            "ae_events": sum(r["ae_n"] for r in grp),
            "dizzy": sum(r["dizzy"] for r in grp),
            "sae": sum(r["sae"] for r in grp),
            "pp": sum(r["pp"] for r in grp),
        }
    complete = [r for r in rows if r["sbp_8"] is not None]
    res["primary"] = _ancova(complete, "sbp_8", "sbp_0")
    bocf = [dict(r, sbp_8=r["sbp_8"] if r["sbp_8"] is not None else r["sbp_0"]) for r in rows]
    res["bocf"] = _ancova(bocf, "sbp_8", "sbp_0")
    res["per_protocol"] = _ancova([r for r in rows if r["pp"]], "sbp_8", "sbp_0")
    res["week4"] = _ancova([r for r in rows if r["sbp_4"] is not None], "sbp_4", "sbp_0")
    res["dbp"] = _ancova(complete, "dbp_8", "dbp_0")
    # Yöntem notlarındaki örnekler: tedavi sürerken stratejisi (araya giren olaydan önceki son ölçüm)
    # ve bileşik strateji (8. hafta ölçümü olmayan herkes yanıtsız sayılır).
    last = [dict(r, sbp_last=r["sbp_8"] if r["sbp_8"] is not None else r["sbp_4"]) for r in rows
            if r["sbp_8"] is not None or r["sbp_4"] is not None]
    res["last_on"] = _ancova(last, "sbp_last", "sbp_0")
    a, p = res["arms"]["active"], res["arms"]["placebo"]
    # İki bağımsız grupta düzeltilmemiş karşılaştırma (öğrencinin t testiyle yeniden bulabileceği sonuç)
    unadj = S.ols([[1.0, 1.0 if r["arm"] == ACTIVE else 0.0] for r in complete],
                  [float(r["sbp_8"] - r["sbp_0"]) for r in complete])
    res["unadjusted"] = S.effect(unadj, 1)
    res["responder"] = S.risk_difference(a["responders"], a["analysed"], p["responders"], p["analysed"])
    res["composite"] = S.risk_difference(a["responders"], a["n"], p["responders"], p["n"])
    res["centres"] = {c: sum(1 for r in rows if r["centre"] == c) for c in sorted({r["centre"] for r in rows})}
    days = sorted(r["rand_day"] for r in rows)
    res["recruitment"] = {"days": days, "last_day": days[-1], "planned_days": PLANNED_DAYS,
                          "at_planned": sum(1 for d in days if d <= PLANNED_DAYS),
                          "by_centre": {c: sorted(r["rand_day"] for r in rows if r["centre"] == c) for c in res["centres"]}}
    return res


def interim(rows: list[dict], count: int) -> dict:
    """İlk randomize edilen `count` gönüllüyle yapılacak bir ara analiz (yöntem notundaki örnek).

    Dönen sözlük: birincil analizin sonucu, ara analiz verisinin tamamlandığı gün ve o güne dek
    randomize edilmiş gönüllü sayısı (ara analiz beklenirken alımın sürdüğünü göstermek için).
    """
    first = sorted(rows, key=lambda r: (r["rand_day"], r["id"]))[:count]
    ready = max(r["day_8"] for r in first if r["day_8"] is not None)
    return {"count": count, "primary": analyse(first)["primary"], "ready_day": ready,
            "randomised_by_then": sum(1 for r in rows if r["rand_day"] <= ready)}


def differences(raw: list[dict], locked: list[dict]) -> list[tuple[str, str, str, str]]:
    """Ham ve kilitli dosya arasındaki farklar: (kimlik, alan, ham değer, kilitli değer).

    Aynı kimlik ham dosyada birden çok kez geçiyorsa alan adı "(kayıt)" olan bir satır döner.
    """
    out = []
    by_id = {r["id"]: r for r in locked}
    seen: dict[str, int] = {}
    for r in raw:
        seen[r["id"]] = seen.get(r["id"], 0) + 1
    for rid, count in seen.items():
        if count > 1:
            out.append((rid, "(kayıt)", str(count), "1"))
    done = set()
    for r in raw:
        if r["id"] in done:
            continue
        done.add(r["id"])
        other = by_id.get(r["id"])
        if other is None:
            out.append((r["id"], "(kayıt)", "1", "0"))
            continue
        for key, value in r.items():
            if value != other[key]:
                out.append((r["id"], key, value, other[key]))
    for rid in by_id:
        if rid not in seen:
            out.append((rid, "(kayıt)", "0", "1"))
    return sorted(out)


# ---------------------------------------------------------------- denetim kuralları ve sapmalar

WINDOW = (49, 63)           # 8. hafta ziyareti: randomizasyondan 56 +/- 7 gün sonra
SBP_ELIGIBLE = (140, 159)   # başlangıç sistolik kan basıncı için uygunluk aralığı
ADHERENCE_MIN = 80          # protokole uygun küme için tablet sayımına göre en düşük uyunç


def _int(value: str):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def edit_checks(raw: list[dict]) -> list[tuple[str, str]]:
    """Beşinci aşamadaki sekiz denetim kuralını ham dosyaya uygular: (kural, gönüllü) çiftleri.

    Kuralların sözle anlatımı content/practice_5.toml içindeki çizelgededir; ikisi birlikte değiştirilir.
    """
    hits: set[tuple[str, str]] = set()
    count: dict[str, int] = {}
    for r in raw:
        count[r["id"]] = count.get(r["id"], 0) + 1
    for r in raw:
        rid = r["id"]
        if count[rid] > 1:
            hits.add(("K01", rid))
        age = _int(r["age"])
        if age is None or not 18 <= age <= 65:
            hits.add(("K02", rid))
        if r["sex"] not in ("F", "M"):
            hits.add(("K03", rid))
        for key in ("sbp_0", "sbp_4", "sbp_8"):
            v = _int(r[key])
            if v is not None and not 80 <= v <= 250:
                hits.add(("K04", rid))
        for s_key, d_key in (("sbp_0", "dbp_0"), ("sbp_8", "dbp_8")):
            s, d = _int(r[s_key]), _int(r[d_key])
            if s is not None and d is not None and s <= d:
                hits.add(("K05", rid))
        day, rand = _int(r["day_8"]), _int(r["rand_day"])
        if day is not None and not WINDOW[0] <= day - rand <= WINDOW[1]:
            hits.add(("K06", rid))
        done, has_8 = r["completed"] == "1", r["sbp_8"] != ""
        if (done and (not has_8 or r["reason"] != "")) or (not done and r["reason"] == ""):
            hits.add(("K07", rid))
        s0 = _int(r["sbp_0"])
        if s0 is None or not SBP_ELIGIBLE[0] <= s0 <= SBP_ELIGIBLE[1]:
            hits.add(("K08", rid))
    return sorted(hits)


def deviations(rows: list[dict]) -> list[dict]:
    """Kilitli dosyadaki protokol sapmaları: uygunluk, ziyaret penceresi ve uyunç (tamamlayanlarda)."""
    out = []
    for r in rows:
        if not SBP_ELIGIBLE[0] <= r["sbp_0"] <= SBP_ELIGIBLE[1]:
            out.append({"id": r["id"], "centre": r["centre"], "kind": "eligibility", "value": r["sbp_0"]})
        if r["day_8"] is not None and not WINDOW[0] <= r["day_8"] - r["rand_day"] <= WINDOW[1]:
            out.append({"id": r["id"], "centre": r["centre"], "kind": "window", "value": r["day_8"] - r["rand_day"]})
        if r["completed"] and r["adherence"] is not None and r["adherence"] < ADHERENCE_MIN:
            out.append({"id": r["id"], "centre": r["centre"], "kind": "adherence", "value": r["adherence"]})
    return sorted(out, key=lambda d: (("eligibility", "window", "adherence").index(d["kind"]), d["id"]))
