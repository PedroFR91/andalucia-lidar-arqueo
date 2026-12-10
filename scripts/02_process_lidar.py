#!/usr/bin/env python3
"""
02_process_lidar.py — LAZ → MDT 0.5 m con PDAL (paralelo).

Uso:
    python 02_process_lidar.py --input /ruta/laz/ --output /ruta/mdt/ --workers 4
"""
from __future__ import annotations
import argparse, json, subprocess, sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_PIPELINE = SCRIPT_DIR / "pdal_pipelines" / "ground_to_dtm.json"


def process_one(laz_path, output_dir, pipeline_template, resolution):
    output_path = output_dir / (laz_path.stem + "_dtm.tif")
    if output_path.exists():
        return (output_path, True, "ya existe")
    pipeline = json.loads(pipeline_template.read_text())
    for stage in pipeline["pipeline"]:
        if stage.get("filename") == "INPUT_PLACEHOLDER":
            stage["filename"] = str(laz_path)
        elif stage.get("filename") == "OUTPUT_PLACEHOLDER":
            stage["filename"] = str(output_path)
        if stage.get("type") == "writers.gdal":
            stage["resolution"] = resolution
    try:
        subprocess.run(["pdal", "pipeline", "--stdin"],
                       input=json.dumps(pipeline), text=True,
                       capture_output=True, check=True, timeout=1800)
        return (output_path, True, "ok")
    except subprocess.CalledProcessError as e:
        return (output_path, False, f"PDAL: {e.stderr[:300]}")
    except Exception as e:
        return (output_path, False, str(e))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--pipeline", type=Path, default=DEFAULT_PIPELINE)
    ap.add_argument("--resolution", type=float, default=0.5)
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    if not args.input.is_dir():
        sys.exit(f"No existe: {args.input}")
    args.output.mkdir(parents=True, exist_ok=True)

    laz = sorted(list(args.input.glob("*.laz")) + list(args.input.glob("*.las")))
    if not laz:
        sys.exit(f"No hay LAZ en {args.input}")

    print(f"Procesando {len(laz)} archivos con {args.workers} workers")
    ok = err = 0
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(process_one, p, args.output, args.pipeline,
                            args.resolution): p for p in laz}
        for fut in as_completed(futs):
            path, good, msg = fut.result()
            print(f"  [{'OK' if good else 'ERR'}] {futs[fut].name} ({msg})")
            ok += good; err += not good
    print(f"\nTerminado. OK: {ok}  Err: {err}")


if __name__ == "__main__":
    main()
