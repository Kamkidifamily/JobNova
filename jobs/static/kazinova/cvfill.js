/* KaziNova: read an uploaded CV (PDF or Word) and fill the form fields */
(function () {
  var MAP = [
    ["first_name", /first.?name|given.?name|fname/],
    ["last_name", /last.?name|surname|family.?name|lname/],
    ["full_name", /full.?name|^name$|your.?name|candidate.?name|display.?name/],
    ["email", /e.?mail/],
    ["phone", /phone|mobile|tel|contact.?number|whatsapp/],
    ["linkedin", /linked.?in/],
    ["github", /git.?hub/],
    ["website", /website|portfolio|personal.?url|^url$/],
    ["headline", /headline|job.?title|current.?(role|title|position)|profession|designation|^title$|^role$/],
    ["location", /location|city|town|address|based/],
    ["years_experience", /years|yrs|experience.?years/],
    ["summary", /summary|profile|about|bio|objective|statement|overview/],
    ["experience", /experience|employment|work.?history|career|positions?/],
    ["education", /education|qualification|academic|degree/],
    ["skills", /skill|competenc|expertise|keywords|tools/],
    ["certifications", /certif|licen|training|course/],
    ["languages", /language/],
    ["projects", /project/],
    ["achievements", /achiev|award|honou?r/],
    ["referees", /referee|reference/],
    ["interests", /interest|hobb/]
  ];
  function csrf(form) {
    var i = (form || document).querySelector('input[name="csrfmiddlewaretoken"]') || document.querySelector('input[name="csrfmiddlewaretoken"]');
    if (i) return i.value;
    var m = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    return m ? decodeURIComponent(m[1]) : "";
  }
  function labelText(el) {
    var t = "";
    if (el.id) { var l = document.querySelector('label[for="' + CSS.escape(el.id) + '"]'); if (l) t = l.textContent; }
    if (!t && el.closest("label")) t = el.closest("label").textContent;
    return t;
  }
  function keyFor(el) {
    var hay = [el.name, el.id, el.getAttribute("placeholder"), el.getAttribute("aria-label"), labelText(el)]
      .filter(Boolean).join(" ").toLowerCase().replace(/[_\-]+/g, " ");
    var number = el.type === "number";
    for (var i = 0; i < MAP.length; i++) {
      var k = MAP[i][0], rx = MAP[i][1];
      if (k === "years_experience" && !number) continue;
      if (k !== "years_experience" && number) continue;
      if (k === "experience" && el.tagName !== "TEXTAREA" && !/experience/.test(hay)) continue;
      var parts = hay.split(/\s{2,}|\s/).join(" ");
      if (rx.test(parts) || rx.test((el.name || "").toLowerCase()) || rx.test((el.id || "").toLowerCase())) return k;
    }
    return null;
  }
  function fields(scope) {
    return Array.prototype.filter.call(scope.querySelectorAll("input, textarea"), function (el) {
      return !/^(file|hidden|password|checkbox|radio|submit|button|reset|image|date|datetime-local)$/i.test(el.type) &&
        el.name !== "csrfmiddlewaretoken" && !el.disabled && !el.readOnly;
    });
  }
  function value(data, k, el) {
    var v = data[k];
    if (k === "full_name" && !v && data.first_name) v = (data.first_name + " " + (data.last_name || "")).trim();
    if (k === "skills" && el.tagName === "TEXTAREA" && data.skills_list) v = data.skills_list.join(", ");
    if (v == null || v === "") return null;
    if (el.tagName === "INPUT" && typeof v === "string") v = v.split("\n")[0];
    if (el.maxLength > 0 && String(v).length > el.maxLength) v = String(v).slice(0, el.maxLength);
    return String(v);
  }
  function setVal(el, v) {
    var proto = el.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
    Object.getOwnPropertyDescriptor(proto, "value").set.call(el, v);
    el.dispatchEvent(new Event("input", { bubbles: true }));
    el.dispatchEvent(new Event("change", { bubbles: true }));
    el.classList.add("kn-filled");
    setTimeout(function () { el.classList.remove("kn-filled"); }, 2500);
  }
  function fill(scope, data, overwrite) {
    var done = 0, skipped = 0, used = {};
    fields(scope).forEach(function (el) {
      var k = keyFor(el); if (!k || used[k + "|" + el.name]) return;
      var v = value(data, k, el); if (v == null) return;
      if (el.value.trim() && !overwrite) { skipped++; return; }
      setVal(el, v); used[k + "|" + el.name] = 1; done++;
    });
    return { done: done, skipped: skipped };
  }
  function status(input) {
    var s = input.parentNode.querySelector(".kn-cv-status");
    if (!s) { s = document.createElement("div"); s.className = "kn-cv-status"; s.setAttribute("aria-live", "polite"); input.insertAdjacentElement("afterend", s); }
    return s;
  }
  function isCvInput(el) {
    if (el.type !== "file") return false;
    var hay = [el.name, el.id, el.accept, labelText(el)].join(" ").toLowerCase();
    return /cv|resume|curriculum|\.pdf|\.doc|word|pdf/.test(hay) || /\/library/.test(location.pathname);
  }
  function handle(input) {
    var f = input.files && input.files[0]; if (!f) return;
    var form = input.form || input.closest("form") || document;
    var scope = form;
    if (fields(form).filter(function (e) { return keyFor(e); }).length < 2) scope = document.querySelector("main") || document.body;
    var s = status(input);
    var tf = input.form; /* kn-template-form */
    if (tf && tf.querySelector('[name*="layout"],[name*="accent"],[name*="instruction"]')) {
      s.className = "kn-cv-status ok";
      s.textContent = /\.(pdf|docx)$/i.test(f.name) ? "When you save, your Career profile will be filled from this CV (empty fields only)." : "Upload a PDF or .docx to fill your Career profile automatically.";
      return;
    }
    if (!/\.(pdf|docx)$/i.test(f.name)) {
      s.className = "kn-cv-status err";
      s.textContent = /\.doc$/i.test(f.name) ? "Old .doc files can't be read. In Word use File > Save As > .docx." : "Auto-fill works with PDF or Word (.docx) files.";
      return;
    }
    s.className = "kn-cv-status busy"; s.textContent = "Reading your CV...";
    var fd = new FormData(); fd.append("cv", f);
    fetch("/kn/cv-parse/", { method: "POST", body: fd, credentials: "same-origin", headers: { "X-CSRFToken": csrf(form) } })
      .then(function (r) { return r.json().catch(function () { return { ok: false, error: "Server error (" + r.status + ")." }; }); })
      .then(function (res) {
        if (!res.ok) { s.className = "kn-cv-status err"; s.textContent = res.error || "Could not read this CV."; return; }
        var r = fill(scope, res.fields, false);
        s.className = "kn-cv-status ok";
        s.innerHTML = "";
        s.appendChild(document.createTextNode(r.done ? "Filled " + r.done + " field" + (r.done === 1 ? "" : "s") + " from your CV. Check them before saving." : "Your CV was read, but no empty fields matched."));
        if (r.skipped) {
          var b = document.createElement("button"); b.type = "button"; b.className = "btn btn-ghost btn-sm";
          b.textContent = "Replace " + r.skipped + " filled field" + (r.skipped === 1 ? "" : "s");
          b.addEventListener("click", function () { var r2 = fill(scope, res.fields, true); b.remove(); s.firstChild.nodeValue = "Updated " + r2.done + " fields from your CV. "; });
          s.appendChild(document.createTextNode(" ")); s.appendChild(b);
        }
      })
      .catch(function () { s.className = "kn-cv-status err"; s.textContent = "Network problem - try again."; });
  }
  var css = document.createElement("style");
  css.textContent = ".kn-cv-status{margin:.5rem 0 .25rem;font-size:.86rem;padding:.55rem .8rem;border-radius:10px;border:1px solid var(--border,#ddd);background:var(--surface-2,#f4f4f4);color:var(--text,#111)}" +
    ".kn-cv-status.busy::before{content:'';display:inline-block;width:12px;height:12px;margin-right:.5rem;border:2px solid currentColor;border-right-color:transparent;border-radius:50%;vertical-align:-1px;animation:knspin .8s linear infinite}" +
    ".kn-cv-status.ok{border-color:color-mix(in srgb,var(--success,#1f9d6b) 40%,transparent)}.kn-cv-status.err{border-color:color-mix(in srgb,var(--danger,#c33) 45%,transparent)}" +
    ".kn-filled{box-shadow:0 0 0 3px color-mix(in srgb,var(--success,#1f9d6b) 35%,transparent)!important;transition:box-shadow .4s}@keyframes knspin{to{transform:rotate(360deg)}}";
  document.head.appendChild(css);
  document.addEventListener("change", function (e) { if (e.target && isCvInput(e.target)) handle(e.target); });
  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll('input[type="file"]').forEach(function (el) {
      if (isCvInput(el) && (!el.accept || !/docx/.test(el.accept))) el.accept = ".pdf,.docx" + (el.accept ? "," + el.accept : "");
    });
  });
})();