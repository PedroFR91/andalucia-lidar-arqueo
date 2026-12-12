#!/usr/bin/env python3
"""
05_export_3d.py — prepara un recorte de una tesela para verlo en 3D en Blender.

Exporta, para una ventana cuadrada alrededor de un punto:
  alturas.npy    MDT (float32, fila 0 = norte)
  residuo.npy    relieve local: MDT menos su tendencia suavizada
  orto.jpg       ortofoto PNOA actual (WMS del IGN)
  relieve.png    sombreado + relieve local en color
  meta.json      límites, resolución y parámetros

Después, en Blender:
    blender --background --python scripts/blender/build_terrain.py -- <carpeta>

Uso:
    python scripts/05_export_3d.py --tile 354-4098 --data C:/lidar-arqueo-datos \\
        --centro 354960,4099700 --lado 600 --nombre singilia-barba

Requiere haber ejecutado antes 04_review_tile.py para esa tesela.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import rasterio
from rasterio.fill import fillnodata
from rasterio.windows import from_bounds

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
from matplotlib import cm

SCRIPT_DIR = Path(__file__).resolve().parent


def review_module():
    spec = importlib.util.spec_from_file_location(
        "lidar_04", SCRIPT_DIR / "04_review_tile.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def box_mean(a: np.ndarray, radius: int) -> np.ndarray:
    """Media móvil cuadrada (lado 2·radius+1) con bordes reflejados, sin SciPy."""
    pad = np.pad(a, radius, mode="reflect").astype("float64")
    c = np.cumsum(np.cumsum(pad, axis=0), axis=1)
    c = np.pad(c, ((1, 0), (1, 0)))
    k = 2 * radius + 1
    total = c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]
    return (total / (k * k)).astype("float32")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--tile", required=True)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--centro", required=True, metavar="X,Y",
                    help="centro de la ventana en UTM30N")
    ap.add_argument("--lado", type=float, default=600.0,
                    help="lado de la ventana en metros (def. 600)")
    ap.add_argument("--nombre", default="recorte",
                    help="nombre de la carpeta de salida dentro de <tesela>/3d/")
    ap.add_argument("--tendencia", type=float, default=20.0,
                    help="ventana en metros para la tendencia del terreno (def. 20): "
                         "más pequeña resalta estructuras, más grande, formas del cerro")
    ap.add_argument("--no-orto", action="store_true")
    args = ap.parse_args()

    rev = review_module()
    tb = rev.tile_bounds(args.tile)
    try:
        cx, cy = (float(v) for v in args.centro.split(","))
    except ValueError:
        sys.exit("--centro debe ser X,Y")
    half = args.lado / 2
    b = (cx - half, cy - half, cx + half, cy + half)
    if b[0] < tb[0] or b[1] < tb[1] or b[2] > tb[2] or b[3] > tb[3]:
        sys.exit(f"La ventana se sale de la tesela {args.tile} "
                 f"(X {tb[0]:.0f}-{tb[2]:.0f}, Y {tb[1]:.0f}-{tb[3]:.0f}). "
                 "Reduce --lado o mueve --centro.")

    tile_dir = args.data / args.tile
    dtm_path = tile_dir / "dtm" / f"{args.tile}_dtm.tif"
    if not dtm_path.exists():
        sys.exit(f"Falta {dtm_path}: ejecuta antes 04_review_tile.py")
    out = tile_dir / "3d" / args.nombre
    out.mkdir(parents=True, exist_ok=True)

    with rasterio.open(dtm_path) as r:
        z = r.read(1, window=from_bounds(*b, r.transform), masked=True)
        res = float(r.res[0])
    holes = np.ma.getmaskarray(z)
    if holes.all():
        sys.exit("No hay datos en esa ventana.")
    z = np.asarray(z.filled(0.0), dtype="float32")
    if holes.any():
        # Bajo edificios y vegetación densa no hay puntos de suelo: se rellena
        # interpolando desde el borde del hueco (no es terreno medido).
        z = fillnodata(z, mask=(~holes).astype("uint8"),
                       max_search_distance=400, smoothing_iterations=1)

    radius = max(1, int(round(args.tendencia / res / 2)))
    trend = box_mean(box_mean(z, radius), radius)   # dos pasadas ≈ suavizado gaussiano
    resid = z - trend
    np.save(out / "alturas.npy", z)
    np.save(out / "residuo.npy", resid.astype("float32"))

    # Textura de relieve: sombreado del proyecto + residuo en color.
    der = rev.Derived(tile_dir / "derivados", args.tile)
    hs = np.asarray(rev.stretch(der.read("hs_multi", b)).filled(0.5))
    rgb = cm.gray(hs)[..., :3]
    lim = 0.6
    col = cm.RdBu_r(np.clip((resid + lim) / (2 * lim), 0, 1))[..., :3]
    weight = np.clip(np.abs(resid) / lim, 0, 1)[..., None] * 0.75
    h = min(rgb.shape[0], col.shape[0]); w = min(rgb.shape[1], col.shape[1])
    blend = rgb[:h, :w] * (1 - weight[:h, :w]) + col[:h, :w] * weight[:h, :w]
    mpimg.imsave(out / "relieve.png", blend)

    has_orto = False
    if not args.no_orto:
        px = int(min(4096, round(args.lado / 0.25)))
        has_orto = rev.fetch_wms(rev.WMS_PNOA, b, out / "orto.jpg", px=px)

    meta = dict(tesela=args.tile, nombre=args.nombre, limites_utm30n=b,
                resolucion_m=res, filas=int(z.shape[0]), columnas=int(z.shape[1]),
                z_min=float(z.min()), z_max=float(z.max()),
                tendencia_m=args.tendencia, orto=has_orto,
                huecos_rellenados_pct=round(100 * float(holes.mean()), 2),
                residuo_p01=float(np.percentile(resid, 1)),
                residuo_p99=float(np.percentile(resid, 99)))
    (out / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Exportado {z.shape[1]}×{z.shape[0]} px a {out}")
    print(f"  altura {meta['z_min']:.1f}–{meta['z_max']:.1f} m; "
          f"relieve local P1–P99 {meta['residuo_p01']:+.2f} / {meta['residuo_p99']:+.2f} m")
    print("Siguiente paso:")
    print(f'  blender --background --python scripts/blender/build_terrain.py -- "{out}"')


if __name__ == "__main__":
    main()
