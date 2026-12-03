/* ==========================================================================
   app.js — initialization, app state, API data loading, and sidebar UI.
   Depends on: Filters (filters.js), MapView (map.js), Leaflet.
   ========================================================================== */

// ---- Data source configuration --------------------------------------------
// The API is the areas blueprint (blueprints/areas.py) on the same Flask app.
const API_BASE = "/api";
// Set in templates/index.html with url_for, so it always points into /static/.
const BOUNDARY_URL = window.BOUNDARY_URL || "/static/data/georgia-boundary.geojson";

// ---- App state ------------------------------------------------------------
const state = {
  areas: [],
  cityName: null,
  radius: Filters.DEFAULT_RADIUS,
  activities: new Set(Object.keys(MapView.ACTIVITY_STYLES)),
  agency: "",       // "" = any; otherwise an AGENCY_GROUPS key in blueprints/areas.py (N4)
  minAcres: 0,      // 0 = any size (N4)
  selectedId: null,
};

// ---- Data loading (all API calls live here) -------------------------------
async function fetchJson(path, params) {
  const url = new URL(API_BASE + path, window.location.origin);
  if (params) url.search = params.toString();
  const res = await fetch(url);
  if (!res.ok) {
    let message = `HTTP ${res.status}`;
    try { message = (await res.json()).error || message; } catch { /* not JSON */ }
    throw new Error(`${path}: ${message}`);
  }
  return res.json();
}

/** Add the Managed by and Minimum size filters (N4), only when they are set. */
function addAgencyAndSize(params) {
  if (state.agency) params.set("agency", state.agency);
  if (state.minAcres > 0) params.set("min_acres", state.minAcres);
}

async function loadCities() {
  const data = await fetchJson("/cities");
  return data.cities;
}

/**
 * Load the areas matching the current filters (summary fields, no boundaries).
 * Filtering by distance and activity happens in MySQL; see /api/areas in server.py.
 */
async function loadAreas() {
  if (state.activities.size === 0) return [];
  const params = new URLSearchParams({ activities: [...state.activities].join(",") });
  const city = Filters.getCity(state.cityName);
  if (city) {
    params.set("city", city.id);
    params.set("radius", state.radius);
  }
  addAgencyAndSize(params);
  const data = await fetchJson("/areas", params);
  return data.areas.map(normalizeArea);
}

/** Full record for one area, including its boundary GeoJSON and description. */
async function loadAreaDetail(id) {
  return normalizeArea(await fetchJson(`/areas/${encodeURIComponent(id)}`));
}

/** Boundary polygons inside the visible map area (called by map.js on moveend). */
async function loadPolygons(bbox, activities) {
  const params = new URLSearchParams({ bbox, activities: [...activities].join(",") });
  addAgencyAndSize(params);   // so the outlines on the map match the list
  return fetchJson("/areas/geojson", params);
}

/** Map API field names (snake_case) to what the UI uses. Adjust if the API changes. */
function normalizeArea(raw) {
  return {
    id: raw.id,
    name: raw.name || "Unnamed area",
    landType: raw.land_type || "",
    activities: Array.isArray(raw.activities) ? raw.activities : [],
    lat: Number(raw.lat),
    lng: Number(raw.lng),
    county: raw.county || "",
    acres: raw.acres == null ? NaN : Number(raw.acres),
    agency: raw.agency || "",
    url: raw.url || "",
    phone: raw.phone || "",
    description: raw.description || "",
    boundary: raw.boundary || null,
    distance: raw.distance_mi == null ? null : Number(raw.distance_mi),
  };
}

