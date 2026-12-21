/* PoliticsCrucible: small helpers. Plain JavaScript, no libraries. */
(function () {
  var d = document.getElementById("today");
  if (d) d.textContent = new Date().toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric", year: "numeric" });

  var b = document.querySelector(".burger"), n = document.querySelector("nav.main");
  if (b && n) b.addEventListener("click", function () {
    var o = n.classList.toggle("open");
    b.setAttribute("aria-expanded", o ? "true" : "false");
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
