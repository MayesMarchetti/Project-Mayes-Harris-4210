/* ==========================================================================
   filters.js — city list and filter settings.
   Distance and activity filtering now happen on the server (MySQL
   ST_Distance_Sphere and JSON_OVERLAPS); see GET /api/areas in server.py.
   Exposes a single global: Filters
   ========================================================================== */

const Filters = (() => {
  // Filled from GET /api/cities at startup: { "Atlanta": { id, name, county, lat, lng }, ... }
  let cities = {};

  const RADIUS_OPTIONS = [10, 25, 50, 100];
  const DEFAULT_RADIUS = 25;

  function setCities(list) {
    cities = Object.fromEntries(list.map((c) => [c.name, c]));
  }

  function getCity(name) {
    return name ? cities[name] || null : null;
  }

  /** Case-insensitive search over city names. Prefix matches sort first. */
  function searchCities(query) {
    const q = query.trim().toLowerCase();
    const names = Object.keys(cities).sort((a, b) => a.localeCompare(b));
    if (!q) return names;
    return names
      .filter((name) => name.toLowerCase().includes(q))
      .sort((a, b) => {
        const aStarts = a.toLowerCase().startsWith(q) ? 0 : 1;
        const bStarts = b.toLowerCase().startsWith(q) ? 0 : 1;
        return aStarts - bStarts || a.localeCompare(b);
      });
  }

  return { RADIUS_OPTIONS, DEFAULT_RADIUS, setCities, getCity, searchCities };
})();
