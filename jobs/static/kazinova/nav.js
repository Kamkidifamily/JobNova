/* KaziNova nav: plain Sign out button (no dropdown) + "Job sites" menu item */
(function () {
  var GLOBE = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg>';
  var css = '.kn-userbar{display:flex;align-items:center;gap:.5rem;flex-wrap:wrap}' +
    '.kn-userbar a.kn-userlink{font-size:.88rem;opacity:.9}' +
    '.kn-userbar form{margin:0;display:inline}' +
    '.kn-signout-btn{display:inline-flex;align-items:center;gap:.4rem;padding:.45rem .95rem!important;border-radius:999px!important;font-weight:600;font-size:.88rem;' +
    'background:transparent!important;color:inherit!important;border:1px solid currentColor!important;cursor:pointer;text-decoration:none!important;opacity:.9}' +
    '.kn-signout-btn:hover{opacity:1;background:rgba(127,127,127,.15)!important}';

  function csrf() {
    var i = document.querySelector('input[name="csrfmiddlewaretoken"]');
    if (i) return i.value;
    var m = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    return m ? decodeURIComponent(m[1]) : null;
  }
  function signoutButton(src) {
    if (src.tagName === "FORM") {
      var b = src.querySelector("button,input[type=submit]");
      if (b) { b.className = "kn-signout-btn"; if (b.tagName === "BUTTON") b.textContent = "Sign out"; else b.value = "Sign out"; }
      return src;
    }
    var token = csrf();
    if (!token) { src.className = "kn-signout-btn"; src.textContent = "Sign out"; return src; }
    var f = document.createElement("form");
    f.method = "post"; f.action = src.getAttribute("href");
    f.innerHTML = '<input type="hidden" name="csrfmiddlewaretoken"><button type="submit" class="kn-signout-btn">Sign out</button>';
    f.firstChild.value = token;
    return f;
  }
  function flatten() {
    var outs = document.querySelectorAll('a[href*="logout"], form[action*="logout"]');
    Array.prototype.forEach.call(outs, function (o) {
      var dd = o.closest('details, .dropdown, .user-menu, .account-menu, .profile-menu, .menu-dropdown, [data-dropdown], .nav-user, .user-dropdown');
      if (!dd || dd.getAttribute("data-kn-flat")) return;
      dd.setAttribute("data-kn-flat", "1");
      var box = document.createElement("div");
      box.className = "kn-userbar";
      Array.prototype.forEach.call(dd.querySelectorAll("a[href]"), function (a) {
        var h = a.getAttribute("href") || "";
        if (h.indexOf("logout") > -1 || h === "#" ) return;
        if (/\/admin/.test(h) || /profile|settings|account/i.test(h)) { a.className = "kn-userlink"; box.appendChild(a); }
      });
      box.appendChild(signoutButton(o));
      dd.parentNode.replaceChild(box, dd);
    });
  }
  function addJobSites() {
    var here = location.pathname.indexOf("/job-sites") === 0;
    var existing = document.querySelector('a[href^="/job-sites"]');
    if (existing) { if (here) existing.classList.add("active"); return; }
    var ref = document.querySelector('aside a[href*="pipeline"], nav a[href*="pipeline"], header a[href*="pipeline"], aside a[href*="source"], nav a[href*="source"], header a[href*="source"]') ||
              document.querySelector("aside nav a, aside a:not(.brand):not(.logo), header nav a, nav a:not(.brand):not(.logo)");
    if (!ref) return;
    var item = ref.parentElement && ref.parentElement.tagName === "LI" ? ref.parentElement : ref;
    var clone = item.cloneNode(true);
    var a = clone.tagName === "A" ? clone : clone.querySelector("a");
    a.setAttribute("href", "/job-sites/");
    a.classList.remove("active");
    a.removeAttribute("aria-current");
    var hadIcon = !!a.querySelector("svg, i, img");
    while (a.firstChild) a.removeChild(a.firstChild);
    a.innerHTML = (hadIcon ? GLOBE + " " : "") + "<span>Add jobs &amp; links</span>";
    if (here) { a.classList.add("active"); a.setAttribute("aria-current", "page"); }
    item.parentNode.insertBefore(clone, item.nextSibling);
  }
  function run() {
    var s = document.createElement("style"); s.textContent = css; document.head.appendChild(s);
    try { flatten(); } catch (e) {}
    try { addJobSites(); } catch (e) {}
    
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", run); else run();
})();