// ---- DOM refs -------------------------------------------------------------
const els = {
  sidebar: document.getElementById("sidebar"),
  menuToggle: document.getElementById("menu-toggle"),
  backdrop: document.getElementById("drawer-backdrop"),
  cityInput: document.getElementById("city-input"),
  cityClear: document.getElementById("city-clear"),
  cityOptions: document.getElementById("city-options"),
  radiusGroup: document.getElementById("radius-group"),
  radiusHint: document.getElementById("radius-hint"),
  activityToggles: document.getElementById("activity-toggles"),
  agencySelect: document.getElementById("agency-select"),
  acresGroup: document.getElementById("acres-group"),
  detailPanel: document.getElementById("detail-panel"),
  detailBody: document.getElementById("detail-body"),
  detailClose: document.getElementById("detail-close"),
  resultsList: document.getElementById("results-list"),
  resultsCount: document.getElementById("results-count"),
  reset: document.getElementById("reset-filters"),
};

// ---- Rendering ------------------------------------------------------------
let areasRequestId = 0;

async function update() {
  const requestId = ++areasRequestId;
  els.resultsCount.textContent = "Loading…";
  try {
    const areas = await loadAreas();
    if (requestId !== areasRequestId) return;   // a newer request has started
    state.areas = areas;
  } catch (err) {
    if (requestId !== areasRequestId) return;
    console.error("[Georgia Outdoors]", err);
    els.resultsCount.textContent = "";
    renderMessage("⚠️", "Couldn't load areas",
      "The database may not be set up yet: check that DATABASE_URL is set and the tables are loaded. See README.md.");
    return;
  }
  MapView.renderMarkers(state.areas);
  renderResults(state.areas);
}

function renderMessage(icon, title, text) {
  els.resultsList.innerHTML = `
    <li class="empty-state">
      <div class="empty-icon">${icon}</div>
      <strong>${MapView.escapeHtml(title)}</strong>
      <p>${MapView.escapeHtml(text)}</p>
    </li>`;
}

function renderResults(areas) {
  els.resultsCount.textContent = `${areas.length} ${areas.length === 1 ? "area" : "areas"}`;

  if (areas.length === 0) {
    // C2's Done when asks for exactly this heading when a city search finds nothing.
    const title = state.cityName && state.activities.size > 0
      ? "No areas match — try a larger radius"
      : "No areas found here… yet";
    const narrowed = state.agency || state.minAcres > 0;
    const reason = state.activities.size === 0
      ? "Turn on at least one activity to see areas."
      : narrowed
        ? "Managed by or Minimum size is hiding areas. Set one back to Any" +
          (state.cityName ? ", or widen the radius." : ".")
      : state.cityName
        ? `Nothing within this radius of ${state.cityName}. Widen it, or pick another city.`
        : "Try adjusting your filters.";
    renderMessage("🌲", title, reason);
    return;
  }

  els.resultsList.innerHTML = areas
    .map((area) => {
      const chips = area.activities
        .filter((a) => MapView.ACTIVITY_STYLES[a])
        .map((a) => {
          const s = MapView.ACTIVITY_STYLES[a];
          return `<span class="chip" style="--chip-color:${s.color}">${s.icon} ${s.label}</span>`;
        })
        .join("");
      const meta = [
        area.county && (area.county.includes(",") ? `${area.county} counties` : `${area.county} County`),
        area.agency,
        area.distance !== null ? `${area.distance.toFixed(1)} mi` : "",
      ].filter(Boolean).map(MapView.escapeHtml).join(" · ");
      return `
        <li class="result-item" tabindex="0" data-id="${MapView.escapeHtml(area.id)}">
          <div class="result-name">${MapView.escapeHtml(area.name)}</div>
          <div class="result-meta">${meta}</div>
          <div class="result-chips">${chips}</div>
        </li>`;
    })
    .join("");
}

function renderRadius() {
  els.radiusGroup.querySelectorAll("button").forEach((btn) => {
    btn.setAttribute("aria-checked", String(Number(btn.dataset.radius) === state.radius));
  });
  els.radiusGroup.classList.toggle("is-disabled", !state.cityName);
  els.radiusHint.textContent = state.cityName
    ? `Showing areas within ${state.radius} miles of ${state.cityName}.`
    : "Pick a city to filter by distance.";
}

