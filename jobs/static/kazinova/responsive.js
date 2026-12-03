/* KaziNova responsive helpers: scrollable tables (the app has its own sidebar menu) */
(function () {
  function tables(root) {
    (root || document).querySelectorAll("table").forEach(function (t) {
      if (t.closest(".kn-table-scroll, .table-wrap, .table-responsive, .cv-preview, .document")) return;
      var w = document.createElement("div"); w.className = "kn-table-scroll";
      t.parentNode.insertBefore(w, t); w.appendChild(t);
    });
  }
  function run() {
    document.querySelectorAll(".kn-menu-btn, .kn-scrim").forEach(function (e) { e.remove(); });
    document.body.classList.remove("kn-has-drawer", "kn-drawer-open");
    tables(document);
    var pending = false;
    new MutationObserver(function () {
      if (pending) return; pending = true;
      requestAnimationFrame(function () { pending = false; tables(document); });
    }).observe(document.body, { childList: true, subtree: true });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", run); else run();
})();