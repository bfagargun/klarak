"""Uygulama dosyasındaki sonuçları veri dosyasından hesaplayan küçük istatistik işlevleri.

Yalnızca standart kitaplık kullanılır. Böylece sayfadaki her sayı, site üretilirken
src/assets/data/ klasöründeki veri dosyasından yeniden hesaplanır; metne elle sayı yazılmaz.
İşlevler tools/test_practice.py içinde SciPy ile üretilmiş başvuru değerleriyle sınanır.
"""
from __future__ import annotations

import math


def mean(xs) -> float:
    xs = list(xs)
    return sum(xs) / len(xs)


def sd(xs) -> float:
    """Örneklem standart sapması (n - 1)."""
    xs = list(xs)
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


# ------------------------------------------------------------------ t dağılımı

def _beta_fraction(a: float, b: float, x: float) -> float:
    """Tamamlanmamış beta işlevinin sürekli kesri (Lentz yöntemi)."""
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < tiny:
        d = tiny
    d = 1.0 / d
    h = d
    for m in range(1, 400):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-15:
            break
    return h


def betainc(a: float, b: float, x: float) -> float:
    """Düzenlenmiş tamamlanmamış beta işlevi I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1.0) / (a + b + 2.0):
        return front * _beta_fraction(a, b, x) / a
    return 1.0 - front * _beta_fraction(b, a, 1.0 - x) / b


def t_sf(t: float, df: float) -> float:
    """P(T > t): t dağılımının üst kuyruğu."""
    x = df / (df + t * t)
    tail = 0.5 * betainc(df / 2.0, 0.5, x)
    return tail if t >= 0 else 1.0 - tail


def t_two_sided(t: float, df: float) -> float:
    """İki yönlü p değeri."""
    return min(1.0, 2.0 * t_sf(abs(t), df))


def t_ppf(p: float, df: float) -> float:
    """t dağılımının p. yüzdeliği (ikiye bölme yöntemiyle)."""
    if not 0.0 < p < 1.0:
        raise ValueError("p 0 ile 1 arasında olmalı")
    if p == 0.5:
        return 0.0
    if p < 0.5:
        return -t_ppf(1.0 - p, df)
    lo, hi = 0.0, 1.0
    while t_sf(hi, df) > 1.0 - p:
        hi *= 2.0
    for _ in range(200):
        mid = (lo + hi) / 2.0
        if t_sf(mid, df) > 1.0 - p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def norm_ppf(p: float) -> float:
    """Standart normal dağılımın p. yüzdeliği (ikiye bölme; yalnızca güven aralığı için)."""
    lo, hi = -10.0, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2.0
        if 0.5 * math.erfc(-mid / math.sqrt(2.0)) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


# ------------------------------------------------------------------ doğrusal model

def norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def two_look_alpha(c1: float, c2: float, t: float, steps: int = 400) -> float:
    """İki bakışlı bir tasarımda iki yönlü tip 1 hata: ara analizde |Z1| >= c1 ya da sonda |Z2| >= c2.

    t ara analizdeki bilgi oranıdır. Z2 = sqrt(t) Z1 + sqrt(1 - t) W yazılır ve ara analizde
    durmayan bölge üzerinde Simpson kuralıyla integral alınır.
    """
    root, rest = math.sqrt(t), math.sqrt(1.0 - t)
    h = 2.0 * c1 / steps
    total = 0.0
    for i in range(steps + 1):
        z = -c1 + i * h
        w = 1 if i in (0, steps) else (4 if i % 2 else 2)
        dens = math.exp(-z * z / 2.0) / math.sqrt(2.0 * math.pi)
        total += w * dens * (1.0 - norm_cdf((c2 - root * z) / rest) + norm_cdf((-c2 - root * z) / rest))
    return 2.0 * (1.0 - norm_cdf(c1)) + total * h / 3.0


def two_look_boundaries(alpha: float = 0.05, t: float = 0.5) -> dict:
    """Bir ara analizli tasarım için Pocock ve O'Brien-Fleming sınırları (|Z| için kritik değerler).

    Pocock iki bakışta aynı sınırı kullanır; O'Brien-Fleming'de ara sınır son sınırın 1/sqrt(t) katıdır.
    Bilinen değerler (alpha 0,05, t 0,5): Pocock 2,178; O'Brien-Fleming 2,797 ve 1,977.
    """
    def solve(first) -> float:
        lo, hi = 1.0, 6.0
        for _ in range(60):
            mid = (lo + hi) / 2.0
            if two_look_alpha(first(mid), mid, t) > alpha:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2.0

    def p(z: float) -> float:
        return 2.0 * (1.0 - norm_cdf(z))

    pocock = solve(lambda c: c)
    obf = solve(lambda c: c / math.sqrt(t))
    first = obf / math.sqrt(t)
    return {"t": t, "fixed": norm_ppf(1.0 - alpha / 2.0),
            "pocock": {"z": (pocock, pocock), "p": (p(pocock), p(pocock))},
            "obf": {"z": (first, obf), "p": (p(first), p(obf))}}


def _invert(a: list[list[float]]) -> list[list[float]]:
    """Küçük bir kare matrisin tersi (kısmi eksen seçimli Gauss-Jordan)."""
    n = len(a)
    m = [list(row) + [1.0 if i == j else 0.0 for j in range(n)] for i, row in enumerate(a)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[pivot][col]) < 1e-12:
            raise ValueError("matris tekil: değişkenlerden biri ötekilerin doğrusal bileşimi")
        m[col], m[pivot] = m[pivot], m[col]
        p = m[col][col]
        m[col] = [v / p for v in m[col]]
        for r in range(n):
            if r != col and m[r][col] != 0.0:
                f = m[r][col]
                m[r] = [v - f * w for v, w in zip(m[r], m[col])]
    return [row[n:] for row in m]


def ols(rows: list[list[float]], y: list[float]) -> dict:
    """En küçük kareler. rows: her gözlem için açıklayıcı değişkenler (sabit terim dahil).

    Döndürür: katsayılar (coef), standart hatalar (se), artık serbestlik derecesi (df),
    artık standart sapma (sigma).
    """
    n, k = len(rows), len(rows[0])
    xtx = [[sum(r[i] * r[j] for r in rows) for j in range(k)] for i in range(k)]
    xty = [sum(r[i] * v for r, v in zip(rows, y)) for i in range(k)]
    inv = _invert(xtx)
    coef = [sum(inv[i][j] * xty[j] for j in range(k)) for i in range(k)]
    resid = [v - sum(c * x for c, x in zip(coef, r)) for r, v in zip(rows, y)]
    df = n - k
    s2 = sum(e * e for e in resid) / df
    se = [math.sqrt(s2 * inv[i][i]) for i in range(k)]
    return {"coef": coef, "se": se, "df": df, "sigma": math.sqrt(s2), "n": n}


def effect(fit: dict, index: int, level: float = 0.95) -> dict:
    """Bir katsayının kestirimi, güven aralığı ve iki yönlü p değeri."""
    est, se, df = fit["coef"][index], fit["se"][index], fit["df"]
    crit = t_ppf(1.0 - (1.0 - level) / 2.0, df)
    t = est / se
    return {"est": est, "se": se, "df": df, "lo": est - crit * se, "hi": est + crit * se,
            "t": t, "p": t_two_sided(t, df), "n": fit["n"], "sigma": fit["sigma"]}


def mean_ci(xs, level: float = 0.95) -> tuple[float, float, float]:
    """Ortalama ve t dağılımına göre güven aralığı: (ortalama, alt uç, üst uç)."""
    xs = list(xs)
    m, half = mean(xs), t_ppf(1.0 - (1.0 - level) / 2.0, len(xs) - 1) * sd(xs) / math.sqrt(len(xs))
    return m, m - half, m + half


def risk_difference(a: int, n1: int, b: int, n2: int, level: float = 0.95) -> dict:
    """İki oran arasındaki fark (p1 - p2) ve Wald güven aralığı."""
    p1, p2 = a / n1, b / n2
    se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    z = norm_ppf(1.0 - (1.0 - level) / 2.0)
    d = p1 - p2
    return {"est": d, "lo": d - z * se, "hi": d + z * se, "p1": p1, "p2": p2}
