#!/usr/bin/env python3
"""
01_download_lidar.py — descarga la nube de puntos LiDAR de una tesela.

Fuente: repositorio público de descargas de la REDIAM (Junta de Andalucía),
producto «PNOA LiDAR Andalucía 2020-21», ficheros LAZ de 2×2 km.
https://portalrediam.cica.es/descargas

Se usa esta fuente y no el Centro de Descargas del CNIG porque el CNIG
bloquea expresamente las descargas automáticas. Si quieres el MDT de 0,5 m
de la 3ª cobertura del CNIG, descárgalo a mano a <data>/<tesela>/mdt/.

Uso:
    python scripts/01_download_lidar.py --tile 370-4104 --data C:/lidar-arqueo-datos
    python scripts/01_download_lidar.py --tile 370-4104 372-4104 --data ...

Deja el fichero en <data>/<tesela>/laz/. Sé considerado con el servidor:
descarga solo las teselas que vayas a revisar.
"""
from __future__ import annotations

import argparse
import base64
import struct
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SHARE = "mxHMWXyHfrCxyNK"   # identificador del recurso público «Descargas Rediam»
BASE = f"https://portalrediam.cica.es/descargas/public.php/dav/files/{SHARE}/"
LAZ_ROOT = ("01_CARACTERIZACION_TERRITORIO/03_SENSORES_AEREOTRANSPORTADOS/03_LIDAR/"
            "01_PROYECTOS_REGIONALES/2020-21_AND_PNOA_LIDAR_V226_laz/InfGeografica/"
            "InfVectorial/ETRS89_30/LAZ_2x2km/")
# El vuelo se publica en cuatro bloques; el código del bloque va en el nombre.
BLOCKS = (("SUR", "S"), ("CENTRO", "C"), ("NE", "NE"), ("NW", "NW"))
HEADERS = {
    "User-Agent": "andalucia-lidar-arqueo (ciencia ciudadana)",
    "X-Requested-With": "XMLHttpRequest",
    "Authorization": "Basic " + base64.b64encode(f"{SHARE}:".encode()).decode(),
}
TILE_KM = 2


def tile_corner(tile_id: str) -> tuple[int, int]:
    try:
        x_km, y_km = (int(v) for v in tile_id.split("-"))
    except ValueError:
        raise SystemExit(f"ID de tesela no válido: {tile_id!r} (ejemplo: 370-4104)")
    return x_km, y_km


def remote_name(tile_id: str, block_code: str) -> str:
    """
    El proyecto identifica la tesela por su esquina SW; los ficheros PNOA
    llevan en el nombre la esquina NW (X mínima, Y máxima), en km.
    """
    x_km, y_km = tile_corner(tile_id)
    return (f"PNOA_2020_AND-{block_code}_{x_km}-{y_km + TILE_KM}"
            "_ORT-CLA-EDIT-IRC_h30.laz")


def _open(url: str, extra: dict | None = None):
    req = urllib.request.Request(url, headers={**HEADERS, **(extra or {})})
    return urllib.request.urlopen(req, timeout=120)


def find_remote(tile_id: str) -> tuple[str, str, int]:
    """Devuelve (url, nombre, tamaño) comprobando que el fichero cubre la tesela."""
    x_km, y_km = tile_corner(tile_id)
    for folder, code in BLOCKS:
        name = remote_name(tile_id, code)
        url = BASE + urllib.parse.quote(LAZ_ROOT + folder + "/" + name)
        try:
            with _open(url, {"Range": "bytes=0-374"}) as resp:
                header = resp.read()
                total = int(resp.headers.get("Content-Range", "/0").split("/")[-1])
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                continue
            raise
        # Cabecera LAS: max X, min X, max Y, min Y a partir del byte 179.
        max_x, min_x, max_y, min_y = struct.unpack("<4d", header[179:211])
        expected = (x_km * 1000, y_km * 1000)
        if abs(min_x - expected[0]) > 5 or abs(min_y - expected[1]) > 5:
            raise SystemExit(
                f"{name}: cubre X {min_x:.0f}-{max_x:.0f}, Y {min_y:.0f}-{max_y:.0f}; "
                f"no coincide con la tesela {tile_id}")
        return url, name, total
    raise SystemExit(
        f"La tesela {tile_id} no está en el LiDAR 2020-21 de la REDIAM "
        "(¿está fuera de Andalucía?).")


def download(tile_id: str, data_dir: Path) -> Path:
    """Descarga el LAZ de la tesela si no está ya; devuelve su ruta."""
    laz_dir = data_dir / tile_id / "laz"
    laz_dir.mkdir(parents=True, exist_ok=True)
    url, name, total = find_remote(tile_id)
    dest = laz_dir / name
    if dest.exists() and dest.stat().st_size == total:
        print(f"  {name}: ya descargado")
        return dest

    part = dest.parent / (dest.name + ".part")
    print(f"  {name}: {total / 1e6:.0f} MB")
    done = 0
    with _open(url) as resp, open(part, "wb") as fh:
        while chunk := resp.read(1 << 20):
            fh.write(chunk)
            done += len(chunk)
            if sys.stdout.isatty():
                print(f"\r    {100 * done / max(total, 1):5.1f} %", end="", flush=True)
    if sys.stdout.isatty():
        print()
    if done != total:
        part.unlink(missing_ok=True)
        raise SystemExit(f"{name}: descarga incompleta ({done} de {total} bytes)")
    part.replace(dest)
    return dest


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--tile", required=True, nargs="+",
                    help="una o varias teselas, p. ej. 370-4104")
    ap.add_argument("--data", type=Path, required=True,
                    help="carpeta de datos; se usa <data>/<tesela>/laz/")
    args = ap.parse_args()
    for tile_id in args.tile:
        print(f"Tesela {tile_id}")
        path = download(tile_id, args.data)
        print(f"  → {path}")


if __name__ == "__main__":
    main()
