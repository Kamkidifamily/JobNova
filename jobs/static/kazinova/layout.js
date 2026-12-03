/* KaziNova layout helper:
   1) when the sidebar is hidden on a laptop/desktop, the page re-flows to use the full width (no empty half)
   2) the top bar hides when you scroll down and comes back when you scroll up */
(function () {
  var mq = window.matchMedia("(max-width:1024px)");
  var touched = [];

  function findSide() {
    if (typeof window.knFindSide === "function") return window.knFindSide();
    var c = Array.prototype.filter.call(document.querySelectorAll(".sidebar, .side-nav, aside"), function (el) {
      return !el.closest("main .card, main section, .kn-scene, form") && el.querySelectorAll("a[href]").length >= 3;
    });
    return c[0] || null;
  }
  function set(el, prop, val) {
    touched.push([el, prop, el.style.getPropertyValue(prop), el.style.getPropertyPriority(prop)]);
    el.style.setProperty(prop, val, "important");
  }
  function restore() {
    touched.reverse().forEach(function (t) {
      if (t[2]) t[0].style.setProperty(t[1], t[2], t[3]); else t[0].style.removeProperty(t[1]);
    });
    touched = [];
  }
  function skip(c) {
    if (/kn-nav-toggle|kn-nav-scrim|kn-theme-picker|kn-admin-pill/.test(c.className || "")) return true;
    var t = c.tagName;
    return t === "SCRIPT" || t === "STYLE" || t === "LINK" || t === "TEMPLATE";
  }

  /* ---------- 1. full-width layout when the sidebar is collapsed ---------- */
  function layout() {
    restore();
    var side = findSide();
    if (!side || mq.matches || !document.body.classList.contains("kn-nav-collapsed")) return;
    var el = side;
    while (el && el !== document.body && el !== document.documentElement) {
      var p = el.parentElement;
      if (!p) break;
      var pcs = getComputedStyle(p);
      var grid = pcs.display.indexOf("grid") > -1;
      if (grid) { set(p, "grid-template-columns", "minmax(0,1fr)"); set(p, "grid-template-areas", "none"); }
      Array.prototype.forEach.call(p.children, function (c) {
        if (c === el || skip(c)) return;
        var cs = getComputedStyle(c);
        if (cs.display === "none") return;
        var isBar = /header|topbar|navbar/i.test(c.tagName + " " + c.className);
        if (cs.position === "fixed" && !isBar) return;
        if (grid) set(c, "grid-column", "1 / -1");
        if (parseFloat(cs.marginLeft) > 40) set(c, "margin-left", "0px");
        if ((cs.position === "fixed" || cs.position === "sticky" || cs.position === "absolute") && parseFloat(cs.left) > 40) set(c, "left", "0px");
        if (cs.position === "fixed" && isBar) set(c, "width", "100%");
        else if (parseFloat(cs.width) < window.innerWidth * 0.85) {
          set(c, "width", "auto"); set(c, "flex", "1 1 auto");
        }
        set(c, "max-width", "none");
      });
      el = p;
    }
    /* keep the floating toggle clear of the top bar's contents */
    var bar = topBar();
    if (bar) set(bar, "padding-left", "calc(4.25rem + env(safe-area-inset-left))");
  }

  /* ---------- 2. hide the top bar on scroll down, show on scroll up ---------- */
  function topBar() {
    var c = document.querySelectorAll("body > header, .topbar, .navbar, .site-header, .app-header, main > header, header");
    for (var i = 0; i < c.length; i++) {
      var h = c[i];
      if (h.closest("aside, .sidebar, .side-nav, .card, .kn-scene")) continue;
      if (h.querySelector('input, a[href*="logout"], form[action*="logout"], .kn-userbar, button')) return h;
    }
    return null;
  }
  function autohide() {
    var bar = topBar();
    if (!bar) return;
    var st = document.createElement("style");
    st.textContent =
      ".kn-autohide{position:sticky;top:0;z-index:1100;transition:transform .28s ease,box-shadow .28s ease;will-change:transform}" +
      ".kn-autohide.kn-bar-hidden{transform:translateY(-110%);box-shadow:none!important}" +
      ".kn-autohide.kn-bar-shadow{box-shadow:0 6px 20px rgba(0,0,0,.12)}" +
      "@media (prefers-reduced-motion:reduce){.kn-autohide{transition:none}}";
    document.head.appendChild(st);
    var pos = getComputedStyle(bar).position;
    if (pos !== "fixed") bar.classList.add("kn-autohide"); else { bar.classList.add("kn-autohide"); bar.style.position = "fixed"; }
    var last = 0, ticking = false;
    function y(e) {
      var t = e && e.target;
      if (t && t !== document && t.nodeType === 1 && t.scrollHeight > t.clientHeight + 200 && t.contains(document.querySelector("main"))) return t.scrollTop;
      return window.pageYOffset || document.documentElement.scrollTop || 0;
    }
    function onScroll(e) {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(function () {
        ticking = false;
        var now = y(e), d = now - last;
        var typing = bar.contains(document.activeElement) && /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName);
        if (now < 60 || typing || document.body.classList.contains("kn-nav-open")) bar.classList.remove("kn-bar-hidden");
        else if (d > 6) bar.classList.add("kn-bar-hidden");
        else if (d < -6) bar.classList.remove("kn-bar-hidden");
        bar.classList.toggle("kn-bar-shadow", now > 8);
        if (Math.abs(d) > 6 || now < 60) last = now;
      });
    }
    window.addEventListener("scroll", onScroll, { passive: true });
    document.addEventListener("scroll", onScroll, { passive: true, capture: true });
    bar.addEventListener("focusin", function () { bar.classList.remove("kn-bar-hidden"); });
    document.addEventListener("mousemove", function (e) { if (e.clientY < 12) bar.classList.remove("kn-bar-hidden"); }, { passive: true });
  }

  function init() {
    autohide();
    layout();
    new MutationObserver(function () { requestAnimationFrame(layout); })
      .observe(document.body, { attributes: true, attributeFilter: ["class"] });
    mq.addEventListener("change", layout);
    var t; window.addEventListener("resize", function () { clearTimeout(t); t = setTimeout(layout, 150); });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
