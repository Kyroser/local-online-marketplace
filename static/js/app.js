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
  document.querySelectorAll("[data-password-toggle]").forEach(function (button) {
    button.hidden = false;

    button.addEventListener("click", function () {
      var input = document.getElementById(button.getAttribute("aria-controls"));
      if (!input) return;

      var isVisible = input.type === "text";
      input.type = isVisible ? "password" : "text";
      button.setAttribute("aria-pressed", isVisible ? "false" : "true");
      button.setAttribute(
        "aria-label",
        isVisible ? "نمایش رمز عبور" : "پنهان کردن رمز عبور"
      );
    });
  });

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text);
    }

    return new Promise(function (resolve, reject) {
      var area = document.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.opacity = "0";
      document.body.appendChild(area);
      area.select();

      var copied = false;
      try {
        copied = document.execCommand("copy");
      } catch (error) {
        copied = false;
      }

      area.remove();
      copied ? resolve() : reject(new Error("copy failed"));
    });
  }

  document.querySelectorAll("[data-share-url]").forEach(function (button) {
    button.addEventListener("click", function () {
      var url = button.getAttribute("data-share-url");
      var title = button.getAttribute("data-share-title") || document.title;
      var feedback = document.querySelector("[data-share-feedback]");

      function showFeedback(text) {
        if (!feedback) return;
        feedback.textContent = text;
        window.setTimeout(function () {
          feedback.textContent = "";
        }, 2800);
      }

      if (navigator.share) {
        navigator
          .share({ title: title, url: url })
          .then(function () {
            showFeedback("آگهی به اشتراک گذاشته شد.");
          })
          .catch(function (error) {
            if (error && error.name === "AbortError") return;
            copyText(url)
              .then(function () {
                showFeedback("لینک آگهی کپی شد.");
              })
              .catch(function () {
                showFeedback("اشتراک‌گذاری ممکن نشد؛ آدرس صفحه را کپی کن.");
              });
          });
        return;
      }

      copyText(url)
        .then(function () {
          showFeedback("لینک آگهی کپی شد.");
        })
        .catch(function () {
          showFeedback("اشتراک‌گذاری ممکن نشد؛ آدرس صفحه را کپی کن.");
        });
    });
  });

  document.querySelectorAll("form[data-submit-once]").forEach(function (form) {
    form.addEventListener("submit", function () {
      var button = form.querySelector('button[type="submit"]');
      if (!button || button.disabled) return;

      window.setTimeout(function () {
        button.disabled = true;
        button.textContent = "در حال ارسال...";
      }, 0);
    });
  });

  var firstError = document.querySelector(
    ".form-field.has-error input:not([type='hidden']), " +
    ".form-field.has-error select, " +
    ".form-field.has-error textarea"
  );

  if (firstError) {
    firstError.focus({ preventScroll: false });
  }

})();
