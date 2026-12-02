/* KaziNova: "My profile" avatar + "Admin" link in the header */
(function () {
  var CSS = '.kn-me-link{display:inline-flex;align-items:center;gap:.45rem;font-weight:600;font-size:.88rem;text-decoration:none!important;color:inherit!important}' +
    '.kn-me-ava{width:32px;height:32px;border-radius:10px;display:grid;place-items:center;font-weight:800;color:#fff;background:linear-gradient(135deg,var(--primary),var(--accent))}' +
    '.kn-admin-link{display:inline-flex;align-items:center;padding:.4rem .85rem;border-radius:999px;font-weight:700;font-size:.82rem;text-decoration:none!important;' +
    'background:var(--accent);color:var(--on-accent,#fff)!important}' +
    '.kn-me-wrap{display:inline-flex;align-items:center;gap:.6rem;margin-right:.5rem}' +
    '@media (max-width:640px){.kn-me-link span.n{display:none}}';
  function esc(s){ return String(s).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c];}); }
  function place(d) {
    if (document.querySelector(".kn-me-wrap")) return;
    var st = document.createElement("style"); st.textContent = CSS; document.head.appendChild(st);
    var w = document.createElement("span"); w.className = "kn-me-wrap";
    w.innerHTML = (d.staff ? '<a class="kn-admin-link" href="/staff/">Admin</a>' : '') +
      '<a class="kn-me-link" href="/me/" title="My profile"><span class="kn-me-ava">' + esc(d.initial) + '</span><span class="n">' + esc(d.name.split(" ")[0]) + '</span></a>';
    var out = document.querySelector('.kn-signout-btn, form[action*="logout"], a[href*="logout"]');
    var anchor = out ? (out.closest("form") || out) : null;
    if (anchor && anchor.parentNode) anchor.parentNode.insertBefore(w, anchor);
    else { var h = document.querySelector("body > header, .topbar, .navbar, .site-header"); if (h) h.appendChild(w); }
  }
  function run() {
    if (/^\/(accounts|me\/whoami)/.test(location.pathname)) return;
    fetch("/me/whoami/", {credentials: "same-origin"}).then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) { if (d && d.auth) setTimeout(function () { place(d); }, 50); }).catch(function () {});
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", run); else run();
})();