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

  function initDetailMap() {
    var element = document.getElementById("listing-detail-map");
    if (!element || element.dataset.mapReady === "true") return;

    var lat = parseFloat(element.dataset.lat);
    var lng = parseFloat(element.dataset.lng);
    if (!isFinite(lat) || !isFinite(lng)) return;

    element.dataset.mapReady = "true";
    var map = createMap(element, [lat, lng], 15);
    L.marker([lat, lng])
      .addTo(map)
      .bindPopup(
        makePopup(element.dataset.title, element.dataset.location)
      );
  }

  function initPicker() {
    var mapElement = document.getElementById("listing-location-map");
    if (!mapElement || mapElement.dataset.mapReady === "true") return;

    var latInput = document.getElementById("id_latitude");
    var lngInput = document.getElementById("id_longitude");
    var statusElement = document.getElementById("location-status");
    var clearButton = document.getElementById("clear-location");

    if (!latInput || !lngInput) return;

    mapElement.dataset.mapReady = "true";

    var defaultCenter = [35.6892, 51.389];
    var lat = parseFloat(latInput.value);
    var lng = parseFloat(lngInput.value);
    var hasInitial = isFinite(lat) && isFinite(lng);

    var map = createMap(
      mapElement,
      hasInitial ? [lat, lng] : defaultCenter,
      hasInitial ? 15 : 11
    );
    var marker = null;

    function setStatus(text) {
      if (statusElement) statusElement.textContent = text;
    }

    function updateInputs(position) {
      latInput.value = position.lat.toFixed(6);
      lngInput.value = position.lng.toFixed(6);
    }

    function placeMarker(position) {
      if (marker) {
        marker.setLatLng(position);
        return;
      }

      marker = L.marker(position, { draggable: true }).addTo(map);
      marker.on("dragend", function () {
        var current = marker.getLatLng();
        updateInputs(current);
        setStatus("موقعیت انتخاب شد.");
      });
    }

    if (hasInitial) {
      placeMarker([lat, lng]);
      setStatus("موقعیت فعلی آگهی روی نقشه نمایش داده شده است.");
    }

    map.on("click", function (event) {
      placeMarker(event.latlng);
      updateInputs(event.latlng);
      setStatus("موقعیت انتخاب شد.");
    });

    if (clearButton) {
      clearButton.addEventListener("click", function () {
        if (marker) {
          map.removeLayer(marker);
          marker = null;
        }
        latInput.value = "";
        lngInput.value = "";
        setStatus("موقعیتی انتخاب نشده است.");
      });
    }
  }

  window.MahaleYarMap = {
    create: createMap,
    popup: makePopup,
    providers: TILE_PROVIDERS
  };

  initDetailMap();
  initPicker();
})();
