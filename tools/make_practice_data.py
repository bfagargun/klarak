#!/usr/bin/env python3
"""Uygulama dosyasındaki kurgusal KURGU-1 araştırmasının veri kümesini üretir.

    python3 tools/make_practice_data.py

İki dosya yazar (src/assets/data/):
    kurgu-1-ham.csv      veri girişinden çıktığı haliyle: içinde bilerek bırakılmış veri sorunları vardır
    kurgu-1-kilitli.csv  sorgular kapatıldıktan sonra kilitlenen veri tabanı: analiz bu dosyayla yapılır

Veri GERÇEK DEĞİLDİR. Hiçbir kişiye ait değildir; aşağıdaki modelden, sabit bir tohumla ve
yalnızca Python standart kitaplığıyla üretilir. Aynı Python sürümünde yeniden çalıştırıldığında
aynı dosyaları verir; dosyalar depoya da konmuştur, site üretilirken yeniden üretilmez.

Model (özet):
    gerçek sistolik düzey      mu ~ N(147, 6,5)
    her ziyaretteki ölçüm      mu + ziyaret etkisi + N(0, 5,5); tam sayıya yuvarlanır
    uygunluk                   başlangıç sistolik 140-159, diyastolik 100'ün altında (ölçüte uymayan yeniden çekilir)
    plasebo kolunda ziyaret etkisi   4. hafta -2,0; 8. hafta -2,5 mmHg
    Ürün K kolunda ek etki           4. hafta -4,0; 8. hafta -5,5 mmHg (kişiden kişiye değişir)
Sonra araştırmadan ayrılanlar, advers olaylar, protokol sapmaları ve ham dosyadaki veri sorunları eklenir.
Sayfadaki sorgu kaydı (content/practice_stages.toml) bu sorunları tek tek anlatır; site üretilirken
iki dosya karşılaştırılır ve sorgu kaydıyla uyuşmazsa üretim durur.
"""
from __future__ import annotations

import csv
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "assets" / "data"

SEED = 20270813
CENTRES = {1: 60, 2: 48, 3: 36}          # merkez -> randomize edilen gönüllü sayısı (4'ün katı)
START_DAY = {1: 1, 2: 12, 3: 30}         # merkezin ilk gönüllüyü aldığı araştırma günü
MEAN_GAP = {1: 3.4, 2: 4.3, 3: 5.4}      # iki gönüllü arasındaki ortalama gün
ACTIVE, PLACEBO = "B", "A"               # körlük anahtarı: B = Ürün K, A = plasebo
COLUMNS = ["id", "centre", "arm", "age", "sex", "rand_day", "sbp_0", "dbp_0", "sbp_4", "sbp_8", "dbp_8",
           "day_8", "completed", "reason", "adherence", "ae_n", "dizzy", "sae"]


def clipped(rng: random.Random, mu: float, sigma: float, lo: float, hi: float) -> float:
    while True:
        v = rng.gauss(mu, sigma)
        if lo <= v <= hi:
            return v


