// Theme toggle + show the "swap offer" field only when the request type is Swap
(function () {
  var root = document.documentElement, btn = document.getElementById("theme-toggle");
  function apply(t) { root.setAttribute("data-theme", t); if (btn) btn.textContent = t === "dark" ? "\u2600\uFE0F" : "\uD83C\uDF19"; }
  var saved = null; try { saved = localStorage.getItem("bx-theme"); } catch (e) {}
  apply(saved || (window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));
  if (btn) btn.addEventListener("click", function () {
    var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark"; apply(next);
    try { localStorage.setItem("bx-theme", next); } catch (e) {}
  });

  var kind = document.querySelector("select[name=kind]"), offer = document.querySelector("[name=swap_offer]");
  if (kind && offer) {
    var wrap = offer.closest(".field");
    function toggle() { var swap = kind.value === "swap"; wrap.style.display = swap ? "" : "none"; offer.required = swap; }
    kind.addEventListener("change", toggle); toggle();
  }
})();
