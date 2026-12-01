document.addEventListener("DOMContentLoaded", function () {
  // Keep the comparison theme while browsing between pages.
  if (document.documentElement.classList.contains("theme-red")) {
    document.querySelectorAll('a[href^="/"]').forEach(function (a) {
      var url = new URL(a.href, location.href);
      url.searchParams.set("theme", "red");
      a.href = url.pathname + url.search + url.hash;
    });
  }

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
  var update = function () {
    var max = gallery.scrollWidth - gallery.clientWidth - 2;
    paddles[0].disabled = gallery.scrollLeft <= 2;
    paddles[1].disabled = gallery.scrollLeft >= max;
  };
  paddles.forEach(function (p) {
    p.addEventListener("click", function () {
      var card = gallery.querySelector(".scene");
      var step = card ? card.getBoundingClientRect().width + 20 : 400;
      gallery.scrollBy({ left: step * Number(p.dataset.dir), behavior: "smooth" });
    });
  });
  gallery.addEventListener("scroll", update, { passive: true });
  window.addEventListener("resize", update);
  update();
});
