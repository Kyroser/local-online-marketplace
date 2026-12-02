(function () {
  "use strict";


  var detailsMenus = Array.prototype.slice.call(
    document.querySelectorAll(".user-menu, .mobile-menu")
  );

  function closeMenus(except) {
    detailsMenus.forEach(function (menu) {
      if (menu !== except) {
        menu.removeAttribute("open");
      }
    });
  }

  detailsMenus.forEach(function (menu) {
    menu.addEventListener("toggle", function () {
      if (menu.open) {
        closeMenus(menu);
      }
    });
  });

  document.addEventListener("click", function (event) {
    if (detailsMenus.length && !event.target.closest("details")) {
      closeMenus();
    }
  });

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
      closeMenus();
    }
  });

  document.querySelectorAll(".mobile-menu-panel a").forEach(function (link) {
    link.addEventListener("click", function () {
      closeMenus();
    });
  });

  document.documentElement.classList.add("js");

  var revealItems = Array.prototype.slice.call(
    document.querySelectorAll("[data-reveal]")
  );

  if (revealItems.length) {
    var reduceMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches;

    if (!reduceMotion && "IntersectionObserver" in window) {
      var revealObserver = new IntersectionObserver(
        function (entries) {
          entries.forEach(function (entry) {
            if (!entry.isIntersecting) {
              return;
            }

            entry.target.classList.add("is-visible");
            revealObserver.unobserve(entry.target);
          });
        },
        {
          rootMargin: "0px 0px -8% 0px",
          threshold: 0.08
        }
      );

      revealItems.forEach(function (item) {
        revealObserver.observe(item);
      });
    } else {
      revealItems.forEach(function (item) {
        item.classList.add("is-visible");
      });
    }
  }

  document.querySelectorAll("[data-dismiss-message]").forEach(function (button) {
    button.hidden = false;

    button.addEventListener("click", function () {
      var message = button.closest(".message");

      if (!message) {
        return;
      }

      message.classList.add("is-leaving");

      var removed = false;

      function removeMessage() {
        if (removed) {
          return;
        }

        removed = true;
        message.remove();
      }

      message.addEventListener("transitionend", removeMessage, { once: true });
      window.setTimeout(removeMessage, 260);
    });
  });
})();
