/* Araçların tarayıcıda çalışan arayüzü: örneklem büyüklüğü, başvuru yolu bulucu, test seçici,
   araştırma planı, başvuru denetim listesi, yeterlilik haritası ve site içi arama.
   Hiçbir şey sunucuya gönderilmez. Plan, denetim listesi ve yeterlilik haritası yalnızca tarayıcının
   kendi belleğinde (localStorage) saklanır. Hesabın kendisi src/assets/js/calc.js içindedir.
   Sayfadaki metinler betiğe sayfanın içindeki veri bloklarından gelir; bu dosyada görünen metin yoktur. */
(function () {
  "use strict";

  var doc = document;
  var lang = doc.documentElement.lang === "en" ? "en" : "tr";

  // ---------------------------------------------------------------- ortak yardımcılar
  // Bellek anahtarları sitenin adından bağımsızdır ("site-..."). İlk sürüm başka bir önek kullanıyordu;
  // o sürümde kaydedilmiş plan, denetim listesi ve öz değerlendirme ilk okumada yeni anahtara taşınır.
  var OLD_PREFIX = "klarak-";
  function oldKey(key) { return key.indexOf("site-") === 0 ? OLD_PREFIX + key.slice(5) : null; }
  var store = {
    read: function (key) {
      try {
        var raw = window.localStorage.getItem(key);
        var old = raw === null ? oldKey(key) : null;
        if (old) {
          raw = window.localStorage.getItem(old);
          if (raw !== null) {
            window.localStorage.setItem(key, raw);
            window.localStorage.removeItem(old);
          }
        }
        return raw ? JSON.parse(raw) : null;
      } catch (e) { return null; }
    },
    write: function (key, value) {
      try { window.localStorage.setItem(key, JSON.stringify(value)); return true; } catch (e) { return false; }
    },
    clear: function (key) {
      try {
        window.localStorage.removeItem(key);
        if (oldKey(key)) { window.localStorage.removeItem(oldKey(key)); }
      } catch (e) { /* bellek kapalı olabilir */ }
    }
  };

  function readJson(node) {
    if (!node) { return null; }
    try { return JSON.parse(node.textContent); } catch (e) { return null; }
  }

  function el(tag, cls, text) {
    var node = doc.createElement(tag);
    if (cls) { node.className = cls; }
    if (text !== undefined && text !== null) { node.textContent = text; }
    return node;
  }

  function button(cls, label, onClick) {
    var node = el("button", cls, label);
    node.type = "button";
    node.addEventListener("click", onClick);
    return node;
  }

  // "{n} sonuç" gibi kalıplardaki yer tutucuları doldurur.
  function fill(template, values) {
    return String(template).replace(/\{(\w+)\}/g, function (all, key) {
      return Object.prototype.hasOwnProperty.call(values, key) ? String(values[key]) : all;
    });
  }

  function debounce(fn, ms) {
    var timer = null;
    return function () {
      window.clearTimeout(timer);
      timer = window.setTimeout(fn, ms);
    };
  }

  // Sayılar sayfanın diline göre yazılır: Türkçede 1.260 ve 0,05; İngilizcede 1,260 ve 0.05.
  function fixed(value, digits) {
    return value.toLocaleString(lang, { minimumFractionDigits: digits, maximumFractionDigits: digits });
  }
  function trimmed(value, digits) { return value.toLocaleString(lang, { maximumFractionDigits: digits }); }
  function whole(value) { return value.toLocaleString(lang, { maximumFractionDigits: 0 }); }
  function percent(text) { return lang === "tr" ? "%" + text : text + "%"; }

  // Yazı alanı içeriği kadar uzar; yazdırırken metin kesilmez.
  function grow(area) {
    area.style.height = "auto";
    area.style.height = (area.scrollHeight + 2) + "px";
  }

  function copyText(value, done) {
    var fallback = function () {
      var area = el("textarea");
      area.value = value;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.opacity = "0";
      doc.body.appendChild(area);
      area.select();
      try { if (doc.execCommand("copy")) { done(); } } catch (e) { /* kopyalanamadı */ }
      doc.body.removeChild(area);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) { navigator.clipboard.writeText(value).then(done, fallback); }
    else { fallback(); }
  }

  function download(name, content) {
    var blob = new Blob(["\ufeff" + content], { type: "text/plain;charset=utf-8" });
    var url = URL.createObjectURL(blob);
    var link = el("a");
    link.href = url;
    link.download = name;
    doc.body.appendChild(link);
    link.click();
    doc.body.removeChild(link);
    window.setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
  }

  // Kâğıtta metin alanının kutusu taşan yazıyı keser. Bu yüzden alanın metni, yalnızca yazdırırken
  // görünen bir kutuya kopyalanır; kutu yazının uzunluğu kadar yer kaplar.
  function mirror(area) {
    var holder = area.parentNode;
    var box = holder.querySelector(".print-value");
    if (!box) {
      box = el("div", "print-value");
      box.setAttribute("aria-hidden", "true");
      holder.insertBefore(box, area.nextSibling);
      holder.classList.add("is-mirrored");
    }
    box.textContent = area.value;
  }

  // Yazdırılan sayfadaki tarih.
  function stampDates() {
    Array.prototype.forEach.call(doc.querySelectorAll("[data-print-date]"), function (node) {
      node.textContent = new Date().toLocaleDateString(lang);
    });
  }
  stampDates();
  window.addEventListener("beforeprint", stampDates);

  // Aramada Türkçe harfler sadeleştirilir. Aynı kural site.js ve src/templates.py içinde de vardır.
  var FOLD = { "ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u", "â": "a", "î": "i", "û": "u", "é": "e" };
  function fold(text) {
    return String(text).replace(/I/g, "ı").replace(/İ/g, "i").toLowerCase()
      .replace(/[çğıöşüâîûé]/g, function (ch) { return FOLD[ch]; });
  }

  // ---------------------------------------------------------------- örneklem büyüklüğü
  var calcRoot = doc.querySelector("[data-calc]");
  var Calc = window.SiteCalc;
  if (calcRoot && Calc) {
    (function () {
      var text = readJson(calcRoot.querySelector("[data-calc-text]")) || {};
      var form = calcRoot.querySelector("form");
      var out = calcRoot.querySelector("[data-calc-out]");
      var holders = calcRoot.querySelectorAll("[data-for]");
      // Yüzde olarak yazılan alanlar hesap çekirdeğine 0 ile 1 arasında bir oran olarak verilir.
      var PERCENT = { p1: true, p2: true, p: true, prec: true, conf: true, loss: true };
      // Hesap çekirdeğinin hata kodu, seçilen duruma göre hangi alana aittir.
      var FIELD_OF = {
        two: { delta: "delta", sd: "sd" },
        paired: { delta: "pdelta", sd: "psd" },
        prop: { same: "p2" },
        one: { d: "prec" }
      };

      function scenario() {
        var on = form.querySelector('input[name="scenario"]:checked');
        return on ? on.value : "two";
      }

      // "0,05", "0.05" ve "%5" kabul edilir; binlik ayırıcı kabul edilmez, çünkü 1.000 ile 1,000 karışır.
      function parse(raw) {
        var s = String(raw).replace(/\s+/g, "").replace(/%/g, "").replace(/\u2212/g, "-");
        if (s === "") { return null; }
        if (!/^[-+]?(\d+([.,]\d*)?|[.,]\d+)$/.test(s)) { return NaN; }
        return Number(s.replace(",", "."));
      }

      function setError(name, message) {
        var input = form.elements[name];
        var box = doc.getElementById("e-" + name);
        if (!input || !box) { return false; }
        box.textContent = message || "";
        box.hidden = !message;
        if (message) { input.setAttribute("aria-invalid", "true"); } else { input.removeAttribute("aria-invalid"); }
        return true;
      }

      function show(node) {
        out.textContent = "";
        out.appendChild(node);
      }

      function fact(list, label, value, cls) {
        var row = el("div", cls);
        row.appendChild(el("dt", "", label));
        row.appendChild(el("dd", "", value));
        list.appendChild(row);
      }

      function render(sc, o, r, loss) {
        var frag = doc.createDocumentFragment();
        var groups = sc === "two" || sc === "prop";
        var equal = groups && r.n1 === r.n2;
        var single = sc === "one" && r.nFinite !== undefined ? r.nFinite : r.n;
        var unit = sc === "paired" ? text.pairs : text.participants;
        var lossText = trimmed(loss * 100, 2);
        var main = el("div", "calc-main");
        var facts = el("dl", "calc-facts");
        var values, sentence, m1, m2, enrol;

        var big = function (value, label) {
          var p = el("p", "calc-n");
          p.appendChild(el("span", "calc-num", whole(value)));
          p.appendChild(doc.createTextNode(" "));
          p.appendChild(el("span", "calc-unit", label));
          main.appendChild(p);
        };

        frag.appendChild(el("p", "calc-kicker", text.kicker));
        if (equal) { big(r.n1, text.per_group); }
        else if (groups) { big(r.n1, text.group1); big(r.n2, text.group2); }
        else { big(single, unit); }
        frag.appendChild(main);
        if (groups) { frag.appendChild(el("p", "calc-total", text.total + ": " + whole(r.total) + " " + text.participants)); }
        if (sc === "one" && r.nFinite !== undefined) {
          frag.appendChild(el("p", "calc-total", fill(text.finite, { N: whole(o.population) })));
        }

        if (loss > 0) {
          var line = el("p", "calc-loss");
          line.appendChild(doc.createTextNode(fill(text.with_loss, { loss: lossText }) + ": "));
          if (groups) {
            m1 = Calc.inflate(r.n1, loss);
            m2 = Calc.inflate(r.n2, loss);
            enrol = equal
              ? whole(m1) + " " + text.per_group + ", " + text.total + " " + whole(m1 + m2)
              : text.group1 + " " + whole(m1) + ", " + text.group2 + " " + whole(m2) + ", " + text.total + " " + whole(m1 + m2);
          } else {
            m1 = Calc.inflate(single, loss);
            enrol = whole(m1) + " " + unit;
          }
          line.appendChild(el("strong", "", enrol));
          frag.appendChild(line);
        }

        var power = function () {
          var value = r.power * 100;
          return value > 99.95 ? "> " + percent(fixed(99.9, 1)) : percent(fixed(value, 1));
        };
        var zPair = function () { return "z\u03b1 = " + fixed(r.za, 3) + "; z\u03b2 = " + fixed(r.zb, 3); };
        if (sc === "two" || sc === "paired") {
          fact(facts, text.effect, fixed(r.d, r.d < 0.1 ? 3 : 2));
          fact(facts, text.achieved, power());
          fact(facts, text.approx, fixed(r.approx, 1));
          fact(facts, text.z_used, zPair(), "is-wide");
        } else if (sc === "prop") {
          fact(facts, text.achieved, power());
          fact(facts, text.z_used, zPair(), "is-wide");
        } else {
          fact(facts, text.z_used, "z = " + fixed(r.z, 3));
        }
        frag.appendChild(facts);

        values = { loss: lossText };
        if (sc !== "one") {
          values.side = o.twoSided ? text.side_two : text.side_one;
          values.alpha = trimmed(o.alpha * 100, 4);
          values.power = trimmed(o.power * 100, 4);
        }
        if (sc === "two" || sc === "paired") {
          values.delta = trimmed(Math.abs(o.delta), 4);
          values.sd = trimmed(o.sd, 4);
          values.d = fixed(r.d, r.d < 0.1 ? 3 : 2);
        }
        if (groups) {
          values.n1 = whole(r.n1);
          values.n2 = whole(r.n2);
          values.total = whole(r.total);
        }
        if (sc === "two") {
          sentence = fill(equal ? text.sent_two : text.sent_two_unequal, values);
        } else if (sc === "paired") {
          values.n = whole(r.n);
          sentence = fill(text.sent_paired, values);
        } else if (sc === "prop") {
          values.p1 = trimmed(o.p1 * 100, 2);
          values.p2 = trimmed(o.p2 * 100, 2);
          sentence = fill(equal ? text.sent_prop : text.sent_prop_unequal, values);
        } else {
          values.p = trimmed(o.p * 100, 2);
          values.d = trimmed(o.d * 100, 2);
          values.conf = trimmed(o.conf * 100, 2);
          values.n = whole(single);
          if (r.nFinite !== undefined) { values.N = whole(o.population); }
          sentence = fill(r.nFinite !== undefined ? text.sent_one_finite : text.sent_one, values);
        }
        if (loss > 0) {
          sentence += " " + (groups
            ? fill(text.sent_loss_groups, { loss: lossText, total: whole(m1 + m2) })
            : fill(text.sent_loss_single, { loss: lossText, n: whole(m1) }));
        }

        var box = el("div", "calc-sentence");
        var row = el("p", "calc-copy");
        var said = el("span", "tool-bar-state");
        said.setAttribute("role", "status");
        box.appendChild(el("p", "mini-head", text.sentence));
        box.appendChild(el("p", "calc-sent", sentence));
        row.appendChild(button("btn btn-ghost", text.copy, function () {
          copyText(sentence, function () {
            said.textContent = text.copied;
            window.setTimeout(function () { said.textContent = ""; }, 2500);
          });
        }));
        row.appendChild(said);
        box.appendChild(row);
        frag.appendChild(box);
        show(frag);
      }

      function compute() {
        var sc = scenario();
        var bad = false;
        var o, r, loss;

        form.querySelectorAll(".field-error").forEach(function (box) { setError(box.id.slice(2), ""); });

        var get = function (name, optional) {
          var value = parse(form.elements[name].value);
          if (value === null && optional) { return undefined; }
          if (value === null || isNaN(value)) {
            setError(name, text.err_number);
            bad = true;
            return NaN;
          }
          return PERCENT[name] ? value / 100 : value;
        };

        loss = get("loss", true);
        if (loss === undefined) { loss = 0; }
        if (sc === "one") {
          o = { p: get("p"), d: get("prec"), conf: get("conf"), population: get("population", true) };
        } else {
          o = { alpha: get("alpha"), power: get("power"), twoSided: form.querySelector('input[name="sides"]:checked').value !== "1" };
          if (sc === "two") { o.delta = get("delta"); o.sd = get("sd"); o.ratio = get("ratio"); }
          else if (sc === "paired") { o.delta = get("pdelta"); o.sd = get("psd"); }
          else { o.p1 = get("p1"); o.p2 = get("p2"); o.ratio = get("ratio"); }
        }
        if (bad) {
          show(el("p", "calc-wait", text.waiting));
          return;
        }
        try {
          if (!(loss >= 0 && loss < 1)) { throw new Error("loss"); }
          r = sc === "two" ? Calc.twoMeans(o) : sc === "paired" ? Calc.pairedMeans(o)
            : sc === "prop" ? Calc.twoProportions(o) : Calc.oneProportion(o);
        } catch (err) {
          var code = err && err.message;
          var message = text["err_" + code];
          if (!message) { throw err; }            // beklenmeyen bir hata gizlenmez
          if (setError((FIELD_OF[sc] && FIELD_OF[sc][code]) || code, message)) { show(el("p", "calc-wait", text.waiting)); }
          else { show(el("p", "calc-error", message)); }   // tek bir alana ait olmayan uyarı (ör. sonuç çok büyük)
          return;
        }
        render(sc, o, r, loss);
      }

      function showFields() {
        var sc = scenario();
        holders.forEach(function (box) { box.hidden = box.getAttribute("data-for").split(" ").indexOf(sc) === -1; });
      }

      var later = debounce(compute, 150);
      form.addEventListener("input", function (event) {
        if (event.target.type !== "radio") { later(); }
      });
      form.addEventListener("change", function (event) {
        if (event.target.type === "radio") { showFields(); compute(); }
      });
      form.addEventListener("submit", function (event) { event.preventDefault(); compute(); });
      showFields();
      compute();
    })();
  }

  // ---------------------------------------------------------------- başvuru yolu bulucu
  var wizard = doc.querySelector("[data-wizard]");
  if (wizard) {
    (function () {
      var data = readJson(wizard.querySelector("[data-wizard-data]"));
      var stage = wizard.querySelector("[data-wizard-stage]");
      var next = wizard.querySelector("[data-wizard-next]");
      if (!data || !stage) { return; }
      var labels = data.labels;
      var byId = {};
      var path = [];   // verilen yanıtlar: { q: soru, o: seçilen yanıt }
      data.questions.forEach(function (q) { byId[q.id] = q; });

      function current() {
        var last = path[path.length - 1];
        if (!last) { return { q: data.questions[0] }; }
        return last.o.route !== undefined ? { route: data.routes[last.o.route] } : { q: byId[last.o.next] };
      }

      function draw(focus) {
        var now = current();
        var frag = doc.createDocumentFragment();
        var nav = el("p", "wizard-nav");
        var head;
        if (now.q) {
          frag.appendChild(el("p", "wizard-step", fill(labels.step, { n: path.length + 1 })));
          head = el("h3", "wizard-q", now.q.text);
          frag.appendChild(head);
          if (now.q.hint) { frag.appendChild(el("p", "wizard-hint", now.q.hint)); }
          var options = el("div", "wizard-options");
          now.q.options.forEach(function (option) {
            options.appendChild(button("wizard-option", option.text, function () {
              path.push({ q: now.q, o: option });
              draw(true);
            }));
          });
          frag.appendChild(options);
        } else {
          frag.appendChild(el("p", "wizard-step wizard-step-result", labels.result));
          head = el("h3", "wizard-q", now.route.type);
          frag.appendChild(head);
          var result = el("dl", "wizard-result");
          fact(result, labels.where, now.route.where);
          fact(result, labels.basis, now.route.note);
          frag.appendChild(result);
          var answers = el("div", "wizard-answers");
          var list = el("ol");
          answers.appendChild(el("p", "mini-head", labels.answers));
          path.forEach(function (step) {
            var item = el("li");
            item.appendChild(el("span", "wizard-asked", step.q.text));
            item.appendChild(doc.createTextNode(" "));
            item.appendChild(el("span", "wizard-said", step.o.text));
            list.appendChild(item);
          });
          answers.appendChild(list);
          frag.appendChild(answers);
        }
        if (path.length) {
          nav.appendChild(button("btn btn-quiet", labels.back, function () { path.pop(); draw(true); }));
          if (!now.q) { nav.appendChild(button("btn btn-ghost", labels.restart, function () { path = []; draw(true); })); }
          frag.appendChild(nav);
        }
        stage.textContent = "";
        stage.appendChild(frag);
        if (next) { next.hidden = !!now.q; }
        if (focus) {      // klavye ve ekran okuyucu yeni soruya ya da sonuca taşınır
          head.tabIndex = -1;
          head.focus();
        }
      }

      function fact(list, label, value) {
        var row = el("div");
        row.appendChild(el("dt", "", label));
        row.appendChild(el("dd", "", value));
        list.appendChild(row);
      }

      draw(false);
    })();
  }

  // ---------------------------------------------------------------- istatistiksel test seçici
  var chooser = doc.querySelector("[data-chooser]");
  if (chooser) {
    (function () {
      var outBox = chooser.querySelector("[data-chooser-out]");
      var table = doc.querySelector("[data-chooser-table]");
      var rows = table ? Array.prototype.slice.call(table.querySelectorAll("tbody tr")) : [];
      var selects = chooser.querySelectorAll("[data-chooser-select]");

      function chosen(name) {
        var select = chooser.querySelector('[data-chooser-select="' + name + '"]');
        return select ? select.value : "";
      }

      function update() {
        var outcome = chosen("outcome");
        var design = chosen("design");
        var fits = function (row, both) {
          return (!outcome || row.getAttribute("data-outcome") === outcome) &&
            (!both || !design || row.getAttribute("data-design") === design);
        };
        var exact = rows.filter(function (row) { return fits(row, true); });
        // Seçilen birleşim çizelgede yoksa çizelge boş kalmasın: aynı sonuç değişkeninin satırları görünür.
        var visible = exact.length ? exact : rows.filter(function (row) { return fits(row, false); });
        rows.forEach(function (row) { row.hidden = visible.indexOf(row) === -1; });

        outBox.textContent = "";
        if (!outcome || !design) {
          outBox.appendChild(el("p", "calc-wait", chooser.getAttribute("data-pick")));
          return;
        }
        if (!exact.length) {
          outBox.appendChild(el("p", "calc-wait", chooser.getAttribute("data-none")));
          return;
        }
        outBox.appendChild(el("p", "calc-kicker", chooser.getAttribute("data-result")));
        outBox.appendChild(el("p", "chooser-test", exact[0].querySelector(".test-name").textContent));
        var note = exact[0].querySelector(".cell-note");
        if (note) {
          var p = el("p", "chooser-note");
          Array.prototype.forEach.call(note.childNodes, function (child) { p.appendChild(child.cloneNode(true)); });
          outBox.appendChild(p);
        }
      }

      selects.forEach(function (select) { select.addEventListener("change", update); });
      update();
    })();
  }

  // ---------------------------------------------------------------- araştırma planı
  var plan = doc.querySelector("[data-plan]");
  if (plan) {
    (function () {
      var key = plan.getAttribute("data-key");
      var fields = plan.querySelectorAll("[data-plan-field]");
      var state = plan.querySelector("[data-plan-state]");
      var saved = store.read(key) || {};
      var timer = null;

      fields.forEach(function (area) {
        if (typeof saved[area.name] === "string") { area.value = saved[area.name]; }
        grow(area);
        mirror(area);
      });

      var save = debounce(function () {
        var data = {};
        fields.forEach(function (area) { if (area.value) { data[area.name] = area.value; } });
        if (!Object.keys(data).length) { store.clear(key); return; }
        if (store.write(key, data) && state) {
          state.textContent = plan.getAttribute("data-saved");
          window.clearTimeout(timer);
          timer = window.setTimeout(function () { state.textContent = ""; }, 2500);
        }
      }, 400);

      plan.addEventListener("input", function (event) {
        if (event.target.hasAttribute("data-plan-field")) { grow(event.target); mirror(event.target); save(); }
      });
      plan.addEventListener("submit", function (event) { event.preventDefault(); });
      window.addEventListener("beforeprint", function () { fields.forEach(grow); });

      plan.querySelector("[data-plan-print]").addEventListener("click", function () { window.print(); });
      plan.querySelector("[data-plan-clear]").addEventListener("click", function () {
        if (!window.confirm(plan.getAttribute("data-confirm"))) { return; }
        fields.forEach(function (area) { area.value = ""; grow(area); mirror(area); });
        store.clear(key);
        if (state) { state.textContent = ""; }
      });
      plan.querySelector("[data-plan-download]").addEventListener("click", function () {
        var lines = [plan.getAttribute("data-title"),
          plan.getAttribute("data-date") + ": " + new Date().toLocaleDateString(lang), ""];
        plan.querySelectorAll(".plan-section").forEach(function (section) {
          lines.push(section.querySelector("h2").textContent.toLocaleUpperCase(lang), "");
          section.querySelectorAll("[data-plan-field]").forEach(function (area) {
            var label = plan.querySelector('label[for="' + area.id + '"]');
            lines.push(label ? label.textContent : area.name, area.value.trim() || "-", "");
          });
        });
        download(plan.getAttribute("data-filename") + ".txt", lines.join("\r\n"));
      });
    })();
  }

  // ---------------------------------------------------------------- başvuru denetim listesi
  var checks = doc.querySelector("[data-checks]");
  if (checks) {
    (function () {
      var key = checks.getAttribute("data-key");
      var boxes = checks.querySelectorAll("[data-check]");
      var progress = checks.querySelector("[data-checks-progress]");
      var done = store.read(key);
      if (!Array.isArray(done)) { done = []; }
      boxes.forEach(function (box) { box.checked = done.indexOf(box.getAttribute("data-check")) !== -1; });

      function update(save) {
        var on = [];
        boxes.forEach(function (box) { if (box.checked) { on.push(box.getAttribute("data-check")); } });
        if (progress) { progress.textContent = fill(checks.getAttribute("data-progress"), { done: on.length, all: boxes.length }); }
        if (!save) { return; }
        if (on.length) { store.write(key, on); } else { store.clear(key); }
      }

      checks.addEventListener("change", function (event) {
        if (event.target.hasAttribute("data-check")) { update(true); }
      });
      checks.querySelector("[data-checks-reset]").addEventListener("click", function () {
        boxes.forEach(function (box) { box.checked = false; });
        update(true);
      });
      checks.querySelector("[data-checks-print]").addEventListener("click", function () { window.print(); });
      update(false);
    })();
  }

  // ---------------------------------------------------------------- yeterlilik haritası
  // Değerlendirme bu tarayıcının dışına çıkmaz: ne bir sunucuya gönderilir ne de başka bir yerde saklanır.
  var comp = doc.querySelector("[data-comp]");
  if (comp) {
    (function () {
      var text = readJson(comp.querySelector("[data-comp-text]")) || {};
      var key = comp.getAttribute("data-key");
      var summary = comp.querySelector("[data-comp-summary]");
      var saved = store.read(key) || {};
      var domains = Array.prototype.map.call(comp.querySelectorAll("[data-domain]"), function (item) {
        var n = item.getAttribute("data-domain");
        return { n: n, item: item, radios: item.querySelectorAll('input[name="now-' + n + '"]'),
          target: item.querySelector("select"), step: item.querySelector("textarea"),
          row: comp.querySelector('[data-profile="' + n + '"]'),
          print: comp.querySelectorAll('[data-print-row="' + n + '"] td') };   // yazdırılan çizelgedeki satır
      });

      function level(value) {
        var n = parseInt(value, 10);
        return n >= 0 && n <= 3 ? n : null;
      }

      function read(d) {
        var now = null;
        d.radios.forEach(function (radio) { if (radio.checked) { now = level(radio.value); } });
        return { now: now, target: d.target.value === "" ? null : level(d.target.value), step: d.step.value };
      }

      function update(save) {
        var data = {};
        var done = 0;
        var goals = 0;
        domains.forEach(function (d) {
          var value = read(d);
          var bits = [];
          var mark = d.row.querySelector(".profile-target");
          d.row.querySelector(".profile-now").setAttribute("data-level", value.now === null ? "0" : String(value.now));
          mark.hidden = value.target === null;
          if (value.target !== null) { mark.setAttribute("data-level", String(value.target)); }
          if (value.now !== null) { done += 1; bits.push(text.now + ": " + text.levels[value.now]); }
          if (value.target !== null) { goals += 1; bits.push(text.target + ": " + text.levels[value.target]); }
          d.row.querySelector(".profile-state").textContent = bits.length ? bits.join(" \u00b7 ") : text.none;
          d.item.classList.toggle("is-done", value.now !== null);
          if (d.print.length === 3) {
            d.print[0].textContent = value.now === null ? "" : text.levels[value.now];
            d.print[1].textContent = value.target === null ? "" : text.levels[value.target];
            d.print[2].textContent = value.step;
          }
          if (value.now !== null || value.target !== null || value.step) { data[d.n] = value; }
        });
        summary.textContent = done || goals ? fill(text.summary, { done: done, all: domains.length, goals: goals }) : text.empty;
        if (!save) { return; }
        if (Object.keys(data).length) { store.write(key, data); } else { store.clear(key); }
      }

      domains.forEach(function (d) {
        var value = saved[d.n];
        if (value && typeof value === "object") {
          d.radios.forEach(function (radio) { radio.checked = level(value.now) !== null && String(level(value.now)) === radio.value; });
          if (level(value.target) !== null && level(value.target) > 0) { d.target.value = String(level(value.target)); }
          if (typeof value.step === "string") { d.step.value = value.step; }
        }
        grow(d.step);
      });

      var later = debounce(function () { update(true); }, 400);
      comp.addEventListener("change", function () { update(true); });
      comp.addEventListener("input", function (event) {
        if (event.target.tagName === "TEXTAREA") { grow(event.target); later(); }
      });
      comp.addEventListener("submit", function (event) { event.preventDefault(); });
      window.addEventListener("beforeprint", function () { update(false); });
      comp.querySelector("[data-comp-print]").addEventListener("click", function () { update(false); window.print(); });
      comp.querySelector("[data-comp-reset]").addEventListener("click", function () {
        if (!window.confirm(text.confirm)) { return; }
        comp.reset();
        store.clear(key);
        domains.forEach(function (d) { grow(d.step); });
        update(false);
      });
      update(false);
    })();
  }

  // ---------------------------------------------------------------- site içi arama
  var search = doc.querySelector("[data-search]");
  if (search) {
    (function () {
      var text = readJson(search.querySelector("[data-search-text]")) || {};
      var index = readJson(search.querySelector("[data-search-index]")) || [];
      var input = search.querySelector("[data-search-input]");
      var list = search.querySelector("[data-search-results]");
      var count = search.querySelector("[data-search-count]");
      var form = search.querySelector("form");
      var all = doc.querySelector("[data-search-all]");
      var LIMIT = 40;
      if (!input || !list) { return; }

      index.forEach(function (entry, i) {
        entry.i = i;
        entry.ft = fold(entry.t);
        entry.fa = fold(entry.a || "");
        entry.fx = fold(entry.x);
      });

      // Başlıktaki eşleşme özetteki eşleşmeden değerlidir; aranan her sözcük kayıtta geçmelidir.
      function score(entry, words, whole) {
        var total = 0;
        var k, at, points;
        for (k = 0; k < words.length; k += 1) {
          at = entry.ft.indexOf(words[k]);
          if (at === 0) { points = 8; }
          else if (at > 0) { points = /[\s(\/.-]/.test(entry.ft.charAt(at - 1)) ? 6 : 4; }
          else if (entry.fa.indexOf(words[k]) !== -1) { points = 3; }
          else if (entry.fx.indexOf(words[k]) !== -1) { points = 1; }
          else { return 0; }
          total += points;
        }
        if (entry.ft === whole) { total += 4; }
        if (entry.k === "page" || entry.k === "tool") { total += 1; }
        return total;
      }

      // Eşleşen parçaları <mark> içine alır. fold() harf sayısını değiştirmez; değiştirdiği ender durumda işaretlenmez.
      function mark(node, value, words) {
        var folded = fold(value);
        var spans = [];
        var pos = 0;
        if (folded.length === value.length) {
          words.forEach(function (word) {
            var from = 0;
            var at = folded.indexOf(word, from);
            while (at !== -1) {
              spans.push([at, at + word.length]);
              from = at + word.length;
              at = folded.indexOf(word, from);
            }
          });
        }
        spans.sort(function (a, b) { return a[0] - b[0]; });
        spans.forEach(function (span) {
          var start = Math.max(span[0], pos);
          if (span[1] <= start) { return; }
          if (start > pos) { node.appendChild(doc.createTextNode(value.slice(pos, start))); }
          node.appendChild(el("mark", "", value.slice(start, span[1])));
          pos = span[1];
        });
        if (pos < value.length) { node.appendChild(doc.createTextNode(value.slice(pos))); }
      }

      function remember(query) {
        try {
          window.history.replaceState(null, "", query ? "?q=" + encodeURIComponent(query) : window.location.pathname);
        } catch (e) { /* adres çubuğu güncellenemedi; arama yine çalışır */ }
      }

      function run() {
        var query = input.value.trim();
        var words = fold(query).split(/\s+/).filter(Boolean);
        var hits = [];
        list.textContent = "";
        remember(query);
        if (!words.length) {
          count.textContent = "";
          if (all) { all.hidden = false; }
          return;
        }
        index.forEach(function (entry) {
          var points = score(entry, words, words.join(" "));
          if (points) { hits.push({ entry: entry, points: points }); }
        });
        hits.sort(function (a, b) { return b.points - a.points || a.entry.i - b.entry.i; });
        if (all) { all.hidden = hits.length > 0; }
        if (!hits.length) { count.textContent = text.none; return; }
        count.textContent = (hits.length === 1 ? text.count_one : fill(text.count, { n: hits.length })) +
          (hits.length > LIMIT ? " " + fill(text.more, { n: LIMIT }) : "");
        hits.slice(0, LIMIT).forEach(function (hit) {
          var entry = hit.entry;
          var item = el("li", "sr");
          var link = el("a");
          var title = el("span", "sr-title");
          var body = el("span", "sr-text");
          link.href = entry.u;
          link.appendChild(el("span", "sr-kind", text.kinds[entry.k] || ""));
          mark(title, entry.t, words);
          link.appendChild(title);
          if (entry.x) {
            mark(body, entry.x, words);
            link.appendChild(body);
          }
          item.appendChild(link);
          list.appendChild(item);
        });
      }

      var initial = null;
      try { initial = new URLSearchParams(window.location.search).get("q"); } catch (e) { /* eski tarayıcı */ }
      if (initial) { input.value = initial; }
      input.addEventListener("input", debounce(run, 120));
      if (form) { form.addEventListener("submit", function (event) { event.preventDefault(); run(); }); }
      run();
      if (!initial && !window.location.hash) { input.focus(); }
    })();
  }
})();
