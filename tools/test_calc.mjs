// Örneklem büyüklüğü hesaplayıcısının sınaması.
//
//   node tools/test_calc.mjs
//
// src/assets/js/calc.js içindeki hesapları, SciPy ile üretilmiş başvuru değerleriyle
// (tools/calc_reference.json) ve yayımlanmış bilinen sonuçlarla karşılaştırır. Uygulama dosyasındaki
// örneklem çizelgesinin (content/practice_2.toml) hesaplayıcıyla tuttuğunu da denetler.
// Yayın iş akışı bu sınama geçmeden siteyi yayımlamaz.
import { createRequire } from "node:module";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const C = require(join(here, "..", "src", "assets", "js", "calc.js"));
const ref = JSON.parse(readFileSync(join(here, "calc_reference.json"), "utf8"));

let failed = 0;
const lines = [];
function group(name, cases, check) {
  let bad = 0, worst = 0;
  for (const c of cases) {
    const err = check(c);
    if (err === true) { continue; }
    if (typeof err === "number") { worst = Math.max(worst, err); continue; }
    bad++;
    if (bad <= 5) { lines.push(`    ${JSON.stringify(c)} -> ${err}`); }
  }
  failed += bad;
  lines.push(`${bad ? "HATA" : "tamam"}  ${name}: ${cases.length - bad}/${cases.length}` +
    (worst ? ` (en büyük sapma ${worst.toExponential(1)})` : ""));
}
const close = (got, want, tol) => {
  const err = Math.abs(got - want) / Math.max(1, Math.abs(want));
  return err <= tol ? err || true : `beklenen ${want}, bulunan ${got}`;
};
const same = (got, want) => (got === want ? true : `beklenen ${want}, bulunan ${got}`);

// 1. Temel işlevler (SciPy ile)
group("pnorm", ref.pnorm, ([x, v]) => close(C.pnorm(x), v, 1e-12));
group("qnorm", ref.qnorm, ([p, v]) => close(C.qnorm(p), v, Math.abs(v) > 5.5 ? 2e-9 : 1e-10));
group("lgamma", ref.lgamma, ([z, v]) => close(C.lgamma(z), v, 1e-11));
group("t kritik değeri", ref.tcrit, ([a, df, two, v]) => close(C.tCrit(a, df, !!two), v, 1e-10));
group("merkezî olmayan t, ret olasılığı", ref.treject,
  ([tc, df, ncp, two, v]) => close(C.tReject(tc, df, ncp, !!two), v, 1e-10));

// 2. Örneklem büyüklükleri (SciPy ile bulunan en küçük n ile birebir aynı olmalı)
group("iki ortalama: grup başına n", ref.twoMeans, ([d, alpha, power, ratio, two, n1, n2]) => {
  const r = C.twoMeans({ delta: d, sd: 1, alpha, power, ratio, twoSided: !!two });
  return r.n1 === n1 && r.n2 === n2 ? true : `beklenen ${n1}+${n2}, bulunan ${r.n1}+${r.n2}`;
});
group("eşleştirilmiş ortalama: n", ref.paired, ([d, alpha, power, two, n]) =>
  same(C.pairedMeans({ delta: d, sd: 1, alpha, power, twoSided: !!two }).n, n));

group("iki oran: grup başına n", ref.twoProportions, ([p1, p2, alpha, power, ratio, two, exact]) => {
  const r = C.twoProportions({ p1, p2, alpha, power, ratio, twoSided: !!two });
  const n1 = Math.max(2, Math.ceil(exact - 1e-9));
  const ok = close(r.exact, exact, 1e-9);
  if (typeof ok === "string") { return ok; }
  return r.n1 === n1 && r.n2 === Math.max(2, Math.ceil(ratio * n1 - 1e-9)) ? ok : `n beklenen ${n1}, bulunan ${r.n1}`;
});
group("tek oran: n", ref.oneProportion, ([p, d, conf, population, n0, nFinite]) => {
  const r = C.oneProportion(population ? { p, d, conf, population } : { p, d, conf });
  const ok = close(r.exact, n0, 1e-9);
  if (typeof ok === "string") { return ok; }
  if (r.n !== Math.max(1, Math.ceil(n0 - 1e-9))) { return `n beklenen ${Math.ceil(n0)}, bulunan ${r.n}`; }
  if (population && r.nFinite !== Math.max(1, Math.ceil(nFinite - 1e-9))) { return `sonlu evren: beklenen ${Math.ceil(nFinite)}, bulunan ${r.nFinite}`; }
  return ok;
});

