(function () {
  var THEMES = [
    ["ocean-sunset","Ocean Sunset"],["midnight-focus","Midnight Focus"],["savanna-light","Savanna Light"],
    ["orchid-studio","Orchid Studio"],["new-york-souvenir","New York Souvenir"],["nairobi-dusk","Nairobi Dusk"],
    ["nordic-frost","Nordic Frost"],["kyoto-matcha","Kyoto Matcha"]
  ];
  var KEY = "kazinova-theme", root = document.documentElement;
  function valid(t){ return THEMES.some(function(x){ return x[0] === t; }); }
  function apply(t){
    if (!valid(t)) return;
    root.setAttribute("data-theme", t);
    if (document.body) document.body.setAttribute("data-theme", t);
  }
  var saved = null; try { saved = localStorage.getItem(KEY); } catch (e) {}
  var server = root.getAttribute("data-theme") || (document.body && document.body.getAttribute("data-theme"));
  apply(saved || server || "ocean-sunset");
  document.addEventListener("DOMContentLoaded", function () {
    apply(saved || server || "ocean-sunset");
    if (document.querySelector(".kn-theme-picker")) return;
    var wrap = document.createElement("div"); wrap.className = "kn-theme-picker";
    var label = document.createElement("label"); label.textContent = "Theme"; label.htmlFor = "kn-theme-select";
    var sel = document.createElement("select"); sel.id = "kn-theme-select"; sel.setAttribute("aria-label","Choose theme");
    THEMES.forEach(function (t) { var o = document.createElement("option"); o.value = t[0]; o.textContent = t[1]; sel.appendChild(o); });
    sel.value = root.getAttribute("data-theme") || "ocean-sunset";
    sel.addEventListener("change", function () { apply(sel.value); try { localStorage.setItem(KEY, sel.value); } catch (e) {} });
    wrap.appendChild(label); wrap.appendChild(sel); document.body.appendChild(wrap);
  });
})();