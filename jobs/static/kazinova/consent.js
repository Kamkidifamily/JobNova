/* KaziNova analytics consent: Microsoft Clarity loads ONLY after the visitor clicks Accept.
   Personal fields (email, password, phone, tokens, CV text, auth pages) are masked. */
(function () {
  if (window.__knConsent) return; window.__knConsent = 1;
  var me = document.currentScript, ID = me && me.getAttribute("data-clarity-id"), KEY = "kn-analytics-consent";
  if (!ID) return;
  function mask() {
    var sel = 'input[type="email"],input[type="password"],input[type="tel"],input[type="hidden"],input[name*="token"],input[name*="code"],' +
      'input[name*="email"],input[name*="phone"],input[name*="login"],input[name*="username"],textarea,.cv-preview,.paper,.document,.letter';
    document.querySelectorAll(sel).forEach(function (e) { e.setAttribute("data-clarity-mask", "true"); });
    if (/^\/(accounts|me|staff|studio)\b/.test(location.pathname)) document.body.setAttribute("data-clarity-mask", "true");
  }
  function load() {
    mask();
    new MutationObserver(mask).observe(document.body, { childList: true, subtree: true });
    (function (c, l, a, r, i, t, y) {
      c[a] = c[a] || function () { (c[a].q = c[a].q || []).push(arguments); };
      t = l.createElement(r); t.async = 1; t.src = "https://www.clarity.ms/tag/" + i;
      y = l.getElementsByTagName(r)[0]; y.parentNode.insertBefore(t, y);
    })(window, document, "clarity", "script", ID);
    window.clarity("consentv2", { ad_Storage: "denied", analytics_Storage: "granted" });
  }
  function banner() {
    var b = document.createElement("div");
    b.setAttribute("role", "dialog"); b.setAttribute("aria-label", "Analytics consent");
    b.style.cssText = "position:fixed;left:1rem;right:1rem;bottom:calc(1rem + env(safe-area-inset-bottom));z-index:5000;max-width:560px;margin:0 auto;" +
      "background:var(--surface,#fff);color:var(--text,#111);border:1px solid var(--border,#ddd);border-radius:14px;padding:1rem 1.1rem;" +
      "box-shadow:0 12px 40px rgba(0,0,0,.2);font:500 .9rem/1.5 system-ui,sans-serif;display:flex;gap:.8rem;flex-wrap:wrap;align-items:center";
    b.innerHTML = '<span style="flex:1 1 260px">We use Microsoft Clarity to see how KaziNova is used so we can improve it. ' +
      'Typed details such as emails, passwords and CV text are hidden. Allow analytics?</span>' +
      '<button type="button" data-v="no" class="btn btn-secondary btn-sm">Decline</button>' +
      '<button type="button" data-v="yes" class="btn btn-sm">Accept</button>';
    b.addEventListener("click", function (e) {
      var v = e.target.getAttribute && e.target.getAttribute("data-v"); if (!v) return;
      try { localStorage.setItem(KEY, v); } catch (x) {}
      b.remove(); if (v === "yes") load();
    });
    document.body.appendChild(b);
  }
  function run() {
    var v = null; try { v = localStorage.getItem(KEY); } catch (x) {}
    if (v === "yes") load(); else if (v !== "no") banner();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", run); else run();
})();