// 3. Yayımlanmış bilinen sonuçlar
const known = [
  ["Cohen (1988), d = 0,5, alfa 0,05, güç 0,80: grup başına 64",
    () => C.twoMeans({ delta: 5, sd: 10, alpha: 0.05, power: 0.8 }).n1, 64],
  ["d = 0,8, alfa 0,05, güç 0,80: grup başına 26",
    () => C.twoMeans({ delta: 0.8, sd: 1, alpha: 0.05, power: 0.8 }).n1, 26],
  ["d = 0,5, alfa 0,05, güç 0,90: grup başına 86",
    () => C.twoMeans({ delta: 0.5, sd: 1, alpha: 0.05, power: 0.9 }).n1, 86],
  ["farkın işareti sonucu değiştirmez",
    () => C.twoMeans({ delta: -5, sd: 10, alpha: 0.05, power: 0.8 }).n1, 64],
  ["eşleştirilmiş, d = 0,5, alfa 0,05, güç 0,80: 34",
    () => C.pairedMeans({ delta: 0.5, sd: 1, alpha: 0.05, power: 0.8 }).n, 34],
  ["R power.prop.test(p1 = .5, p2 = .75, power = .9): 76,7, yani grup başına 77",
    () => C.twoProportions({ p1: 0.5, p2: 0.75, alpha: 0.05, power: 0.9 }).n1, 77],
  ["iki oran, 0,20 ve 0,30, alfa 0,05, güç 0,80: 293,2, yani grup başına 294",
    () => C.twoProportions({ p1: 0.2, p2: 0.3, alpha: 0.05, power: 0.8 }).n1, 294],
  ["iki oran: grupların sırası sonucu değiştirmez",
    () => C.twoProportions({ p1: 0.75, p2: 0.5, alpha: 0.05, power: 0.9 }).n1, 77],
  ["tek oran, p = 0,5, d = 0,05, %95 güven: 385",
    () => C.oneProportion({ p: 0.5, d: 0.05, conf: 0.95 }).n, 385],
  ["tek oran, evren 1000 kişi: 278",
    () => C.oneProportion({ p: 0.5, d: 0.05, conf: 0.95, population: 1000 }).nFinite, 278],
  ["tek oran, p = 0,2, d = 0,03, %95 güven: 683",
    () => C.oneProportion({ p: 0.2, d: 0.03, conf: 0.95 }).n, 683],
  ["kayıp payı: 64 kişi, %20 kayıp: 80", () => C.inflate(64, 0.2), 80],
  ["kayıp payı: 64 kişi, %10 kayıp: 72", () => C.inflate(64, 0.1), 72],
  ["kayıp payı: kayıp yoksa sayı değişmez", () => C.inflate(64, 0), 64],
];
group("bilinen sonuçlar", known, ([, fn, want]) => same(fn(), want));

// 4. İç tutarlılık
const exact = C.twoProportions({ p1: 0.5, p2: 0.75, alpha: 0.05, power: 0.9 }).exact;
group("iki oran formülü 76,7 verir", [[exact]], ([v]) => close(v, 76.7, 1e-3));
group("bulunan n hedef gücü sağlar, bir eksiği sağlamaz", [
  { delta: 3, sd: 7.5, alpha: 0.05, power: 0.8 }, { delta: 1, sd: 4, alpha: 0.01, power: 0.9, ratio: 2 },
  { delta: 10, sd: 12, alpha: 0.05, power: 0.95, twoSided: false }, { delta: 2, sd: 2.2, alpha: 0.1, power: 0.85, ratio: 0.5 },
], (o) => {
  const r = C.twoMeans({ ...o });
  const tw = o.twoSided !== false, ratio = o.ratio || 1;
  const less = C.powerTwoMeans(r.d, r.n1 - 1, Math.max(2, Math.ceil(ratio * (r.n1 - 1) - 1e-9)), o.alpha, tw);
  return r.power >= o.power && less < o.power ? true : `güç ${r.power}, bir eksikte ${less}`;
});
// Merkezî durumda ret olasılığı alfanın kendisidir; df = 1 iken kapalı biçim: 1/2 - atan(tc)/pi
group("merkezî durumda ret olasılığı alfaya eşit", [[0.05, 1], [0.01, 1], [0.0001, 1], [0.001, 2], [0.05, 9], [0.01, 40], [0.05, 5000]],
  ([alpha, df]) => {
    const two = close(C.tReject(C.tCrit(alpha, df, true), df, 0, true), alpha, 1e-11);
    const one = close(C.tReject(C.tCrit(alpha, df, false), df, 0, false), alpha, 1e-11);
    return typeof two === "string" ? two : one;
  });
