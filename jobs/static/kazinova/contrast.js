/* KaziNova auto-contrast: no light text on light backgrounds (or dark on dark) in any theme */
(function () {
  var MIN = 4.5, MARK = "data-kn-contrast";
  function rgba(s) {
    var m = s && s.match(/rgba?\(([^)]+)\)/); if (!m) return null;
    var p = m[1].split(/[ ,\/]+/).filter(Boolean).map(parseFloat);
    return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1];
  }
  function lum(c) {
    var a = c.slice(0, 3).map(function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
    return 0.2126 * a[0] + 0.7152 * a[1] + 0.0722 * a[2];
  }
  function ratio(a, b) { var x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  function bgOf(el) {
    while (el && el.nodeType === 1) {
      var cs = getComputedStyle(el);
      if (cs.backgroundImage && cs.backgroundImage !== "none" && el !== document.body && el !== document.documentElement) { var g = rgba((cs.backgroundImage.match(/rgba?\([^)]+\)/) || [])[0]); if (g) return g; }
      var c = rgba(cs.backgroundColor);
      if (c && c[3] >= 0.5) return c;
      el = el.parentElement;
    }
    return rgba(getComputedStyle(document.body).backgroundColor) || [255, 255, 255, 1];
  }
  function ownText(el) {
    for (var n = el.firstChild; n; n = n.nextSibling) if (n.nodeType === 3 && n.nodeValue.trim()) return true;
    return el.tagName === "INPUT" || el.tagName === "SELECT" || el.tagName === "TEXTAREA";
  }
  function themeText() {
    var v = getComputedStyle(document.documentElement).getPropertyValue("--text").trim();
    var probe = document.createElement("span"); probe.style.color = v || "#111"; document.body.appendChild(probe);
    var c = rgba(getComputedStyle(probe).color); probe.remove(); return c;
  }
  function fix() {
    var tt = themeText(), dark = [17, 20, 26, 1], light = [250, 250, 250, 1];
    var all = document.body.querySelectorAll("*"), count = 0;
    for (var i = 0; i < all.length && count < 6000; i++) {
      var el = all[i];
      if (/^(SCRIPT|STYLE|SVG|PATH|NOSCRIPT|BR|IMG)$/i.test(el.tagName) || !ownText(el)) continue;
      count++;
      var bg = bgOf(el); if (!bg) continue;
      var fg = rgba(getComputedStyle(el).color); if (!fg || fg[3] === 0) continue;
      if (ratio(fg, bg) >= MIN) continue;
      var best = [tt, dark, light].filter(Boolean).sort(function (a, b) { return ratio(b, bg) - ratio(a, bg); })[0];
      el.style.setProperty("color", "rgb(" + best[0] + "," + best[1] + "," + best[2] + ")", "important");
      el.setAttribute(MARK, "1");
    }
  }
  function reset() {
    document.querySelectorAll("[" + MARK + "]").forEach(function (el) { el.style.removeProperty("color"); el.removeAttribute(MARK); });
  }
  var timer = null;
  function schedule(full) {
    clearTimeout(timer);
    timer = setTimeout(function () { if (full) reset(); requestAnimationFrame(fix); }, full ? 60 : 250);
  }
  function start() {
    fix();
    new MutationObserver(function (list) {
      var themed = list.some(function (m) { return m.type === "attributes"; });
      schedule(themed);
    }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    new MutationObserver(function () { schedule(false); }).observe(document.body, { childList: true, subtree: true });
    window.addEventListener("load", function () { schedule(true); });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();