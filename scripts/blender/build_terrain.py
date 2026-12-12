"""
build_terrain.py — monta en Blender el recorte exportado por 05_export_3d.py.

Se ejecuta DENTRO de Blender:

    blender --background --python scripts/blender/build_terrain.py -- <carpeta> [opciones]

Opciones (después de «--»):
    --exag 1.5      exageración vertical de todo el terreno
    --realce 3.0    multiplicador del relieve local (resalta muros, taludes,
                    túmulos…); 1 = terreno real
    --sin-render    solo guarda escena.blend

Crea dos objetos con la misma malla y distinta textura («Terreno_orto» y
«Terreno_relieve»), cámara y sol rasante. Guarda escena.blend y, salvo que
se indique lo contrario, render_orto.png y render_relieve.png.

OJO: con --realce distinto de 1 la forma NO es la real: el relieve local
está amplificado para hacerlo visible. Indícalo siempre al enseñar la imagen.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not argv:
        raise SystemExit(__doc__)
    opts = dict(folder=Path(argv[0]), exag=1.5, realce=3.0, render=True)
    i = 1
    while i < len(argv):
        if argv[i] == "--exag":
            opts["exag"] = float(argv[i + 1]); i += 2
        elif argv[i] == "--realce":
            opts["realce"] = float(argv[i + 1]); i += 2
        elif argv[i] == "--sin-render":
            opts["render"] = False; i += 1
        else:
            raise SystemExit(f"opción desconocida: {argv[i]}")
    return opts


def make_material(name, image_path):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.9
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(image_path))
    tex.extension = "EXTEND"
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def build_mesh(name, z, res):
    rows, cols = z.shape
    size_x, size_y = (cols - 1) * res, (rows - 1) * res
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=cols - 1, y_subdivisions=rows - 1,
                                    size=1.0, calc_uvs=True)
    obj = bpy.context.active_object
    obj.name = name
    mesh = obj.data
    n = len(mesh.vertices)
    co = np.empty(n * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    # La rejilla va de -0,5 a 0,5: localizar cada vértice en el ráster sin
    # depender del orden en que Blender los numera.
    col = np.rint((co[:, 0] + 0.5) * (cols - 1)).astype(np.int64)
    row = np.rint((0.5 - co[:, 1]) * (rows - 1)).astype(np.int64)   # fila 0 = norte
    co[:, 0] *= size_x
    co[:, 1] *= size_y
    co[:, 2] = z[row, col]
    mesh.vertices.foreach_set("co", co.ravel())
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth = True
    return obj


def main():
    opts = parse_args()
    folder = opts["folder"]
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    z = np.load(folder / "alturas.npy").astype(np.float32)
    resid = np.load(folder / "residuo.npy").astype(np.float32)
    res = meta["resolucion_m"]

    # Forma mostrada = (tendencia + realce · relieve local) · exageración
    shown = ((z - resid) + opts["realce"] * resid - float(z.min())) * opts["exag"]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    terrain = build_mesh("Terreno_relieve", shown, res)
    terrain.data.materials.append(make_material("Relieve", folder / "relieve.png"))
    objects = {"relieve": terrain}
    if meta.get("orto") and (folder / "orto.jpg").exists():
        orto = terrain.copy()                    # copia con otra textura
        orto.name = "Terreno_orto"
        orto.data = terrain.data.copy()
        orto.data.materials.clear()
        orto.data.materials.append(make_material("Ortofoto", folder / "orto.jpg"))
        scene.collection.objects.link(orto)
        objects["orto"] = orto

    side = max(z.shape) * res
    height = float(shown.max())

    # Sol rasante desde el noroeste, como en un sombreado clásico.
    sun_data = bpy.data.lights.new("Sol", "SUN")
    sun_data.energy = 4.0
    sun_data.angle = math.radians(2.0)
    sun = bpy.data.objects.new("Sol", sun_data)
    sun.rotation_euler = (math.radians(62), 0, math.radians(135))
    scene.collection.objects.link(sun)

    world = bpy.data.worlds.new("Mundo")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.75, 0.82, 0.9, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    scene.world = world

    # Cámara oblicua desde el sur-sureste mirando al centro.
    cam_data = bpy.data.cameras.new("Camara")
    cam_data.lens = 50
    cam_data.clip_end = side * 20
    cam = bpy.data.objects.new("Camara", cam_data)
    cam.location = (side * 0.45, -side * 1.45, height + side * 1.0)
    scene.collection.objects.link(cam)
    target = bpy.data.objects.new("Centro", None)
    target.location = (0, 0, height * 0.4)
    scene.collection.objects.link(target)
    track = cam.constraints.new("TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"
    scene.camera = cam

    scene.render.engine = "CYCLES"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1200
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"

    scene["tesela"] = meta["tesela"]
    scene["exageracion_vertical"] = opts["exag"]
    scene["realce_relieve_local"] = opts["realce"]
    scene["limites_utm30n"] = str(meta["limites_utm30n"])

    if opts["render"]:
        for key, obj in objects.items():
            for other in objects.values():
                other.hide_render = other is not obj
                other.hide_viewport = other is not obj
            scene.render.filepath = str(folder / f"render_{key}.png")
            bpy.ops.render.render(write_still=True)
            print("render:", scene.render.filepath)

    # Dejar visible la versión de relieve al abrir el fichero.
    for key, obj in objects.items():
        obj.hide_render = obj.hide_viewport = key != "relieve"
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "escena.blend"))
    print("escena:", folder / "escena.blend")


main()
