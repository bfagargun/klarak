/* Örneklem büyüklüğü hesaplayıcısının sayısal çekirdeği.
 *
 * Tarayıcıda window.KlarakCalc olarak, Node içinde module.exports olarak kullanılır.
 * Arayüzden bağımsızdır; tools/test_calc.mjs bu dosyayı SciPy ile üretilmiş
 * başvuru değerleriyle (tools/calc_reference.json) karşılaştırır.
 *
 * Yöntemler
 *   İki ortalama, eşleştirilmiş ortalama: t testinin gücü merkezî olmayan t dağılımıyla
 *     hesaplanır; gereken en küçük örneklem büyüklüğü aranır (G*Power ve R ile aynı yaklaşım).
 *     Kritik değer t dağılımının kendisinden (eksik beta işlevi), güç ise dağılımın tanımından
 *     sayısal integralle (Romberg) bulunur.
 *   İki oran: havuzlanmış varyanslı normal yaklaşım (Fleiss; R power.prop.test ile aynı formül).
 *   Tek oran (kestirim): n = z^2 p (1 - p) / d^2, istenirse sonlu evren düzeltmesi.
 */
(function (root, factory) {
  "use strict";
  var api = factory();
  if (typeof module === "object" && module.exports) { module.exports = api; }
  else { root.KlarakCalc = api; }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  // ------------------------------------------------------------ temel işlevler

  // Standart normal dağılım işlevi. Marsaglia (2004), "Evaluating the Normal Distribution".
  function pnorm(x) {
    if (x < -8.3) { return 0; }
    if (x > 8.3) { return 1; }
    var s = x, t = 0, b = x, q = x * x, i = 1;
    while (s !== t) { t = s; i += 2; b *= q / i; s = t + b; }
    return 0.5 + s * Math.exp(-0.5 * q - 0.91893853320467274178);
  }

  // Standart normal dağılımın ters işlevi. Acklam yaklaşımı, ardından bir Halley adımı.
  var QA = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
    1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00];
  var QB = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
    6.680131188771972e+01, -1.328068155288572e+01];
  var QC = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
    -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00];
  var QD = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00,
    3.754408661907416e+00];

  function qnorm(p) {
    if (!(p > 0 && p < 1)) { return NaN; }
    var x, q, r;
    if (p < 0.02425) {
      q = Math.sqrt(-2 * Math.log(p));
      x = (((((QC[0] * q + QC[1]) * q + QC[2]) * q + QC[3]) * q + QC[4]) * q + QC[5]) /
        ((((QD[0] * q + QD[1]) * q + QD[2]) * q + QD[3]) * q + 1);
    } else if (p > 1 - 0.02425) {
      q = Math.sqrt(-2 * Math.log(1 - p));
      x = -(((((QC[0] * q + QC[1]) * q + QC[2]) * q + QC[3]) * q + QC[4]) * q + QC[5]) /
        ((((QD[0] * q + QD[1]) * q + QD[2]) * q + QD[3]) * q + 1);
    } else {
      q = p - 0.5;
      r = q * q;
      x = (((((QA[0] * r + QA[1]) * r + QA[2]) * r + QA[3]) * r + QA[4]) * r + QA[5]) * q /
        (((((QB[0] * r + QB[1]) * r + QB[2]) * r + QB[3]) * r + QB[4]) * r + 1);
    }
    // Kuyruğun çok ucunda pnorm'un göreli doğruluğu düzeltmeye yetmez; orada yaklaşım olduğu gibi kalır.
    if (Math.abs(x) > 5.5) { return x; }
    var e = pnorm(x) - p;
    var u = e * Math.sqrt(2 * Math.PI) * Math.exp(x * x / 2);
    return x - u / (1 + x * u / 2);
  }

  // Gama işlevinin doğal logaritması (Lanczos, g = 7).
  var LG = [0.99999999999980993, 676.5203681218851, -1259.1392167224028, 771.32342877765313,
    -176.61502916214059, 12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6,
    1.5056327351493116e-7];

  function lgamma(z) {
    if (z < 0.5) { return Math.log(Math.PI / Math.sin(Math.PI * z)) - lgamma(1 - z); }
    z -= 1;
    var x = LG[0];
    for (var i = 1; i < 9; i++) { x += LG[i] / (z + i); }
    var t = z + 7.5;
    return 0.5 * Math.log(2 * Math.PI) + (z + 0.5) * Math.log(t) - t + Math.log(x);
  }

  // ------------------------------------------------------------ t dağılımı

  // Düzenlenmiş eksik beta işlevi I_x(a, b); y = 1 - x ayrıca verilir (x 1'e yakınken duyarlık için).
  // Sürekli kesir, Lentz yöntemi (Press ve ark., Numerical Recipes, bölüm 6.4).
  function betaFraction(a, b, x) {
    var tiny = 1e-300, qab = a + b, qap = a + 1, qam = a - 1;
    var c = 1, d = 1 - qab * x / qap, m, m2, aa, del;
    if (Math.abs(d) < tiny) { d = tiny; }
    d = 1 / d;
    var h = d;
    for (m = 1; m <= 20000; m++) {
      m2 = 2 * m;
      aa = m * (b - m) * x / ((qam + m2) * (a + m2));
      d = 1 + aa * d; if (Math.abs(d) < tiny) { d = tiny; }
      c = 1 + aa / c; if (Math.abs(c) < tiny) { c = tiny; }
      d = 1 / d; h *= d * c;
      aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2));
      d = 1 + aa * d; if (Math.abs(d) < tiny) { d = tiny; }
      c = 1 + aa / c; if (Math.abs(c) < tiny) { c = tiny; }
      d = 1 / d; del = d * c; h *= del;
      if (Math.abs(del - 1) < 2e-16) { break; }
    }
    return h;
  }

  function pbeta(x, y, a, b) {
    if (x <= 0) { return 0; }
    if (y <= 0) { return 1; }
    var front = Math.exp(lgamma(a + b) - lgamma(a) - lgamma(b) + a * Math.log(x) + b * Math.log(y));
    if (x < (a + 1) / (a + b + 2)) { return front * betaFraction(a, b, x) / a; }
    return 1 - front * betaFraction(b, a, y) / b;
  }

  // t dağılımının üst kuyruğu: P(T > t), t >= 0.
  function tUpper(t, df) {
    var q = df + t * t;
    return 0.5 * pbeta(df / q, t * t / q, df / 2, 0.5);
  }

  // t dağılımının kritik değeri: iki yönlüde P(|T| > tc) = alpha, tek yönlüde P(T > tc) = alpha.
  function tCrit(alpha, df, twoSided) {
    var target = twoSided ? alpha / 2 : alpha;
    var lo = 0, hi = 4, mid, i;
    while (tUpper(hi, df) > target) { lo = hi; hi *= 2; if (hi > 1e12) { return NaN; } }
    for (i = 0; i < 200; i++) {
      mid = (lo + hi) / 2;
      if (mid === lo || mid === hi) { break; }
      if (tUpper(mid, df) > target) { lo = mid; } else { hi = mid; }
    }
    return (lo + hi) / 2;
  }

  // Ki dağılımının (ki-karenin karekökü) dağılım işlevi, tam sayı serbestlik derecesi için kapalı biçim.
  function pchi(x, df) {
    if (x <= 0) { return 0; }
    var y = x * x / 2, term, sum, k;
    if (y > 700) { return 1; }
    if (df % 2 === 0) {
      term = 1; sum = 1;
      for (k = 1; k < df / 2; k++) { term *= y / k; sum += term; }
      return 1 - Math.exp(-y) * sum;
    }
    term = Math.sqrt(y) / 0.88622692545275801; // gama(3/2)
    sum = 0;
    for (k = 0; k < (df - 1) / 2; k++) { if (k > 0) { term *= y / (k + 0.5); } sum += term; }
    return 2 * pnorm(x) - 1 - Math.exp(-y) * sum;
  }

  // Romberg yöntemiyle sayısal integral: aralık ikiye bölünerek sonuç 1e-13 içinde durulana dek sürer.
  function romberg(f, a, b) {
    if (!(b > a)) { return 0; }
    var n = 32, h = (b - a) / n, i, j, k, sum = 0.5 * (f(a) + f(b));
    for (i = 1; i < n; i++) { sum += f(a + i * h); }
    var t = h * sum, prev = [t], row, mid, p4, top;
    for (k = 1; k <= 9; k++) {
      mid = 0;
      for (i = 0; i < n; i++) { mid += f(a + (i + 0.5) * h); }
      t = 0.5 * (t + h * mid); n *= 2; h /= 2;
      row = [t]; p4 = 1; top = Math.min(k, 5);
      for (j = 1; j <= top; j++) { p4 *= 4; row[j] = row[j - 1] + (row[j - 1] - prev[j - 1]) / (p4 - 1); }
      if (k >= 3 && Math.abs(row[top] - prev[prev.length - 1]) <= 1e-13) { return row[top]; }
      prev = row;
    }
    return prev[prev.length - 1];
  }

  // T ~ merkezî olmayan t(df, ncp) için ret olasılığı: P(T > tc), iki yönlüde ayrıca P(T < -tc); tc > 0.
  // T = (Z + ncp) / (S / sqrt(df)); Z standart normal, S ~ ki(df), ikisi bağımsız.
  // İntegral, hangisinde daha düzgünse o değişken üzerinden alınır:
  //   S üzerinden:  E[ pnorm(ncp - tc S / sqrt(df)) ]            (tc^2 <= df iken)
  //   Z üzerinden:  E[ pchi(sqrt(df) |Z + ncp| / tc) ]            (tc^2 > df iken; küçük df, büyük tc)
  function tReject(tc, df, ncp, twoSided) {
    var m = Math.sqrt(df);
    if (tc * tc > df && df <= 60 && df === Math.floor(df)) {
      var g = function (z) { return Math.exp(-0.5 * z * z) * 0.3989422804014327 * pchi(m * Math.abs(z + ncp) / tc, df); };
      var cut = Math.min(9, Math.max(-9, -ncp));
      return romberg(g, cut, 9) + (twoSided ? romberg(g, -9, cut) : 0);
    }
    var dens;
    if (df < 30) {
      var c0 = (1 - df / 2) * Math.LN2 - lgamma(df / 2);
      dens = function (s) {
        if (s > 0) { return Math.exp(c0 + (df - 1) * Math.log(s) - s * s / 2); }
        return df === 1 ? Math.exp(c0) : 0;
      };
    } else {
      // Büyük df: yoğunluk tepe noktasına (sqrt(df - 1)) göre yazılır; böylece büyük sayılar birbirini götürmez.
      var top = Math.sqrt(df - 1);
      var peak = (1 - df / 2) * Math.LN2 - lgamma(df / 2) + (df - 1) * Math.log(top) - top * top / 2;
      dens = function (s) {
        var u = s - top, v = u / top;
        return Math.exp(peak + (df - 1) * (Math.log1p(v) - v) - u * u / 2);
      };
    }
    var f = function (s) {
      var a = tc * s / m;
      return dens(s) * (pnorm(ncp - a) + (twoSided ? pnorm(-ncp - a) : 0));
    };
    return romberg(f, Math.max(0, m - 9), m + 9);
  }

  // Bağımsız iki grupta t testinin gücü. d = |fark| / standart sapma.
  function powerTwoMeans(d, n1, n2, alpha, twoSided) {
    var df = n1 + n2 - 2;
    return tReject(tCrit(alpha, df, twoSided), df, d * Math.sqrt(n1 * n2 / (n1 + n2)), twoSided);
  }

  // Eşleştirilmiş (ya da tek örneklem) t testinin gücü. d = |ortalama fark| / farkların standart sapması.
  function powerPaired(d, n, alpha, twoSided) {
    var df = n - 1;
    return tReject(tCrit(alpha, df, twoSided), df, d * Math.sqrt(n), twoSided);
  }

  function smallest(start, min, enough) {
    var n = Math.max(min, start);
    if (enough(n)) {
      while (n > min && enough(n - 1)) { n--; }
    } else {
      do { n++; } while (!enough(n));
    }
    return n;
  }

  // ------------------------------------------------------------ örneklem büyüklüğü

  var LIMIT = 1e6; // grup başına bundan büyük sonuçlar hesaplanmaz

  function zAlpha(alpha, twoSided) { return qnorm(1 - alpha / (twoSided ? 2 : 1)); }

  function check(cond, code) { if (!cond) { throw new Error(code); } }

  function common(o) {
    check(o.alpha >= 0.0001 && o.alpha < 0.5, "alpha");
    check(o.power >= 0.5 && o.power <= 0.9999, "power");
    if (o.ratio === undefined) { o.ratio = 1; }
    check(o.ratio >= 0.1 && o.ratio <= 10, "ratio");
    if (o.twoSided === undefined) { o.twoSided = true; }
  }

  // İki bağımsız grubun ortalamalarının karşılaştırılması.
  // o: { delta, sd, alpha, power, ratio (n2 / n1), twoSided }
  function twoMeans(o) {
    common(o);
    check(o.sd > 0, "sd");
    check(Math.abs(o.delta) > 0, "delta");
    var d = Math.abs(o.delta) / o.sd, r = o.ratio;
    var za = zAlpha(o.alpha, o.twoSided), zb = qnorm(o.power);
    var approx = (1 + 1 / r) * (za + zb) * (za + zb) / (d * d);
    check(approx < LIMIT, "large");
    var n2of = function (n1) { return Math.max(2, Math.ceil(r * n1 - 1e-9)); };
    var n1 = smallest(Math.floor(approx), 2, function (n) {
      return powerTwoMeans(d, n, n2of(n), o.alpha, o.twoSided) >= o.power;
    });
    var n2 = n2of(n1);
    return { n1: n1, n2: n2, total: n1 + n2, d: d, za: za, zb: zb, approx: approx,
      power: powerTwoMeans(d, n1, n2, o.alpha, o.twoSided) };
  }

  // Eşleştirilmiş ölçümlerde ortalama farkın sınanması (önce-sonra, eşleştirilmiş çiftler).
  // o: { delta, sd (farkların standart sapması), alpha, power, twoSided }
  function pairedMeans(o) {
    common(o);
    check(o.sd > 0, "sd");
    check(Math.abs(o.delta) > 0, "delta");
    var d = Math.abs(o.delta) / o.sd;
    var za = zAlpha(o.alpha, o.twoSided), zb = qnorm(o.power);
    var approx = (za + zb) * (za + zb) / (d * d);
    check(approx < LIMIT, "large");
    var n = smallest(Math.floor(approx), 2, function (k) {
      return powerPaired(d, k, o.alpha, o.twoSided) >= o.power;
    });
    return { n: n, d: d, za: za, zb: zb, approx: approx, power: powerPaired(d, n, o.alpha, o.twoSided) };
  }

  // İki bağımsız grubun oranlarının karşılaştırılması (normal yaklaşım, süreklilik düzeltmesi yok).
  // o: { p1, p2, alpha, power, ratio (n2 / n1), twoSided }
  function twoProportions(o) {
    common(o);
    check(o.p1 > 0 && o.p1 < 1, "p1");
    check(o.p2 > 0 && o.p2 < 1, "p2");
    check(o.p1 !== o.p2, "same");
    var r = o.ratio, q1 = 1 - o.p1, q2 = 1 - o.p2;
    var pbar = (o.p1 + r * o.p2) / (1 + r), qbar = 1 - pbar;
    var za = zAlpha(o.alpha, o.twoSided), zb = qnorm(o.power);
    var s0 = Math.sqrt((1 + 1 / r) * pbar * qbar);
    var s1 = Math.sqrt(o.p1 * q1 + o.p2 * q2 / r);
    var diff = Math.abs(o.p1 - o.p2);
    var exact = Math.pow(za * s0 + zb * s1, 2) / (diff * diff);
    check(exact < LIMIT, "large");
    var n1 = Math.max(2, Math.ceil(exact - 1e-9));
    var n2 = Math.max(2, Math.ceil(r * n1 - 1e-9));
    return { n1: n1, n2: n2, total: n1 + n2, pbar: pbar, za: za, zb: zb, exact: exact,
      power: pnorm((diff * Math.sqrt(n1) - za * s0) / s1) };
  }

  // Tek bir oranın (ör. yaygınlık) belirli bir kesinlikle kestirimi.
  // o: { p, d (güven aralığının yarı genişliği), conf (güven düzeyi), population (isteğe bağlı) }
  function oneProportion(o) {
    check(o.p > 0 && o.p < 1, "p");
    check(o.d > 0 && o.d < 1, "d");
    check(o.conf > 0.5 && o.conf < 1, "conf");
    var z = qnorm(1 - (1 - o.conf) / 2);
    var exact = z * z * o.p * (1 - o.p) / (o.d * o.d);
    check(exact < LIMIT, "large");
    var out = { z: z, exact: exact, n: Math.max(1, Math.ceil(exact - 1e-9)) };
    if (o.population !== undefined && o.population !== null) {
      check(o.population >= 2, "population");
      out.exactFinite = exact / (1 + (exact - 1) / o.population);
      out.nFinite = Math.max(1, Math.ceil(out.exactFinite - 1e-9));
    }
    return out;
  }

  // Kayıp payı: n kişi analizde kalsın diye araştırmaya alınması gereken kişi sayısı.
  function inflate(n, loss) {
    check(loss >= 0 && loss < 1, "loss");
    return Math.ceil(n / (1 - loss) - 1e-9);
  }

  return {
    pnorm: pnorm, qnorm: qnorm, lgamma: lgamma, tUpper: tUpper, tCrit: tCrit, pchi: pchi, tReject: tReject,
    powerTwoMeans: powerTwoMeans, powerPaired: powerPaired,
    twoMeans: twoMeans, pairedMeans: pairedMeans, twoProportions: twoProportions,
    oneProportion: oneProportion, inflate: inflate
  };
});