function renderAcres() {
  els.acresGroup.querySelectorAll("button").forEach((btn) => {
    btn.setAttribute("aria-checked", String(Number(btn.dataset.acres) === state.minAcres));
  });
}

function buildActivityToggles() {
  els.activityToggles.innerHTML = Object.entries(MapView.ACTIVITY_STYLES)
    .map(([key, s]) => `
      <button type="button" class="activity-toggle" data-activity="${key}"
              aria-pressed="${state.activities.has(key)}" style="--act-color:${s.color}">
        <span class="icon" aria-hidden="true">${s.icon}</span>${s.label}
      </button>`)
    .join("");
}

function renderActivityToggles() {
  els.activityToggles.querySelectorAll(".activity-toggle").forEach((btn) => {
    btn.setAttribute("aria-pressed", String(state.activities.has(btn.dataset.activity)));
  });
}

// ---- Area detail ------------------------------------------------------------
let detailRequestId = 0;

async function selectArea(id, { fly = false } = {}) {
  const requestId = ++detailRequestId;
  state.selectedId = id;
  els.detailPanel.hidden = false;
  els.detailBody.innerHTML = '<p class="hint">Loading…</p>';
  try {
    const area = await loadAreaDetail(id);
    if (requestId !== detailRequestId) return;
    els.detailBody.innerHTML = MapView.detailHtml(area);
    MapView.showDetail(area, { fly });
  } catch (err) {
    if (requestId !== detailRequestId) return;
    console.error("[Georgia Outdoors]", err);
    els.detailBody.innerHTML = '<p class="hint">Couldn\'t load details for this area.</p>';
  }
}

function closeDetail() {
  state.selectedId = null;
  els.detailPanel.hidden = true;
  els.detailBody.innerHTML = "";
  MapView.clearSelection();
}

// ---- City combobox --------------------------------------------------------
let highlighted = -1;

function openCityOptions() {
  const matches = Filters.searchCities(els.cityInput.value);
  highlighted = matches.length ? 0 : -1;
  els.cityOptions.innerHTML = matches.length
    ? matches.map((name, i) => {
        const safe = MapView.escapeHtml(name);
        return `<li role="option" data-city="${safe}" aria-selected="${i === highlighted}">${safe}</li>`;
      }).join("")
    : '<li class="no-match">No matching cities</li>';
  els.cityOptions.hidden = false;
  els.cityInput.setAttribute("aria-expanded", "true");
}

function closeCityOptions() {
  els.cityOptions.hidden = true;
  els.cityInput.setAttribute("aria-expanded", "false");
}

function moveHighlight(delta) {
  const items = [...els.cityOptions.querySelectorAll("[data-city]")];
  if (!items.length) return;
  highlighted = (highlighted + delta + items.length) % items.length;
  items.forEach((li, i) => li.setAttribute("aria-selected", String(i === highlighted)));
  items[highlighted].scrollIntoView({ block: "nearest" });
}

function selectCity(name) {
  const city = Filters.getCity(name);
  if (!city) return;
  state.cityName = name;
  els.cityInput.value = name;
  els.cityClear.hidden = false;
  closeCityOptions();
  renderRadius();
  MapView.showCity(name, city, state.radius);
  update();
}

function clearCity() {
  state.cityName = null;
  els.cityInput.value = "";
  els.cityClear.hidden = true;
  closeCityOptions();
  renderRadius();
  MapView.resetView();
  update();
}

// ---- Mobile drawer --------------------------------------------------------
const isMobile = () => window.matchMedia("(max-width: 768px)").matches;

function setDrawer(open) {
  els.sidebar.classList.toggle("is-open", open);
  els.backdrop.hidden = !open;
  els.menuToggle.setAttribute("aria-expanded", String(open));
  els.menuToggle.setAttribute("aria-label", open ? "Close filters" : "Open filters");
}

