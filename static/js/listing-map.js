(function () {
  if (typeof window === "undefined" || !window.L) return;

  var TILE_PROVIDERS = [
    {
      name: "esri-street",
      url: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
      options: {
        maxZoom: 19,
        attribution:
          'Tiles &copy; <a href="https://www.esri.com/">Esri</a> &mdash; Esri, HERE, Garmin, &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
      }
    },
    {
      name: "osm-hot",
      url: "https://a.tile.openstreetmap.fr/hot/{z}/{x}/{y}.png",
      options: {
        maxZoom: 19,
        attribution:
          '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors, tiles by <a href="https://www.hotosm.org/">HOT</a>'
      }
    },
    {
      name: "opentopomap",
      url: "https://tile.opentopomap.org/{z}/{x}/{y}.png",
      options: {
        maxZoom: 17,
        attribution:
          'Map data &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors, style &copy; <a href="https://opentopomap.org">OpenTopoMap</a>'
      }
    }
  ];

  function showTileWarning(map) {
    var container = map.getContainer();
    if (container.querySelector(".map-tile-warning")) return;

    var note = document.createElement("div");
    note.className = "map-tile-warning";
    note.textContent =
      "تصاویر نقشه بارگذاری نشد؛ اتصال اینترنت یا دسترسی به سرویس نقشه را بررسی کنید. انتخاب موقعیت با کلیک روی نقشه همچنان ممکن است.";
    container.appendChild(note);
  }

  function addProvider(map, index) {
    if (index >= TILE_PROVIDERS.length) {
      showTileWarning(map);
      return null;
    }

    var provider = TILE_PROVIDERS[index];
    var layer = L.tileLayer(provider.url, provider.options);
    var errors = 0;
    var switched = false;

    layer.on("tileerror", function () {
      if (switched) return;

      errors += 1;
      if (errors < 3) return;

      switched = true;
      map.removeLayer(layer);
      addProvider(map, index + 1);
    });

    layer.addTo(map);
    return layer;
  }

  function createMap(element, center, zoom) {
    var map = L.map(element).setView(center, zoom);
    addProvider(map, 0);
    return map;
  }

  function makePopup(title, subtitle, url) {
    var content = document.createElement("div");
    var heading = document.createElement("strong");

    if (url) {
      var link = document.createElement("a");
      link.href = url;
      link.textContent = title || "";
      heading.appendChild(link);
    } else {
      heading.textContent = title || "";
    }

    content.appendChild(heading);

    if (subtitle) {
      var sub = document.createElement("div");
      sub.textContent = subtitle;
      content.appendChild(sub);
    }

    return content;
  }

  window.MahaleYarMap = {
    create: createMap,
    popup: makePopup,
    providers: TILE_PROVIDERS
  };
})();
