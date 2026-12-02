/* KaziNova responsive helpers: drawer menu for the sidebar + scrollable tables */
(function () {
  var MENU = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16"/></svg>';
  var CLOSE = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>';
  function drawer() {
    var side = document.querySelector("aside, .sidebar, .side-nav");
    if (!side || document.querySelector(".kn-menu-btn") || side.closest(".kn-scene")) return;
    if (!side.id) side.id = "kn-sidebar";
    document.body.classList.add("kn-has-drawer");
    var btn = document.createElement("button");
    btn.type = "button"; btn.className = "kn-menu-btn";
    btn.setAttribute("aria-controls", side.id); btn.setAttribute("aria-expanded", "false"); btn.setAttribute("aria-label", "Open menu");
    btn.innerHTML = MENU;
    var scrim = document.createElement("div"); scrim.className = "kn-scrim";
    document.body.appendChild(scrim); document.body.appendChild(btn);
    function set(open) {
      document.body.classList.toggle("kn-drawer-open", open);
      btn.setAttribute("aria-expanded", open ? "true" : "false");
      btn.setAttribute("aria-label", open ? "Close menu" : "Open menu");
      btn.innerHTML = open ? CLOSE : MENU;
    }
    btn.addEventListener("click", function () { set(!document.body.classList.contains("kn-drawer-open")); });
    scrim.addEventListener("click", function () { set(false); });
    side.addEventListener("click", function (e) { if (e.target.closest("a")) set(false); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") set(false); });
    window.matchMedia("(min-width:1025px)").addEventListener("change", function (m) { if (m.matches) set(false); });
  }
  function tables(root) {
    (root || document).querySelectorAll("table").forEach(function (t) {
      if (t.closest(".kn-table-scroll, .table-wrap, .table-responsive, .cv-preview, .document")) return;
      var w = document.createElement("div"); w.className = "kn-table-scroll";
      t.parentNode.insertBefore(w, t); w.appendChild(t);
    });
  }
  function run() {
    try { drawer(); } catch (e) {}
    tables(document);
    var pending = false;
    new MutationObserver(function () {
      if (pending) return; pending = true;
      requestAnimationFrame(function () { pending = false; tables(document); });
    }).observe(document.body, { childList: true, subtree: true });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", run); else run();
})();