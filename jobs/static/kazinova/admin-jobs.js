/* KaziNova (admins only): adds a Delete button to every job card the server recognises. */
(function () {
  function csrf() {
    var i = document.querySelector('input[name="csrfmiddlewaretoken"]');
    if (i) return i.value;
    var m = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    return m ? decodeURIComponent(m[1]) : "";
  }
  var SEL = ".job-card, .kn-row, article, .card, li, tr, [class*='job'], [class*='listing'], [class*='opening']";
  var done = new WeakSet(), busy = false;
  function cards() {
    var list = [];
    document.querySelectorAll("main a[href]").forEach(function (a) {
      if (a.closest("aside, nav, header, footer, form, .kn-adm")) return;
      var c = a.closest(SEL);
      if (!c || c === document.body || c.closest(".kn-src-panel")) return;
      while (c.parentElement && c.parentElement.closest(SEL) && c.parentElement.querySelectorAll("a[href]").length === c.querySelectorAll("a[href]").length) c = c.parentElement.closest(SEL);
      if (done.has(c) || list.indexOf(c) > -1 || c.querySelectorAll("a[href]").length > 12) return;
      list.push(c);
    });
    return list;
  }
  function addBtn(card, job) {
    done.add(card);
    var b = document.createElement("button");
    b.type = "button"; b.className = "btn btn-danger btn-sm kn-adm";
    b.textContent = "Delete"; b.title = "Admin: delete this job for everyone";
    b.style.cssText = "margin:.5rem .25rem 0 0;padding:.35rem .8rem;font-size:.8rem";
    b.addEventListener("click", function (e) {
      e.preventDefault(); e.stopPropagation();
      if (!confirm("Delete this job for all users?\n\n" + job.title)) return;
      b.disabled = true; b.textContent = "Deleting...";
      var fd = new FormData(); fd.append("kind", job.kind); fd.append("id", job.id);
      fetch("/kn/job/delete/", { method: "POST", body: fd, credentials: "same-origin", headers: { "X-CSRFToken": csrf() } })
        .then(function (r) { return r.json(); })
        .then(function (r) {
          if (!r.ok) throw new Error(r.error || "failed");
          card.style.transition = "opacity .3s, transform .3s"; card.style.opacity = "0"; card.style.transform = "scale(.98)";
          setTimeout(function () { card.remove(); }, 320);
        })
        .catch(function () { b.disabled = false; b.textContent = "Delete"; alert("Could not delete this job."); });
    });
    var spot = card.querySelector(".actions, .side, .card-footer") || card;
    if (card.tagName === "TR") { var td = document.createElement("td"); td.appendChild(b); card.appendChild(td); } else spot.appendChild(b);
  }
  function scan() {
    if (busy) return;
    var list = cards(); if (!list.length) return;
    busy = true;
    var payload = list.map(function (c) {
      return Array.prototype.map.call(c.querySelectorAll("a[href]"), function (a) { return a.href; });
    });
    fetch("/kn/job/lookup/", { method: "POST", credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() }, body: JSON.stringify({ cards: payload }) })
      .then(function (r) { return r.ok ? r.json() : { jobs: [] }; })
      .then(function (r) {
        list.forEach(function (c) { done.add(c); });
        (r.jobs || []).forEach(function (j) { if (list[j.i]) { done.delete(list[j.i]); addBtn(list[j.i], j); } });
      })
      .catch(function () {})
      .then(function () { busy = false; });
  }
  function run() {
    scan();
    var t; new MutationObserver(function () { clearTimeout(t); t = setTimeout(scan, 400); })
      .observe(document.querySelector("main") || document.body, { childList: true, subtree: true });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", run); else run();
})();
