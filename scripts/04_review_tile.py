#!/usr/bin/env python3
"""
04_review_tile.py — prepara la revisión completa de una tesela en un solo paso.

Consigue el modelo del terreno de la tesela y deja todo listo para revisar:

  1. Usa los MDT que hayas descargado a mano del CNIG («MDT50 cm - 3ª
     cobertura») en <data>/<tesela>/mdt/. Si no hay, o no cubren toda la
     tesela, descarga el LiDAR 2020-21 de la REDIAM (01_download_lidar.py)
     y calcula el MDT con PDAL (02_process_lidar.py) para lo que falte.
  2. Une todo, lo recorta a los 2×2 km de la tesela y avisa si aún falta algo.
  3. Genera los derivados (reutiliza 03_derivatives.py).
  4. Dibuja una vista general y paneles a 0,5 m/px.
  5. Propone puntos destacados del relieve (ayuda, no sustituye a la revisión).
  6. Para cada punto monta una ficha: sombreado, LRM, ortofoto PNOA actual
     y vuelo americano de 1956-57 (servicios WMS del IGN).
  7. Escribe un índice HTML para verlo todo en el navegador.

Uso:
    python scripts/04_review_tile.py --tile 370-4104 --data C:/lidar-arqueo-datos

Entradas opcionales (si no existen, se descarga el LiDAR):
    <data>/<tesela>/mdt/*.tif      MDT descargados a mano del CNIG
    <data>/<tesela>/laz/*.laz      nubes de puntos ya descargadas

Resultados, todos dentro de <data>/<tesela>/:
    dtm/  derivados/  vistas/  index.html  puntos.csv

Las fichas contienen coordenadas exactas: no las subas al repositorio ni a
issues públicos (ver CONTRIBUTING.md).
"""
from __future__ import annotations

import argparse
import csv
import html
import importlib.util
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.features import geometry_mask, shapes
from rasterio.merge import merge
from rasterio.transform import from_origin
from rasterio.windows import from_bounds
from shapely.geometry import Polygon, box, shape
from shapely.ops import unary_union
from pyproj import CRS as ProjCRS, Transformer

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt

SCRIPT_DIR = Path(__file__).resolve().parent
TILE_SIZE = 2000.0          # m
RES = 0.5                   # m/px del MDT
NODATA = -32767.0
CRS = "EPSG:25830"

WMS_PNOA = ("https://www.ign.es/wms-inspire/pnoa-ma", "OI.OrthoimageCoverage")
WMS_1956 = ("https://www.ign.es/wms/pnoa-historico", "AMS_1956-1957")

TO_LONLAT = Transformer.from_crs(25830, 4326, always_xy=True)


# --- tesela ---------------------------------------------------------------

def tile_bounds(tile_id: str) -> tuple[float, float, float, float]:
    """ID 'XXX-YYYY' = esquina SW en km (UTM30N ETRS89)."""
    try:
        x_km, y_km = (int(v) for v in tile_id.split("-"))
    except ValueError:
        sys.exit(f"ID de tesela no válido: {tile_id!r} (ejemplo: 370-4104)")
    x0, y0 = x_km * 1000.0, y_km * 1000.0
    return (x0, y0, x0 + TILE_SIZE, y0 + TILE_SIZE)


def lonlat(x: float, y: float) -> tuple[float, float]:
    return TO_LONLAT.transform(x, y)


# --- 1 y 2: MDT de la tesela y cobertura ----------------------------------

def is_utm30(crs) -> bool:
    """ETRS89 / UTM 30N, lleve o no componente vertical (los LAZ la llevan)."""
    if crs is None:
        return False
    parsed = ProjCRS.from_wkt(crs.to_wkt())
    if parsed.is_compound:
        parsed = parsed.sub_crs_list[0]
    return parsed.to_epsg() == 25830


