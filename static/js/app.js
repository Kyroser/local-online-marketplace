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
