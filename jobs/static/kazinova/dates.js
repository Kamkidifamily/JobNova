(function () {
  var MONTHS = {jan:0,feb:1,mar:2,apr:3,may:4,jun:5,jul:6,aug:7,sep:8,sept:8,oct:9,nov:10,dec:11};
  var LABEL = /^\s*(date posted|posted on|posted|published|deadline|closing date|closes on|closes|closing|apply by|application deadline)\s*[:\-]?\s*/i;
  var ICON_CAL = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/></svg>';
  var ICON_CLOCK = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>';

  function esc(s){ return String(s).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c];}); }
  function parse(s){
    if (!s) return null;
    s = String(s).trim();
    var m = s.match(/^(\d{4})-(\d{2})-(\d{2})/);
    if (m) return new Date(+m[1], +m[2]-1, +m[3]);
    m = s.match(/^(\d{1,2})[\/.\-](\d{1,2})[\/.\-](\d{4})/);          // dd/mm/yyyy (Kenya)
    if (m) return new Date(+m[3], +m[2]-1, +m[1]);
    m = s.match(/(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})/); // 12 Dec 2026
    if (m && MONTHS[m[2].slice(0,4).toLowerCase()] !== undefined) return new Date(+m[3], MONTHS[m[2].slice(0,4).toLowerCase()], +m[1]);
    if (m && MONTHS[m[2].slice(0,3).toLowerCase()] !== undefined) return new Date(+m[3], MONTHS[m[2].slice(0,3).toLowerCase()], +m[1]);
    m = s.match(/([A-Za-z]{3,9})\.?\s+(\d{1,2}),?\s+(\d{4})/);           // Dec. 12, 2026
    if (m) { var k = m[1].slice(0,3).toLowerCase(); if (MONTHS[k] !== undefined) return new Date(+m[3], MONTHS[k], +m[2]); }
    if (/^today$/i.test(s)) { var t = new Date(); return new Date(t.getFullYear(), t.getMonth(), t.getDate()); }
    return null;
  }
  function days(d){ var t = new Date(); t = new Date(t.getFullYear(), t.getMonth(), t.getDate()); return Math.round((d - t) / 86400000); }
  function fmt(d){ return d.toLocaleDateString("en-GB", {day:"numeric", month:"short", year:"numeric"}); }
  function kind(label, el){
    if (el.matches(".deadline,[data-deadline]")) return "deadline";
    if (el.matches(".posted,.date-posted,[data-posted]")) return "posted";
    return /post|publish/i.test(label) ? "posted" : "deadline";
  }
  function chip(el){
    if (el.dataset.knDone) return;
    if (el.closest(".cv-preview,.document,.letter,.paper,form,textarea,.kn-date")) return;
    var raw = (el.getAttribute("data-deadline") || el.getAttribute("data-posted") || el.getAttribute("datetime") || el.textContent || "").trim();
    var lm = (el.textContent || "").match(LABEL);
    var label = lm ? lm[1] : (el.matches(".posted,.date-posted,[data-posted]") ? "Posted" : "Deadline");
    var type = kind(label, el);
    var valueText = raw.replace(LABEL, "").trim();
    var d = parse(el.getAttribute("data-deadline") || el.getAttribute("data-posted") || valueText);
    if (!valueText && !d) return;
    var cls = "kn-date kn-date--" + type, left = "", bar = "";
    if (d) {
      var n = days(d);
      if (type === "deadline") {
        if (n < 0) { cls += " kn-date--closed"; left = "Closed"; }
        else if (n === 0) { cls += " kn-date--urgent"; left = "Closes today"; }
        else if (n <= 3) { cls += " kn-date--urgent"; left = n + (n === 1 ? " day left" : " days left"); }
        else if (n <= 7) { cls += " kn-date--soon"; left = n + " days left"; }
        else { cls += " kn-date--open"; left = n + " days left"; }
        if (n >= 0 && n <= 30) bar = '<span class="kn-deadline-bar" aria-hidden="true"><span style="width:' + Math.max(6, 100 - (n / 30) * 100) + '%"></span></span>';
      } else {
        var a = -n;
        if (a <= 2 && a >= 0) cls += " kn-date--new";
        left = a <= 0 ? "Today" : a === 1 ? "Yesterday" : a < 30 ? a + " days ago" : "";
      }
    }
    var label2 = type === "deadline" ? "Deadline" : "Posted";
    el.dataset.knDone = "1";
    el.classList.add("kn-dated");
    el.innerHTML = '<span class="' + cls + '" title="' + esc(label2 + ": " + (d ? fmt(d) : valueText)) + '">' +
      (type === "deadline" ? ICON_CLOCK : ICON_CAL) +
      '<span class="kn-date__label">' + label2 + '</span>' +
      '<span class="kn-date__value">' + esc(d ? fmt(d) : valueText) + '</span>' +
      (left ? '<span class="kn-date__left">' + esc(left) + '</span>' : '') + '</span>' + bar;
  }
  function scan(root){
    (root || document).querySelectorAll(".posted,.date-posted,.deadline,[data-deadline],[data-posted]").forEach(chip);
    var scope = (root || document).querySelectorAll("main span, main small, main p, main li, main div, main td, main dd");
    scope.forEach(function (el) {
      if (el.dataset.knDone || el.children.length) return;
      var t = (el.textContent || "").trim();
      if (t.length > 0 && t.length < 70 && LABEL.test(t)) chip(el);
    });
  }
  function run(){
    scan(document);
    if ("MutationObserver" in window) {
      var pending = false;
      new MutationObserver(function () {
        if (pending) return; pending = true;
        requestAnimationFrame(function () { pending = false; scan(document); });
      }).observe(document.body, {childList:true, subtree:true});
    }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", run); else run();
})();