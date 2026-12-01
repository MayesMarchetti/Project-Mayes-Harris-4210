/* ==========================================================================
   map.js — Leaflet setup, clustered center markers, boundary polygons,
   popups, legend, and the state outline.
   Exposes a single global: MapView
   ========================================================================== */

const MapView = (() => {
  const GEORGIA_CENTER = [32.65, -83.44];
  const GEORGIA_ZOOM = 7;

  // Boundaries are only requested at this zoom or closer, so the statewide view
  // doesn't download every polygon at once. Lower it if your dataset is small.
  const MIN_POLYGON_ZOOM = 9;
  const POLYGON_DEBOUNCE_MS = 300;
  const POLYGON_OPACITY = 0.3;

  const DISCLAIMER =
    "Boundaries and activities are approximate. Always check the managing agency's regulations before you go.";

  // Colors and icons for each activity. Keep colors in sync with the
  // --hiking / --fishing / --hunting CSS variables in css/styles.css.
  // To add an activity, add it here AND to ACTIVITIES in server.py.
  const ACTIVITY_STYLES = {
    hunting: { label: "Hunting", color: "#d35400", icon: "🦌" },
    fishing: { label: "Fishing", color: "#1565c0", icon: "🎣" },
    hiking:  { label: "Hiking",  color: "#2e7d32", icon: "🥾" },
  };

  let map;
  let georgiaBounds = null;
  let cityLayer, polygonLayer, selectedLayer, clusterLayer, zoomHint;
  let polygonTimer = null;
  let polygonRequestId = 0;

  // Set by app.js in init(): where data comes from and what to do on click.
  let hooks = {
    getActivities: () => new Set(),
    fetchPolygons: async () => ({ type: "FeatureCollection", features: [] }),
    onSelect: () => {},
  };

  function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[c]);
  }

  /** Color for an area: its first activity that's currently switched on. */
  function colorFor(activities = []) {
    const active = hooks.getActivities();
    const key = Object.keys(ACTIVITY_STYLES).find((a) => activities.includes(a) && active.has(a)) || activities[0];
    return ACTIVITY_STYLES[key]?.color || "#6b6a5c";
  }

  function init(elementId, options = {}) {
    hooks = { ...hooks, ...options };
    map = L.map(elementId, { zoomControl: true }).setView(GEORGIA_CENTER, GEORGIA_ZOOM);

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 18,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map);

    cityLayer = L.layerGroup().addTo(map);

    polygonLayer = L.geoJSON(null, {
      style: (feature) => {
        const color = colorFor(feature.properties.activities);
        return { color, weight: 1.5, opacity: 0.9, fillColor: color, fillOpacity: POLYGON_OPACITY };
      },
      onEachFeature: (feature, layer) => {
        layer.bindTooltip(escapeHtml(feature.properties.name), { sticky: true });
        layer.on("click", () => hooks.onSelect(feature.properties.id));
      },
    }).addTo(map);

    selectedLayer = L.geoJSON(null, {
      interactive: false,
      style: { color: "#23271f", weight: 3, fill: false },
    }).addTo(map);

    // Center markers cluster when zoomed out; tune maxClusterRadius / disableClusteringAtZoom to taste.
    clusterLayer = L.markerClusterGroup({
      showCoverageOnHover: false,
      maxClusterRadius: 45,
      disableClusteringAtZoom: 11,
      chunkedLoading: true,
    }).addTo(map);

    addLegend();
    addZoomHint();
    map.on("moveend", schedulePolygonLoad);
    return map;
  }

  /** Draw the Georgia outline. If the file is missing, the map still works. */
  async function loadBoundary(url) {
    try {
      const res = await fetch(url);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const layer = L.geoJSON(await res.json(), {
        interactive: false,
        style: { color: "#4a3b2a", weight: 2, dashArray: "6 4", fill: false },
      }).addTo(map);
      layer.bringToBack();
      georgiaBounds = layer.getBounds();
      map.fitBounds(georgiaBounds, { padding: [12, 12] });
    } catch (err) {
      console.info(`[Georgia Outdoors] State boundary not loaded from "${url}" (${err.message}). The map works without it.`);
    }
  }

  function addLegend() {
    const legend = L.control({ position: "bottomright" });
    legend.onAdd = () => {
      const div = L.DomUtil.create("div", "legend");
      div.innerHTML =
        "<strong>Activities</strong>" +
        Object.values(ACTIVITY_STYLES)
          .map((s) => `<div><span class="legend-swatch" style="background:${s.color}"></span>${s.icon} ${s.label}</div>`)
          .join("");
      return div;
    };
    legend.addTo(map);
  }

  function addZoomHint() {
    zoomHint = L.control({ position: "bottomleft" });
    zoomHint.onAdd = () => {
      const div = L.DomUtil.create("div", "zoom-hint");
      div.textContent = "Zoom in to see area boundaries";
      return div;
    };
    zoomHint.addTo(map);
  }

  // ---- Boundary polygons (loaded for the visible map area) -----------------
  function schedulePolygonLoad() {
    clearTimeout(polygonTimer);
    polygonTimer = setTimeout(loadPolygons, POLYGON_DEBOUNCE_MS);
  }

  async function loadPolygons() {
    const tooFar = map.getZoom() < MIN_POLYGON_ZOOM;
    zoomHint.getContainer().hidden = !tooFar;
    const activities = hooks.getActivities();
    const requestId = ++polygonRequestId;
    if (tooFar || activities.size === 0) {
      polygonLayer.clearLayers();
      return;
    }

    const b = map.getBounds();
    const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
    const bbox = [
      clamp(b.getWest(), -180, 180), clamp(b.getSouth(), -90, 90),
      clamp(b.getEast(), -180, 180), clamp(b.getNorth(), -90, 90),
    ].map((n) => n.toFixed(5)).join(",");

    try {
      const collection = await hooks.fetchPolygons(bbox, activities);
      if (requestId !== polygonRequestId) return;   // a newer request has started
      polygonLayer.clearLayers();
      polygonLayer.addData(collection);
      if (collection.truncated) console.info("[Georgia Outdoors] Too many boundaries in view; showing the largest.");
    } catch (err) {
      console.error("[Georgia Outdoors] Could not load boundaries:", err);
    }
  }

  // ---- Center markers --------------------------------------------------------
  /** Pin icon; areas with several visible activities get a split-color pin. */
  function buildIcon(activities) {
    const colors = activities.map((a) => ACTIVITY_STYLES[a]?.color || "#777");
    const step = 360 / colors.length;
    const bg = colors.length === 1
      ? colors[0]
      : `conic-gradient(${colors.map((c, i) => `${c} ${i * step}deg ${(i + 1) * step}deg`).join(", ")})`;
    const icon = activities.length === 1 ? ACTIVITY_STYLES[activities[0]]?.icon || "" : "";

    return L.divIcon({
      className: "area-marker",
      html: `<div class="area-pin" style="--pin-bg:${bg}"><span>${icon}</span></div>`,
      iconSize: [30, 30],
      iconAnchor: [15, 30],
      popupAnchor: [0, -28],
    });
  }

  /** Replace all center markers with the given areas (from GET /api/areas). */
  function renderMarkers(areas) {
    const active = hooks.getActivities();
    clusterLayer.clearLayers();
    const markers = areas.map((area) => {
      const visible = area.activities.filter((a) => active.has(a));
      const marker = L.marker([area.lat, area.lng], {
        icon: buildIcon(visible.length ? visible : area.activities),
        title: area.name,
        alt: area.name,
      });
      marker.on("click", () => hooks.onSelect(area.id));
      return marker;
    });
    clusterLayer.addLayers(markers);
  }

  // ---- Detail popup ------------------------------------------------------------
  function directionsUrl(area) {
    return `https://www.google.com/maps/dir/?api=1&destination=${area.lat},${area.lng}`;
  }

  /** Shared HTML for the map popup and the sidebar detail panel. */
  function detailHtml(area) {
    const chips = area.activities
      .filter((a) => ACTIVITY_STYLES[a])
      .map((a) => `<span class="chip" style="--chip-color:${ACTIVITY_STYLES[a].color}">${ACTIVITY_STYLES[a].icon} ${ACTIVITY_STYLES[a].label}</span>`)
      .join("");
    const facts = [
      ["Type", area.landType],
      ["Acreage", Number.isFinite(area.acres) ? Math.round(area.acres).toLocaleString() : null],
      ["Agency", area.agency],
      [area.county && area.county.includes(",") ? "Counties" : "County", area.county],
      ["Phone", area.phone],
    ].filter(([, v]) => v);
    const website = area.url
      ? `<a href="${escapeHtml(area.url)}" target="_blank" rel="noopener">Official website &rarr;</a>`
      : "";

    return `
      <div class="area-detail">
        <h3>${escapeHtml(area.name)}</h3>
        ${chips ? `<div class="result-chips">${chips}</div>` : ""}
        ${area.description ? `<p class="area-desc">${escapeHtml(area.description)}</p>` : ""}
        <dl>${facts.map(([k, v]) => `<dt>${k}</dt><dd>${escapeHtml(v)}</dd>`).join("")}</dl>
        <div class="area-links">
          <a href="/areas/${area.id}">Area page &rarr;</a>
          <a href="${directionsUrl(area)}" target="_blank" rel="noopener">Directions</a>
          ${website}
        </div>
        <p class="disclaimer">${DISCLAIMER}</p>
      </div>`;
  }

  /** Outline the selected area and open its popup. fly=true zooms to it first. */
  function showDetail(area, { fly = false } = {}) {
    selectedLayer.clearLayers();
    if (area.boundary) selectedLayer.addData(area.boundary);

    const open = () =>
      L.popup({ maxWidth: 300, offset: [0, -22], autoPanPadding: [20, 20] })
        .setLatLng([area.lat, area.lng])
        .setContent(`<div class="popup">${detailHtml(area)}</div>`)
        .openOn(map);

    if (fly && selectedLayer.getLayers().length) {
      map.once("moveend", open);
      map.flyToBounds(selectedLayer.getBounds(), { padding: [30, 30], maxZoom: 13, duration: 0.9 });
    } else {
      open();
    }
  }

  function clearSelection() {
    selectedLayer.clearLayers();
    map.closePopup();
  }

  // ---- City / view -------------------------------------------------------------
  function showCity(name, coords, radiusMiles) {
    cityLayer.clearLayers();
    const center = [coords.lat, coords.lng];
    const circle = L.circle(center, {
      radius: radiusMiles * 1609.344,
      color: "#4a3b2a",
      weight: 1.5,
      dashArray: "4 4",
      fillColor: "#e9e1cf",
      fillOpacity: 0.12,
      interactive: false,
    }).addTo(cityLayer);

    L.marker(center, {
      icon: L.divIcon({ className: "", html: '<div class="city-marker"></div>', iconSize: [14, 14], iconAnchor: [7, 7] }),
    }).bindTooltip(escapeHtml(name), { direction: "top", offset: [0, -8] }).addTo(cityLayer);

    map.flyToBounds(circle.getBounds(), { padding: [20, 20], duration: 1.0 });
  }

  function resetView() {
    cityLayer.clearLayers();
    clearSelection();
    if (georgiaBounds) map.flyToBounds(georgiaBounds, { padding: [12, 12], duration: 1.0 });
    else map.flyTo(GEORGIA_CENTER, GEORGIA_ZOOM, { duration: 1.0 });
  }

  function invalidateSize() {
    if (map) map.invalidateSize();
  }

  return {
    ACTIVITY_STYLES,
    init,
    loadBoundary,
    renderMarkers,
    refreshPolygons: schedulePolygonLoad,
    detailHtml,
    showDetail,
    clearSelection,
    showCity,
    resetView,
    invalidateSize,
    escapeHtml,
  };
})();
