(function () {
  "use strict";

  var gallery = document.querySelector("[data-gallery]");
  if (!gallery) return;

  var mainImage = document.getElementById("gallery-main-image");
  var dialog = document.getElementById("gallery-dialog");
  var dialogImage = document.getElementById("gallery-dialog-image");
  var counter = gallery.querySelector("[data-gallery-counter]");
  var thumbs = Array.prototype.slice.call(
    gallery.querySelectorAll("[data-gallery-thumb]")
  );
  var openButton = gallery.querySelector("[data-gallery-open]");
  var closeButton = gallery.querySelector("[data-gallery-close]");
  var previousButton = gallery.querySelector("[data-gallery-prev]");
  var nextButton = gallery.querySelector("[data-gallery-next]");

  if (!mainImage) return;

  var currentIndex = 0;
  var lastTrigger = null;

  function faNumber(value) {
    return String(value).replace(/[0-9]/g, function (digit) {
      return "۰۱۲۳۴۵۶۷۸۹"[Number(digit)];
    });
  }

  function images() {
    if (thumbs.length) {
      return thumbs.map(function (thumb) {
        return {
          src: thumb.dataset.src,
          alt: thumb.dataset.alt
        };
      });
    }

    return [{ src: mainImage.src, alt: mainImage.alt }];
  }

  function setIndex(index) {
    var all = images();
    if (!all.length) return;

    currentIndex = (index + all.length) % all.length;
    var image = all[currentIndex];

    mainImage.src = image.src;
    mainImage.alt = image.alt;

    thumbs.forEach(function (thumb, thumbIndex) {
      var active = thumbIndex === currentIndex;
      thumb.classList.toggle("is-active", active);
      thumb.setAttribute("aria-pressed", active ? "true" : "false");
    });

    if (dialogImage) {
      dialogImage.src = image.src;
      dialogImage.alt = image.alt;
    }

    if (counter) {
      counter.textContent =
        faNumber(currentIndex + 1) + " / " + faNumber(all.length);
    }
  }

  thumbs.forEach(function (thumb, index) {
    thumb.addEventListener("click", function () {
      setIndex(index);
    });
  });

  function openDialog() {
    if (!dialog || !dialogImage) return;

    lastTrigger = document.activeElement;
    setIndex(currentIndex);

    if (typeof dialog.showModal === "function") {
      dialog.showModal();
    } else {
      dialog.setAttribute("open", "");
    }

    if (closeButton) closeButton.focus();
  }

  function closeDialog() {
    if (!dialog) return;

    if (typeof dialog.close === "function") {
      dialog.close();
    } else {
      dialog.removeAttribute("open");
    }

    if (lastTrigger && typeof lastTrigger.focus === "function") {
      lastTrigger.focus();
    }
  }

  if (openButton) openButton.addEventListener("click", openDialog);
  if (closeButton) closeButton.addEventListener("click", closeDialog);
  if (previousButton) {
    previousButton.addEventListener("click", function () {
      setIndex(currentIndex - 1);
    });
  }
  if (nextButton) {
    nextButton.addEventListener("click", function () {
      setIndex(currentIndex + 1);
    });
  }

  if (dialog) {
    dialog.addEventListener("click", function (event) {
      if (event.target === dialog) closeDialog();
    });

    dialog.addEventListener("keydown", function (event) {
      if (event.key === "ArrowLeft") {
        event.preventDefault();
        setIndex(currentIndex + 1);
      } else if (event.key === "ArrowRight") {
        event.preventDefault();
        setIndex(currentIndex - 1);
      } else if (event.key === "Escape") {
        closeDialog();
      }
    });
  }

  setIndex(0);
})();
