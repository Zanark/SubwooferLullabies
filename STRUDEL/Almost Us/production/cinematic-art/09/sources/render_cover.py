"""Blender entry point: original 3D scenes, editable masters, no external image assets."""
import argparse
import hashlib
import importlib
import json
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from artlib import world

parser = argparse.ArgumentParser()
parser.add_argument("--track", required=True, type=int)
parser.add_argument("--size", type=int, default=3000)
parser.add_argument("--samples", type=int, default=64)
parser.add_argument("--engine", choices=["eevee", "cycles"], default="eevee")
parser.add_argument("--preview", action="store_true")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
if not 1 <= args.track <= 13:
    raise ValueError("Track must be1-13")
album = json.loads((ROOT / "album.json").read_text(encoding="utf-8"))
track = album["tracks"][args.track-1]
out = ROOT / "production" / "cinematic-art" / f"{args.track:02}"
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
if args.engine == "eevee":
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = args.samples
    scene.eevee.use_raytracing = True
    scene.eevee.ray_tracing_options.resolution_scale = "2"
    scene.eevee.volumetric_samples = 48
    scene.eevee.shadow_pool_size = "1024"
else:
    scene.render.engine = "CYCLES"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.adaptive_threshold = .035
    scene.cycles.max_bounces = 7
    scene.cycles.volume_bounces = 1
scene.render.threads_mode = "FIXED"
scene.render.threads = 8
scene.render.resolution_x = scene.render.resolution_y = args.size
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.color_depth = "16"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = .7
scene.render.film_transparent = False
world()
module = "signal" if args.track <= 4 else "possibility" if args.track <= 7 else "questions" if args.track <= 10 else "after"
config = importlib.import_module("scenes_" + module).build(args.track)
if not scene.camera:
    raise RuntimeError("Each scene must author its own camera")
scene.view_settings.exposure = config.get("exposure", .7)
scene.use_nodes = True
nodes, links = scene.node_tree.nodes, scene.node_tree.links
nodes.clear()
image = nodes.new("CompositorNodeRLayers")
glare = nodes.new("CompositorNodeGlare")
glare.glare_type, glare.quality = "FOG_GLOW", "HIGH"
glare.inputs["Threshold"].default_value = 1.8
glare.inputs["Size"].default_value = .35
glare.inputs["Strength"].default_value = .18
composite = nodes.new("CompositorNodeComposite")
links.new(image.outputs["Image"], glare.inputs["Image"])
links.new(glare.outputs["Image"], composite.inputs["Image"])
name = "preview" if args.preview else "scene"
scene.render.filepath = str(out / (name + ".png"))
config.update(id=track["id"], title=track["title"], color=track["color"], size=args.size,
              engine=scene.render.engine, samples=args.samples, people=False,
              shadow_pool_mb=int(scene.eevee.shadow_pool_size) if args.engine == "eevee" else None,
              blender_version=bpy.app.version_string,
              source_sha256={path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                             for path in [HERE / "artlib.py", HERE / "render_cover.py",
                                          HERE / ("scenes_" + module + ".py")]},
              origin="Original procedural3D artwork; no external photography, stock images or human models.")
(out / (name + "-direction.json")).write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
if not args.preview:
    source_folder = out / "sources"
    source_folder.mkdir(exist_ok=True)
    for filename in config["source_sha256"]:
        (source_folder / filename).write_bytes((HERE / filename).read_bytes())
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "scene.blend"))
bpy.ops.render.render(write_still=True)
print("COVER_RENDERED", args.track, scene.render.filepath, flush=True)
