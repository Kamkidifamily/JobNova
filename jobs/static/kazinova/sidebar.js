/* KaziNova sidebar toggle: the header menu button opens the sidebar as a side panel */
(function () {
  var X = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>';
  var THEIRS = ["open", "is-open", "show", "active", "visible", "expanded"];
  var BODY = ["nav-open", "sidebar-open", "menu-open", "drawer-open", "kn-drawer-open"];
  function side() { return document.querySelector("aside, .sidebar, .side-nav"); }
  function isMenuBtn(el) {
    if (!el || el.closest("aside, .sidebar, .side-nav, .kn-theme-picker")) return false;
    var t = (el.textContent || "").trim(), a = (el.getAttribute("aria-label") || "") + " " + (el.className || "") + " " + (el.id || "");
    return t === "\u2630" || t === "\u2261" || /menu|sidebar|nav-toggle|hamburger|drawer/i.test(a) ||
      (!t && el.querySelectorAll("svg line, svg path, span").length >= 2 && el.closest("header, .topbar, .navbar"));
  }
  function narrow() { return window.matchMedia("(max-width:1024px)").matches; }
  function set(open) {
    var s = side(); if (!s) return;
    document.body.classList.toggle("kn-nav-open", open);
    if (!open) {
      THEIRS.forEach(function (c) { s.classList.remove(c); });
      BODY.forEach(function (c) { document.body.classList.remove(c); });
    }
    document.querySelectorAll("[data-kn-menu]").forEach(function (b) { b.setAttribute("aria-expanded", open ? "true" : "false"); });
    if (open) { var f = s.querySelector("a, button"); if (f) setTimeout(function () { f.focus({ preventScroll: true }); }, 50); }
  }
  function dedupe(s) {
    var seen = {};
    Array.prototype.slice.call(s.querySelectorAll("a")).forEach(function (a) {
      var key = (a.getAttribute("href") || "").split("#")[0].split("?")[0].replace(/\/+$/, "");
      if (!key) return;
      if (seen[key]) {
        var keep = seen[key], hasIcon = function (x) { return !!x.querySelector("svg, i, img") || /^[^\w\s]/.test(x.textContent.trim()); };
        var drop = hasIcon(keep) || !hasIcon(a) ? a : keep;
        if (drop === keep) seen[key] = a;
        var li = drop.parentElement && drop.parentElement.tagName === "LI" && drop.parentElement.children.length === 1 ? drop.parentElement : drop;
        li.remove();
      } else seen[key] = a;
    });
  }
  function init() {
    document.querySelectorAll(".kn-menu-btn, .kn-scrim").forEach(function (e) { e.remove(); });
    var s = side(); if (!s) return;
    dedupe(s);
    s.id = s.id || "kn-sidebar";
    if (!s.querySelector(".kn-nav-close")) {
      var c = document.createElement("button");
      c.type = "button"; c.className = "kn-nav-close"; c.setAttribute("aria-label", "Close menu"); c.innerHTML = X;
      c.addEventListener("click", function () { set(false); });
      s.style.position = s.style.position || "";
      s.insertBefore(c, s.firstChild);
    }
    var scrim = document.createElement("div"); scrim.className = "kn-nav-scrim";
    scrim.addEventListener("click", function () { set(false); });
    document.body.appendChild(scrim);
    Array.prototype.forEach.call(document.querySelectorAll("header button, header a, .topbar button, .navbar button, button"), function (b) {
      if (isMenuBtn(b)) { b.setAttribute("data-kn-menu", "1"); b.setAttribute("aria-controls", s.id); b.setAttribute("aria-expanded", "false"); }
    });
    document.addEventListener("click", function (e) {
      var b = e.target.closest("[data-kn-menu]");
      if (b && narrow()) {
        e.preventDefault(); e.stopImmediatePropagation();
        set(!document.body.classList.contains("kn-nav-open"));
        return;
      }
      if (e.target.closest("aside a, .sidebar a, .side-nav a")) set(false);
    }, true);
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") set(false); });
    window.matchMedia("(max-width:1024px)").addEventListener("change", function (m) { if (!m.matches) set(false); });
    var x0 = null;
    s.addEventListener("touchstart", function (e) { x0 = e.touches[0].clientX; }, { passive: true });
    s.addEventListener("touchend", function (e) { if (x0 !== null && e.changedTouches[0].clientX - x0 < -60) set(false); x0 = null; }, { passive: true });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();