// ---- Event wiring ---------------------------------------------------------
function bindEvents() {
  els.cityInput.addEventListener("focus", openCityOptions);
  els.cityInput.addEventListener("input", openCityOptions);
  els.cityInput.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown") { e.preventDefault(); els.cityOptions.hidden ? openCityOptions() : moveHighlight(1); }
    else if (e.key === "ArrowUp") { e.preventDefault(); moveHighlight(-1); }
    else if (e.key === "Enter") {
      const item = els.cityOptions.querySelectorAll("[data-city]")[highlighted];
      if (item) { e.preventDefault(); selectCity(item.dataset.city); els.cityInput.blur(); }
    } else if (e.key === "Escape") { closeCityOptions(); }
  });
  // mousedown (not click) so it fires before the input's blur
  els.cityOptions.addEventListener("mousedown", (e) => {
    const li = e.target.closest("[data-city]");
    if (li) { e.preventDefault(); selectCity(li.dataset.city); els.cityInput.blur(); }
  });
  els.cityInput.addEventListener("blur", () => {
    closeCityOptions();
    els.cityInput.value = state.cityName || "";
  });
  els.cityClear.addEventListener("click", clearCity);

  els.radiusGroup.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-radius]");
    if (!btn) return;
    state.radius = Number(btn.dataset.radius);
    renderRadius();
    const city = Filters.getCity(state.cityName);
    if (city) MapView.showCity(state.cityName, city, state.radius);
    update();
  });

  els.activityToggles.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-activity]");
    if (!btn) return;
    const key = btn.dataset.activity;
    state.activities.has(key) ? state.activities.delete(key) : state.activities.add(key);
    renderActivityToggles();
    update();
    MapView.refreshPolygons();
  });

  els.agencySelect.addEventListener("change", () => {
    state.agency = els.agencySelect.value;
    update();
    MapView.refreshPolygons();
  });

  els.acresGroup.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-acres]");
    if (!btn) return;
    state.minAcres = Number(btn.dataset.acres);
    renderAcres();
    update();
    MapView.refreshPolygons();
  });

  const openResult = (li) => {
    if (isMobile()) setDrawer(false);
    selectArea(li.dataset.id, { fly: true });
  };
  els.resultsList.addEventListener("click", (e) => {
    const li = e.target.closest(".result-item");
    if (li) openResult(li);
  });
  els.resultsList.addEventListener("keydown", (e) => {
    const li = e.target.closest(".result-item");
    if (li && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); openResult(li); }
  });

  els.detailClose.addEventListener("click", closeDetail);

  els.reset.addEventListener("click", () => {
    state.radius = Filters.DEFAULT_RADIUS;
    state.activities = new Set(Object.keys(MapView.ACTIVITY_STYLES));
    state.agency = "";
    els.agencySelect.value = "";
    state.minAcres = 0;
    renderActivityToggles();
    renderAcres();
    closeDetail();
    clearCity(); // also re-renders radius, resets the view, and reloads areas
    MapView.refreshPolygons();
  });

  els.menuToggle.addEventListener("click", () => setDrawer(!els.sidebar.classList.contains("is-open")));
  els.backdrop.addEventListener("click", () => setDrawer(false));
  window.addEventListener("resize", () => {
    if (!isMobile()) setDrawer(false);
    MapView.invalidateSize();
  });
}

// ---- Boot -----------------------------------------------------------------
async function init() {
  MapView.init("map", {
    getActivities: () => state.activities,
    fetchPolygons: loadPolygons,
    onSelect: (id) => selectArea(id),
  });
  buildActivityToggles();
  renderRadius();
  renderAcres();
  bindEvents();

  MapView.loadBoundary(BOUNDARY_URL); // non-blocking; fails gracefully

  try {
    Filters.setCities(await loadCities());
  } catch (err) {
    console.error("[Georgia Outdoors] Could not load cities:", err);
    els.cityInput.placeholder = "Cities unavailable";
    els.cityInput.disabled = true;
  }

  await update();
  MapView.refreshPolygons();
}

init();
