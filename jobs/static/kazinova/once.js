/* KaziNova: stop double-submits (e.g. clicking "Create account" twice while the server wakes up) */
(function () {
  document.addEventListener("submit", function (e) {
    var f = e.target;
    if (!(f instanceof HTMLFormElement) || (f.method || "get").toLowerCase() !== "post") return;
    if (f.dataset.knSent) { e.preventDefault(); return; }
    f.dataset.knSent = "1";
    f.setAttribute("aria-busy", "true");
    var b = e.submitter || f.querySelector('button[type="submit"],button:not([type]),input[type="submit"]');
    if (b && b.tagName === "BUTTON" && !b.querySelector("svg")) { b.dataset.knLabel = b.textContent; setTimeout(function () { b.textContent = "Please wait..."; }, 0); }
    setTimeout(function () { delete f.dataset.knSent; f.removeAttribute("aria-busy"); if (b && b.dataset.knLabel) b.textContent = b.dataset.knLabel; }, 12000);
  }, true);
  window.addEventListener("pageshow", function () {
    document.querySelectorAll("form[data-kn-sent]").forEach(function (f) { delete f.dataset.knSent; });
  });
})();