def build_dtm(sources: list[Path], bounds, out_path: Path) -> np.ndarray:
    """Une las hojas, recorta a la tesela y devuelve la máscara de datos válidos."""
    datasets = [rasterio.open(p) for p in sources]
    try:
        for ds in datasets:
            if not is_utm30(ds.crs):
                sys.exit(f"{ds.name}: se esperaba ETRS89 / UTM 30N (EPSG:25830)")
        mosaic, transform = merge(datasets, bounds=bounds, res=RES,
                                  nodata=NODATA, dtype="float32")
    finally:
        for ds in datasets:
            ds.close()

    out_path.parent.mkdir(parents=True, exist_ok=True)
    profile = dict(driver="GTiff", height=mosaic.shape[1], width=mosaic.shape[2],
                   count=1, dtype="float32", crs=CRS, transform=transform,
                   nodata=NODATA, compress="deflate", tiled=True)
    # Sin PREDICTOR: WhiteboxTools no lee GeoTIFF con predictor de coma flotante.
    with rasterio.open(out_path, "w", **profile) as dst:
        dst.write(mosaic)
    return mosaic[0] != NODATA


def coverage_gaps(valid: np.ndarray, bounds) -> list[tuple[float, float, float]]:
    """Huecos sin datos de más de 1 ha: (x, y, hectáreas) de un punto interior."""
    step = 20  # 10 m/px para localizar huecos
    coarse = valid[::step, ::step]
    transform = from_origin(bounds[0], bounds[3], RES * step, RES * step)
    gaps = []
    for geom, value in shapes((~coarse).astype("uint8"), transform=transform):
        if value != 1:
            continue
        poly = shape(geom)
        if poly.area >= 10_000:
            p = poly.representative_point()
            gaps.append((p.x, p.y, poly.area / 10_000))
    return sorted(gaps, key=lambda g: -g[2])