def generate(seed: int = SEED) -> tuple[list[dict], list[dict], dict]:
    """(kilitli satırlar, ham satırlar, özel durumların kimlikleri) döndürür."""
    rng = random.Random(seed)
    rows: list[dict] = []
    for centre, n in CENTRES.items():
        day = START_DAY[centre]
        arms: list[str] = []
        for _ in range(n // 4):                       # dörtlü bloklar, merkeze göre tabakalı
            block = [ACTIVE, ACTIVE, PLACEBO, PLACEBO]
            rng.shuffle(block)
            arms += block
        for k in range(n):
            if k:
                day += max(1, round(rng.expovariate(1.0 / MEAN_GAP[centre])))
            arm = arms[k]
            while True:                                # uygunluk ölçütlerini sağlayan bir gönüllü
                mu = rng.gauss(147.0, 6.5)
                sbp0 = round(mu + rng.gauss(0.0, 5.5))
                dbp0 = round(91.0 + 0.35 * (sbp0 - 149.0) + rng.gauss(0.0, 5.0))
                if 140 <= sbp0 <= 159 and 78 <= dbp0 <= 99:
                    break
            resp = max(0.0, rng.gauss(1.0, 0.5)) if arm == ACTIVE else 0.0
            sbp4 = round(mu - 2.0 - 4.0 * resp + rng.gauss(0.0, 5.5))
            sbp8 = round(mu - 2.5 - 5.5 * resp + rng.gauss(0.0, 5.5))
            dbp8 = round(dbp0 + 0.45 * (sbp8 - sbp0) + rng.gauss(0.0, 4.0))
            adherence = min(100, round(100 - abs(rng.gauss(0.0, 6.0))))
            rows.append({
                "id": f"{centre}-{k + 1:03d}", "centre": centre, "arm": arm,
                "age": round(clipped(rng, 51.0, 9.5, 18, 65)), "sex": "F" if rng.random() < 0.46 else "M",
                "rand_day": day, "sbp_0": sbp0, "dbp_0": dbp0, "sbp_4": sbp4, "sbp_8": sbp8, "dbp_8": dbp8,
                "day_8": day + 56 + rng.randint(-3, 3), "completed": 1, "reason": "",
                "adherence": adherence, "ae_n": 0, "dizzy": 0, "sae": 0,
            })

    by_arm = {a: [r for r in rows if r["arm"] == a] for a in (PLACEBO, ACTIVE)}
    special: dict[str, object] = {}
    taken: set[str] = set()

    def pick(pool: list[dict], count: int) -> list[dict]:
        free = [r for r in pool if r["id"] not in taken]
        chosen = rng.sample(free, count)
        taken.update(r["id"] for r in chosen)
        return chosen

    def leave(r: dict, reason: str, before_week4: bool) -> None:
        r.update(completed=0, reason=reason, sbp_8="", dbp_8="", day_8="")
        r["adherence"] = min(r["adherence"], rng.randint(58, 92))
        if before_week4:                             # başlangıçtan sonra hiç gelmedi: ölçüm ve tablet sayımı yok
            r["sbp_4"] = ""
            r["adherence"] = ""

    # Advers olaylar: en az bir olay bildirenler ve baş dönmesi bildirenler (kollara göre sabit sayılar)
    for arm, n_any, n_dizzy in ((PLACEBO, 16, 3), (ACTIVE, 23, 9)):
        with_ae = rng.sample(by_arm[arm], n_any)
        for r in with_ae:
            r["ae_n"] = 1 + (rng.random() < 0.3) + (rng.random() < 0.08)
        for r in rng.sample(with_ae, n_dizzy):
            r["dizzy"] = 1

    # Kurtarma ölçütü (sistolik 180 mmHg ve üzeri): 4. haftada en yüksek değerler
    rescue = []
    for arm, count, values in ((PLACEBO, 3, (186, 183, 181)), (ACTIVE, 1, (180,))):
        top = sorted(by_arm[arm], key=lambda r: (-r["sbp_4"], r["id"]))[:count]
        for r, v in zip(top, values):
            r["sbp_4"] = v
            leave(r, "rescue", before_week4=False)
            taken.add(r["id"])
            rescue.append(r["id"])
    special["rescue"] = rescue

    # Advers olay nedeniyle ayrılanlar: Ürün K kolunda baş dönmesi olan iki gönüllü, plaseboda bir gönüllü
    dizzy_active = [r for r in by_arm[ACTIVE] if r["dizzy"] and r["id"] not in taken]
    syncope, dizzy_stop = sorted(dizzy_active, key=lambda r: r["id"])[:2]
    syncope["sae"] = 1
    syncope["ae_n"] = max(2, syncope["ae_n"])
    leave(syncope, "ae", before_week4=False)
    leave(dizzy_stop, "ae", before_week4=True)
    taken.update((syncope["id"], dizzy_stop["id"]))
    placebo_ae = sorted((r for r in by_arm[PLACEBO] if r["ae_n"] and not r["dizzy"] and r["id"] not in taken),
                        key=lambda r: r["id"])
    headache = placebo_ae[0]
    leave(headache, "ae", before_week4=False)
    taken.add(headache["id"])
    appendix = placebo_ae[-1]                      # hastaneye yatış: ciddi ama ürünle ilişkisiz; araştırmayı tamamlar
    appendix["sae"] = 1
    taken.add(appendix["id"])
    special.update(syncope=syncope["id"], dizzy_stop=dizzy_stop["id"], headache=headache["id"], appendix=appendix["id"])

    # Oluru geri çekenler ve takipten çıkanlar
    consent, lost = [], []
    for arm, n_consent, n_lost in ((PLACEBO, 2, 2), (ACTIVE, 2, 1)):
        for i, r in enumerate(pick(by_arm[arm], n_consent)):
            leave(r, "consent", before_week4=(i == 0))
            consent.append(r["id"])
        for i, r in enumerate(pick(by_arm[arm], n_lost)):
            leave(r, "lost", before_week4=(i == 0))
            lost.append(r["id"])
    special.update(consent=sorted(consent), lost=sorted(lost))

    completers = [r for r in rows if r["completed"] and r["id"] not in taken]

    # Protokol sapmaları (gerçek durumlar; kilitli dosyada da kalır)
    elig = pick([r for r in completers if r["centre"] == 2 and 140 <= r["sbp_0"] <= 143], 1)[0]
    shift = 138 - elig["sbp_0"]
    elig["sbp_0"] = 138                              # 140'ın altında olduğu halde randomize edilmiş
    window = pick([r for r in completers if r["centre"] == 3], 1)[0]
    window["day_8"] = window["rand_day"] + 71        # ziyaret penceresi 56 +/- 7 gün
    low = pick(completers, 5)                        # tablet sayımına göre uyuncu yüzde 80'in altında olanlar
    for r, v in zip(low, (62, 68, 71, 74, 77)):
        r["adherence"] = v
    special.update(eligibility=elig["id"], eligibility_shift=shift, window=window["id"],
                   low_adherence=sorted(r["id"] for r in low))

    for r in rows:                                   # protokole uygun küme: kör veri gözden geçirme toplantısında belirlenir
        in_window = r["completed"] and abs(r["day_8"] - r["rand_day"] - 56) <= 7
        r["pp"] = int(bool(r["completed"] and in_window and r["adherence"] >= 80 and r["sbp_0"] >= 140))

    # Ham dosyadaki veri sorunları (sorgularla düzeltilir; kilitli dosyada yoktur)
    raw = [dict(r) for r in rows]
    for r in raw:
        del r["pp"]
    index = {r["id"]: r for r in raw}
    plain = [r for r in completers if r["id"] not in taken]

    def one(centre: int, cond=lambda r: True) -> dict:
        r = pick([x for x in plain if x["centre"] == centre and cond(x)], 1)[0]
        return index[r["id"]]

    q_range = one(1, lambda r: 100 <= r["sbp_8"] <= 199 and str(r["sbp_8"])[1] in "345")
    q_range_true = q_range["sbp_8"]
    s = str(q_range_true)
    q_range["sbp_8"] = int(s[1] + s[0] + s[2])       # ilk iki rakam yer değiştirmiş (ör. 133 yerine 313)
    q_swap = one(2)
    q_swap["sbp_0"], q_swap["dbp_0"] = q_swap["dbp_0"], q_swap["sbp_0"]   # sistolik ile diyastolik yer değiştirmiş
    q_day = one(3, lambda r: r["day_8"] >= 100)
    q_day_true = q_day["day_8"]
    q_day["day_8"] = int(str(q_day_true)[1:])        # baştaki rakam yazılmamış (ör. 137 yerine 37)
    q_age = one(1)
    q_age_true = q_age["age"]
    q_age["age"] = ""                                # boş bırakılmış
    q_sex = one(2, lambda r: r["sex"] == "F")
    q_sex["sex"] = "K"                               # kod listesinde olmayan değer (Türkçe "kadın")
    q_status = index[special["lost"][0]]
    q_status["completed"] = 1                        # 8. hafta verisi yokken "tamamladı" işaretlenmiş
    q_dup = one(3)
    raw.insert(raw.index(q_dup) + 1, dict(q_dup))    # aynı kayıt iki kez girilmiş
    special.update(q_range=q_range["id"], q_range_true=q_range_true, q_range_raw=q_range["sbp_8"],
                   q_swap=q_swap["id"], q_day=q_day["id"], q_day_true=q_day_true, q_day_raw=q_day["day_8"],
                   q_age=q_age["id"], q_age_true=q_age_true, q_sex=q_sex["id"], q_status=q_status["id"],
                   q_dup=q_dup["id"])
    return rows, raw, special


def write(path: Path, rows: list[dict], columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(columns)
        for r in rows:
            w.writerow([r[c] for c in columns])


def main() -> int:
    locked, raw, special = generate()
    write(OUT / "kurgu-1-kilitli.csv", locked, COLUMNS + ["pp"])
    write(OUT / "kurgu-1-ham.csv", raw, COLUMNS)
    print(f"kurgu-1-kilitli.csv: {len(locked)} satır; kurgu-1-ham.csv: {len(raw)} satır")
    for key, value in special.items():
        print(f"  {key}: {value}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
