/* Sitenin küçük etkileşimleri: tema, menü, dil şeridi, arama ve süzgeç, açılır yanıtlar, günün terimi, yazdırma,
   içindekiler işareti, öneri formu.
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
  // İki düğme vardır: üst bilgideki simge ve dar ekranda menünün içindeki yazılı satır. İkisi aynı işi yapar.
  var themeBtns = Array.prototype.slice.call(doc.querySelectorAll(".theme-toggle"));

  // Site açık temayla açılır; koyu tema yalnızca bu düğmeyle seçilir.
  function currentTheme() {
    return root.getAttribute("data-theme") === "dark" ? "dark" : "light";
  }

  function syncTheme(forced) {
    var next = currentTheme() === "dark" ? "light" : "dark";
    themeBtns.forEach(function (btn) {
      var label = btn.getAttribute("data-label-" + next);
      var text = btn.querySelector(".theme-row-label");
      if (text) { text.textContent = label; } else { btn.setAttribute("aria-label", label); }
    });
    if (forced) {
      doc.querySelectorAll('meta[name="theme-color"]').forEach(function (meta) {
        meta.setAttribute("content", forced === "dark" ? "#0A131B" : "#F3F6F7");
      });
    }
  }

  themeBtns.forEach(function (btn) {
    btn.addEventListener("click", function () {
      var next = currentTheme() === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      store.set("site-theme", next);
      syncTheme(next);
    });
  });
  syncTheme(root.getAttribute("data-theme"));

  // ---------------------------------------------------------------- menü
  // Geniş ekranda gruplar (ör. Rehberler) düğmeyle açılan küçük menülerdir ve aynı anda yalnızca biri açık kalır.
  // Dar ekranda bütün menü tek düğmeyle açılır; yalnızca bulunulan sayfanın grubu açık gelir.
  var header = doc.querySelector(".site-header");
  var navBtn = doc.querySelector(".nav-toggle");
  var groups = Array.prototype.slice.call(doc.querySelectorAll(".nav-group"));
  var wide = window.matchMedia("(min-width: 62rem)");

  function setGroup(group, open) {
    group.classList.toggle("is-open", open);
    group.querySelector(".nav-btn").setAttribute("aria-expanded", open ? "true" : "false");
  }

  function setGroups(open, except) {
    groups.forEach(function (group) {
      if (group !== except) { setGroup(group, open); }
    });
  }

  function setNav(open) {
    header.classList.toggle("nav-open", open);
    navBtn.setAttribute("aria-expanded", open ? "true" : "false");
    navBtn.setAttribute("aria-label", navBtn.getAttribute(open ? "data-label-close" : "data-label-open"));
    groups.forEach(function (group) {
      setGroup(group, open && !wide.matches && group.classList.contains("is-current"));
    });
  }

  groups.forEach(function (group) {
    group.querySelector(".nav-btn").addEventListener("click", function () {
      var open = !group.classList.contains("is-open");
      if (wide.matches) { setGroups(false, group); }
      setGroup(group, open);
    });
    group.addEventListener("focusout", function (event) {
      if (wide.matches && event.relatedTarget && !group.contains(event.relatedTarget)) { setGroup(group, false); }
    });
  });

  doc.addEventListener("click", function (event) {
    if (!wide.matches) { return; }
    groups.forEach(function (group) {
      if (!group.contains(event.target)) { setGroup(group, false); }
    });
  });

  if (header && navBtn) {
    navBtn.addEventListener("click", function () { setNav(!header.classList.contains("nav-open")); });
    doc.addEventListener("keydown", function (event) {
      if (event.key !== "Escape") { return; }
      var openGroup = wide.matches ? doc.querySelector(".nav-group.is-open") : null;
      if (openGroup) {
        setGroup(openGroup, false);
        openGroup.querySelector(".nav-btn").focus();
      } else if (header.classList.contains("nav-open")) {
        setNav(false);
        navBtn.focus();
      }
    });
    var onWidth = function () { setNav(false); };
    if (wide.addEventListener) { wide.addEventListener("change", onWidth); } else if (wide.addListener) { wide.addListener(onWidth); }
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
    // Yeterlilik alanı ve düzey seçimleri: her öğe data-domain ve data-level taşır.
    var facets = Array.prototype.slice.call(bar.querySelectorAll("[data-facet]"));
    var clear = bar.querySelector("[data-facet-clear]");
    var group = "all";

    function facetsOk(item) {
      return facets.every(function (select) {
        return !select.value || item.getAttribute("data-" + select.getAttribute("data-facet")) === select.value;
      });
    }

    function groupOf(item) {
      var holder = item.closest("[data-group]");
      return holder ? holder.getAttribute("data-group") : "";
    }

    function apply() {
      var words = fold(input.value).split(/\s+/).filter(Boolean);
      var shown = 0;
      items.forEach(function (item) {
        var text = item.getAttribute("data-text");
        var ok = (group === "all" || groupOf(item) === group) && facetsOk(item) &&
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
      facets.forEach(function (select) { select.classList.toggle("is-set", !!select.value); });
      if (clear) { clear.hidden = !facets.some(function (select) { return select.value; }); }
      if (empty) { empty.hidden = shown !== 0; }
      if (count) {
        count.textContent = shown === 1 ? bar.getAttribute("data-count-one")
          : bar.getAttribute("data-count").replace("{n}", String(shown));
      }
    }

    function setFilter(value) {
      group = value;
      chips.forEach(function (chip) {
        var on = chip.getAttribute("data-filter") === value;
        chip.classList.toggle("is-on", on);
        chip.setAttribute("aria-pressed", on ? "true" : "false");
      });
    }

    chips.forEach(function (chip) {
      chip.addEventListener("click", function () {
        setFilter(chip.getAttribute("data-filter"));
        apply();
      });
    });
    input.addEventListener("input", apply);
    facets.forEach(function (select) { select.addEventListener("change", apply); });

    function clearFacets() {
      facets.forEach(function (select) { select.value = ""; });
    }

    if (clear) {
      clear.addEventListener("click", function () {
        clearFacets();
        apply();
        if (facets[0]) { facets[0].focus(); }
      });
    }

    // Süzgeç açıkken gizli kalan bir terime bağlantı verilirse süzgeci kaldır ve terime git.
    function reveal() {
      var id = decodeURIComponent(window.location.hash.slice(1));
      var target = id ? doc.getElementById(id) : null;
      if (target && list.contains(target) && (target.hidden || target.closest("[hidden]"))) {
        input.value = "";
        setFilter("all");
        clearFacets();
        apply();
        target.scrollIntoView();
      }
    }
    window.addEventListener("hashchange", reveal);

    // Adres süzgeci taşıyabilir: ?q=sözcük, ?d=alan (1-8), ?l=düzey (1-3). Yeterlilik haritasındaki sayılar böyle bağlanır.
    var params = null;
    try { params = new URLSearchParams(window.location.search); } catch (e) { /* eski tarayıcı */ }
    if (params) {
      if (params.get("q")) { input.value = params.get("q"); }
      facets.forEach(function (select) {
        var value = params.get(select.getAttribute("data-param")) || "";
        if (!/^[1-9]$/.test(value)) { return; }
        var option = select.querySelector('option[value="' + value + '"]');
        if (option && !option.disabled) { select.value = value; }
      });
    }
    apply();
    reveal();
  });

  // ---------------------------------------------------------------- açılır yanıtlar
  // Adres bir soruyu gösteriyorsa (ör. .../sss/#kayit) o sorunun yanıtı açık gelir.
  function openTarget() {
    var target = null;
    try { target = doc.getElementById(decodeURIComponent(window.location.hash.slice(1))); } catch (e) { target = null; }
    if (target && target.tagName === "DETAILS") { target.open = true; }
  }
  window.addEventListener("hashchange", openTarget);
  openTarget();

  // Kâğıtta kapalı yanıt görünmez: yazdırırken hepsi açılır, sonra eski haline döner.
  var opened = [];
  window.addEventListener("beforeprint", function () {
    opened = Array.prototype.slice.call(doc.querySelectorAll("details:not([open])"));
    opened.forEach(function (item) { item.open = true; });
  });
  window.addEventListener("afterprint", function () {
    opened.forEach(function (item) { item.open = false; });
    opened = [];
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

  // ---------------------------------------------------------------- yazdırma düğmeleri
  doc.addEventListener("click", function (event) {
    var target = event.target;
    if (target && target.closest && target.closest("[data-print]")) { window.print(); }
  });

  // ---------------------------------------------------------------- içindekiler
  // Uzun sayfalardaki içindekiler listesinde, o an okunan bölümün bağlantısını işaretler.
  var spy = doc.querySelector("[data-spy]");
  if (spy && "IntersectionObserver" in window) {
    var spyLinks = {};
    var spyOrder = [];
    var spySeen = {};
    spy.querySelectorAll('a[href^="#"]').forEach(function (link) {
      var id = link.getAttribute("href").slice(1);
      if (doc.getElementById(id)) { spyLinks[id] = link; spyOrder.push(id); }
    });
    var spyWatch = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) { spySeen[entry.target.id] = entry.isIntersecting; });
      var current = spyOrder.filter(function (id) { return spySeen[id]; })[0];
      if (!current) { return; }
      spyOrder.forEach(function (id) {
        if (id === current) { spyLinks[id].setAttribute("aria-current", "location"); }
        else { spyLinks[id].removeAttribute("aria-current"); }
      });
    }, { rootMargin: "-18% 0px -62% 0px" });
    spyOrder.forEach(function (id) { spyWatch.observe(doc.getElementById(id)); });
  }

  // ---------------------------------------------------------------- kayan çizelgeler
  // Yatay kayan çizelge kutusu klavyeyle kaydırılabilsin diye odaklanabilir gelir (tabindex, rol, ad).
  // Kutu taşmıyorsa bu özellikler kaldırılır; böylece Tab tuşu gereksiz yere çizelgelerde durmaz.
  var scrollers = Array.prototype.slice.call(doc.querySelectorAll("[data-scroll]"));
  function syncScrollers() {
    scrollers.forEach(function (box) {
      var over = box.scrollWidth > box.clientWidth + 1;
      if (over === box.hasAttribute("tabindex")) { return; }
      if (over) {
        box.setAttribute("tabindex", "0");
        box.setAttribute("role", "group");
        box.setAttribute("aria-label", box.getAttribute("data-scroll"));
      } else {
        box.removeAttribute("tabindex");
        box.removeAttribute("role");
        box.removeAttribute("aria-label");
      }
    });
  }
  if (scrollers.length) {
    syncScrollers();
    if ("ResizeObserver" in window) {
      var scrollWatch = new ResizeObserver(syncScrollers);
      scrollers.forEach(function (box) {
        scrollWatch.observe(box);
        if (box.firstElementChild) { scrollWatch.observe(box.firstElementChild); }
      });
    } else {
      window.addEventListener("resize", syncScrollers);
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
