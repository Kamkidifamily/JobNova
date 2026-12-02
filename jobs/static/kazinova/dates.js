/* KaziNova dates v2 - turns "Posted ... Deadline ..." text (any markup) into clean chips */
(function () {
  var MONTHS = {jan:0,feb:1,mar:2,apr:3,may:4,jun:5,jul:6,aug:7,sep:8,oct:9,nov:10,dec:11};
  var P_LBL = "(?:date posted|posted on|posted|published|listed)";
  var D_LBL = "(?:application deadline|deadline|closing date|closes on|closes|apply by|expires|expiry)";
  var BOTH = new RegExp("^\\s*" + P_LBL + "\\s*:?\\s*(.*?)\\s*[|\\u00b7\\u2022,-]?\\s*" + D_LBL + "\\s*:?\\s*(.*?)\\s*$", "i");
  var BOTH_REV = new RegExp("^\\s*" + D_LBL + "\\s*:?\\s*(.*?)\\s*[|\\u00b7\\u2022,-]?\\s*" + P_LBL + "\\s*:?\\s*(.*?)\\s*$", "i");
  var ONLY_P = new RegExp("^\\s*" + P_LBL + "\\s*:?\\s*(.+?)\\s*$", "i");
  var ONLY_D = new RegExp("^\\s*" + D_LBL + "\\s*:?\\s*(.+?)\\s*$", "i");
  var OPEN = /(open until filled|until filled|rolling|ongoing|not specified|n\/?a|none|tbc|tba|-{1,2})/i;
  var ICON = {
    cal: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/></svg>',
    clock: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
    inf: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18.2 8.2a5.3 5.3 0 1 1 0 7.6L12 12l-6.2-3.8a5.3 5.3 0 1 0 0 7.6L12 12z"/></svg>'
  };
  function esc(s){ return String(s).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c];}); }
  function parse(s){
    if (!s) return null; s = String(s).trim(); var m, k;
    if ((m = s.match(/(\d{4})-(\d{2})-(\d{2})/))) return new Date(+m[1], +m[2]-1, +m[3]);
    if ((m = s.match(/(\d{1,2})[\/.](\d{1,2})[\/.](\d{4})/))) return new Date(+m[3], +m[2]-1, +m[1]);
    if ((m = s.match(/(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})/)) && (k = m[2].slice(0,3).toLowerCase()) in MONTHS) return new Date(+m[3], MONTHS[k], +m[1]);
    if ((m = s.match(/([A-Za-z]{3,9})\.?\s+(\d{1,2}),?\s+(\d{4})/)) && (k = m[1].slice(0,3).toLowerCase()) in MONTHS) return new Date(+m[3], MONTHS[k], +m[2]);
    if (/^today$/i.test(s)) return today();
    if (/^yesterday$/i.test(s)) { var y = today(); y.setDate(y.getDate()-1); return y; }
    return null;
  }
  function today(){ var t = new Date(); return new Date(t.getFullYear(), t.getMonth(), t.getDate()); }
  function days(d){ return Math.round((d - today()) / 86400000); }
  function fmt(d){ return d.toLocaleDateString("en-GB", {day:"numeric", month:"short", year:"numeric"}); }

  function posted(v){
    var d = parse(v); if (!v && !d) return "";
    var cls = "kn-date kn-date--posted", left = "";
    if (d) { var a = -days(d); left = a <= 0 ? "Today" : a === 1 ? "Yesterday" : a < 30 ? a + " days ago" : ""; if (a >= 0 && a <= 2) cls += " kn-date--new"; }
    return '<span class="' + cls + '" title="Posted ' + esc(d ? fmt(d) : v) + '">' + ICON.cal +
      '<span class="kn-date__label">Posted</span><span class="kn-date__value">' + esc(d ? fmt(d) : v) + '</span>' +
      (left ? '<span class="kn-date__left">' + left + '</span>' : '') + '</span>';
  }
  function deadline(v){
    var d = parse(v), bar = "";
    if (!d) {
      if (!v || OPEN.test(v)) return '<span class="kn-date kn-date--rolling" title="No fixed deadline">' + ICON.inf +
        '<span class="kn-date__label">Deadline</span><span class="kn-date__value">Open until filled</span></span>';
      return '<span class="kn-date kn-date--deadline">' + ICON.clock + '<span class="kn-date__label">Deadline</span><span class="kn-date__value">' + esc(v) + '</span></span>';
    }
    var n = days(d), cls = "kn-date kn-date--deadline", left;
    if (n < 0) { cls += " kn-date--closed"; left = "Closed"; }
    else if (n === 0) { cls += " kn-date--urgent"; left = "Closes today"; }
    else if (n <= 3) { cls += " kn-date--urgent"; left = n + (n === 1 ? " day left" : " days left"); }
    else if (n <= 7) { cls += " kn-date--soon"; left = n + " days left"; }
    else { cls += " kn-date--open"; left = n + " days left"; }
    if (n >= 0 && n <= 30) bar = '<span class="kn-deadline-bar" aria-hidden="true"><span style="width:' + Math.max(6, 100 - n / 30 * 100) + '%"></span></span>';
    return '<span class="' + cls + '" title="Deadline ' + esc(fmt(d)) + '">' + ICON.clock +
      '<span class="kn-date__label">Deadline</span><span class="kn-date__value">' + fmt(d) + '</span><span class="kn-date__left">' + left + '</span></span>' + bar;
  }
  /* text with a space between every element, so "<span>Posted</span><b>2 Dec</b>" -> "Posted 2 Dec" */
  function spaced(el){
    var out = [], w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null);
    while (w.nextNode()) { var t = w.currentNode.nodeValue.trim(); if (t) out.push(t); }
    return out.join(" ").replace(/\s+/g, " ").trim();
  }
  function render(el, html){
    el.setAttribute("data-kn-dates", "1");
    el.classList.add("kn-dates");
    el.innerHTML = html;
  }
  function convert(el){
    if (el.hasAttribute("data-kn-dates") || el.closest("[data-kn-dates], .cv-preview, .document, .letter, .paper, form, textarea, script, style")) return;
    var t = spaced(el); if (!t || t.length > 120) return;
    var m;
    if ((m = t.match(BOTH))) return render(el, posted(m[1]) + deadline(m[2]));
    if ((m = t.match(BOTH_REV))) return render(el, posted(m[2]) + deadline(m[1]));
    if ((m = t.match(ONLY_D))) return render(el, deadline(m[1]));
    if ((m = t.match(ONLY_P))) return render(el, posted(m[1]));
  }
  var HINT = /posted|published|listed|deadline|closing|closes|apply by|expir/i;
  function scan(root){
    var els = (root || document.body).querySelectorAll("p, div, span, li, small, footer, dd, td, time, section");
    var hits = [];
    for (var i = 0; i < els.length; i++) {
      var el = els[i];
      if (el.hasAttribute("data-kn-dates") || el.closest("[data-kn-dates]")) continue;
      var tc = el.textContent; if (!tc || tc.length > 160 || !HINT.test(tc)) continue;
      hits.push(el);
    }
    /* keep the outermost element that contains BOTH labels, else the smallest single-label element */
    hits.forEach(function (el) {
      if (!el.isConnected || el.closest("[data-kn-dates]")) return;
      var t = spaced(el);
      var both = BOTH.test(t) || BOTH_REV.test(t);
      if (both) {
        var p = el.parentElement;
        if (p && p.textContent.length <= 160 && (BOTH.test(spaced(p)) || BOTH_REV.test(spaced(p)))) return; /* parent will handle it */
        return convert(el);
      }
      if (el.querySelector("*") && Array.prototype.some.call(el.querySelectorAll("*"), function (c) { return HINT.test(c.textContent) && (ONLY_D.test(spaced(c)) || ONLY_P.test(spaced(c))) && c.textContent.trim().length > 9; })) return;
      var p2 = el.parentElement;
      if (p2 && (BOTH.test(spaced(p2)) || BOTH_REV.test(spaced(p2)))) return;
      if (ONLY_D.test(t) || ONLY_P.test(t)) convert(el);
    });
    /* "1 hour, 24 minutes ago" footers -> "Added 1h ago" (removes clash with Posted) */
    var ago = /^(\d+)\s+(minute|hour|day|week|month)s?(?:,\s*\d+\s+\w+)?\s+ago$/i;
    (root || document.body).querySelectorAll("span, small, time, div, p").forEach(function (el) {
      if (el.children.length || el.hasAttribute("data-kn-ago")) return;
      var m = el.textContent.trim().match(ago); if (!m) return;
      var unit = {minute:"m", hour:"h", day:"d", week:"w", month:"mo"}[m[2].toLowerCase()];
      el.setAttribute("data-kn-ago", "1");
      el.classList.add("kn-ago");
      el.textContent = "Synced " + m[1] + unit + " ago";
    });
  }
  function run(){
    scan(document.body);
    var pending = false;
    new MutationObserver(function () {
      if (pending) return; pending = true;
      requestAnimationFrame(function () { pending = false; scan(document.body); });
    }).observe(document.body, {childList: true, subtree: true});
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", run); else run();
})();