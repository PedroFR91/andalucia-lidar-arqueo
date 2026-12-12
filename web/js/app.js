/* Andalucía LiDAR Arqueológico — mapa de progreso
 *
 * Carga GeoJSON de /data/ y los pinta sobre un mapa Leaflet con un
 * overlay oscuro sobre toda Andalucía: las teselas revisadas "iluminan"
 * el mapa a medida que la comunidad avanza.
 */

// --- config --- -------------------------------------------------------

const ANDALUSIA_BBOX = [[36.0, -7.6], [38.75, -1.6]];
const INITIAL_VIEW = { center: [36.95, -4.55], zoom: 9 }; // provincia de Málaga

const STYLES = {
  pending:   { color: "#3a4253", weight: 0.3, fillColor: "#3a4253", fillOpacity: 0.55 },
  in_review: { color: "#ffb703", weight: 0.6, fillColor: "#ffb703", fillOpacity: 0.35 },
  clean:     { color: "#8ecae6", weight: 0.4, fillColor: "#8ecae6", fillOpacity: 0.28 },
  finding:   { color: "#e63946", weight: 1.0, fillColor: "#e63946", fillOpacity: 0.45 },
  reviewed:  { color: "#8ecae6", weight: 0.4, fillColor: "#8ecae6", fillOpacity: 0.28 },
};

// --- map --- ----------------------------------------------------------

const map = L.map("map", {
  center: INITIAL_VIEW.center,
  zoom: INITIAL_VIEW.zoom,
  minZoom: 7,
  maxZoom: 16,
  zoomControl: false,
});
L.control.zoom({ position: "topright" }).addTo(map);
L.control.scale({ metric: true, imperial: false, position: "bottomright" }).addTo(map);

// Capa base: mapa del IGN (WMTS abierto, sin clave de API). Se oscurece
// con un filtro CSS (.basemap-dark) para mantener el tema oscuro.
L.tileLayer(
  "https://www.ign.es/wmts/ign-base?service=WMTS&request=GetTile&version=1.0.0" +
  "&layer=IGNBaseTodo&style=default&format=image/jpeg" +
  "&tilematrixset=GoogleMapsCompatible&tilematrix={z}&tilerow={y}&tilecol={x}",
  {
    attribution:
      '&copy; <a href="https://www.ign.es/" target="_blank" rel="noopener">' +
      "Instituto Geográfico Nacional</a> (CC BY 4.0)",
    maxZoom: 19,
    className: "basemap-dark",
  }
).addTo(map);

// Panes para ordenar z-index:
map.createPane("zonesPane");    map.getPane("zonesPane").style.zIndex = 410;
map.createPane("tilesPane");    map.getPane("tilesPane").style.zIndex = 420;
map.createPane("sitesPane");    map.getPane("sitesPane").style.zIndex = 450;

// --- layers (vacíos al inicio) --- ------------------------------------

const zonesLayer      = L.geoJSON(null, { pane: "zonesPane", style: styleZone,
                                          onEachFeature: onEachZone }).addTo(map);
const tilesLayer      = L.geoJSON(null, { pane: "tilesPane", style: styleTile,
                                          onEachFeature: onEachTile }).addTo(map);
const knownLayer      = L.geoJSON(null, { pane: "sitesPane", pointToLayer: ptKnown,
                                          onEachFeature: onEachSite }).addTo(map);
const candidatesLayer = L.geoJSON(null, { pane: "sitesPane", pointToLayer: ptCandidate,
                                          onEachFeature: onEachSite }).addTo(map);
const verifiedLayer   = L.geoJSON(null, { pane: "sitesPane", pointToLayer: ptVerified,
                                          onEachFeature: onEachSite }).addTo(map);

// --- styles --- -------------------------------------------------------

function styleZone(f) {
  return {
    color: f.properties.color || "#e9c46a",
    weight: 2,
    fillColor: f.properties.color || "#e9c46a",
    fillOpacity: 0.05,
    dashArray: "4 4",
  };
}

function styleTile(f) {
  const s = f.properties.status || "pending";
  return STYLES[s] || STYLES.pending;
}

function ptKnown(f, latlng) {
  return L.circleMarker(latlng, {
    pane: "sitesPane",
    radius: 5, color: "#fff", weight: 1,
    fillColor: "#ffd166", fillOpacity: 0.9,
  });
}
function ptCandidate(f, latlng) {
  return L.circleMarker(latlng, {
    pane: "sitesPane",
    radius: 6, color: "#fff", weight: 1,
    fillColor: "#ff9f1c", fillOpacity: 0.9,
  });
}
function ptVerified(f, latlng) {
  return L.circleMarker(latlng, {
    pane: "sitesPane",
    radius: 7, color: "#fff", weight: 1.5,
    fillColor: "#06d6a0", fillOpacity: 0.95,
  });
}

// --- popups --- -------------------------------------------------------

function onEachZone(f, layer) {
  const p = f.properties;
  layer.bindPopup(
    `<h4>${p.name}</h4>
     <p style="margin:0 0 6px;color:#8b95a8;font-size:12px">Zona piloto #${p.priority}</p>
     <p style="margin:0">${p.description}</p>`
  );
}

