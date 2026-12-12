#!/usr/bin/env python3
"""
03_derivatives.py — MDT → derivados arqueológicos con WhiteboxTools.

Genera por cada MDT:
  hillshade multidireccional, hillshade 315°, pendiente,
  Local Relief Model (LRM), TPI, curvatura.

Uso:
    python 03_derivatives.py --input /ruta/mdt/ --output /ruta/derivados/
"""
from __future__ import annotations
import argparse, sys
from pathlib import Path

try:
    import whitebox
except ImportError:
    sys.exit("pip install whitebox")


def make_derivatives(mdt, out, wbt):
    stem = mdt.stem.replace("_dtm", "")
    out.mkdir(parents=True, exist_ok=True)
    m = str(mdt)

    wbt.multidirectional_hillshade(dem=m,
        output=str(out / f"{stem}_hs_multi.tif"), altitude=45.0, full_mode=True)
    wbt.hillshade(dem=m,
        output=str(out / f"{stem}_hs315.tif"), azimuth=315.0, altitude=30.0)
    wbt.slope(dem=m, output=str(out / f"{stem}_slope.tif"), units="degrees")

    # Local Relief Model — el derivado clave para arqueología.
    wbt.diff_from_mean_elev(dem=m,
        output=str(out / f"{stem}_lrm.tif"), filterx=25, filtery=25)

    wbt.relative_topographic_position(dem=m,
        output=str(out / f"{stem}_tpi.tif"), filterx=21, filtery=21)
    wbt.profile_curvature(dem=m,
        output=str(out / f"{stem}_profcurv.tif"))

    # WhiteboxTools no lanza excepción si una herramienta falla: comprobar
    # que cada derivado existe de verdad antes de darlo por bueno.
    expected = ["hs_multi", "hs315", "slope", "lrm", "tpi", "profcurv"]
    missing = [s for s in expected if not (out / f"{stem}_{s}.tif").exists()]
    if missing:
        raise RuntimeError("no se generaron: " + ", ".join(missing))
    print(f"  ✓ {stem}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()

    mdts = sorted(args.input.glob("*_dtm.tif")) or sorted(args.input.glob("*.tif"))
    if not mdts:
        sys.exit(f"No hay MDT en {args.input}")

    wbt = whitebox.WhiteboxTools()
    wbt.verbose = False
    wbt.compress_rasters = True

    print(f"Derivados para {len(mdts)} MDT...")
    for m in mdts:
        try:
            make_derivatives(m, args.output, wbt)
        except Exception as e:
            print(f"  ✗ {m.stem}: {e}")

    print("\nRecomendación de visualización:")
    print("  - hillshade_multi como base")
    print("  - LRM encima, paleta RdBu, rango ±0.5 m, opacidad 50%")


if __name__ == "__main__":
    main()
