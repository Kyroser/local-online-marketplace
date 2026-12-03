(function () {
  "use strict";

  var input = document.querySelector("[data-image-input]");
  var preview = document.querySelector("[data-image-preview]");
  var status = document.querySelector("[data-image-status]");

  if (!input || !preview) return;

  var allowedTypes = ["image/jpeg", "image/png", "image/webp"];
  var maxFiles = 8;
  var maxBytes = 5 * 1024 * 1024;
  var objectUrls = [];

  function faNumber(value) {
    return String(value).replace(/[0-9]/g, function (digit) {
      return "۰۱۲۳۴۵۶۷۸۹"[Number(digit)];
    });
  }

  function setStatus(text, isError) {
    if (!status) return;
    status.textContent = text;
    status.classList.toggle("is-error", Boolean(isError));
  }

  function clearPreview() {
    objectUrls.forEach(function (url) {
      URL.revokeObjectURL(url);
    });
    objectUrls = [];
    preview.innerHTML = "";
  }

  function addPreview(file, index) {
    var url = URL.createObjectURL(file);
    objectUrls.push(url);

    var figure = document.createElement("figure");
    var image = document.createElement("img");
    var caption = document.createElement("figcaption");

    image.src = url;
    image.alt = "پیش‌نمایش تصویر " + faNumber(index + 1);
    image.loading = "lazy";
    caption.textContent = file.name;

    figure.appendChild(image);
    figure.appendChild(caption);
    preview.appendChild(figure);
  }

  input.addEventListener("change", function () {
    clearPreview();

    var files = Array.prototype.slice.call(input.files || []);
    if (!files.length) {
      setStatus("", false);
      return;
    }

    if (files.length > maxFiles) {
      setStatus(
        "حداکثر " + faNumber(maxFiles) + " تصویر قابل انتخاب است.",
        true
      );
      return;
    }

    var validFiles = [];
    var invalidType = false;
    var invalidSize = false;

    files.forEach(function (file) {
      if (allowedTypes.indexOf(file.type) === -1) {
        invalidType = true;
        return;
      }

      if (file.size > maxBytes) {
        invalidSize = true;
        return;
      }

      validFiles.push(file);
    });

    validFiles.forEach(addPreview);

    if (invalidType) {
      setStatus("فقط تصویر JPG، PNG یا WebP قابل انتخاب است.", true);
      return;
    }

    if (invalidSize) {
      setStatus("حجم هر تصویر باید کمتر از ۵ مگابایت باشد.", true);
      return;
    }

    setStatus(
      faNumber(validFiles.length) + " تصویر آماده ارسال است.",
      false
    );
  });
})();
