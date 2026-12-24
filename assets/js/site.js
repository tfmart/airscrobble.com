document.addEventListener("DOMContentLoaded", function () {
  // Hairline under the nav once the page scrolls.
  var nav = document.querySelector("[data-nav]");
  if (nav) {
    var onScroll = function () { nav.classList.toggle("is-scrolled", window.scrollY > 4); };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  }

  // Gallery paddles scroll one card at a time and disable at the ends.
  var gallery = document.querySelector("[data-gallery]");
  if (!gallery) return;
  var paddles = document.querySelectorAll(".paddle");
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  var update = function () {
    var max = gallery.scrollWidth - gallery.clientWidth - 2;
    paddles[0].disabled = gallery.scrollLeft <= 2;
    paddles[1].disabled = gallery.scrollLeft >= max;
  };
  paddles.forEach(function (p) {
    p.addEventListener("click", function () {
      var card = gallery.querySelector(".scene");
      var step = card ? card.getBoundingClientRect().width + 20 : 400;
      gallery.scrollBy({ left: step * Number(p.dataset.dir), behavior: reduceMotion.matches ? "auto" : "smooth" });
    });
  });
  gallery.addEventListener("scroll", update, { passive: true });
  window.addEventListener("resize", update);
  update();
});
