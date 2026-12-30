#!/usr/bin/env python3
"""Uygulama dosyasının veri kümesini ve hesaplarını sınar.

    python3 tools/test_practice.py

1. src/stats.py içindeki t ve normal dağılım, en küçük kareler ve durdurma sınırı işlevlerini, SciPy ve
   NumPy ile üretilmiş başvuru değerleriyle (tools/practice_reference.json) karşılaştırır.
2. Kilitli veri tabanının kurallara uyduğunu denetler: 144 gönüllü, kollar ve merkezler dengeli,
   değerler tanımlı aralıklarda, protokole uygun küme tanımıyla tutarlı.
3. Sayfalarda yazan bütün analizleri (birincil analiz, duyarlılık analizleri, yanıt oranları, ara analiz)
   bağımsız hesaplanmış başvuru değerleriyle karşılaştırır.
4. Yöntem notlarındaki anlatının veriyle tutarlı olduğunu denetler (ör. ara analizdeki p değeri
   O'Brien-Fleming sınırını geçmez, Pocock sınırını geçer).
5. Ham dosya ile kilitli dosya arasındaki farkların, beşinci aşamadaki sorgu kaydıyla aynı olduğunu denetler.

Başvuru değerleri tools/make_practice_reference.py ile üretilir; o betik sitenin kodunu kullanmaz.
Bu sınama yalnızca standart kitaplığı kullanır; yayın iş akışı bu sınama geçmeden siteyi yayımlamaz.
"""
from __future__ import annotations

import json
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import practicecalc as P  # noqa: E402
import stats as S  # noqa: E402

failed = 0


def check(name: str, ok: bool, detail: str = "") -> None:
    global failed
    if not ok:
        failed += 1
    print(("tamam  " if ok else "HATA   ") + name + (f": {detail}" if detail and not ok else ""))


def close(got: float, want: float, tol: float) -> bool:
    return abs(got - want) <= tol * max(1.0, abs(want))


ref = json.loads((ROOT / "tools" / "practice_reference.json").read_text(encoding="utf-8"))

# ---------------------------------------------------------------- 1. işlevler
bad = [(t, df) for t, df, want in ref["t_sf"] if not close(S.t_sf(t, df), want, 1e-9)]
check(f"t dağılımının üst kuyruğu ({len(ref['t_sf'])} değer)", not bad, str(bad[:3]))
bad = [(p, df) for p, df, want in ref["t_ppf"] if not close(S.t_ppf(p, df), want, 1e-9)]
check(f"t dağılımının yüzdelikleri ({len(ref['t_ppf'])} değer)", not bad, str(bad[:3]))
bad = [p for p, want in ref["norm_ppf"] if not close(S.norm_ppf(p), want, 1e-9)]
check(f"normal dağılımın yüzdelikleri ({len(ref['norm_ppf'])} değer)", not bad, str(bad))
bad = [z for z, want in ref["norm_cdf"] if not close(S.norm_cdf(z), want, 1e-9)]
check(f"normal dağılımın birikimli olasılığı ({len(ref['norm_cdf'])} değer)", not bad, str(bad))

seq, b = ref["sequential"], S.two_look_boundaries()
check("iki bakışlı tasarım: sabit, Pocock ve O'Brien-Fleming sınırları", close(b["fixed"], seq["fixed"], 1e-9)
      and close(b["pocock"]["z"][0], seq["pocock"], 2e-6) and close(b["obf"]["z"][0], seq["obf_first"], 2e-6)
      and close(b["obf"]["z"][1], seq["obf_final"], 2e-6), f"{b} / {seq}")
check("iki bakışlı tasarım: sınırlar toplam tip 1 hatayı 0,05'te tutar",
      all(close(S.two_look_alpha(c1, c2, 0.5), 0.05, 1e-6) for c1, c2 in (b["pocock"]["z"], b["obf"]["z"])))
naive = S.two_look_alpha(b["fixed"], b["fixed"], 0.5)
check("düzeltme yapılmadan iki bakış: tip 1 hata yaklaşık 0,083", close(naive, seq["naive_alpha"], 1e-6), f"{naive} / {seq['naive_alpha']}")

