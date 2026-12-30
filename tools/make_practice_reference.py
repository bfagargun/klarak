#!/usr/bin/env python3
"""Uygulama dosyası sınaması için başvuru değerlerini üretir: tools/practice_reference.json

    pip install numpy scipy
    python3 tools/make_practice_reference.py

Yalnızca veri dosyası (src/assets/data/kurgu-1-kilitli.csv) ya da hesaplar (src/stats.py,
src/practicecalc.py) değiştiğinde gerekir. tools/test_practice.py, sitenin kendi kodunun
sonuçlarını bu dosyayla karşılaştırır.

Bu betik sitenin kodunu (src/) içe aktarmaz: veri dosyasını kendisi okur, aynı analizleri
NumPy ve SciPy ile bağımsız olarak yeniden kurar. İki yol aynı sonucu veriyorsa sayfadaki
sayılara güvenilir.

Değerlerin kaynağı
  t ve normal dağılım : scipy.stats.t, scipy.stats.norm
  ANCOVA              : numpy.linalg.lstsq (sonuç ~ kol + başlangıç değeri + merkez)
  t testi             : scipy.stats.ttest_ind (eşit varyans)
  oran farkı          : Wald aralığı, scipy.stats.norm.ppf ile
  durdurma sınırları  : iki değişkenli normal dağılımın olasılığı, scipy.integrate.quad ile
                        tek boyutlu integral olarak; sınırlar scipy.optimize.brentq ile çözülür
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np
import scipy
from scipy import integrate, optimize, stats

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "src" / "assets" / "data" / "kurgu-1-kilitli.csv"
OUT = ROOT / "tools" / "practice_reference.json"
ACTIVE = "B"


def num(value: str):
    return int(value) if value != "" else None


def load() -> list[dict]:
    with DATA.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        for key in ("centre", "rand_day", "sbp_0", "dbp_0", "sbp_4", "sbp_8", "dbp_8", "day_8", "pp"):
            r[key] = num(r[key])
    return rows


def ancova(rows: list[dict], outcome: str, baseline: str = "sbp_0") -> dict:
    """Sonuç ~ kol + başlangıç değeri + merkez; kol katsayısı Ürün K eksi plasebo."""
    x = np.array([[1.0, 1.0 if r["arm"] == ACTIVE else 0.0, float(r[baseline]),
                   1.0 if r["centre"] == 2 else 0.0, 1.0 if r["centre"] == 3 else 0.0] for r in rows])
    y = np.array([float(r[outcome]) for r in rows])
    coef, *_ = np.linalg.lstsq(x, y, rcond=None)
    resid = y - x @ coef
    df = len(y) - x.shape[1]
    cov = (resid @ resid / df) * np.linalg.inv(x.T @ x)
    se = math.sqrt(cov[1, 1])
    crit = stats.t.ppf(0.975, df)
    t_value = coef[1] / se
    return {"n": len(y), "df": df, "est": float(coef[1]), "se": se, "t": float(t_value),
            "lo": float(coef[1] - crit * se), "hi": float(coef[1] + crit * se),
            "p": float(2.0 * stats.t.sf(abs(t_value), df)), "coef": [float(c) for c in coef],
            "se_all": [float(math.sqrt(cov[i, i])) for i in range(x.shape[1])]}


def risk_difference(a: int, n1: int, b: int, n2: int) -> dict:
    p1, p2 = a / n1, b / n2
    se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    z = stats.norm.ppf(0.975)
    return {"a": a, "n1": n1, "b": b, "n2": n2, "est": p1 - p2, "lo": p1 - p2 - z * se, "hi": p1 - p2 + z * se}


def stay_inside(c1: float, c2: float, t: float) -> float:
    """İki bakışta da sınırın içinde kalma olasılığı: P(|Z1| < c1, |Z2| < c2), corr(Z1, Z2) = sqrt(t)."""
    rho, rest = math.sqrt(t), math.sqrt(1.0 - t)

    def inner(z: float) -> float:
        return stats.norm.pdf(z) * (stats.norm.cdf((c2 - rho * z) / rest) - stats.norm.cdf((-c2 - rho * z) / rest))

    value, _ = integrate.quad(inner, -c1, c1, epsabs=1e-13, epsrel=1e-13, limit=200)
    return value


def sequential(alpha: float = 0.05, t: float = 0.5) -> dict:
    pocock = optimize.brentq(lambda c: 1.0 - stay_inside(c, c, t) - alpha, 1.5, 4.0, xtol=1e-12)
    obf = optimize.brentq(lambda c: 1.0 - stay_inside(c / math.sqrt(t), c, t) - alpha, 1.5, 4.0, xtol=1e-12)
    fixed = stats.norm.ppf(1.0 - alpha / 2.0)
    return {"alpha": alpha, "t": t, "fixed": fixed, "pocock": pocock, "obf_first": obf / math.sqrt(t), "obf_final": obf,
            "naive_alpha": 1.0 - stay_inside(fixed, fixed, t)}


def main() -> None:
    rows = load()
    complete = [r for r in rows if r["sbp_8"] is not None]
    dfs = [1, 2, 3, 5, 10, 20, 30, 60, 125, 130, 1000]
    ref: dict = {
        "_source": f"numpy {np.__version__}, scipy {scipy.__version__}",
        "t_sf": [[t, df, float(stats.t.sf(t, df))] for t in (0.1, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 6.0) for df in dfs],
        "t_ppf": [[p, df, float(stats.t.ppf(p, df))] for p in (0.9, 0.95, 0.975, 0.99, 0.995, 0.9995) for df in dfs],
        "norm_ppf": [[p, float(stats.norm.ppf(p))] for p in (0.9, 0.95, 0.975, 0.995)],
        "norm_cdf": [[z, float(stats.norm.cdf(z))] for z in (-3.5, -1.959964, -0.5, 0.0, 0.25, 1.0, 2.178, 2.797, 4.0)],
    }

    # Birincil analiz ve öteki ANCOVA modelleri
    primary = ancova(complete, "sbp_8")
    ref["ols"] = {"n": primary["n"], "df": primary["df"], "coef": primary["coef"], "se": primary["se_all"],
                  "lo": primary["lo"], "hi": primary["hi"], "p": primary["p"]}
    keep = ("n", "df", "est", "se", "t", "lo", "hi", "p")
    last = [dict(r, sbp_last=r["sbp_8"] if r["sbp_8"] is not None else r["sbp_4"]) for r in rows
            if r["sbp_8"] is not None or r["sbp_4"] is not None]
    bocf = [dict(r, sbp_8=r["sbp_8"] if r["sbp_8"] is not None else r["sbp_0"]) for r in rows]
    half = sorted(rows, key=lambda r: (r["rand_day"], r["id"]))[:len(rows) // 2]
    ready = max(r["day_8"] for r in half if r["day_8"] is not None)
    models = {
        "per_protocol": ancova([r for r in rows if r["pp"]], "sbp_8"),
        "last_on": ancova(last, "sbp_last"),
        "bocf": ancova(bocf, "sbp_8"),
        "week4": ancova([r for r in rows if r["sbp_4"] is not None], "sbp_4"),
        "dbp": ancova(complete, "dbp_8", "dbp_0"),
        "interim": ancova([r for r in half if r["sbp_8"] is not None], "sbp_8"),
    }
    ref["models"] = {name: {k: m[k] for k in keep} for name, m in models.items()}
    ref["interim"] = {"count": len(half), "ready_day": ready,
                      "randomised_by_then": sum(1 for r in rows if r["rand_day"] <= ready)}

    # Düzeltilmemiş karşılaştırma: 8. haftadaki değişim, iki bağımsız grup
    change = {arm: [r["sbp_8"] - r["sbp_0"] for r in complete if (r["arm"] == ACTIVE) == arm] for arm in (True, False)}
    tt = stats.ttest_ind(change[True], change[False], equal_var=True)
    ci = tt.confidence_interval(0.95)
    ref["ttest"] = {"diff": float(np.mean(change[True]) - np.mean(change[False])), "p": float(tt.pvalue),
                    "lo": float(ci.low), "hi": float(ci.high)}

    # Yanıt oranları: gözlenenler içinde ve bileşik stratejide (ölçümü olmayan yanıtsız sayılır)
    counts = {}
    for arm in (True, False):
        grp = [r for r in rows if (r["arm"] == ACTIVE) == arm]
        done = [r for r in grp if r["sbp_8"] is not None]
        counts[arm] = (sum(1 for r in done if r["sbp_8"] < 140), len(done), len(grp))
    ref["responder"] = risk_difference(counts[True][0], counts[True][1], counts[False][0], counts[False][1])
    ref["composite"] = risk_difference(counts[True][0], counts[True][2], counts[False][0], counts[False][2])

    ref["sequential"] = sequential()
    OUT.write_text(json.dumps(ref, indent=1) + "\n", encoding="utf-8")
    print(f"yazıldı: {OUT.relative_to(ROOT)} ({ref['_source']})")
    print("birincil analiz:", {k: round(primary[k], 4) for k in ("est", "lo", "hi", "p")}, "n", primary["n"])
    print("ara analiz:", {k: round(models['interim'][k], 4) for k in ("est", "lo", "hi", "p")}, "n", models["interim"]["n"], ref["interim"])
    print("sınırlar:", {k: round(v, 5) for k, v in ref["sequential"].items()})


if __name__ == "__main__":
    main()
