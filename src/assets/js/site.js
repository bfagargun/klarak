/* Sitenin küçük etkileşimleri: tema, menü, dil şeridi, arama ve süzgeç, günün terimi, öneri formu.
   Betik çalışmasa da bütün içerik okunur. Çerez kullanılmaz; yalnızca tema ve dil şeridi tercihi
   tarayıcının kendi belleğinde (localStorage) saklanır. */
(function () {
  "use strict";

  var doc = document;
  var root = doc.documentElement;
  var store = {
    get: function (key) { try { return window.localStorage.getItem(key); } catch (e) { return null; } },
    set: function (key, value) { try { window.localStorage.setItem(key, value); } catch (e) { /* bellek kapalı olabilir */ } }
  };

  // ---------------------------------------------------------------- tema
  var themeBtn = doc.querySelector(".theme-toggle");
  var darkQuery = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;

  function currentTheme() {
    var set = root.getAttribute("data-theme");
    if (set === "dark" || set === "light") { return set; }
    return darkQuery && darkQuery.matches ? "dark" : "light";
  }

  function syncTheme(forced) {
    if (themeBtn) {
      var next = currentTheme() === "dark" ? "light" : "dark";
      themeBtn.setAttribute("aria-label", themeBtn.getAttribute("data-label-" + next));
    }
    if (forced) {
      doc.querySelectorAll('meta[name="theme-color"]').forEach(function (meta) {
        meta.setAttribute("content", forced === "dark" ? "#0A131B" : "#F3F6F7");
      });
    }
  }

  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      var next = currentTheme() === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      store.set("site-theme", next);
      syncTheme(next);
    });
    if (darkQuery && darkQuery.addEventListener) {
      darkQuery.addEventListener("change", function () { syncTheme(); });
    }
  }
  syncTheme(root.getAttribute("data-theme"));

  // ---------------------------------------------------------------- menü (dar ekran)
  var header = doc.querySelector(".site-header");
  var navBtn = doc.querySelector(".nav-toggle");

  function setNav(open) {
    header.classList.toggle("nav-open", open);
    navBtn.setAttribute("aria-expanded", open ? "true" : "false");
    navBtn.setAttribute("aria-label", navBtn.getAttribute(open ? "data-label-close" : "data-label-open"));
  }

  if (header && navBtn) {
    navBtn.addEventListener("click", function () { setNav(!header.classList.contains("nav-open")); });
    doc.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && header.classList.contains("nav-open")) {
        setNav(false);
        navBtn.focus();
      }
    });
  }

  // ---------------------------------------------------------------- dil şeridi
  var hint = doc.querySelector(".lang-hint");
  if (hint && !store.get("site-lang-hint")) {
    var browserLang = (navigator.language || "").toLowerCase().slice(0, 2);
    if (browserLang === hint.getAttribute("data-for")) {
      hint.hidden = false;
      hint.querySelector(".lang-hint-close").addEventListener("click", function () {
        hint.hidden = true;
        store.set("site-lang-hint", "1");
      });
    }
  }

  // ---------------------------------------------------------------- arama ve süzgeç
  // Aramada Türkçe harfler sadeleştirilir: "korleme" yazan "körleme" terimini bulur.
  // Aynı kural src/templates.py içindeki fold() işlevinde de vardır.
  var FOLD = { "ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u", "â": "a", "î": "i", "û": "u", "é": "e" };

  function fold(text) {
    return text.replace(/I/g, "ı").replace(/İ/g, "i").toLowerCase()
      .replace(/[çğıöşüâîûé]/g, function (ch) { return FOLD[ch]; });
  }

  doc.querySelectorAll("[data-filter-root]").forEach(function (bar) {
    var scope = bar.parentNode;
    var input = bar.querySelector("[data-filter-input]");
    var chips = bar.querySelectorAll("[data-filter]");
    var count = bar.querySelector("[data-filter-count]");
    var list = scope.querySelector("[data-filter-items]");
    var empty = scope.querySelector("[data-filter-empty]");
    if (!input || !list) { return; }
    var items = list.querySelectorAll("[data-text]");
    var boxes = list.querySelectorAll(".res-group, [data-letter]");
    var letters = scope.querySelectorAll(".az a");
    var group = "all";

    function groupOf(item) {
      var holder = item.closest("[data-group]");
      return holder ? holder.getAttribute("data-group") : "";
    }

    function apply() {
      var words = fold(input.value).split(/\s+/).filter(Boolean);
      var shown = 0;
      items.forEach(function (item) {
        var text = item.getAttribute("data-text");
        var ok = (group === "all" || groupOf(item) === group) &&
          words.every(function (word) { return text.indexOf(word) !== -1; });
        item.hidden = !ok;
        if (ok) { shown += 1; }
      });
      boxes.forEach(function (box) {
        box.hidden = !box.querySelector("[data-text]:not([hidden])");
      });
      letters.forEach(function (link) {
        var target = doc.getElementById(link.getAttribute("href").slice(1));
        var off = !target || target.closest("[data-letter]").hidden;
        link.parentNode.classList.toggle("is-off", off);
        if (off) { link.setAttribute("aria-disabled", "true"); link.tabIndex = -1; }
        else { link.removeAttribute("aria-disabled"); link.removeAttribute("tabindex"); }
      });
      if (empty) { empty.hidden = shown !== 0; }
      if (count) {
        count.textContent = shown === 1 ? bar.getAttribute("data-count-one")
          : bar.getAttribute("data-count").replace("{n}", String(shown));
      }
    }

    function setGroup(value) {
      group = value;
      chips.forEach(function (chip) {
        var on = chip.getAttribute("data-filter") === value;
        chip.classList.toggle("is-on", on);
        chip.setAttribute("aria-pressed", on ? "true" : "false");
      });
    }

    chips.forEach(function (chip) {
      chip.addEventListener("click", function () {
        setGroup(chip.getAttribute("data-filter"));
        apply();
      });
    });
    input.addEventListener("input", apply);

    // Süzgeç açıkken gizli kalan bir terime bağlantı verilirse süzgeci kaldır ve terime git.
    function reveal() {
      var id = decodeURIComponent(window.location.hash.slice(1));
      var target = id ? doc.getElementById(id) : null;
      if (target && list.contains(target) && (target.hidden || target.closest("[hidden]"))) {
        input.value = "";
        setGroup("all");
        apply();
        target.scrollIntoView();
      }
    }
    window.addEventListener("hashchange", reveal);

    var query = null;
    try { query = new URLSearchParams(window.location.search).get("q"); } catch (e) { /* eski tarayıcı */ }
    if (query) { input.value = query; }
    apply();
  });

  // ---------------------------------------------------------------- günün terimi
  var tod = doc.querySelector(".tod");
  var todData = doc.getElementById("tod-data");
  if (tod && todData) {
    var pool = [];
    try { pool = JSON.parse(todData.textContent); } catch (e) { pool = []; }
    var body = tod.querySelector(".tod-body");
    var openLink = tod.querySelector(".tod-open");
    var shuffle = tod.querySelector(".tod-shuffle");
    var other = root.lang === "tr" ? "en" : "tr";
    var glossary = tod.getAttribute("data-glossary");
    var index = 0;

    var show = function (i) {
      var term = pool[i];
      if (!term) { return; }
      index = i;
      var name = doc.createElement("p");
      name.className = "tod-term";
      name.textContent = term.t;
      var pair = doc.createElement("p");
      pair.className = "tod-other";
      pair.lang = other;
      var tag = doc.createElement("span");
      tag.className = "tag";
      tag.textContent = other.toUpperCase();
      pair.appendChild(tag);
      pair.appendChild(doc.createTextNode(" " + term.o));
      var def = doc.createElement("p");
      def.className = "tod-def";
      def.innerHTML = term.d; // tanım, site üretilirken hazırlanan güvenli HTML'dir
      body.textContent = "";
      body.appendChild(name);
      body.appendChild(pair);
      body.appendChild(def);
      openLink.setAttribute("href", glossary + "#" + term.a);
    };

    if (pool.length && body && openLink) {
      var now = new Date();
      var day = Math.floor((now.getTime() - now.getTimezoneOffset() * 60000) / 86400000);
      show(day % pool.length);
      if (shuffle && pool.length > 1) {
        shuffle.hidden = false;
        shuffle.addEventListener("click", function () {
          var next = index;
          while (next === index) { next = Math.floor(Math.random() * pool.length); }
          body.setAttribute("aria-live", "polite");
          show(next);
        });
      }
    }
  }

  // ---------------------------------------------------------------- öneri formu
  // Siteye veri göndermez; ziyaretçinin kendi e-posta programında hazır bir taslak açar.
  var form = doc.getElementById("suggest");
  if (form) {
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      var fields = form.elements;
      var lines = [];
      ["kind", "title", "link", "note", "name"].forEach(function (key) {
        var field = fields[key];
        if (!field || !field.value) { return; }
        var label = form.querySelector('label[for="' + field.id + '"]');
        lines.push((label ? label.textContent : key) + ": " + field.value);
      });
      var subject = "[" + form.getAttribute("data-subject") + "] " + fields.kind.value + ": " + fields.title.value;
      window.location.href = "mailto:" + form.getAttribute("data-mail") +
        "?subject=" + encodeURIComponent(subject) + "&body=" + encodeURIComponent(lines.join("\n\n"));
    });
  }
})();