# ---------------------------------------------------------------- 2. kilitli veri tabanı
locked_text = P.read_csv(P.LOCKED)
rows = P.typed(locked_text)
res = P.analyse(rows)
arms = res["arms"]
check("144 gönüllü, her kolda 72", res["n"] == 144 and arms["placebo"]["n"] == 72 and arms["active"]["n"] == 72)
check("kimlikler tekil", len({r["id"] for r in rows}) == len(rows))
balanced = all(sum(1 for r in rows if r["centre"] == c and r["arm"] == a) * 2 == n
               for c, n in res["centres"].items() for a in (P.ACTIVE, P.PLACEBO))
check("randomizasyon merkezlere göre dengeli", balanced)
check("yaş 18-65", all(18 <= r["age"] <= 65 for r in rows))
check("cinsiyet kodları F ya da M", all(r["sex"] in ("F", "M") for r in rows))
low = [r["id"] for r in rows if not 140 <= r["sbp_0"] <= 159]
check("başlangıç sistolik 140-159 (bir uygunluk sapması dışında)", len(low) == 1 and rows[[r["id"] for r in rows].index(low[0])]["sbp_0"] == 138, str(low))
check("başlangıç diyastolik 100'ün altında", all(r["dbp_0"] < 100 for r in rows))
check("ölçümler olası aralıkta", all(90 <= r[k] <= 200 for r in rows for k in ("sbp_4", "sbp_8") if r[k] is not None))
for r in rows:
    gone = not r["completed"]
    if gone != (r["sbp_8"] is None) or gone != (r["reason"] in P.REASONS) or gone != (r["day_8"] is None):
        check(f"{r['id']}: tamamlama durumu ile 8. hafta verisi tutarlı", False)
        break
else:
    check("tamamlama durumu ile 8. hafta verisi tutarlı", True)
rescue = [r for r in rows if r["reason"] == "rescue"]
check("kurtarma ölçütüyle ayrılanların 4. hafta sistolik değeri 180 ve üzeri", all(r["sbp_4"] >= 180 for r in rescue) and
      all(r["sbp_4"] < 180 for r in rows if r["sbp_4"] is not None and r["reason"] != "rescue"))
pp_rule = all(r["pp"] == int(bool(r["completed"] and abs(r["day_8"] - r["rand_day"] - 56) <= 7
                                  and r["adherence"] >= 80 and r["sbp_0"] >= 140)) for r in rows)
check("protokole uygun küme tanımıyla tutarlı", pp_rule)
check("ciddi advers olay her kolda bir gönüllüde", arms["placebo"]["sae"] == 1 and arms["active"]["sae"] == 1)

# NumPy ile bağımsız hesaplanan birincil analiz
o, pr = ref["ols"], res["primary"]
check("birincil analiz: kestirim, güven aralığı ve p değeri", pr["n"] == o["n"] and pr["df"] == o["df"]
      and close(pr["est"], o["coef"][1], 1e-9) and close(pr["se"], o["se"][1], 1e-9)
      and close(pr["lo"], o["lo"], 1e-8) and close(pr["hi"], o["hi"], 1e-8) and close(pr["p"], o["p"], 1e-7),
      f"{pr} / {o}")
u, tt = res["unadjusted"], ref["ttest"]
check("düzeltilmemiş karşılaştırma: t testiyle aynı", close(u["est"], tt["diff"], 1e-9) and close(u["lo"], tt["lo"], 1e-8)
      and close(u["hi"], tt["hi"], 1e-8) and close(u["p"], tt["p"], 1e-7), f"{u} / {tt}")

# ---------------------------------------------------------------- 3. öteki analizler
def same_model(got: dict, want: dict) -> bool:
    return (got["n"] == want["n"] and got["df"] == want["df"] and close(got["est"], want["est"], 1e-9)
            and close(got["se"], want["se"], 1e-9) and close(got["t"], want["t"], 1e-9)
            and close(got["lo"], want["lo"], 1e-8) and close(got["hi"], want["hi"], 1e-8) and close(got["p"], want["p"], 1e-7))


names = {"per_protocol": "protokole uygun küme", "last_on": "tedavi sürerken stratejisi (son ölçüm)",
         "bocf": "başlangıç değeriyle doldurma", "week4": "4. hafta", "dbp": "diyastolik kan basıncı"}
