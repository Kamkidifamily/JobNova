/* KaziNova: friendly "signing you in" screen while the server works */
(function () {
  var MSG = ["Checking your details...", "Waking up your dashboard...", "Gathering fresh jobs for you...", "Lining up roles that match you...", "Almost there..."];
  function isAuth(form) {
    var a = (form.getAttribute("action") || location.pathname).toLowerCase();
    return /\/accounts\/(login|signup|[\w-]+\/login)|\/accounts\/password\/reset\/key|\/login\/?$|\/signup\/?$/.test(a) ||
      (!form.getAttribute("action") && /\/accounts\/(login|signup)/.test(location.pathname));
  }
  function overlay(title) {
    var o = document.getElementById("kn-wait"); if (o) return o;
    o = document.createElement("div"); o.id = "kn-wait"; o.setAttribute("role", "status"); o.setAttribute("aria-live", "polite");
    o.innerHTML = '<div class="kn-w-box"><div class="kn-w-orbit"><span class="kn-w-mark"></span><i></i><i></i><i></i></div>' +
      '<h2>' + title + '</h2><p class="kn-w-msg">' + MSG[0] + '</p><div class="kn-w-bar"><span></span></div>' +
      '<p class="kn-w-tip">First sign-in of the day can take up to a minute while KaziNova starts up.</p></div>';
    var st = document.createElement("style");
    st.textContent = "#kn-wait{position:fixed;inset:0;z-index:5000;display:grid;place-items:center;padding:1.5rem;background:var(--bg,#f6f4ef);color:var(--text,#0b2545);opacity:0;transition:opacity .25s;font-family:var(--font,system-ui,sans-serif)}" +
      "#kn-wait.on{opacity:1}.kn-w-box{max-width:420px;width:100%;text-align:center}" +
      "#kn-wait h2{margin:1.4rem 0 .4rem;font-size:clamp(1.3rem,5vw,1.7rem);color:var(--text,#0b2545)}" +
      ".kn-w-msg{min-height:1.5em;margin:0 0 1.1rem;color:var(--muted,#4f5f73);font-weight:600;transition:opacity .3s}" +
      ".kn-w-orbit{position:relative;width:96px;height:96px;margin:0 auto}" +
      ".kn-w-mark{position:absolute;inset:26px;border-radius:14px;background:linear-gradient(135deg,var(--primary,#0e7c86),var(--accent,#ff6b57));animation:knw-pulse 1.6s ease-in-out infinite}" +
      ".kn-w-orbit i{position:absolute;top:50%;left:50%;width:10px;height:10px;margin:-5px;border-radius:50%;background:var(--accent,#ff6b57);animation:knw-orbit 1.8s linear infinite}" +
      ".kn-w-orbit i:nth-child(3){animation-delay:-.6s;background:var(--primary,#0e7c86)}.kn-w-orbit i:nth-child(4){animation-delay:-1.2s;background:var(--accent-2,#ffb347)}" +
      ".kn-w-bar{height:6px;border-radius:99px;background:var(--surface-2,#e6ecf1);overflow:hidden}" +
      ".kn-w-bar span{display:block;height:100%;width:8%;border-radius:inherit;background:linear-gradient(90deg,var(--primary,#0e7c86),var(--accent,#ff6b57));transition:width 1s ease}" +
      ".kn-w-tip{font-size:.82rem;color:var(--muted,#4f5f73);margin:1rem 0 0}" +
      "@keyframes knw-orbit{from{transform:rotate(0) translateX(44px)}to{transform:rotate(360deg) translateX(44px)}}" +
      "@keyframes knw-pulse{0%,100%{transform:scale(.92)}50%{transform:scale(1.05)}}" +
      "@media (prefers-reduced-motion:reduce){.kn-w-orbit i,.kn-w-mark{animation:none}}";
    document.head.appendChild(st); document.body.appendChild(o);
    requestAnimationFrame(function () { o.classList.add("on"); });
    var i = 0, p = 8, msg = o.querySelector(".kn-w-msg"), bar = o.querySelector(".kn-w-bar span");
    o._t = setInterval(function () {
      i = Math.min(i + 1, MSG.length - 1);
      msg.style.opacity = 0;
      setTimeout(function () { msg.textContent = MSG[i]; msg.style.opacity = 1; }, 250);
      p = Math.min(92, p + (95 - p) * 0.28); bar.style.width = p + "%";
    }, 2200);
    return o;
  }
  function hide() { var o = document.getElementById("kn-wait"); if (o) { clearInterval(o._t); o.remove(); } }
  document.addEventListener("submit", function (e) {
    var f = e.target;
    if (!(f instanceof HTMLFormElement) || (f.method || "").toLowerCase() !== "post" || !isAuth(f)) return;
    if (f.checkValidity && !f.checkValidity()) return;
    setTimeout(function () { if (!e.defaultPrevented) overlay(/signup/.test(location.pathname) ? "Creating your account" : "Signing you in"); }, 300);
  });
  window.addEventListener("pageshow", hide);
})();