function onEachTile(f, layer) {
  const p = f.properties;
  const statusLabel = {
    pending: "Pendiente", in_review: "En revisión",
    clean: "Revisada — limpia", finding: "Con hallazgos",
    reviewed: "Revisada",
  }[p.status] || p.status;
  const issue = p.issue_url
    ? `<br><a href="${p.issue_url}" target="_blank">Ver issue</a>`
    : "";
  const adoptLink =
    `https://github.com/PedroFR91/andalucia-lidar-arqueo/issues/new` +
    `?template=adoptar-tesela.md&title=%5BAdopci%C3%B3n%5D+Tesela+${p.tile_id}`;
  const adopt = p.status === "pending"
    ? `<br><a href="${adoptLink}" target="_blank">Adoptar esta tesela →</a>`
    : "";
  layer.bindPopup(
    `<h4>Tesela ${p.tile_id}</h4>
     <p style="margin:0 0 4px;color:#8b95a8;font-size:12px">
       ${p.pilot_area} · UTM ${p.utm_x}, ${p.utm_y}</p>
     <p style="margin:0"><strong>Estado:</strong> ${statusLabel}</p>
     ${p.adopter ? `<p style="margin:4px 0 0">Adoptada por <strong>${p.adopter}</strong></p>` : ""}
     ${issue}${adopt}`
  );
}

function onEachSite(f, layer) {
  const p = f.properties;
  layer.bindPopup(
    `<h4>${p.name || "Sin nombre"}</h4>
     ${p.period ? `<p style="margin:0 0 2px"><strong>Período:</strong> ${p.period}</p>` : ""}
     ${p.type ? `<p style="margin:0 0 2px"><strong>Tipo:</strong> ${p.type}</p>` : ""}
     ${p.confidence ? `<p style="margin:0 0 2px;color:#8b95a8;font-size:12px">Confianza: ${p.confidence}</p>` : ""}
     ${p.note ? `<p style="margin:4px 0 0;font-style:italic">${p.note}</p>` : ""}`
  );
}

// --- data load --- ----------------------------------------------------

async function loadJSON(path) {
  try {
    const r = await fetch(path, { cache: "no-store" });
    if (!r.ok) throw new Error(r.statusText);
    return await r.json();
  } catch (e) {
    console.warn("No se pudo cargar", path, e);
    return null;
  }
}

(async function init() {
  const [zones, tiles, known, candidates, verified, stats] = await Promise.all([
    loadJSON("data/pilot_areas_all.geojson"),
    loadJSON("data/tiles_status.geojson"),
    loadJSON("data/known_sites.geojson"),
    loadJSON("data/candidates.geojson"),
    loadJSON("data/confirmed_finds.geojson"),
    loadJSON("data/stats.json"),
  ]);

  if (zones)      zonesLayer.addData(zones);
  if (tiles)      tilesLayer.addData(tiles);
  if (known)      knownLayer.addData(known);
  if (candidates) candidatesLayer.addData(candidates);
  if (verified)   verifiedLayer.addData(verified);

  updateStats(stats);
  renderPilotList(zones);
  wireFilters();
  wireMobile();
})();

function updateStats(stats) {
  if (!stats) return;
  const el = id => document.getElementById(id);
  el("stat-tiles").textContent      = (stats.tiles_total || 0).toLocaleString("es-ES");
  el("stat-reviewed").textContent   = (stats.tiles_reviewed || 0).toLocaleString("es-ES");
  el("stat-candidates").textContent = (stats.candidates || 0).toLocaleString("es-ES");
  el("stat-verified").textContent   = (stats.verified || 0).toLocaleString("es-ES");
  const total = stats.tiles_total || 0;
  const done  = stats.tiles_reviewed || 0;
  const pct   = total ? Math.round((done / total) * 100) : 0;
  el("progress-fill").style.width = pct + "%";
  el("progress-pct").textContent  = pct + "%";
}

function renderPilotList(zones) {
  if (!zones) return;
  const container = document.getElementById("pilot-list");
  const feats = zones.features || [];
  feats.sort((a, b) => a.properties.priority - b.properties.priority);
  for (const f of feats) {
    const p = f.properties;
    const item = document.createElement("div");
    item.className = "pilot-item";
    item.style.borderLeftColor = p.color;
    item.innerHTML =
      `<div class="pilot-item-name">${p.name}</div>
       <div class="pilot-item-meta">Prioridad ${p.priority} · ${p.id}</div>`;
    item.addEventListener("click", () => {
      const b = L.geoJSON(f).getBounds();
      map.fitBounds(b, { padding: [40, 40] });
    });
    container.appendChild(item);
  }
}

function wireFilters() {
  const bind = (id, layer) =>
    document.getElementById(id).addEventListener("change", e => {
      if (e.target.checked) map.addLayer(layer);
      else map.removeLayer(layer);
    });
  bind("chk-zones", zonesLayer);
  bind("chk-tiles", tilesLayer);
  bind("chk-known", knownLayer);
  bind("chk-candidates", candidatesLayer);
  bind("chk-verified", verifiedLayer);
}

function wireMobile() {
  const btn = document.getElementById("toggle-sidebar");
  const sb  = document.getElementById("sidebar");
  btn.addEventListener("click", () => {
    sb.classList.toggle("hidden");
    setTimeout(() => map.invalidateSize(), 260);
  });
  // en mobile, empezar con panel cerrado para que el mapa ocupe pantalla
  if (window.innerWidth <= 768) sb.classList.add("hidden");
}