def load_script(filename: str):
    """Importa otro script del proyecto (sus nombres empiezan por un número)."""
    spec = importlib.util.spec_from_file_location(
        "lidar_" + filename[:2], SCRIPT_DIR / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def laz_to_dtm(tile_id: str, data_dir: Path, allow_download: bool) -> list[Path]:
    """MDT calculados a partir de las nubes de puntos de la tesela."""
    laz_dir = data_dir / tile_id / "laz"
    laz = sorted(laz_dir.glob("*.laz")) + sorted(laz_dir.glob("*.las"))
    if not laz:
        if not allow_download:
            return []
        print("      descargando LiDAR 2020-21 de la REDIAM…")
        laz = [load_script("01_download_lidar.py").download(tile_id, data_dir)]
    proc = load_script("02_process_lidar.py")
    out_dir = data_dir / tile_id / "dtm" / "laz"
    out_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for path in laz:
        print(f"      MDT desde {path.name} (PDAL, tarda unos minutos)…")
        out, ok, msg = proc.process_one(path, out_dir, proc.DEFAULT_PIPELINE, RES)
        if not ok:
            sys.exit(f"Fallo al procesar {path.name}: {msg}")
        # Los LAZ declaran un CRS compuesto (UTM 30N + altura). Se deja solo la
        # parte horizontal para poder unirlo con los MDT del CNIG.
        with rasterio.open(out, "r+") as ds:
            if is_utm30(ds.crs) and ds.crs.to_epsg() != 25830:
                ds.crs = CRS
        results.append(out)
    return results


# --- 3: derivados ---------------------------------------------------------

def run_derivatives(dtm: Path, out_dir: Path) -> None:
    mod = load_script("03_derivatives.py")
    wbt = mod.whitebox.WhiteboxTools()
    wbt.verbose = False
    wbt.compress_rasters = True
    mod.make_derivatives(dtm, out_dir, wbt)


# --- lectura de derivados -------------------------------------------------

class Derived:
    def __init__(self, folder: Path, stem: str):
        self.folder, self.stem = folder, stem

    def read(self, kind: str, bounds, scale: float = 1.0) -> np.ma.MaskedArray:
        """Lee una ventana; scale = píxeles de origen por píxel de salida."""
        with rasterio.open(self.folder / f"{self.stem}_{kind}.tif") as r:
            win = from_bounds(*bounds, r.transform)
            shape_out = (max(1, round(win.height / scale)),
                         max(1, round(win.width / scale)))
            arr = r.read(1, window=win, out_shape=shape_out,
                         resampling=Resampling.average, masked=True)
        return arr.astype("float32")


def stretch(hs: np.ma.MaskedArray) -> np.ma.MaskedArray:
    data = hs.compressed()
    data = data[data > 0]          # junto a huecos sin datos el sombreado vale 0
    if data.size == 0:
        return hs
    lo, hi = np.percentile(data, [1, 99])
    return np.ma.clip((hs - lo) / max(hi - lo, 1e-6), 0, 1)


# --- 5: puntos destacados -------------------------------------------------

def detect_spots(der: Derived, bounds, top: int, threshold: float = 0.25):
    """
    Busca relieves compactos en el LRM (ni lineales ni diminutos).

    Es una ayuda para no pasar nada por alto, no un detector arqueológico:
    encuentra igual balsas, casas y afloramientos. Carreteras y cauces se
    descartan por alargados; los olivos, por pequeños.
    """
    scale = 2.0                                   # trabajar a 1 m/px
    lrm = der.read("lrm", bounds, scale)
    transform = from_origin(bounds[0], bounds[3], RES * scale, RES * scale)
    strong = (np.abs(lrm.filled(0.0)) > threshold) & ~np.ma.getmaskarray(lrm)

    pieces = [shape(g) for g, v in shapes(strong.astype("uint8"), transform=transform)
              if v == 1]
    pieces = [p for p in pieces if p.area >= 4]
    if not pieces:
        return []
    # Unir trozos cercanos (un anillo o un recinto suele salir fragmentado).
    merged = unary_union([p.buffer(3.0) for p in pieces]).buffer(-3.0)
    polys = list(getattr(merged, "geoms", [merged]))
    # Un túmulo grande sale como anillo (el LRM solo resalta su borde):
    # rellenar los huecos para puntuarlo como el disco que es. Solo si el
    # disco sigue siendo de tamaño razonable; si no, un contorno grande
    # (el borde de una meseta) se tragaría todo lo que tiene dentro.
    filled = []
    for p in polys:
        if p.is_empty:
            continue
        disc = Polygon(p.exterior)
        minx, miny, maxx, maxy = disc.bounds
        small = disc.area <= 8000 and max(maxx - minx, maxy - miny) <= 150
        filled.append(disc if small else p)
    merged = unary_union(filled)
    polys = list(getattr(merged, "geoms", [merged]))

    tile_box = box(*bounds)
    abs_lrm = np.abs(lrm.filled(0.0))
    spots = []
    for poly in polys:
        if poly.is_empty or not (150 <= poly.area <= 8000):
            continue
        rect = poly.minimum_rotated_rectangle
        xs, ys = rect.exterior.coords.xy
        sides = sorted(np.hypot(np.diff(xs), np.diff(ys))[:2])
        short, long_ = float(sides[0]), float(sides[1])
        if short < 8 or long_ > 150 or long_ / short > 3.0:
            continue                              # lineal o demasiado grande
        if poly.buffer(5).exterior.intersects(tile_box.exterior):
            continue                              # cortado por el borde
        inside = ~geometry_mask([poly], out_shape=abs_lrm.shape,
                                transform=transform)
        relief = float(abs_lrm[inside].mean()) if inside.any() else 0.0
        fill = poly.area / max(rect.area, 1.0)
        score = relief * fill * np.sqrt(poly.area)
        c = poly.centroid
        spots.append(dict(x=c.x, y=c.y, size=long_, area=poly.area,
                          relief=relief, score=score))

    spots.sort(key=lambda s: -s["score"])
    chosen = []
    for s in spots:                               # no repetir puntos vecinos
        if all(np.hypot(s["x"] - c["x"], s["y"] - c["y"]) > 60 for c in chosen):
            chosen.append(s)
        if len(chosen) >= top:
            break
    return chosen


# --- 4: vistas ------------------------------------------------------------

def draw_view(der: Derived, bounds, scale, title, out_png: Path, spots=()):
    hs = stretch(der.read("hs_multi", bounds, scale))
    lrm = der.read("lrm", bounds, scale)
    ext = [bounds[0], bounds[2], bounds[1], bounds[3]]
    fig = plt.figure(figsize=(hs.shape[1] / 100, hs.shape[0] / 100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_facecolor("#555")
    ax.imshow(hs, cmap="gray", vmin=0, vmax=1, extent=ext, interpolation="nearest")
    ax.imshow(lrm, cmap="RdBu_r", vmin=-0.5, vmax=0.5, alpha=0.45, extent=ext,
              interpolation="nearest")
    step = 200 if bounds[2] - bounds[0] > 1000 else 100
    ax.set_xticks(np.arange(bounds[0], bounds[2] + 1, step))
    ax.set_yticks(np.arange(bounds[1], bounds[3] + 1, step))
    ax.ticklabel_format(useOffset=False, style="plain")
    ax.grid(color="yellow", lw=0.4, alpha=0.5)
    ax.tick_params(direction="in", pad=-30, labelsize=7, colors="yellow")
    for s in spots:
        if bounds[0] <= s["x"] <= bounds[2] and bounds[1] <= s["y"] <= bounds[3]:
            r = max(s["size"], 40)
            ax.add_patch(plt.Circle((s["x"], s["y"]), r, fill=False,
                                    ec="lime", lw=1.2))
            ax.text(s["x"] + r, s["y"] + r, str(s["n"]), color="lime",
                    fontsize=11, fontweight="bold")
    ax.set_xlim(bounds[0], bounds[2]); ax.set_ylim(bounds[1], bounds[3])
    ax.text(0.01, 0.985, title, transform=ax.transAxes, color="yellow",
            fontsize=9, va="top", bbox=dict(fc="black", alpha=0.6, lw=0))
    fig.savefig(out_png)
    plt.close(fig)


# --- 6: fichas con ortofotos ----------------------------------------------

def fetch_wms(service, bounds, out_jpg: Path, px: int = 800) -> bool:
    url, layer = service
    query = urllib.parse.urlencode({
        "SERVICE": "WMS", "VERSION": "1.3.0", "REQUEST": "GetMap",
        "LAYERS": layer, "STYLES": "", "CRS": CRS,
        "BBOX": ",".join(f"{v:.2f}" for v in bounds),
        "WIDTH": px, "HEIGHT": px, "FORMAT": "image/jpeg"})
    try:
        req = urllib.request.Request(f"{url}?{query}",
                                     headers={"User-Agent": "andalucia-lidar-arqueo"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            if "image" not in resp.headers.get("Content-Type", ""):
                return False
            out_jpg.write_bytes(resp.read())
        return True
    except Exception as exc:                       # sin red, servicio caído…
        print(f"    (sin ortofoto {layer}: {exc})")
        return False


def draw_sheet(der: Derived, tile_bounds_, spot, out_png: Path, orto_dir: Path,
               with_orto: bool) -> None:
    if spot.get("window"):
        half = float(np.clip(spot["window"] / 2, 50, 500))
    else:
        half = float(np.clip(spot["size"] * 1.5, 100, 200))
    b = (spot["x"] - half, spot["y"] - half, spot["x"] + half, spot["y"] + half)
    # Para los derivados, limitarse a lo que hay dentro de la tesela.
    rb = (max(b[0], tile_bounds_[0]), max(b[1], tile_bounds_[1]),
          min(b[2], tile_bounds_[2]), min(b[3], tile_bounds_[3]))
    rext = [rb[0], rb[2], rb[1], rb[3]]
    ext = [b[0], b[2], b[1], b[3]]

    fig, axes = plt.subplots(1, 4, figsize=(20, 5.4), dpi=100)
    axes[0].imshow(stretch(der.read("hs_multi", rb)), cmap="gray", vmin=0, vmax=1,
                   extent=rext)
    axes[0].set_title("Sombreado multidireccional")
    axes[1].imshow(der.read("lrm", rb), cmap="RdBu_r", vmin=-0.4, vmax=0.4,
                   extent=rext)
    axes[1].set_title("LRM ±0,4 m (rojo = más alto)")
    for ax, service, label, key in (
            (axes[2], WMS_PNOA, "Ortofoto PNOA actual", "pnoa"),
            (axes[3], WMS_1956, "Vuelo americano 1956-57", "1956")):
        ax.set_title(label)
        jpg = orto_dir / f"{spot['n']:02d}_{key}.jpg"
        if with_orto and (jpg.exists() or fetch_wms(service, b, jpg)):
            ax.imshow(mpimg.imread(jpg), extent=ext, cmap="gray")
        else:
            ax.text(0.5, 0.5, "no disponible", ha="center", va="center",
                    transform=ax.transAxes)
    for ax in axes:
        ax.set_xlim(b[0], b[2]); ax.set_ylim(b[1], b[3])
        ax.tick_params(labelsize=6)
        ax.ticklabel_format(useOffset=False, style="plain")
    fig.suptitle(f"Punto {spot['n']} — X {spot['x']:.0f}  Y {spot['y']:.0f} (UTM30N) — "
                 f"≈{spot['size']:.0f} m — ventana {2 * half:.0f} m", fontsize=11)
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


# --- 7: índice ------------------------------------------------------------

def write_index(tile_dir: Path, tile_id: str, coverage: float, gaps, spots, panels,
                source_txt: str):
    rows = "".join(
        f"<tr><td>{s['n']}</td><td>{s['x']:.0f}</td><td>{s['y']:.0f}</td>"
        f"<td>{s['size']:.0f} m</td><td>{s['relief']:.2f} m</td>"
        f"<td>{html.escape(s['origen'])}</td>"
        f"<td><a href='#p{s['n']}'>ficha</a></td></tr>" for s in spots)
    sheets = "".join(
        f"<h3 id='p{s['n']}'>Punto {s['n']}</h3>"
        f"<a href='vistas/punto_{s['n']:02d}.png'>"
        f"<img src='vistas/punto_{s['n']:02d}.png'></a>" for s in spots)
    gap_txt = "".join(
        f"<li>{ha:.0f} ha sin datos — busca en el CNIG el punto "
        f"lon {lonlat(x, y)[0]:.5f}, lat {lonlat(x, y)[1]:.5f}</li>"
        for x, y, ha in gaps)
    panel_links = " · ".join(f"<a href='vistas/{p}'>{p[6:9]}</a>" for p in panels)
    page = f"""<!doctype html><html lang="es"><meta charset="utf-8">
<title>Tesela {tile_id}</title>
<style>body{{font:15px system-ui;margin:24px;max-width:1500px;background:#14181f;color:#e6e9ef}}
img{{max-width:100%;border:1px solid #333}}a{{color:#8ecae6}}
table{{border-collapse:collapse}}td,th{{border:1px solid #333;padding:4px 10px;text-align:right}}
.warn{{background:#4a3210;padding:8px 14px;border-radius:6px}}</style>
<h1>Tesela {tile_id}</h1>
<p>Cobertura del MDT: <strong>{coverage:.0f} %</strong>. Fuente: {html.escape(source_txt)}.
Los puntos numerados son relieves compactos que destacan en el LRM: una ayuda
para la revisión, no hallazgos. La mayoría serán balsas, casas o afloramientos.</p>
{f"<div class='warn'><strong>Falta cobertura:</strong><ul>{gap_txt}</ul></div>" if gaps else ""}
<p class="warn">Este informe contiene coordenadas exactas. No lo publiques.</p>
<h2>Vista general</h2>
<a href="vistas/00_general.png"><img src="vistas/00_general.png"></a>
<p>Paneles a 0,5 m/px (fila-columna, desde el noroeste): {panel_links}</p>
<h2>Puntos destacados</h2>
<table><tr><th>#</th><th>X</th><th>Y</th><th>Tamaño</th><th>Relieve medio</th>
<th>Origen</th><th></th></tr>{rows}</table>
{sheets}
</html>"""
    (tile_dir / "index.html").write_text(page, encoding="utf-8")


# --- principal ------------------------------------------------------------

def parse_point(text: str) -> tuple[float, float, float | None]:
    """X,Y o X,Y,VENTANA (lado en metros de la ficha de ese punto)."""
    try:
        values = [float(v) for v in text.split(",")]
        if len(values) == 2:
            return values[0], values[1], None
        if len(values) == 3:
            return values[0], values[1], values[2]
    except ValueError:
        pass
    raise argparse.ArgumentTypeError(f"punto no válido: {text!r} (usa X,Y o X,Y,VENTANA)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--tile", required=True, help="ID de tesela, p. ej. 370-4104")
    ap.add_argument("--data", type=Path, required=True,
                    help="carpeta de datos; se usa <data>/<tesela>/")
    ap.add_argument("--top", type=int, default=12,
                    help="máximo de puntos destacados automáticos (def. 12)")
    ap.add_argument("--puntos", type=parse_point, nargs="*", default=[],
                    metavar="X,Y[,VENTANA]",
                    help="puntos extra para los que montar ficha; VENTANA es el "
                         "lado de la ficha en metros")
    ap.add_argument("--no-orto", action="store_true",
                    help="no descargar ortofotos del IGN")
    ap.add_argument("--fuente", choices=["auto", "mdt", "laz"], default="auto",
                    help="auto: MDT descargados y, si falta algo, LiDAR; "
                         "mdt: solo MDT descargados; laz: solo LiDAR")
    ap.add_argument("--sin-descarga", action="store_true",
                    help="no descargar el LiDAR aunque falte")
    args = ap.parse_args()

    bounds = tile_bounds(args.tile)
    tile_dir = args.data / args.tile
    mdt_dir = tile_dir / "mdt"
    dtm = tile_dir / "dtm" / f"{args.tile}_dtm.tif"
    print(f"Tesela {args.tile}: X {bounds[0]:.0f}-{bounds[2]:.0f}, "
          f"Y {bounds[1]:.0f}-{bounds[3]:.0f}")
    print("[1/6] Modelo del terreno…")

    manual = sorted(mdt_dir.glob("*.tif")) if mdt_dir.is_dir() else []
    if args.fuente == "laz":
        manual = []
    sources, valid, coverage = list(manual), None, 0.0
    if sources:
        print(f"      {len(sources)} MDT descargados a mano")
        valid = build_dtm(sources, bounds, dtm)
        coverage = 100.0 * valid.mean()
    from_laz = []
    if args.fuente != "mdt" and coverage < 99.5:
        if sources:
            print(f"      solo cubren el {coverage:.0f} %: se completa con LiDAR")
        from_laz = laz_to_dtm(args.tile, args.data, not args.sin_descarga)
        if from_laz:
            sources += from_laz        # los MDT descargados tienen prioridad
            valid = build_dtm(sources, bounds, dtm)
            coverage = 100.0 * valid.mean()
    if not sources or coverage == 0:
        lon, lat = lonlat((bounds[0] + bounds[2]) / 2, (bounds[1] + bounds[3]) / 2)
        mdt_dir.mkdir(parents=True, exist_ok=True)
        sys.exit(
            f"No hay datos del terreno para la tesela {args.tile}.\n"
            "Opciones:\n"
            "  - quita --sin-descarga / --fuente mdt para bajar el LiDAR de la REDIAM;\n"
            "  - o descarga a mano del CNIG (https://centrodedescargas.cnig.es) el\n"
            f"    «MDT50 cm - 3ª cobertura» del punto lon {lon:.5f}, lat {lat:.5f}\n"
            f"    y guárdalo en {mdt_dir}")
    parts = []
    if manual:
        parts.append("MDT 0,5 m descargado del CNIG")
    if from_laz:
        parts.append("MDT calculado del LiDAR 2020-21 (REDIAM)")
    source_txt = " + ".join(parts)
    gaps = coverage_gaps(valid, bounds)
    print(f"      cobertura: {coverage:.0f} % — {source_txt}")
    for x, y, ha in gaps:
        lon, lat = lonlat(x, y)
        print(f"      FALTA {ha:.0f} ha — busca en el CNIG lon {lon:.5f}, lat {lat:.5f}")

    print("[2/6] Derivados (WhiteboxTools)…")
    der_dir = tile_dir / "derivados"
    run_derivatives(dtm, der_dir)
    der = Derived(der_dir, args.tile)

    print("[3/6] Puntos destacados…")
    spots = detect_spots(der, bounds, args.top)
    for s in spots:
        s["origen"] = "automático"
    for x, y, window in args.puntos:
        if not (bounds[0] <= x <= bounds[2] and bounds[1] <= y <= bounds[3]):
            print(f"      punto {x:.0f},{y:.0f} fuera de la tesela: ignorado")
            continue
        spots.append(dict(x=x, y=y, size=60.0, area=0.0, relief=0.0, score=0.0,
                          origen="manual", window=window))
    for n, s in enumerate(spots, 1):
        s["n"] = n
    print(f"      {len(spots)} puntos")

    print("[4/6] Vistas…")
    views = tile_dir / "vistas"
    views.mkdir(exist_ok=True)
    for old in views.glob("*.png"):
        old.unlink()
    draw_view(der, bounds, 4.0, f"Tesela {args.tile} — general (2 m/px)",
              views / "00_general.png", spots)
    panels = []
    n_side = 4
    side = TILE_SIZE / n_side
    for row in range(n_side):
        for col in range(n_side):
            b = (bounds[0] + col * side, bounds[3] - (row + 1) * side,
                 bounds[0] + (col + 1) * side, bounds[3] - row * side)
            r0, r1 = int(row * side / RES), int((row + 1) * side / RES)
            c0, c1 = int(col * side / RES), int((col + 1) * side / RES)
            if not valid[r0:r1, c0:c1].any():
                continue                          # panel sin datos
            name = f"panel_{row + 1}{col + 1}.png"
            draw_view(der, b, 1.0,
                      f"Panel {row + 1}-{col + 1}  X {b[0]:.0f}-{b[2]:.0f}  "
                      f"Y {b[1]:.0f}-{b[3]:.0f}  (0,5 m/px)", views / name, spots)
            panels.append(name)

    print("[5/6] Fichas de cada punto…")
    orto_dir = views / "orto"
    orto_dir.mkdir(exist_ok=True)
    for old in orto_dir.glob("*.jpg"):
        old.unlink()
    for s in spots:
        draw_sheet(der, bounds, s, views / f"punto_{s['n']:02d}.png", orto_dir,
                   with_orto=not args.no_orto)

    print("[6/6] Índice…")
    with open(tile_dir / "puntos.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["n", "x_utm30n", "y_utm30n", "tamano_m", "relieve_medio_m", "origen"])
        for s in spots:
            w.writerow([s["n"], f"{s['x']:.0f}", f"{s['y']:.0f}",
                        f"{s['size']:.0f}", f"{s['relief']:.2f}", s["origen"]])
    write_index(tile_dir, args.tile, coverage, gaps, spots, panels, source_txt)

    print(f"\nListo. Abre {tile_dir / 'index.html'}")
    if gaps:
        print("Ojo: la tesela no está completa; descarga lo que falta y repite.")


if __name__ == "__main__":
    main()
