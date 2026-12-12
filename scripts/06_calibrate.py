#!/usr/bin/env python3
"""
06_calibrate.py — pasa el sistema por yacimientos conocidos.

Para cada yacimiento de data/reference_sites.json:
  1. procesa su tesela con 04_review_tile.py (descarga incluida);
  2. guarda su ficha en el atlas de referencia (docs/atlas/);
  3. comprueba si el detector automático lo ha marcado por sí solo.

Sirve para dos cosas: tener ejemplos reales con los que comparar cualquier
anomalía, y medir el detector cada vez que se cambie.

Uso:
    python scripts/06_calibrate.py --data C:/lidar-arqueo-datos
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

from pyproj import Transformer

SCRIPT_DIR = Path(__file__).resolve().parent
REPO = SCRIPT_DIR.parent
TO_UTM = Transformer.from_crs(4326, 25830, always_xy=True)


def slug(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--sitios", type=Path, default=REPO / "data" / "reference_sites.json")
    ap.add_argument("--atlas", type=Path, default=REPO / "docs" / "atlas")
    ap.add_argument("--top", type=int, default=12,
                    help="puntos automáticos por tesela (def. 12)")
    args = ap.parse_args()

    sites = json.loads(args.sitios.read_text(encoding="utf-8"))["sitios"]
    by_tile = defaultdict(list)
    for s in sites:
        s["x"], s["y"] = TO_UTM.transform(s["lon"], s["lat"])
        s["tile"] = f"{int(s['x'] // 2000) * 2}-{int(s['y'] // 2000) * 2}"
        # Radio de acierto: el detector vale si marca algo dentro del yacimiento.
        s["radio"] = max(75.0, s["ventana_m"] / 3)
        by_tile[s["tile"]].append(s)

    args.atlas.mkdir(parents=True, exist_ok=True)
    for tile, group in by_tile.items():
        print(f"\n=== Tesela {tile}: {', '.join(s['nombre'] for s in group)}")
        cmd = [sys.executable, str(SCRIPT_DIR / "04_review_tile.py"),
               "--tile", tile, "--data", str(args.data), "--top", str(args.top),
               "--puntos", *[f"{s['x']:.0f},{s['y']:.0f},{s['ventana_m']}" for s in group]]
        result = subprocess.run(cmd)
        if result.returncode != 0:
            for s in group:
                s["error"] = "no se pudo procesar la tesela"
            continue

        tile_dir = args.data / tile
        with open(tile_dir / "puntos.csv", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        autos = [(int(r["n"]), float(r["x_utm30n"]), float(r["y_utm30n"]))
                 for r in rows if r["origen"] != "manual"]
        manual = [r for r in rows if r["origen"] == "manual"]
        for s in group:
            mine = min(manual, key=lambda r: (float(r["x_utm30n"]) - s["x"]) ** 2
                       + (float(r["y_utm30n"]) - s["y"]) ** 2)
            near = min(autos, default=None,
                       key=lambda a: (a[1] - s["x"]) ** 2 + (a[2] - s["y"]) ** 2)
            if near:
                dist = ((near[1] - s["x"]) ** 2 + (near[2] - s["y"]) ** 2) ** 0.5
                s["auto_n"], s["auto_dist"] = near[0], dist
                s["acierto"] = dist <= s["radio"]
            else:
                s["acierto"] = False
            s["imagen"] = f"{slug(s['nombre'])}.png"
            shutil.copyfile(tile_dir / "vistas" / f"punto_{int(mine['n']):02d}.png",
                            args.atlas / s["imagen"])

    done = [s for s in sites if "error" not in s]
    hits = sum(1 for s in done if s["acierto"])
    lines = [
        "# Atlas de referencia",
        "",
        "Así se ven en nuestros derivados yacimientos **ya catalogados y de",
        "localización pública**. Sirve para comparar: antes de proponer una",
        "anomalía como túmulo o recinto, mira cómo es uno de verdad.",
        "",
        "Cada ficha muestra, de izquierda a derecha: sombreado multidireccional,",
        "relieve local (LRM, rojo = más alto que su entorno), ortofoto PNOA",
        "actual y vuelo americano de 1956-57.",
        "",
        f"## Resultado del detector automático: {hits} de {len(done)}",
        "",
        "«Marcado» significa que uno de los puntos destacados automáticos de la",
        f"tesela (máximo {args.top}) cae dentro del yacimiento. Es la medida con",
        "la que comparar cualquier cambio en el detector.",
        "",
        "| Yacimiento | Clase | Tesela | ¿Marcado? | Punto más cercano | Fuente de la coordenada |",
        "|---|---|---|---|---|---|",
    ]
    for s in sites:
        if "error" in s:
            lines.append(f"| {s['nombre']} | {s['clase']} | {s['tile']} | — | {s['error']} | {s['fuente']} |")
            continue
        near = (f"n.º {s['auto_n']} a {s['auto_dist']:.0f} m" if "auto_n" in s else "ninguno")
        lines.append(f"| {s['nombre']} | `{s['clase']}` | {s['tile']} | "
                     f"{'sí' if s['acierto'] else 'no'} | {near} | {s['fuente']} |")
    lines.append("")
    for s in done:
        lines += [f"## {s['nombre']}", "",
                  f"Clase `{s['clase']}` · tesela {s['tile']} · ficha de {s['ventana_m']} m de lado",
                  "", f"![{s['nombre']}]({s['imagen']})", ""]
    lines += [
        "---",
        "",
        "Generado con `python scripts/06_calibrate.py`. No edites este fichero a mano.",
        "",
        "Datos: LiDAR PNOA 2020-21 (IGN / Junta de Andalucía, REDIAM); ortofotos",
        "PNOA y vuelo americano © Instituto Geográfico Nacional, CC BY 4.0.",
        "",
    ]
    (args.atlas / "README.md").write_text("\n".join(lines), encoding="utf-8")
    summary = [{k: s.get(k) for k in ("nombre", "clase", "tile", "acierto", "auto_n",
                                      "auto_dist", "error")} for s in sites]
    (args.atlas / "calibracion.json").write_text(
        json.dumps(dict(top=args.top, aciertos=hits, total=len(done), sitios=summary),
                   indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\nDetector: {hits} de {len(done)} yacimientos marcados.")
    print(f"Atlas en {args.atlas}")


if __name__ == "__main__":
    main()
