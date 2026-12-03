function knFindSide() {
  var c = Array.prototype.filter.call(document.querySelectorAll(".sidebar, .side-nav, aside"), function (el) {
    return !el.closest("main .card, main section, .kn-scene, form") && el.querySelectorAll("a[href]").length >= 3;
  });
  return c[0] || null;
}
/* KaziNova sidebar v2: a single toggle that is always visible.
   Phones/tablets: opens the menu as a side panel. Desktop: collapses/expands the sidebar (remembered). */
(function () {
  var ICON_MENU = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16"/></svg>';
  var ICON_X = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>';
  var ICON_LEFT = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg>';
  var KEY = "kazinova-sidebar-collapsed";
  var mq = window.matchMedia("(max-width:1024px)");
  var side, btn;

  function isOldMenuBtn(el) {
    if (!el || el === btn || el.closest("aside, .sidebar, .side-nav, .kn-theme-picker, form")) return false;
    var t = (el.textContent || "").trim(), a = ((el.getAttribute("aria-label") || "") + " " + (el.className || "") + " " + (el.id || "")).toLowerCase();
    return t === "\u2630" || t === "\u2261" || /menu|sidebar|nav-toggle|hamburger|drawer/.test(a) && !/kn-nav-toggle|theme/.test(a);
  }
  function mobileOpen() { return document.body.classList.contains("kn-nav-open"); }
  function collapsed() { return document.body.classList.contains("kn-nav-collapsed"); }
  function render() {
    var open = mq.matches ? mobileOpen() : !collapsed();
    btn.setAttribute("aria-expanded", open ? "true" : "false");
    btn.setAttribute("aria-label", open ? "Hide menu" : "Show menu");
    btn.title = open ? "Hide menu" : "Show menu";
    btn.innerHTML = open ? (mq.matches ? ICON_X : ICON_LEFT) : ICON_MENU;
    measure();
  }
  function setMobile(open) {
    document.body.classList.toggle("kn-nav-open", open);
    ["open", "is-open", "show", "active", "visible", "expanded"].forEach(function (c) { if (!open) side.classList.remove(c); });
    render();
    if (open) { var f = side.querySelector("a, button"); if (f) setTimeout(function () { f.focus({ preventScroll: true }); }, 60); }
  }
  function setDesktop(hide) {
    document.body.classList.toggle("kn-nav-collapsed", hide);
    try { localStorage.setItem(KEY, hide ? "1" : "0"); } catch (e) {}
    render();
  }
  function toggle() { if (mq.matches) setMobile(!mobileOpen()); else setDesktop(!collapsed()); }
  function measure() {
    if (!side || mq.matches || collapsed()) return;
    var w = side.getBoundingClientRect().width;
    if (w > 60) document.documentElement.style.setProperty("--kn-side-w", Math.round(w) + "px");
  }
  function dedupe() {
    var seen = {};
    Array.prototype.slice.call(side.querySelectorAll("a[href]")).forEach(function (a) {
      var k = (a.getAttribute("href") || "").split("#")[0].split("?")[0].replace(/\/+$/, "");
      if (!k) return;
      if (seen[k]) { var li = a.parentElement && a.parentElement.tagName === "LI" && a.parentElement.children.length === 1 ? a.parentElement : a; li.remove(); }
      else seen[k] = 1;
    });
  }
  function init() {
    side = knFindSide();
    if (!side || side.closest(".kn-scene") || document.querySelector(".kn-nav-toggle")) return;
    document.querySelectorAll(".kn-menu-btn, .kn-scrim, .kn-nav-close").forEach(function (e) { e.remove(); });
    side.id = side.id || "kn-sidebar";
    dedupe();

    btn = document.createElement("button");
    btn.type = "button"; btn.className = "kn-nav-toggle"; btn.setAttribute("aria-controls", side.id);
    btn.addEventListener("click", function (e) { e.preventDefault(); toggle(); });
    document.body.appendChild(btn);

    var scrim = document.createElement("div"); scrim.className = "kn-nav-scrim";
    scrim.addEventListener("click", function () { setMobile(false); });
    document.body.appendChild(scrim);

    document.querySelectorAll("button, a").forEach(function (b) { if (isOldMenuBtn(b)) b.setAttribute("data-kn-menu", "1"); });
    document.addEventListener("click", function (e) {
      var old = e.target.closest("[data-kn-menu]");
      if (old) { e.preventDefault(); e.stopImmediatePropagation(); toggle(); return; }
      if (mq.matches && e.target.closest("aside a, .sidebar a, .side-nav a")) setMobile(false);
    }, true);
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && mobileOpen()) { setMobile(false); btn.focus(); }
      if ((e.ctrlKey || e.metaKey) && (e.key === "b" || e.key === "B") && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) { e.preventDefault(); toggle(); }
    });
    mq.addEventListener("change", function () { document.body.classList.remove("kn-nav-open"); render(); });
    window.addEventListener("resize", measure);
    var x0 = null;
    side.addEventListener("touchstart", function (e) { x0 = e.touches[0].clientX; }, { passive: true });
    side.addEventListener("touchend", function (e) { if (x0 !== null && e.changedTouches[0].clientX - x0 < -60) setMobile(false); x0 = null; }, { passive: true });

    var saved = null; try { saved = localStorage.getItem(KEY); } catch (e) {}
    if (saved === "1") document.body.classList.add("kn-nav-collapsed");
    var main = document.querySelector("main, .main");
    if (main) document.documentElement.style.setProperty("--kn-main-pt", getComputedStyle(main).paddingTop);
    document.body.classList.add("kn-side-ready");
    render();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
window.knFindSide = knFindSide;
