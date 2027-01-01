/* PoliticsCrucible: small helpers. Plain JavaScript, no libraries. */
(function () {
  var tb = document.querySelector(".theme");
  function paint() {
    var dark = document.documentElement.getAttribute("data-theme") === "dark";
    if (tb) { tb.setAttribute("aria-pressed", dark ? "true" : "false"); tb.querySelector("span").textContent = dark ? "Light mode" : "Dark mode"; }
  }
  if (tb) tb.addEventListener("click", function () {
    var next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    try { localStorage.setItem("pc-theme", next); } catch (e) {}
    paint();
  });
  paint();
  var d = document.getElementById("today");
  if (d) d.textContent = new Date().toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric", year: "numeric" });

  var b = document.querySelector(".burger"), n = document.querySelector("nav.main");
  if (b && n) b.addEventListener("click", function () {
    var o = n.classList.toggle("open");
    b.setAttribute("aria-expanded", o ? "true" : "false");
  });

  // dropdown menus: chevron toggles on touch screens and keyboards
  Array.prototype.forEach.call(document.querySelectorAll("nav.main .dd"), function (dd) {
    var cv = dd.querySelector(".chev");
    cv.addEventListener("click", function (e) {
      e.stopPropagation();
      var o = dd.classList.toggle("open");
      cv.setAttribute("aria-expanded", o ? "true" : "false");
    });
  });
  document.addEventListener("click", function () {
    Array.prototype.forEach.call(document.querySelectorAll("nav.main .dd.open"), function (d) { d.classList.remove("open"); });
  });

  // Until a newsletter service is connected (Site settings > newsletter form address), show a clear message.
  Array.prototype.forEach.call(document.querySelectorAll("form.sign[data-soon]"), function (f) {
    var msg = f.parentNode.querySelector(".msg");
    f.addEventListener("submit", function (e) {
      e.preventDefault();
      if (msg) msg.textContent = "Thanks. Signups open soon. The newsletter service is not connected yet, so nothing was saved.";
    });
  });
})();