for key, label in names.items():
    check(f"ANCOVA, {label}", same_model(res[key], ref["models"][key]), f"{res[key]} / {ref['models'][key]}")

for key, label in (("responder", "yanıt oranı farkı (ölçümü olanlar)"), ("composite", "yanıt oranı farkı (bileşik strateji)")):
    got, want = res[key], ref[key]
    check(label, close(got["est"], want["est"], 1e-12) and close(got["lo"], want["lo"], 1e-9) and close(got["hi"], want["hi"], 1e-9),
          f"{got} / {want}")
check("bileşik stratejide paydalar randomize edilenlerdir",
      ref["composite"]["n1"] == arms["active"]["n"] and ref["composite"]["n2"] == arms["placebo"]["n"]
      and ref["composite"]["a"] == arms["active"]["responders"] and ref["composite"]["b"] == arms["placebo"]["responders"])

half = P.interim(rows, len(rows) // 2)
want = ref["interim"]
check("ara analiz: ilk 72 gönüllü, verinin tamamlandığı gün ve o güne dek randomize edilenler",
      half["count"] == want["count"] and half["ready_day"] == want["ready_day"]
      and half["randomised_by_then"] == want["randomised_by_then"], f"{half['count']}, {half['ready_day']}, {half['randomised_by_then']} / {want}")
check("ara analiz: kestirim, güven aralığı ve p değeri", same_model(half["primary"], ref["models"]["interim"]),
      f"{half['primary']} / {ref['models']['interim']}")

# ---------------------------------------------------------------- 4. yöntem notlarındaki anlatı
# Notlar bu sıralamalara dayanır; veri ya da analiz değişirse metin de yeniden yazılmalıdır.
p_int, p_fin = half["primary"]["p"], res["primary"]["p"]
check("ara analizdeki p değeri O'Brien-Fleming sınırını geçmez, Pocock sınırını geçer",
      b["obf"]["p"][0] < p_int < b["pocock"]["p"][0], f"p={p_int}, sınırlar {b['obf']['p'][0]} ve {b['pocock']['p'][0]}")
check("son analizdeki p değeri iki tasarımda da sınırı geçer", p_fin < b["obf"]["p"][1] and p_fin < b["pocock"]["p"][1])
check("ara analiz verisi tamamlandığında alım bitmemiştir", half["randomised_by_then"] < res["n"])
check("tedavi sürerken stratejisinde birincil analizden çok, randomize edilenlerden az gönüllü vardır",
      res["primary"]["n"] < res["last_on"]["n"] < res["n"])
check("etkinin yönü bütün analizlerde aynıdır (Ürün K lehine)",
      all(res[k]["est"] < 0 for k in ("primary", "per_protocol", "last_on", "bocf", "unadjusted")) and res["composite"]["est"] > 0)

# ---------------------------------------------------------------- 5. ham dosya ve sorgu kaydı
raw_text = P.read_csv(P.RAW)
diffs = P.differences(raw_text, locked_text)
with (ROOT / "content" / "practice_5.toml").open("rb") as fh:
    queries = tomllib.load(fh)["query"]
expected = sorted((q["id"], ch["field"], str(ch["raw"]), str(ch["fixed"])) for q in queries for ch in q["changes"])
check(f"ham ve kilitli dosya arasındaki farklar sorgu kaydıyla aynı ({len(queries)} sorgu, {len(expected)} değişiklik)",
      sorted(diffs) == expected, f"\n  dosyalar: {sorted(diffs)}\n  sorgu kaydı: {expected}")
flagged = {rid for _rule, rid in P.edit_checks(raw_text)}
check("her sorgu bir denetim kuralının yakaladığı bir gönüllüye aittir", all(q["id"] in flagged for q in queries),
      str([q["id"] for q in queries if q["id"] not in flagged]))
check("ham dosyada 'pp' sütunu yok, kilitli dosyada var", "pp" not in raw_text[0] and "pp" in locked_text[0])

print("hepsi geçti" if not failed else f"{failed} sınama başarısız")
sys.exit(1 if failed else 0)