group("df = 1 iken kapalı biçim", [3, 12.7062, 63.6567, 6366.2], (tc) =>
  close(C.tReject(tc, 1, 0, false), 0.5 - Math.atan(tc) / Math.PI, 1e-12));
group("geçersiz girdiler hata verir", [
  () => C.twoMeans({ delta: 0, sd: 1, alpha: 0.05, power: 0.8 }),
  () => C.twoMeans({ delta: 1, sd: 0, alpha: 0.05, power: 0.8 }),
  () => C.twoMeans({ delta: 1, sd: 1, alpha: 0.7, power: 0.8 }),
  () => C.twoMeans({ delta: 1, sd: 1, alpha: 0.05, power: 0.3 }),
  () => C.twoMeans({ delta: 0.0001, sd: 1, alpha: 0.05, power: 0.8 }),
  () => C.twoProportions({ p1: 0.5, p2: 0.5, alpha: 0.05, power: 0.8 }),
  () => C.twoProportions({ p1: 1.2, p2: 0.5, alpha: 0.05, power: 0.8 }),
  () => C.oneProportion({ p: 0.5, d: 0, conf: 0.95 }),
  () => C.oneProportion({ p: 0.5, d: 0.05, conf: 0.95, population: 1 }),
  () => C.inflate(10, 1),
], (fn) => { try { fn(); return "hata vermedi"; } catch (e) { return true; } });

// 5. Uygulama dosyası (KURGU-1): 2. aşamadaki örneklem çizelgesi ve güç cümlesi hesaplayıcıyla aynı sonucu vermeli.
// Satırlar içerik dosyasından okunur; böylece metin değişip hesap unutulursa sınama durur.
const stage2 = readFileSync(join(here, "..", "content", "practice_2.toml"), "utf8");
const sizeRows = [...stage2.matchAll(/^en = \["(\d+)", "([\d.]+)", "(\d+)", "(\d+)", "(\d+)"\]$/gm)].map((m) => m.slice(1).map(Number));
group("KURGU-1 örneklem çizelgesi (5 mmHg fark, %80 güç, %10 kayıp)", sizeRows, ([sd, d, n, withLoss, total]) => {
  const r = C.twoMeans({ delta: 5, sd, alpha: 0.05, power: 0.8 });
  const loss = C.inflate(r.n1, 0.1);
  return r.n1 === n && loss === withLoss && 2 * loss === total && Math.abs(5 / sd - d) <= 0.005 + 1e-9
    ? true : `hesaplayıcı: ${r.n1}, ${loss}, ${2 * loss}`;
});
group("KURGU-1 örneklem çizelgesinde dört satır okundu", [[sizeRows.length]], ([n]) => same(n, 4));
const claim = stage2.match(/power with 64 participants per arm is (\d+)%/);
group("KURGU-1: standart sapma 12 ise 64 gönüllüyle güç", [[claim ? Number(claim[1]) : NaN]],
  ([v]) => same(v, Math.round(100 * C.powerTwoMeans(5 / 12, 64, 64, 0.05, true))));

console.log(lines.join("\n"));
console.log(failed ? `\n${failed} sınama başarısız` : "\nHesap çekirdeği: bütün sınamalar geçti");
process.exit(failed ? 1 : 0);
