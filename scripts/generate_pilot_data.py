#!/usr/bin/env python3
"""
generate_pilot_data.py
----------------------
Genera los GeoJSON base del proyecto a partir de las definiciones de las
7 zonas piloto en la provincia de Málaga:

  - data/pilot_areas/*.geojson       un polígono por zona
  - data/pilot_areas_all.geojson     colección con todas
  - data/tiles_status.geojson        rejilla 2x2 km de teselas PNOA
                                     dentro de las zonas, con status='pending'
  - data/known_sites.geojson         yacimientos documentados (semilla)
  - data/candidates.geojson          vacío (para colaboradores)
  - data/confirmed_finds.geojson     vacío

Todo en WGS84 para que el mapa web pueda leerlo directamente.

Las bounding boxes de las zonas son aproximaciones generosas. Están para
guiar la prospección; se pueden refinar.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PA_DIR = DATA / "pilot_areas"


# -----------------------------------------------------------------------------
# 1) Zonas piloto — bounding boxes en WGS84
# -----------------------------------------------------------------------------
# Cada zona: id, nombre, descripción breve, prioridad (1 = arrancar primero),
# color (para el mapa), bbox [minLon, minLat, maxLon, maxLat].

PILOT_AREAS = [
    {
        "id": "01-antequera",
        "name": "Antequera y Archidona",
        "priority": 1,
        "color": "#e63946",
        "description": (
            "Depresión de Antequera-Archidona. Conjunto megalítico UNESCO "
            "(Menga, Viera, Romeral), Peña de los Enamorados, Singilia Barba, "
            "Anticaria, Torcal."
        ),
        "bbox": [-4.65, 36.96, -4.33, 37.14],
    },
    {
        "id": "02-sierra-nieves-ronda",
        "name": "Sierra de las Nieves y Serranía de Ronda Oeste",
        "priority": 1,
        "color": "#2a9d8f",
        "description": (
            "Parque Nacional Sierra de las Nieves y Serranía de Ronda Oeste. "
            "Acinipo (Ronda la Vieja), oppida ibéricos, dólmenes dispersos. "
            "Cubierta vegetal densa ideal para LiDAR."
        ),
        "bbox": [-5.20, 36.62, -4.82, 36.88],
    },
    {
        "id": "03-guadalhorce-medio",
        "name": "Valle del Guadalhorce medio",
        "priority": 2,
        "color": "#f4a261",
        "description": (
            "Álora, Pizarra, Alozaina, Bobastro. Red densa de vías romanas "
            "y villae. Bobastro con sustrato prerromano. Presión agrícola media."
        ),
        "bbox": [-4.90, 36.74, -4.60, 36.95],
    },
    {
        "id": "04-axarquia-zafarraya",
        "name": "Axarquía interior y Pasillo de Zafarraya",
        "priority": 2,
        "color": "#8338ec",
        "description": (
            "Sierra de Alhama, Tejeda, Almijara y pasillo de Zafarraya. "
            "Corredor prehistórico costa-interior. Cuevas Nerja y Boquete. "
            "Fenicios costeros con interior apenas explorado."
        ),
        "bbox": [-4.20, 36.76, -3.82, 36.98],
    },
    {
        "id": "05-genal-guadiaro",
        "name": "Valle del Genal y Guadiaro",
        "priority": 3,
        "color": "#ffbe0b",
        "description": (
            "Pueblos blancos del Genal y alto Guadiaro. Territorio turdetano-"
            "bástulo. Dólmenes dispersos conocidos. Pendientes extremas pueden "
            "generar ruido en el LRM."
        ),
        "bbox": [-5.38, 36.52, -5.05, 36.74],
    },
    {
        "id": "06-guadalteba",
        "name": "Guadalteba, Campillos, Teba, Cañete",
        "priority": 3,
        "color": "#3a86ff",
        "description": (
            "Comarca del Guadalteba. Dólmenes, villae romanas, calzadas "
            "poco investigadas. Pantanos como referencia paisajística."
        ),
        "bbox": [-5.10, 36.92, -4.72, 37.12],
    },
    {
        "id": "07-montes-malaga-comares",
        "name": "Montes de Málaga, Comares, Colmenar",
        "priority": 3,
        "color": "#ff006e",
        "description": (
            "Montes de Málaga y pueblos del alfoz norte. Monte bajo poco "
            "prospectado. Posibles oppida menores y atalayas. Red de caminos "
            "antigua."
        ),
        "bbox": [-4.52, 36.78, -4.20, 36.98],
    },
]


# -----------------------------------------------------------------------------
# 2) Yacimientos conocidos — semilla para el entrenamiento
# -----------------------------------------------------------------------------

KNOWN_SITES = [
    # --- Antequera ---
    ("Dolmen de Menga", "Neolítico/Calcolítico", "dolmen", -4.5447, 37.0244,
     True, "UNESCO"),
    ("Dolmen de Viera", "Neolítico/Calcolítico", "dolmen", -4.5436, 37.0238,
     True, "UNESCO"),
    ("Tholos de El Romeral", "Calcolítico/Bronce", "tholos", -4.5261, 37.0345,
     True, "UNESCO"),
    ("Peña de los Enamorados", "Multi-período", "monte_sagrado",
     -4.4972, 37.0508, True, "UNESCO"),
    ("Singilia Barba", "Romano", "ciudad_romana", -4.6305, 37.0325, True, "Cortijo del Castillón; coord. Pleiades 256453"),
    ("Anticaria (Antequera romana)", "Romano", "ciudad_romana",
     -4.5611, 37.0193, False, ""),
    ("Alcazaba de Antequera", "Medieval/Andalusí", "fortificacion",
     -4.5602, 37.0136, True, ""),
    ("Castillo de Archidona", "Andalusí/Medieval", "fortificacion",
     -4.3881, 37.0971, True, ""),
    ("Torcal de Antequera", "Neolítico-Bronce", "habitat", -4.5450, 36.9569,
     False, ""),

    # --- Sierra de las Nieves / Ronda ---
    ("Acinipo (Ronda la Vieja)", "Romano", "ciudad_romana",
     -5.2797, 36.8203, True, ""),
    ("Dolmen del Chopo", "Neolítico", "dolmen", -5.2850, 36.6800, False, ""),
    ("Cueva de la Pileta", "Paleolítico-Neolítico", "cueva",
     -5.2653, 36.7047, True, ""),

    # --- Guadalhorce ---
    ("Bobastro (Mesas de Villaverde)", "Andalusí", "fortificacion",
     -4.8294, 36.9031, True, ""),
    ("Cártama (Cartima romana)", "Romano", "ciudad_romana",
     -4.6319, 36.7097, False, ""),

    # --- Axarquía ---
    ("Cueva de Nerja", "Paleolítico-Bronce", "cueva", -3.8459, 36.7620,
     True, ""),
    ("Cueva del Boquete de Zafarraya", "Paleolítico", "cueva",
     -4.1308, 36.9281, False, ""),

    # --- Genal/Guadiaro ---
    ("Lacipo (Casares)", "Romano", "ciudad_romana", -5.2808, 36.4458,
     False, ""),
    ("Dolmen del Cerro de la Capellanía", "Neolítico", "dolmen",
     -5.1700, 36.6200, False, ""),

    # --- Guadalteba ---
    ("Necrópolis de Las Aguilillas", "Bronce", "necropolis",
     -4.8600, 36.9400, False, ""),
    ("Dolmen del Tesorillo de la Llaná", "Neolítico", "dolmen",
     -4.9100, 36.9800, False, ""),
]


# -----------------------------------------------------------------------------
# 3) Conversor aproximado WGS84 <-> UTM 30N
# -----------------------------------------------------------------------------
# Para generar la rejilla de teselas usamos UTM 30N alineada a 2 km y
# convertimos los vértices de vuelta a WGS84 para el GeoJSON.
# Implementación simple para no requerir pyproj.

A = 6378137.0
F = 1 / 298.257223563
E2 = F * (2 - F)
K0 = 0.9996
LON0 = math.radians(-3.0)  # meridiano central huso 30
FE = 500000.0
FN = 0.0


def wgs84_to_utm30(lon_deg: float, lat_deg: float) -> tuple[float, float]:
    lon = math.radians(lon_deg)
    lat = math.radians(lat_deg)
    N = A / math.sqrt(1 - E2 * math.sin(lat) ** 2)
    T = math.tan(lat) ** 2
    C = E2 / (1 - E2) * math.cos(lat) ** 2
    A1 = math.cos(lat) * (lon - LON0)
    M = A * (
        (1 - E2 / 4 - 3 * E2 ** 2 / 64 - 5 * E2 ** 3 / 256) * lat
        - (3 * E2 / 8 + 3 * E2 ** 2 / 32 + 45 * E2 ** 3 / 1024) * math.sin(2 * lat)
        + (15 * E2 ** 2 / 256 + 45 * E2 ** 3 / 1024) * math.sin(4 * lat)
        - (35 * E2 ** 3 / 3072) * math.sin(6 * lat)
    )
    x = FE + K0 * N * (A1 + (1 - T + C) * A1 ** 3 / 6
                       + (5 - 18 * T + T ** 2 + 72 * C - 58 * E2 / (1 - E2))
                       * A1 ** 5 / 120)
    y = FN + K0 * (M + N * math.tan(lat)
                   * (A1 ** 2 / 2
                      + (5 - T + 9 * C + 4 * C ** 2) * A1 ** 4 / 24
                      + (61 - 58 * T + T ** 2 + 600 * C - 330 * E2 / (1 - E2))
                      * A1 ** 6 / 720))
    return x, y


def utm30_to_wgs84(x: float, y: float) -> tuple[float, float]:
    e1 = (1 - math.sqrt(1 - E2)) / (1 + math.sqrt(1 - E2))
    M = (y - FN) / K0
    mu = M / (A * (1 - E2 / 4 - 3 * E2 ** 2 / 64 - 5 * E2 ** 3 / 256))
    phi1 = (mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * math.sin(2 * mu)
            + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * math.sin(4 * mu)
            + (151 * e1 ** 3 / 96) * math.sin(6 * mu))
    N1 = A / math.sqrt(1 - E2 * math.sin(phi1) ** 2)
    T1 = math.tan(phi1) ** 2
    C1 = E2 / (1 - E2) * math.cos(phi1) ** 2
    R1 = A * (1 - E2) / (1 - E2 * math.sin(phi1) ** 2) ** 1.5
    D = (x - FE) / (N1 * K0)
    lat = phi1 - (N1 * math.tan(phi1) / R1) * (
        D ** 2 / 2
        - (5 + 3 * T1 + 10 * C1 - 4 * C1 ** 2 - 9 * E2 / (1 - E2))
        * D ** 4 / 24
        + (61 + 90 * T1 + 298 * C1 + 45 * T1 ** 2 - 252 * E2 / (1 - E2)
           - 3 * C1 ** 2) * D ** 6 / 720
    )
    lon = LON0 + (D - (1 + 2 * T1 + C1) * D ** 3 / 6
                  + (5 - 2 * C1 + 28 * T1 - 3 * C1 ** 2
                     + 8 * E2 / (1 - E2) + 24 * T1 ** 2) * D ** 5 / 120
                  ) / math.cos(phi1)
    return math.degrees(lon), math.degrees(lat)


# -----------------------------------------------------------------------------
# 4) Generador
# -----------------------------------------------------------------------------

def bbox_to_polygon(bbox):
    minlon, minlat, maxlon, maxlat = bbox
    return [[
        [minlon, minlat],
        [maxlon, minlat],
        [maxlon, maxlat],
        [minlon, maxlat],
        [minlon, minlat],
    ]]


def pilot_area_feature(area):
    return {
        "type": "Feature",
        "geometry": {"type": "Polygon", "coordinates": bbox_to_polygon(area["bbox"])},
        "properties": {
            "id": area["id"],
            "name": area["name"],
            "priority": area["priority"],
            "color": area["color"],
            "description": area["description"],
        },
    }


def generate_tiles_in_bbox(bbox, area_id):
    """Crea teselas 2x2 km en UTM30N dentro del bbox."""
    minlon, minlat, maxlon, maxlat = bbox
    # Convertir las 4 esquinas al UTM para hallar el rango.
    corners = [
        wgs84_to_utm30(minlon, minlat),
        wgs84_to_utm30(maxlon, minlat),
        wgs84_to_utm30(minlon, maxlat),
        wgs84_to_utm30(maxlon, maxlat),
    ]
    xs = [c[0] for c in corners]
    ys = [c[1] for c in corners]
    x0 = (int(min(xs)) // 2000) * 2000
    x1 = ((int(max(xs)) + 1999) // 2000) * 2000
    y0 = (int(min(ys)) // 2000) * 2000
    y1 = ((int(max(ys)) + 1999) // 2000) * 2000

    features = []
    for y in range(y0, y1, 2000):
        for x in range(x0, x1, 2000):
            # 4 esquinas del tile en UTM → WGS84
            corners_wgs = [
                utm30_to_wgs84(x, y),
                utm30_to_wgs84(x + 2000, y),
                utm30_to_wgs84(x + 2000, y + 2000),
                utm30_to_wgs84(x, y + 2000),
                utm30_to_wgs84(x, y),
            ]
            # Filtrar: comprobar si el centroide cae dentro del bbox original
            cx = sum(p[0] for p in corners_wgs[:4]) / 4
            cy = sum(p[1] for p in corners_wgs[:4]) / 4
            if not (minlon <= cx <= maxlon and minlat <= cy <= maxlat):
                continue
            tile_id = f"{x // 1000}-{y // 1000}"
            features.append({
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [corners_wgs]},
                "properties": {
                    "tile_id": tile_id,
                    "pilot_area": area_id,
                    "utm_x": x,
                    "utm_y": y,
                    "status": "pending",   # pending / in_review / clean / finding
                    "adopter": None,
                    "reviewer": None,
                    "adopted_at": None,
                    "reviewed_at": None,
                    "issue_url": None,
                },
            })
    return features


def known_sites_fc():
    features = []
    for name, period, type_, lon, lat, exact, note in KNOWN_SITES:
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": {
                "name": name,
                "period": period,
                "type": type_,
                "confidence": "exact" if exact else "approximate",
                "note": note,
            },
        })
    return {
        "type": "FeatureCollection",
        "name": "known_sites",
        "features": features,
    }


def main():
    PA_DIR.mkdir(parents=True, exist_ok=True)

    # 1) Cada zona piloto a su archivo + colección global
    pilot_features = []
    all_tiles = []
    for area in PILOT_AREAS:
        feat = pilot_area_feature(area)
        pilot_features.append(feat)
        single = {"type": "FeatureCollection", "features": [feat]}
        (PA_DIR / f"{area['id']}.geojson").write_text(
            json.dumps(single, ensure_ascii=False, indent=2))

        tiles = generate_tiles_in_bbox(area["bbox"], area["id"])
        all_tiles.extend(tiles)

    (DATA / "pilot_areas_all.geojson").write_text(json.dumps(
        {"type": "FeatureCollection", "features": pilot_features},
        ensure_ascii=False, indent=2))

    # 2) Teselas (dedup)
    seen = set()
    dedup = []
    for t in all_tiles:
        tid = t["properties"]["tile_id"]
        if tid in seen:
            continue
        seen.add(tid)
        dedup.append(t)

    (DATA / "tiles_status.geojson").write_text(json.dumps(
        {"type": "FeatureCollection", "features": dedup},
        ensure_ascii=False))

    # 3) Yacimientos conocidos
    (DATA / "known_sites.geojson").write_text(json.dumps(
        known_sites_fc(), ensure_ascii=False, indent=2))

    # 4) Candidatos / confirmados vacíos
    for name in ("candidates.geojson", "confirmed_finds.geojson"):
        (DATA / name).write_text(json.dumps(
            {"type": "FeatureCollection", "features": []},
            ensure_ascii=False, indent=2))

    # 5) Stats inicial
    stats = {
        "updated_at": "initial",
        "tiles_total": len(dedup),
        "tiles_reviewed": 0,
        "tiles_in_review": 0,
        "candidates": 0,
        "verified": 0,
        "known_sites": len(KNOWN_SITES),
        "pilot_areas": len(PILOT_AREAS),
    }
    (DATA / "stats.json").write_text(json.dumps(stats, indent=2))

    print(f"✓ {len(PILOT_AREAS)} zonas piloto")
    print(f"✓ {len(dedup)} teselas 2x2 km")
    print(f"✓ {len(KNOWN_SITES)} yacimientos conocidos")


if __name__ == "__main__":
    main()
