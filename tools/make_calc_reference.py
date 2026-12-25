#!/usr/bin/env python3
"""Örneklem büyüklüğü hesaplayıcısı için başvuru değerlerini üretir: tools/calc_reference.json

    pip install scipy mpmath
    python3 tools/make_calc_reference.py

Yalnızca hesap çekirdeği (src/assets/js/calc.js) değiştiğinde ya da sınama ızgarası
genişletilmek istendiğinde gerekir. tools/test_calc.mjs, tarayıcıda çalışan kodun
sonuçlarını bu dosyayla karşılaştırır.

Değerlerin kaynağı
  t testinin gücü merkezî olmayan t dağılımından (scipy.stats.nct), kritik değerler
  scipy.stats.t.ppf işlevinden gelir.

Denetim
  scipy.stats.nct kimi noktalarda (olasılığı sıfıra çok yakın olan alt kuyrukta) sayı
  olmayan bir sonuç (NaN) döndürür. O noktalarda değer, dağılımın tanımından 30 basamak
  duyarlıklı sayısal integralle (mpmath) hesaplanır. Ayrıca ret olasılığı ızgarasının
  uç noktalarının tümünde ve öbür noktaların dörtte birinde SciPy'nin sonucu bu integralle
  karşılaştırılır; fark 1e-12'yi aşarsa dosya yazılmaz.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import mpmath as mp
import scipy
from scipy import special, stats

OUT = Path(__file__).resolve().parent / "calc_reference.json"
FALLBACKS = 0  # SciPy'nin sonuç veremediği, integrale başvurulan nokta sayısı
mp.mp.dps = 30


def reject_scipy(tc: float, df: float, ncp: float, two: bool) -> float:
    """Ret olasılığı: merkezî olmayan t dağılımının kritik değerin dışında kalan alanı."""
    p = stats.nct.sf(tc, df, ncp)
    if two:
        p += stats.nct.cdf(-tc, df, ncp)
    return float(p)


def chi_cdf(x, df: int):
    """Ki dağılımının (ki-karenin karekökü) dağılım işlevi; tam sayı df için kapalı biçim, mpmath sayılarıyla."""
    if x <= 0:
        return mp.mpf(0)
    y = x * x / 2
    if df % 2 == 0:
        return 1 - mp.exp(-y) * mp.fsum(y ** k / mp.factorial(k) for k in range(df // 2))
    half = mp.mpf(1) / 2
    return mp.erf(mp.sqrt(y)) - mp.exp(-y) * mp.fsum(y ** (k + half) / mp.gamma(k + 3 * half) for k in range((df - 1) // 2))


def reject_exact(tc: float, df: int, ncp: float, two: bool) -> float:
    """Aynı olasılık, tanımdan, 30 basamak duyarlıkla: T = (Z + ncp) / S, S = sqrt(ki-kare(df) / df).

    Kritik değer büyükken Z üzerinden, değilse S üzerinden integral alınır; ikisi de aynı olasılığı verir.
    """
    tc_, ncp_ = mp.mpf(tc), mp.mpf(ncp)
    if tc * tc > df:
        root = mp.sqrt(df)

        def over_z(z):
            return mp.npdf(z) * chi_cdf(root * abs(z + ncp_) / tc_, df)

        cut = min(mp.mpf(14), max(mp.mpf(-14), -ncp_))
        total = mp.quad(over_z, mp.linspace(cut, 14, 8)) if cut < 14 else mp.mpf(0)
        if two and cut > -14:
            total += mp.quad(over_z, mp.linspace(-14, cut, 8))
        return float(total)
    half_df = mp.mpf(df) / 2
    logc = mp.log(2) + half_df * mp.log(half_df) - mp.loggamma(half_df)

    def over_s(s):
        if s <= 0:
            return mp.mpf(0)
        p = mp.ncdf(ncp_ - tc_ * s)
        if two:
            p += mp.ncdf(-tc_ * s - ncp_)
        return p * mp.exp(logc + (df - 1) * mp.log(s) - df * s * s / 2)

    sd = 1 / mp.sqrt(2 * df)
    lo, hi = max(mp.mpf(0), 1 - 14 * sd), 1 + 14 * sd
    return float(mp.quad(over_s, mp.linspace(lo, hi, 15)))


def reject(tc: float, df: float, ncp: float, two: bool) -> float:
    global FALLBACKS
    p = reject_scipy(tc, df, ncp, two)
    if math.isnan(p):
        FALLBACKS += 1
        p = reject_exact(tc, df, ncp, two)
    if not 0 <= p <= 1 + 1e-12:
        raise ArithmeticError(f"olasılık aralık dışında: {p} (tc={tc}, df={df}, ncp={ncp})")
    return p


def tcrit(alpha: float, df: float, two: bool) -> float:
    return float(stats.t.ppf(1 - alpha / (2 if two else 1), df))


def power_two(d: float, n1: int, n2: int, alpha: float, two: bool) -> float:
    df = n1 + n2 - 2
    return reject(tcrit(alpha, df, two), df, d * math.sqrt(n1 * n2 / (n1 + n2)), two)


def power_paired(d: float, n: int, alpha: float, two: bool) -> float:
    return reject(tcrit(alpha, n - 1, two), n - 1, d * math.sqrt(n), two)


def n2_of(n1: int, ratio: float) -> int:
    return max(2, math.ceil(ratio * n1 - 1e-9))


def smallest(power_at, target: float, approx: float) -> int:
    """Gücü hedefe ulaştıran en küçük n. Aramaya normal yaklaşımın verdiği değerin biraz altından başlar."""
    n = max(2, math.floor(approx) - 3)
    while n > 2 and power_at(n) >= target:
        n -= 1
    while power_at(n) < target:
        n += 1
    return n


def z(p: float) -> float:
    return float(stats.norm.ppf(p))


def main() -> None:
    ref: dict = {"meta": {"scipy": scipy.__version__,
                          "note": "tools/make_calc_reference.py ile üretilir; elle değiştirmeyin."}}
    ref["pnorm"] = [[x, float(stats.norm.cdf(x))] for x in
                    (-8, -6, -4.5, -3, -2.5758, -1.96, -1.2816, -0.8416, -0.25, 0, 0.1, 0.6745, 1, 1.6449, 2.3263, 3.5, 5, 7)]
    ref["qnorm"] = [[p, float(stats.norm.ppf(p))] for p in
                    (1e-10, 1e-6, 0.0005, 0.001, 0.005, 0.01, 0.02, 0.025, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.8, 0.85,
                     0.9, 0.95, 0.975, 0.99, 0.995, 0.999, 0.9995, 1 - 1e-6)]
    ref["lgamma"] = [[z, float(special.gammaln(z))] for z in
                     (0.5, 1, 1.5, 2, 2.5, 3.7, 5, 10, 25.5, 50, 100, 500.5, 1000, 5000, 20000)]

    dfs = (1, 2, 3, 4, 5, 8, 10, 15, 20, 30, 62, 126, 500, 2000, 20000)
    ref["tcrit"] = [[a, df, int(two), tcrit(a, df, two)]
                    for a in (0.01, 0.025, 0.05, 0.1) for df in dfs for two in (True, False)]
    grid = [(tc, df, ncp, two)
            for df in (1, 2, 5, 10, 30, 126, 1000, 20000)
            for tc in (1.0, 1.98, 2.6, 4.0)
            for ncp in (0.0, 0.5, 1.5, 2.8, 3.6, 5.0)
            for two in (True, False)]
    # Uç durumlar: çok küçük serbestlik derecesi ve çok küçük alfa (kritik değer çok büyük)
    first_extreme = len(grid)
    grid += [(tcrit(a, df, two), df, ncp, two)
             for df in (1, 2, 3, 4, 7, 12, 25)
             for a in (0.05, 0.01, 0.001, 0.0001)
             for ncp in (0.0, 1.0, 3.0, 4.2426, 8.0, 15.0)
             for two in (True, False)]
    ref["treject"] = [[tc, df, ncp, int(two), reject(tc, df, ncp, two)] for tc, df, ncp, two in grid]
    # İki bağımsız yol (SciPy'nin dağılım işlevi ve tanımdan 30 basamaklı integral) birbirini tutmalı
    extreme = grid[first_extreme:]
    sample = extreme + grid[:first_extreme:4]
    gaps = [(abs(reject_scipy(*point) - reject_exact(*point)), point)
            for point in sample if not math.isnan(reject_scipy(*point))]
    gap, where = max(gaps)
    if gap > 1e-12:
        raise ArithmeticError(f"dağılım işlevi ile integral arasındaki fark büyük: {gap} {where}")
    ref["meta"]["integral_checked"] = len(gaps)
    ref["meta"]["integral_gap"] = gap

    ds = (0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0, 1.25, 1.5, 2.0, 3.0)
    alphas = (0.01, 0.05, 0.1)
    powers = (0.8, 0.9, 0.95)
    two_means = []
    for d in ds:
        for a in alphas:
            for pw in powers:
                for ratio in (1, 2, 0.5, 1.5):
                    for two in (True, False):
                        za = z(1 - a / (2 if two else 1))
                        approx = (1 + 1 / ratio) * (za + z(pw)) ** 2 / d ** 2
                        n1 = smallest(lambda n: power_two(d, n, n2_of(n, ratio), a, two), pw, approx)
                        two_means.append([d, a, pw, ratio, int(two), n1, n2_of(n1, ratio)])
    ref["twoMeans"] = two_means
    paired = []
    for d in ds:
        for a in alphas:
            for pw in powers:
                for two in (True, False):
                    za = z(1 - a / (2 if two else 1))
                    approx = (za + z(pw)) ** 2 / d ** 2
                    paired.append([d, a, pw, int(two), smallest(lambda n: power_paired(d, n, a, two), pw, approx)])
    ref["paired"] = paired

    # Oranlar: formüller burada, tarayıcıdaki koddan bağımsız olarak yeniden yazılmıştır.
    two_prop = []
    for p1, p2 in ((0.5, 0.75), (0.2, 0.3), (0.1, 0.05), (0.85, 0.9), (0.02, 0.04), (0.6, 0.4), (0.3, 0.31)):
        for a in alphas:
            for pw in powers:
                for ratio in (1, 2, 0.5):
                    for two in (True, False):
                        za, zb = z(1 - a / (2 if two else 1)), z(pw)
                        pbar = (p1 + ratio * p2) / (1 + ratio)
                        null_sd = math.sqrt((1 + 1 / ratio) * pbar * (1 - pbar))
                        alt_sd = math.sqrt(p1 * (1 - p1) + p2 * (1 - p2) / ratio)
                        two_prop.append([p1, p2, a, pw, ratio, int(two), ((za * null_sd + zb * alt_sd) / (p1 - p2)) ** 2])
    ref["twoProportions"] = two_prop
    one_prop = []
    for prev in (0.5, 0.2, 0.05, 0.9, 0.013):
        for d in (0.05, 0.03, 0.01, 0.1):
            for conf in (0.9, 0.95, 0.99):
                for population in (0, 200, 1000, 25000):
                    zc = z(1 - (1 - conf) / 2)
                    n0 = zc * zc * prev * (1 - prev) / (d * d)
                    one_prop.append([prev, d, conf, population, n0, n0 / (1 + (n0 - 1) / population) if population else 0])
    ref["oneProportion"] = one_prop
    ref["meta"]["integral_fallbacks"] = FALLBACKS

    OUT.write_text(json.dumps(ref, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")
    print(f"{OUT.name}: {len(two_means)} iki ortalama, {len(paired)} eşleştirilmiş, "
          f"{len(ref['tcrit'])} kritik değer, {len(ref['treject'])} ret olasılığı; "
          f"integrale başvurulan nokta: {FALLBACKS}; {ref['meta']['integral_checked']} noktada SciPy ile integral "
          f"arasındaki en büyük fark: {ref['meta']['integral_gap']:.1e}")


if __name__ == "__main__":
    main()
