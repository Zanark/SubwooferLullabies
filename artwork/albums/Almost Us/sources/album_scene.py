"""Original Almost Us album sculpture; independent of the thirteen song scenes."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from artlib import area, camera, curve, haze, material, rock, sphere, water, world

parser = argparse.ArgumentParser()
parser.add_argument("--output", type=Path, required=True)
parser.add_argument("--size", type=int, default=3000)
parser.add_argument("--samples", type=int, default=128)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
args.output.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.eevee.taa_render_samples = args.samples
scene.eevee.use_raytracing = True
scene.eevee.ray_tracing_options.resolution_scale = "2"
scene.eevee.shadow_pool_size = "1024"
scene.eevee.volumetric_samples = 48
scene.render.resolution_x = scene.render.resolution_y = args.size
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.color_depth = "16"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = .65
world("#484965", .32)
water(size=1000, color="#242d49", roughness=.24, waves=.075)
bronze = material("Brushed rose gold", "#d4a173", .24, metallic=.86, bump=.018, noise_scale=65)
silver = material("Pale champagne alloy", "#d5c7b0", .28, metallic=.78, bump=.012, noise_scale=84)
light = material("Fine warm inner seam", "#ffe2ac", .25, emission="#ffc57e", strength=3)
stone = material("Wet charcoal limestone", "#28313c", .37, bump=.14, noise_scale=5)
rock("Low weathered island", (0, 0, -.42), (3.0, 2.0, .8), stone, seed=57, detail=5)

# Two separately supported arcs almost complete one orbit; their ends never meet.
for index, (start, end, depth, metal) in enumerate([
    (14, 166, -.20, bronze), (194, 346, .20, silver),
]):
    angles = [math.radians(start + (end - start) * i / 100) for i in range(101)]
    for offset, radius in [(-.12, .065), (0, .095), (.12, .065)]:
        points = [(2.43 * math.cos(t), depth + offset, 3.05 + 2.43 * math.sin(t)) for t in angles]
        curve(f"Orbit {index} crafted band {offset}", points, radius, metal, smooth=False)
    curve(f"Orbit {index} luminous inner edge",
          [(2.34 * math.cos(t), depth - .15, 3.05 + 2.34 * math.sin(t)) for t in angles],
          .013, light, smooth=False)
    for angle in angles[::4]:
        curve(f"Orbit {index} engraved rib",
              [(2.43 * math.cos(angle), depth - .19, 3.05 + 2.43 * math.sin(angle)),
               (2.43 * math.cos(angle), depth + .19, 3.05 + 2.43 * math.sin(angle))],
              .009, metal)

random.seed(20261012)
for i in range(36):
    x, y = random.uniform(-12, 12), random.uniform(7, 24)
    rock(f"Distant weathered skerry {i}", (x, y, -.15),
         (random.uniform(.4, 2.8), random.uniform(.4, 1.4), random.uniform(.1, .85)),
         stone, seed=i + 70, detail=2)
for i in range(75):
    t = random.uniform(0, math.tau)
    r = random.uniform(2.9, 5)
    sphere(f"Drifting copper fleck {i}", (math.cos(t) * r, random.uniform(-.5, 4), random.uniform(.4, 6)),
           (.024, .012, .044), bronze, segments=8, rings=4)
mountain = material("Violet distant mountains", "#40465e", .95, bump=.08)
for i in range(13):
    rock(f"Distant mountain range {i}", (-52 + i * 9, 48 + i % 3 * 6, 1),
         (10, 8, 8 + i % 4 * 2), mountain, seed=130 + i, detail=4)
haze("Continuous violet atmosphere", loc=(0, 0, 25), size=(900, 900, 180), density=.004,
     color="#b4b2d0")
key = area("Soft champagne key", (-6, -5, 8), (0, 0, 3), 2200, "#ffe0bc", 5)
key.data.shape = "DISK"
key.data.specular_factor = .15
rim = area("Lavender rim", (4, 3, 7), (0, 0, 3), 3200, "#a9adff", 4)
rim.data.shape = "DISK"
rim.data.specular_factor = .35
fill = area("Soft face fill", (2, -6, 3), (0, 0, 3), 500, "#fff1d8", 6)
fill.data.shape = "DISK"
fill.data.specular_factor = .05
camera((6, -18, 6.6), (0, 0, 2.65), lens=61)
scene.use_nodes = True
nodes, links = scene.node_tree.nodes, scene.node_tree.links
nodes.clear()
source = nodes.new("CompositorNodeRLayers")
glow = nodes.new("CompositorNodeGlare")
glow.glare_type, glow.quality = "FOG_GLOW", "HIGH"
glow.inputs["Threshold"].default_value = 1.8
glow.inputs["Size"].default_value = .32
glow.inputs["Strength"].default_value = .15
output = nodes.new("CompositorNodeComposite")
links.new(source.outputs["Image"], glow.inputs["Image"])
links.new(glow.outputs["Image"], output.inputs["Image"])
stem = "preview" if args.size < 3000 else "scene"
scene.render.filepath = str(args.output / f"{stem}.png")
if args.size >= 3000:
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output / "scene.blend"))
bpy.ops.render.render(write_still=True)
record = {
    "title": "Almost Us", "people": False, "size": args.size,
    "concept": "Two rose-gold and champagne arcs almost complete a suspended orbit above a violet lake.",
    "alt": "Two finely ribbed metallic arcs hover above a low limestone island. Warm inner seams stop short of meeting; violet mist, distant skerries and water reflections surround the open center.",
    "blender_version": bpy.app.version_string, "engine": scene.render.engine,
    "samples": args.samples, "origin": "Original procedural 3D album artwork; no stock imagery or human models.",
    "source_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in [Path(__file__), Path(__file__).with_name("artlib.py")]},
}
(args.output / f"{stem}-direction.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
