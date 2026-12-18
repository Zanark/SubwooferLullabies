"""Three original, fully modeled tableaux for The Possibility.

All meshes, marks, materials and atmospheres are procedural.  The calling
renderer owns resetting the scene, rendering and the final typography.
"""
import math
import random

import bpy
from mathutils import Euler, Matrix, Vector, noise

from artlib import (
    area, assign, camera, cube, curve, cylinder, haze, material, mesh,
    particles, point, rgba, ribbon, rod, sphere, spot, torus, world,
)


TAU = math.tau


def _bevel(obj, width=.025, segments=3):
    modifier = obj.modifiers.new("Small physical edge highlights", "BEVEL")
    modifier.width = width
    modifier.segments = segments
    obj.modifiers.new("Weighted crafted normals", "WEIGHTED_NORMAL")
    return obj


def _wood(name, dark, light, grain=(3, 65, 5), polished=False):
    mat = material(name, dark, roughness=.19 if polished else .52,
                   bump=0, variation=0)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Coat Weight"].default_value = .52 if polished else .025
    shader.inputs["Coat Roughness"].default_value = .13 if polished else .34
    shader.inputs["Specular IOR Level"].default_value = .38 if polished else .19
    coordinates = nodes.new("ShaderNodeTexCoord")
    stretch = nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = grain
    links.new(coordinates.outputs["Generated"], stretch.inputs[0])
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3
    noise.inputs["Detail"].default_value = 3.2
    noise.inputs["Roughness"].default_value = .72
    links.new(stretch.outputs["Vector"], noise.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = .20
    ramp.color_ramp.elements[0].color = rgba(dark)
    ramp.color_ramp.elements[1].position = .80
    ramp.color_ramp.elements[1].color = rgba(light)
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .13
    bump.inputs["Distance"].default_value = .006 if polished else .008
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return mat


def _silk(name, color):
    mat = material(name, color, roughness=.31, metallic=.16,
                   bump=.004, noise_scale=130, variation=.12)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Sheen Weight"].default_value = .62
    shader.inputs["Sheen Roughness"].default_value = .28
    shader.inputs["Anisotropic"].default_value = .40
    return mat


def _paper_material(name, color):
    mat = material(name, color, roughness=.79, bump=.004,
                   noise_scale=155, variation=.055)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Subsurface Weight"].default_value = .035
    translucent = nodes.new("ShaderNodeBsdfTranslucent")
    translucent.inputs["Color"].default_value = rgba(color)
    mixture = nodes.new("ShaderNodeMixShader")
    mixture.inputs[0].default_value = .22
    links.new(shader.outputs["BSDF"], mixture.inputs[1])
    links.new(translucent.outputs["BSDF"], mixture.inputs[2])
    links.new(mixture.outputs["Shader"], nodes.get("Material Output").inputs["Surface"])
    return mat


def _transform(loc, rotation=(0, 0, 0)):
    return Matrix.Translation(Vector(loc)) @ Euler(rotation).to_matrix().to_4x4()


def _reserve_title(scene_camera, subject, opaque_cloud_level=None):
    scene = bpy.context.scene
    if scene.render.resolution_x != scene.render.resolution_y:
        raise ValueError("The authored title-safe framing requires a square image")
    bpy.context.view_layer.update()
    inverse = scene_camera.matrix_world.inverted()
    projected = []
    for obj in subject:
        if obj.type not in {"MESH", "CURVE"}:
            continue
        for corner in obj.bound_box:
            point_ = obj.matrix_world @ Vector(corner)
            if opaque_cloud_level is not None:
                point_.z = max(point_.z, opaque_cloud_level)
            point_ = inverse @ point_
            if point_.z >= -.01:
                raise ValueError(f"Subject geometry is behind the camera: {obj.name}")
            projected.append((point_.x / -point_.z, point_.y / -point_.z))
    if not projected:
        raise ValueError("Title-safe framing requires visible subject geometry")
    xmin, xmax = min(p[0] for p in projected), max(p[0] for p in projected)
    ymin, ymax = min(p[1] for p in projected), max(p[1] for p in projected)
    data = scene_camera.data
    data.shift_x = data.shift_y = 0
    frame = data.view_frame(scene=scene)
    width = max(p.x / -p.z for p in frame) - min(p.x / -p.z for p in frame)
    height = max(p.y / -p.z for p in frame) - min(p.y / -p.z for p in frame)
    scale = min(1.0, width * .87 / (xmax - xmin), height * .675 / (ymax - ymin))
    data.lens *= scale
    width, height = width / scale, height / scale
    data.shift_x = (xmin + xmax) / (2 * width)
    data.shift_y = (ymin + ymax) / (2 * height) - .0625
    frame = data.view_frame(scene=scene)
    left, right = min(p.x / -p.z for p in frame), max(p.x / -p.z for p in frame)
    bottom, top = min(p.y / -p.z for p in frame), max(p.y / -p.z for p in frame)
    visible_bottom = (ymin - bottom) / (top - bottom)
    visible_top = (ymax - bottom) / (top - bottom)
    visible_left = (xmin - left) / (right - left)
    visible_right = (xmax - left) / (right - left)
    if not (.214 < visible_bottom and visible_top < .911
            and .054 < visible_left and visible_right < .946):
        raise RuntimeError("The camera-space typography clearance check failed")
    print("POSSIBILITY_TITLE_SAFE", round(visible_bottom, 4),
          round(visible_top, 4), "lens", round(data.lens, 2), flush=True)


def _strokes(name, paths, radius, mat):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 1
    data.bevel_depth = radius
    data.bevel_resolution = 2
    for path in paths:
        if len(path) < 2:
            raise ValueError(f"{name}: a stroke needs at least two points")
        spline = data.splines.new("POLY")
        spline.points.add(len(path) - 1)
        for vertex, co in zip(spline.points, path):
            vertex.co = (*co, 1)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    return assign(obj, mat)


def _sheet(name, surface, mat, transform, rows=0, ink=None, seed=1,
           columns=24, vertical=30, ragged=True):
    rng = random.Random(seed)
    verts, faces = [], []
    for j in range(vertical + 1):
        for i in range(columns + 1):
            u, v = i / columns, j / vertical
            if ragged:
                if i in (0, columns):
                    u += rng.uniform(-.0028, .0028)
                if j in (0, vertical):
                    v += rng.uniform(-.0028, .0028)
            verts.append(tuple(transform @ Vector(surface(u, v))))
    for j in range(vertical):
        for i in range(columns):
            a = j * (columns + 1) + i
            faces.append((a, a + 1, a + columns + 2, a + columns + 1))
    du = Vector(surface(.501, .5)) - Vector(surface(.499, .5))
    dv = Vector(surface(.5, .501)) - Vector(surface(.5, .499))
    if du.cross(dv).z < 0:
        faces = [tuple(reversed(face)) for face in faces]
    obj = mesh(name, verts, faces, mat, smooth=True)
    thickness = obj.modifiers.new("Real thin paper edge", "SOLIDIFY")
    thickness.thickness = .0038
    thickness.offset = 0
    if rows:
        if ink is None:
            raise ValueError("Written sheets require an ink material")
        paths = []
        for row in range(rows):
            v0 = .15 + row * .70 / max(rows - 1, 1)
            u = rng.uniform(.105, .15)
            while u < .82:
                length = min(rng.uniform(.085, .20), .89 - u)
                loops = rng.randint(3, 7)
                phase = rng.uniform(0, TAU)
                path = []
                for k in range(loops * 9 + 1):
                    t = k / (loops * 9)
                    angle = t * loops * TAU
                    x = u + length * t + .007 * math.sin(angle)
                    y = v0 + .009 * math.sin(angle + phase)
                    y += .005 * math.sin(angle * .5) + .003 * t
                    p = Vector(surface(x, y))
                    p.z += .0055
                    path.append(tuple(transform @ p))
                paths.append(path)
                u += length + rng.uniform(.018, .032)
        _strokes(name + " invented cursive ink", paths, .0026, ink)
    return obj


def _letter(name, loc, rotation, width, height, curl, paper, ink, seed):
    def surface(u, v):
        x, y = (u - .5) * width, (v - .5) * height
        rolled = max(0, (u + v - 1.40) / .60)
        z = curl * ((u - .35) ** 2 + .26 * (v - .4) ** 2)
        z += .065 * math.sin(u * math.pi) * math.sin(v * TAU + seed)
        z += .22 * rolled ** 3
        x -= .07 * rolled ** 2
        return x, y, z
    return _sheet(name, surface, paper, _transform(loc, rotation),
                  rows=11, ink=ink, seed=seed)


def _envelope(name, loc, rotation, scale, paper, lining):
    transform = _transform(loc, rotation)
    def world_points(points):
        return [tuple(transform @ Vector((x * scale, y * scale, z * scale)))
                for x, y, z in points]
    backing = [(-.60, -.37, 0), (.60, -.37, 0), (.60, .37, 0), (-.60, .37, 0)]
    obj = mesh(name + " stationery back", world_points(backing), [(0, 1, 2, 3)], paper)
    obj.modifiers.new("Folded stationery thickness", "SOLIDIFY").thickness = .004
    triangles = [
        [(-.60, -.37, .012), (-.60, .37, .012), (.06, -.04, .045)],
        [(.60, .37, .014), (.60, -.37, .014), (-.06, -.04, .045)],
        [(-.60, -.37, .02), (.60, -.37, .02), (0, .12, .06)],
    ]
    for i, triangle in enumerate(triangles):
        folded = mesh(name + f" overlap fold {i}", world_points(triangle), [(0, 1, 2)], paper)
        folded.modifiers.new("Fold thickness", "SOLIDIFY").thickness = .004
    flap = [(-.60, .37, .002), (.60, .37, .002),
            (.36, .66, .15), (0, .90, .33), (-.36, .66, .15)]
    mesh(name + " lifted open flap", world_points(flap), [(0, 1, 2, 3, 4)], paper)
    inner = [(-.52, .39, .012), (.52, .39, .012),
             (.30, .62, .16), (0, .80, .285), (-.30, .62, .16)]
    mesh(name + " warm inner lining", world_points(inner), [(0, 1, 2, 3, 4)], lining)


def _tell_me_everything():
    world("#17212B", .18)
    walnut = _wood("Dark figured walnut writing desk", "#070504", "#28180E", (2, 72, 6))
    edge = _wood("Desk crossgrain edges", "#070504", "#21130C", (30, 3, 9))
    paper = _paper_material("Luminous deckle ivory #E2D3B5", "#E2D3B5")
    bright_paper = _paper_material("Fresh folded cream stationery", "#F1E5CB")
    page_edge = material("Old book page edges", "#B8A68B", roughness=.85,
                         bump=.008, noise_scale=120, variation=.14)
    ink = material("Invented sepia handwriting", "#48382C", roughness=.85, variation=0)
    leather = material("Oxblood linen book binding", "#4B2527", roughness=.59,
                       bump=.009, noise_scale=120, variation=.20)
    brass = material("Brushed antique brass", "#B48A49", roughness=.28, metallic=.8,
                     bump=.008, noise_scale=60, variation=.10)
    burgundy = _silk("Long wine silk bookmark", "#6B2E3F")
    taupe = _silk("Warm taupe silk reverse", "#AC8A71")
    wax = material("Burgundy wax seal", "#71333B", roughness=.32,
                   bump=.015, noise_scale=18, variation=.17)

    cube("Single fine-veneered writing desktop", (0, .9, -.16),
         (9.8, 8, .32), walnut, bevel=.085)
    cube("Rounded front edge of the writing desk", (0, -3.08, -.24),
         (9.76, .19, .28), edge, bevel=.055)
    cube("Substantial walnut desk apron", (0, -3.015, -.65),
         (9.55, .23, .68), edge, bevel=.045)
    cube("Recessed desk drawer front", (0, -3.15, -.64),
         (3.70, .065, .49), walnut, bevel=.030)
    for x in (-.73, .73):
        sphere("Small antique brass drawer pull", (x, -3.22, -.61),
               (.055, .04, .055), brass, segments=20, rings=12)
    for x in (-4.25, 4.25):
        cube("Writing desk front leg", (x, -2.82, -1.98),
             (.26, .28, 2.95), edge, bevel=.038)
    floor = material("Unlit floor beneath the desk", "#080B0E", roughness=.93,
                     bump=.01, noise_scale=12, variation=.12)
    cube("Room floor beyond the physical desk", (0, 0, -3.51), (70, 70, .2), floor)
    blotter = material("Deep wine leather writing blotter", "#160D10", roughness=.73,
                       bump=.007, noise_scale=140, variation=.13)
    cube("Leather writing surface under the open book", (0, -.15, .028),
         (5.32, 4.23, .044), blotter, bevel=.060)
    backdrop = material("Warm shadowed study wall", "#171C20", roughness=.96,
                        bump=.06, noise_scale=6, variation=.28)
    cube("Far plaster wall with no visible plane edge", (0, 7.5, 5),
         (32, .24, 17), backdrop)
    for x in (-7, -3.5, 0, 3.5, 7):
        cube("Receding walnut wall pilaster", (x, 7.32, 3.3),
             (.085, .12, 6.1), edge, bevel=.020)
    for z in (1.3, 3.5):
        cube("Quiet horizontal library molding", (0, 7.28, z),
             (24, .18, .095), edge, bevel=.025)
    for z in (1.44, 2.95):
        cube("Distant shallow library shelf", (-4.6, 6.75, z),
             (3.5, 1.0, .11), walnut, bevel=.025)
    book_colors = ("#51413A", "#625144", "#3E4944", "#765742", "#514951")
    book_mats = [material(f"Distant library cloth {i}", color, roughness=.83,
                          bump=.014, noise_scale=90, variation=.13)
                 for i, color in enumerate(book_colors)]
    for row, shelf_z in enumerate((1.44, 2.95)):
        for i in range(11):
            width = .15 + .035 * (i % 3)
            height = .63 + .13 * ((i + row) % 4)
            cube("Small unlettered volume in distant study",
                 (-6.0 + i * .25, 6.62, shelf_z + .055 + height / 2),
                 (width, .46, height), book_mats[(i + row) % len(book_mats)],
                 bevel=.015, rotation=(0, -.05 if i % 5 == 0 else 0, 0))
    before_subject = set(bpy.context.scene.objects)

    book_y = -.55
    for side in (-1, 1):
        cube(f"Book {side} linen cover", (side * 1.06, book_y, .105),
             (2.12, 2.93, .115), leather, bevel=.052,
             rotation=(0, side * -.025, 0))
        cube(f"Book {side} dense page block", (side * 1.025, book_y, .242),
             (2.00, 2.78, .22), page_edge, bevel=.044)
        for leaf in range(27):
            z = .15 + leaf * .0072
            path = [(side * .04, book_y - 1.391, z + .006),
                    (side * .65, book_y - 1.401, z + .018),
                    (side * 1.4, book_y - 1.397, z + .011),
                    (side * 2.017, book_y - 1.385, z)]
            curve(f"Visible uneven book leaf edge {side} {leaf}", path,
                  .0029, paper, smooth=False)
        for layer in range(4):
            def book_surface(u, v, side=side, layer=layer):
                return (side * (.045 + u * 1.985),
                        book_y + (v - .5) * 2.79,
                        .365 + layer * .009 + .115 * math.sin(u * math.pi)
                        - .062 * math.exp(-u * 15)
                        + .025 * math.sin(v * math.pi) * u ** 3)
            _sheet(f"Open book sculpted top leaf {side} {layer}", book_surface,
                   paper, Matrix.Identity(4), rows=16 if layer == 3 else 0,
                   ink=ink, seed=505 + layer + side, columns=28, vertical=32)
        for y in (book_y - 1.32, book_y + 1.32):
            curve("Restrained gilt cover corner",
                  [(side * 1.80, y, .168), (side * 2.06, y, .168),
                   (side * 2.06, y + (-.18 if y > book_y else .18), .168)],
                  .011, brass, smooth=False)
    curve("Rounded cloth spine", [(0, book_y - 1.48, .17), (0, book_y, .11),
                                  (0, book_y + 1.48, .17)], .075, leather)
    curve("Deep open-book gutter", [(0, book_y - 1.38, .334), (0, book_y, .308),
                                   (0, book_y + 1.38, .334)], .014, leather)

    poses = [
        ((.52, -.12, .89), (.18, -.40, -.28), 1.22, 1.48, .65),
        ((1.17, .10, 1.56), (.83, -.32, -.44), 1.10, 1.33, .56),
        ((1.20, .57, 2.32), (1.01, .24, -.10), 1.13, 1.43, .73),
        ((.65, .87, 3.12), (.86, .22, .49), 1.03, 1.35, .65),
        ((-.28, .94, 3.73), (1.17, -.24, .40), 1.05, 1.30, .63),
        ((-1.38, .67, 3.62), (.74, -.52, -.42), .95, 1.20, .56),
        ((-1.99, .21, 2.98), (.96, .38, -.81), .88, 1.15, .55),
        ((-.82, 1.36, 2.18), (.62, -.64, -.38), .88, 1.18, .72),
    ]
    for i, (loc, rotation, width, height, curl_amount) in enumerate(poses):
        _letter(f"Rising handwritten letter {i + 1}", loc, rotation, width, height,
                curl_amount, bright_paper if i % 3 == 0 else paper, ink, 520 + i)
    _envelope("Floating open envelope on outer spiral", (-2.09, .05, 1.86),
              (.83, -.26, -.42), .75, bright_paper, page_edge)
    _envelope("Small open envelope near high paper", (-.55, 1.48, 4.40),
              (1.15, .12, .70), .52, paper, page_edge)
    _envelope("Opened correspondence beside the book", (2.57, .37, .06),
              (.04, -.03, -.26), .95, bright_paper, page_edge)

    silk_path = []
    for i in range(100):
        t = i / 99
        angle = -.80 + t * 6.9
        radius = .60 + 1.00 * math.sin(t * math.pi * .80)
        silk_path.append((radius * math.cos(angle) - .18,
                          .35 + radius * .53 * math.sin(angle),
                          .41 + 3.53 * t + .12 * math.sin(t * 11)))
    ribbon("Continuous burgundy silk through the correspondence", silk_path,
           .12, burgundy, twist=1.55)
    ribbon("Taupe bookmark resting across lower pages",
           [(-.13, .56, .425), (-.19, -.05, .48), (-.36, -.73, .51),
            (-.71, -1.45, .43), (-.92, -2.05, .12), (-1.02, -2.60, .07)],
           .15, taupe, twist=.21)

    cylinder("Uneven round wax seal on desktop", (2.50, -.72, .07),
             .19, .07, wax, vertices=64, bevel=.025)
    torus("Pressed wax seal perimeter", (2.50, -.72, .113), .126, .014, wax)
    petals = []
    for k in range(90):
        angle = TAU * k / 89
        r = .070 + .018 * math.cos(angle * 6)
        petals.append((2.50 + r * math.cos(angle), -.72 + r * math.sin(angle), .113))
    curve("Original abstract rosette wax impression", petals, .007, wax, cyclic=True)
    nib_start, nib_end = Vector((2.03, -1.53, .12)), Vector((2.92, -1.14, .12))
    rod("Dark fountain pen barrel", nib_start, nib_end, .048, leather, vertices=24)
    direction = (nib_end - nib_start).normalized()
    rod("Brass pen grip", nib_end, nib_end + direction * .21, .043, brass, vertices=24)
    side = Vector((-direction.y, direction.x, 0)) * .050
    root = nib_end + direction * .21
    tip = root + direction * .25
    mesh("Sculpted fountain pen nib",
         [tuple(root - side), tuple(root + side), tuple(tip),
          tuple(root + direction * .08 + Vector((0, 0, .034)))],
         [(0, 1, 3), (1, 2, 3), (2, 0, 3), (2, 1, 0)], brass, smooth=True)
    curve("Fine split in fountain nib", [tuple(root + Vector((0, 0, .035))),
                                       tuple(tip + Vector((0, 0, .006)))], .003, ink)
    rod("Fine brass pen clip", nib_start + Vector((0, 0, .049)),
        nib_start + direction * .30 + Vector((0, 0, .053)), .010, brass)
    subject = set(bpy.context.scene.objects) - before_subject

    window_glow = material("Soft amber beyond the study window", "#594529",
                           roughness=.8, emission="#D7B279", strength=.065, variation=.23)
    cube("Inset window light behind the real mullions", (-5.35, 1.2, 4.3),
         (.055, 3.7, 3.08), window_glow, bevel=.005)
    for z in (2.8, 4.3, 5.8):
        cube("Off-frame window horizontal mullion", (-4.35, 1.2, z),
             (.09, 3.7, .075), edge, bevel=.013)
    for y in (-.65, 1.2, 3.05):
        cube("Off-frame window vertical mullion", (-4.35, y, 4.3),
             (.09, .075, 3.08), edge, bevel=.013)
    area("Amber window key across paper fibers", (-4.9, 1.8, 5.0), (0, -.2, 1.7),
         power=1400, color="#FFD6A0", size=1.6, size_y=2.4)
    area("Soft page-face fill", (2.0, -4.5, 5.5), (0, .2, 1.8),
         power=95, color="#C5D6E7", size=3.0)
    area("Restrained warm pool on the distant library", (-3, 3.5, 5.8), (-4.2, 7, 3),
         power=80, color="#DFC8A4", size=2.5)
    area("Honey thin-edge backlight", (-.5, 3.3, 5.9), (-.4, .4, 2.5),
         power=850, color="#FFD696", size=1.7)
    spot("Visible diagonal amber window shaft", (-5.2, 2.6, 6.7), (1.5, -1.7, .3),
         power=2100, color="#FFD092", angle=.42, blend=.30)
    haze("Fine study dust air", (0, .5, 3), (17, 17, 10),
         density=.0024, color="#D8BE94")
    dust = material("Only lit airborne dust", "#DBC6A0", roughness=.7,
                    emission="#C8A86B", strength=.10, variation=0)
    particles("Window-shaft dust motes", 170, ((-3, 1.9), (-.7, 2.1), (.7, 5.0)),
              dust, radius=.008, seed=505)
    scene_camera = camera((5, -8, 6), (-.02, .22, 1.93), lens=48, fstop=7.5)
    _reserve_title(scene_camera, subject)
    return {
        "concept": "An open clothbound book releases a curling ivory conversation into amber windowlight.",
        "alt": "An open, handwritten book on a walnut desk sends curved letters and open envelopes into a luminous spiral, threaded with burgundy silk; a wax seal and brass fountain pen rest beside it. No people.",
        "title_position": "bottom",
        "title_color": "#E2D3B5",
        "exposure": -.55,
    }


def _catmull(points, samples=12, closed=False):
    points = [Vector(p) for p in points]
    result = []
    count = len(points) if closed else len(points) - 1
    for i in range(count):
        p0 = points[(i - 1) % len(points)] if closed else points[max(0, i - 1)]
        p1 = points[i]
        p2 = points[(i + 1) % len(points)]
        p3 = points[(i + 2) % len(points)] if closed else points[min(len(points) - 1, i + 2)]
        for j in range(samples):
            t = j / samples
            value = .5 * (2 * p1 + (-p0 + p2) * t
                          + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                          + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t)
            result.append(value)
    if not closed:
        result.append(points[-1])
    return result


def _resample(points, count):
    distances = [0.0]
    for a, b in zip(points, points[1:]):
        distances.append(distances[-1] + (b - a).length)
    if distances[-1] <= 0:
        raise ValueError("A stair path must have positive length")
    result, index = [], 0
    for i in range(count):
        distance = distances[-1] * i / (count - 1)
        while index < len(points) - 2 and distances[index + 1] < distance:
            index += 1
        length = distances[index + 1] - distances[index]
        result.append(points[index].lerp(points[index + 1], (distance - distances[index]) / length))
    return result


def _sky(top, horizon, strength):
    world(horizon, strength)
    nodes, links = bpy.context.scene.world.node_tree.nodes, bpy.context.scene.world.node_tree.links
    coordinates = nodes.new("ShaderNodeTexCoord")
    separate = nodes.new("ShaderNodeSeparateXYZ")
    links.new(coordinates.outputs["Normal"], separate.inputs[0])
    remap = nodes.new("ShaderNodeMapRange")
    remap.inputs["From Min"].default_value = -.12
    remap.inputs["From Max"].default_value = .75
    links.new(separate.outputs["Z"], remap.inputs["Value"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = rgba(horizon)
    ramp.color_ramp.elements[1].color = rgba(top)
    links.new(remap.outputs["Result"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], nodes.get("Background").inputs["Color"])


def _cloud_material(name, color, density):
    if not 0 < density <= .40:
        raise ValueError("Cloud peak density must be greater than zero and at most .40")
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    volume = nodes.new("ShaderNodeVolumePrincipled")
    volume.inputs["Color"].default_value = rgba(color)
    volume.inputs["Anisotropy"].default_value = .42
    volume.inputs["Emission Color"].default_value = rgba("#9BBED7")
    coordinates = nodes.new("ShaderNodeTexCoord")
    subtract = nodes.new("ShaderNodeVectorMath")
    subtract.operation = "SUBTRACT"
    subtract.inputs[1].default_value = (.5, .5, .5)
    links.new(coordinates.outputs["Generated"], subtract.inputs[0])
    absolute = nodes.new("ShaderNodeVectorMath")
    absolute.operation = "ABSOLUTE"
    links.new(subtract.outputs["Vector"], absolute.inputs[0])
    axes = nodes.new("ShaderNodeSeparateXYZ")
    links.new(absolute.outputs["Vector"], axes.inputs[0])
    edge_xy = nodes.new("ShaderNodeMath")
    edge_xy.operation = "MAXIMUM"
    links.new(axes.outputs["X"], edge_xy.inputs[0])
    links.new(axes.outputs["Y"], edge_xy.inputs[1])
    edge_xyz = nodes.new("ShaderNodeMath")
    edge_xyz.operation = "MAXIMUM"
    links.new(edge_xy.outputs[0], edge_xyz.inputs[0])
    links.new(axes.outputs["Z"], edge_xyz.inputs[1])
    falloff = nodes.new("ShaderNodeMapRange")
    falloff.interpolation_type = "SMOOTHERSTEP"
    falloff.inputs["From Min"].default_value = .32
    falloff.inputs["From Max"].default_value = .50
    falloff.inputs["To Min"].default_value = 1
    falloff.inputs["To Max"].default_value = 0
    falloff.clamp = True
    links.new(edge_xyz.outputs[0], falloff.inputs["Value"])
    core_noise = nodes.new("ShaderNodeTexNoise")
    core_noise.inputs["Scale"].default_value = 4.8
    core_noise.inputs["Detail"].default_value = 4
    core_noise.inputs["Roughness"].default_value = .72
    links.new(coordinates.outputs["Generated"], core_noise.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    ramp.color_ramp.elements[0].position = .23
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = .80
    ramp.color_ramp.elements[1].color = (density, density, density, 1)
    thin = ramp.color_ramp.elements.new(.43)
    thin.color = (density * .13, density * .13, density * .13, 1)
    core = ramp.color_ramp.elements.new(.61)
    core.color = (density * .72, density * .72, density * .72, 1)
    links.new(core_noise.outputs["Fac"], ramp.inputs["Fac"])
    fine_noise = nodes.new("ShaderNodeTexNoise")
    fine_noise.inputs["Scale"].default_value = 19
    fine_noise.inputs["Detail"].default_value = 2
    fine_noise.inputs["Roughness"].default_value = .65
    links.new(coordinates.outputs["Generated"], fine_noise.inputs["Vector"])
    fine_range = nodes.new("ShaderNodeMapRange")
    fine_range.inputs["From Min"].default_value = .1
    fine_range.inputs["From Max"].default_value = .9
    fine_range.inputs["To Min"].default_value = .62
    fine_range.inputs["To Max"].default_value = 1
    fine_range.clamp = True
    links.new(fine_noise.outputs["Fac"], fine_range.inputs["Value"])
    irregular = nodes.new("ShaderNodeMath")
    irregular.operation = "MULTIPLY"
    links.new(ramp.outputs["Color"], irregular.inputs[0])
    links.new(fine_range.outputs["Result"], irregular.inputs[1])
    multiply = nodes.new("ShaderNodeMath")
    multiply.operation = "MULTIPLY"
    links.new(irregular.outputs[0], multiply.inputs[0])
    links.new(falloff.outputs["Result"], multiply.inputs[1])
    links.new(multiply.outputs[0], volume.inputs["Density"])
    indirect = nodes.new("ShaderNodeMath")
    indirect.operation = "MULTIPLY"
    indirect.inputs[1].default_value = .025
    links.new(multiply.outputs[0], indirect.inputs[0])
    links.new(indirect.outputs[0], volume.inputs["Emission Strength"])
    links.new(volume.outputs["Volume"], output.inputs["Volume"])
    return mat


def _cloud_bank_material(name, color, density):
    return _cloud_material(name, color, density)


def _sculpt_cloud_bank(name, center, radii, mat, seed):
    rng = random.Random(seed)
    data = bpy.data.metaballs.new(name)
    data.resolution = .24
    data.render_resolution = .20
    data.threshold = .68
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    lobes = [(-3.4, 0, -.2, 1.8), (-1.7, -.22, .34, 2.0),
             (.1, .2, .08, 2.4), (2.0, .18, .28, 2.1),
             (3.5, .1, -.30, 1.65), (-1.45, .15, 1.05, 1.3),
             (.90, .05, 1.18, 1.45), (2.48, -.28, .93, 1.05)]
    for x, y, z, radius in lobes:
        element = data.elements.new()
        element.co = (x + rng.uniform(-.16, .16), y + rng.uniform(-.15, .15),
                      z + rng.uniform(-.12, .12))
        element.radius = radius * rng.uniform(.94, 1.06)
        element.stiffness = 2
    for selected in bpy.context.selected_objects:
        selected.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.object
    obj.name = name
    offset = Vector((seed * .271, .83, 2.19))
    for vertex in obj.data.vertices:
        p = vertex.co.copy()
        irregularity = .09 * noise.fractal(p * 3.8 + offset, 1, 2, 3)
        irregularity += .025 * noise.noise(p * 12.5 + offset)
        vertex.co += vertex.normal * irregularity
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    obj.data.update()
    obj.location = center
    obj.scale = (radii[0] / 4.8, radii[1] / 1.8, radii[2] / 2.2)
    return assign(obj, mat)


def _sun(name, loc, target, energy, color, angle=.07):
    data = bpy.data.lights.new(name, "SUN")
    data.energy, data.color, data.angle = energy, rgba(color)[:3], angle
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


def _cloud_sea(name, color, seed, top=0, spread=24, abyss=False):
    shadow = _cloud_bank_material(name + " blue-grey scattering swells", "#B3C6D5", .24)
    middle = _cloud_bank_material(name + " irregular misty cloud cores", color, .30)
    distant = _cloud_bank_material(name + " translucent silver cloud crests", "#D2DEE5", .21)
    banks = [
        (-11, -6, -3.2, 8.0, 5.4, 3.4, shadow),
        (3, -7, -4.0, 8.2, 5.7, 3.4, shadow),
        (13, -4, -3.0, 7.8, 5.4, 3.3, shadow),
        (-9, 1.5, -2.5, 7.5, 5.0, 3.3, middle),
        (0, 2.0, -6.3 if abyss else -2.7, 7.0, 5.0, 3.1, middle),
        (9, 3.2, -2.2, 7.6, 5.2, 3.4, middle),
        (-14, 10, -1.5, 8.0, 5.3, 3.2, distant),
        (-1, 12, -1.2, 8.0, 6.0, 3.0, distant),
        (12, 13, -.8, 8.4, 6.0, 3.2, distant),
    ]
    for i, (x, y, z, rx, ry, rz, mat) in enumerate(banks):
        _sculpt_cloud_bank(name + f" joined turbulent bank {i}", (x, y, top + z),
                          (rx, ry, rz), mat, seed + i)
    vapor = _cloud_material(name + " sparse translucent crest wisps", color, .12)
    for i, (x, y) in enumerate(((-8, 2), (5, 5), (-2, 12))):
        sphere(name + f" translucent wisp over a vapor bank {i}", (x, y, top - .65),
               (5.3, 3.0, .65), vapor, segments=20, rings=12)
    haze(name + " continuous low silver stratus", (0, 15, top - 2.4),
         (spread * 6, spread * 6, 4.8), density=.012, color="#B4C8D7")
    haze(name + " continuous lower abyss perspective", (0, spread * .35, top - 6),
         (spread * 6, spread * 6, 8), density=.022, color="#9CB7CC")


def _distant_cloudscape(name, color, seed, warm):
    cloud = _cloud_bank_material(name + " translucent horizon cloud terraces", color, .13)
    for layer, y in enumerate((27, 45, 68)):
        for i in range(3):
            _sculpt_cloud_bank(name + f" sculpted horizon {layer} {i}",
                              (-34 + i * 24, y, .5 + layer * 3.0),
                              (15.5, 7.0, 4.1 - layer * .45),
                              cloud, seed + layer * 7 + i)
    haze(name + " low continuous distant cloud bed", (-8, 46, 1.2),
         (155, 95, 9), density=.0035, color="#B9CBD7")
    area(name + " grazing light along distant cloud crests", (-26, 29, 18),
         (-12, 45, 4), power=4200, color=warm, size=9)


def _arch_support(name, center, normal, tangent, top, stone):
    normal, tangent = Vector(normal), Vector(tangent)
    center = Vector((center.x, center.y, 0))
    outer, inner = .88, .56
    spring = top - outer
    bottom = -7.0
    verts, faces = [], []
    segments = 24
    for depth in (-.31, .31):
        for i in range(segments + 1):
            angle = math.pi * i / segments
            for radius in (inner, outer):
                p = center + normal * (math.cos(angle) * radius) + tangent * depth
                p.z = spring + math.sin(angle) * radius
                verts.append(tuple(p))
    offset = (segments + 1) * 2
    for i in range(segments):
        a, b = 2 * i, 2 * i + 2
        faces.extend([(a, b, b + 1, a + 1),
                      (a + offset + 1, b + offset + 1, b + offset, a + offset),
                      (a, a + offset, b + offset, b),
                      (a + 1, b + 1, b + offset + 1, a + offset + 1)])
    faces.extend([(0, 1, offset + 1, offset),
                  (2 * segments, 2 * segments + offset, 2 * segments + offset + 1,
                   2 * segments + 1)])
    _bevel(mesh(name + " curved stone archivolt", verts, faces, stone), .035)
    rotation = math.atan2(tangent.y, tangent.x)
    for side in (-1, 1):
        position = center + normal * (side * (outer + inner) / 2)
        position.z = (spring + bottom) / 2
        cube(name + f" continuous pier {side}", position,
             (.62, outer - inner, spring - bottom), stone, bevel=.045,
             rotation=(0, 0, rotation))


def _staircase(name, controls, steps, width, base, height, stone, tread, brass):
    path = _resample(_catmull([(x, y, 0) for x, y in controls], samples=24), steps + 1)
    normals, tangents = [], []
    for i in range(len(path)):
        tangent = path[min(i + 1, steps)] - path[max(i - 1, 0)]
        tangent.normalize()
        tangents.append(tangent)
        normals.append(Vector((-tangent.y, tangent.x, 0)))
    rise = height / steps
    for i in range(steps):
        p0, p1 = path[i], path[i + 1]
        a, b = p0 - normals[i] * width / 2, p0 + normals[i] * width / 2
        c, d = p1 + normals[i + 1] * width / 2, p1 - normals[i + 1] * width / 2
        z = base + (i + 1) * rise
        verts = [(p.x, p.y, z) for p in (a, b, c, d)]
        verts += [(p.x, p.y, z - .60 - (rise if j < 2 else 0))
                  for j, p in enumerate((a, b, c, d))]
        obj = mesh(name + f" full-riser stone tread {i:02}", verts,
                   [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
                    (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], stone)
        obj.data.materials.append(tread)
        obj.data.polygons[0].material_index = 1
        _bevel(obj, .027, 3)
        rod(name + f" narrow brass tread nosing {i:02}",
            (a.x, a.y, z + .018), (b.x, b.y, z + .018), .009, brass)
    for side in (-1, 1):
        handrail, lower_rail = [], []
        for i, p in enumerate(path):
            p = p + normals[i] * (side * (width / 2 - .045))
            z = base + (i + .5) * rise
            handrail.append((p.x, p.y, z + .78))
            lower_rail.append((p.x, p.y, z + .12))
            if i % 3 == 0 or i == steps:
                rod(name + f" brass baluster {side} {i}", (p.x, p.y, z),
                    (p.x, p.y, z + .78), .017, brass)
                sphere(name + " small rail collar", (p.x, p.y, z + .69),
                       .026, brass, segments=12, rings=8)
        curve(name + f" continuous curved brass handrail {side}", handrail,
              .032, brass, smooth=False)
        curve(name + f" continuous lower brass rail {side}", lower_rail,
              .012, brass, smooth=False)
    for i in (12, 26, 40):
        _arch_support(name + f" sculpted transverse arch {i}", path[i],
                      normals[i], tangents[i], base + i * rise - .61, stone)
    return path[-1], tangents[-1], normals[-1]


def _this_is_getting_serious():
    _sky("#1D354D", "#647B8D", .22)
    stone = material("Deep blue-grey weathered cast stone", "#3D566C",
                     roughness=.82, bump=.075, noise_scale=5.7, variation=.24)
    tread = material("Cool worn limestone tread faces #8094A4", "#8094A4", roughness=.87,
                     bump=.035, noise_scale=24, variation=.17)
    brass = material("Subdued aged brass railings", "#9C855B",
                     roughness=.35, metallic=.78, bump=.012, noise_scale=40, variation=.16)
    before_subject = set(bpy.context.scene.objects)
    left = [(-6.4, -3.9), (-7.5, -.8), (-6.5, 3.4), (-4.1, 4.9),
            (-2.35, 3.3), (-3.05, 1.0), (-1.68, .47), (-.64, .62)]
    right = [(7.2, 5.9), (8.1, 2.7), (7.0, -.7), (4.8, -2.1),
             (2.7, -1.35), (3.0, .80), (1.62, .72), (.64, .62)]
    _staircase("Near sweeping ascent", left, 57, 1.48, .10, 7.9, stone, tread, brass)
    _staircase("Distant answering ascent", right, 61, 1.38, -.25, 8.25, stone, tread, brass)
    for side in (-1, 1):
        cube(f"Separate final landing {side}", (side * .47, .62, 7.79),
             (.46, 1.48, .43), stone, bevel=.045)
        cube(f"Brass edge at the withheld connection {side}", (side * .242, .62, 8.015),
             (.028, 1.49, .035), brass, bevel=.008)
        for y in (-.04, 1.28):
            rod("Short landing end baluster", (side * .62, y, 8.01),
                (side * .62, y, 8.78), .019, brass)
            rod("Landing edge handrail", (side * .64, y, 8.78),
                (side * .25, y, 8.78), .030, brass)
    lantern = material("One warm lantern glass", "#FAD69B", roughness=.22,
                       emission="#FFD397", strength=2.1, variation=0)
    cylinder("Tiny brass lantern base", (.49, 1.10, 8.08), .105, .12, brass)
    cylinder("Tiny amber light at the future landing", (.49, 1.10, 8.26),
             .067, .27, lantern, vertices=24, bevel=.01)
    cylinder("Lantern rain cap", (.49, 1.10, 8.42), .11, .035, brass)
    for angle in (0, math.pi / 2, math.pi, math.pi * 1.5):
        x, y = .49 + .077 * math.cos(angle), 1.10 + .077 * math.sin(angle)
        rod("Lantern cage", (x, y, 8.14), (x, y, 8.4), .008, brass)
    point("Small hopeful pool at the gap", (.49, 1.10, 8.30),
          power=25, color="#FFD398", radius=.20)
    subject = set(bpy.context.scene.objects) - before_subject
    _cloud_sea("Blue-grey ocean of clouds", "#B4C7D6", 606, top=.20, spread=26)
    _distant_cloudscape("Layered steel-blue dawn storm", "#C1D1DC", 616, "#E1CEAE")
    haze("Thin steel-blue altitude haze", (0, 4, 7), (75, 80, 28),
         density=.0012, color="#8094A4")
    area("Broad steel-blue skylight", (4, -3, 20), (0, 0, 3),
         power=2400, color="#9EBEDA", size=12)
    area("Warm dawn carving the worn treads", (-12, 3, 16), (0, 1, 4),
         power=5600, color="#F7D7A5", size=4)
    area("Cool reflected cloud fill", (4, -14, 9), (0, 1, 3.8),
         power=900, color="#8FABCC", size=8)
    _sun("Long dawn shadows over the cloud architecture", (-14, 9, 16), (0, 0, 1),
         energy=1.85, color="#FFE2B6", angle=.055)
    spot("A quiet diagonal shaft of dawn", (-13, 5, 19), (1, -.5, 4),
         power=8500, color="#F9D19D", angle=.34, blend=.40)
    scene_camera = camera((12, -19, 9.8), (0, 1, 5.9), lens=48)
    _reserve_title(scene_camera, subject, opaque_cloud_level=-.25)
    return {
        "concept": "Two monumental winding stairways rise out of steel-blue clouds and stop one breath apart.",
        "alt": "Twin curved, weathered stone staircases climb above dense blue-grey cloud, with full risers, arched piers and slender brass railings. Their brass-edged top landings almost meet around a small gap and one amber lantern. No people.",
        "title_position": "bottom",
        "title_color": "#E5E6E1",
        "exposure": -.30,
    }


def _extrude_outline(name, outline, bottom, top, mat, transform=None, bevel=.025):
    vertices = [(p[0], p[1], z) for z in (bottom, top) for p in outline]
    if transform is not None:
        vertices = [tuple(transform @ Vector(p)) for p in vertices]
    count = len(outline)
    faces = [tuple(reversed(range(count))), tuple(range(count, count * 2))]
    faces += [(i, (i + 1) % count, (i + 1) % count + count, i + count)
              for i in range(count)]
    return _bevel(mesh(name, vertices, faces, mat), bevel)


def _piano_rim(outline, wood, brass):
    inner = [(p[0] * .94, .85 + (p[1] - .85) * .948) for p in outline]
    count = len(outline)
    verts = []
    for z, ring in ((.57, outline), (1.08, outline), (1.08, inner), (.68, inner)):
        verts.extend([(p[0], p[1], z) for p in ring])
    faces = []
    for i in range(count):
        j = (i + 1) % count
        faces.extend([(i, j, j + count, i + count),
                      (i + count, j + count, j + 2 * count, i + 2 * count),
                      (i + 2 * count, j + 2 * count, j + 3 * count, i + 3 * count),
                      (i + 3 * count, j + 3 * count, j, i)])
    _bevel(mesh("Continuous bent black-walnut grand-piano rim", verts, faces, wood), .027)
    curve("Fine brass line following the grand silhouette",
          [(p[0], p[1], 1.081) for p in outline], .012, brass, cyclic=True, smooth=False)
    curve("Lower cabinet polished beading",
          [(p[0], p[1], .60) for p in outline], .033, wood, cyclic=True, smooth=False)
    return inner


def _lathe(name, center, profile, mat):
    verts, faces = [], []
    segments = 32
    if profile[0][0] > profile[-1][0]:
        profile = list(reversed(profile))
    for z, radius in profile:
        for i in range(segments):
            angle = TAU * i / segments
            verts.append((center[0] + radius * math.cos(angle),
                          center[1] + radius * math.sin(angle), z))
    for j in range(len(profile) - 1):
        for i in range(segments):
            a, b = j * segments + i, j * segments + (i + 1) % segments
            faces.append((a, b, b + segments, a + segments))
    faces.extend([tuple(reversed(range(segments))),
                  tuple(range((len(profile) - 1) * segments, len(profile) * segments))])
    return mesh(name, verts, faces, mat, smooth=True)


def _tail_y(outline, x):
    intersections = []
    for a, b in zip(outline, outline[1:] + outline[:1]):
        if (a[0] <= x < b[0]) or (b[0] <= x < a[0]):
            t = (x - a[0]) / (b[0] - a[0])
            intersections.append(a[1] + t * (b[1] - a[1]))
    if len(intersections) < 2:
        raise ValueError(f"String x={x} is outside the piano soundboard")
    return max(intersections)


def _build_grand_piano():
    before = set(bpy.context.scene.objects)
    walnut = _wood("Deep lacquered black walnut grand piano", "#050608", "#21170E",
                   (5, 60, 3), polished=True)
    underside = _wood("Lid underside dark walnut veneer", "#160D08", "#513522",
                      (4, 70, 3), polished=True)
    spruce = _wood("Shadowed interior spruce soundboard", "#2D2013", "#6F4F2F",
                   (95, 2, 3), polished=False)
    gold = material("Piano cast brass plate and hardware", "#B8873E", roughness=.26,
                    metallic=.80, bump=.008, noise_scale=60, variation=.11)
    strings = material("Copper-wound piano strings", "#D4AA69", roughness=.22,
                       metallic=.85, variation=.05)
    ivory = material("Warm ivory-colored piano keys", "#F1E8D4", roughness=.26,
                     bump=.001, noise_scale=120, variation=.025)
    ebony = material("Polished ebony accidentals", "#100E0C", roughness=.22,
                     bump=.002, noise_scale=90, variation=.08)
    felt = material("Deep wine key felt", "#682D32", roughness=.98,
                    bump=.009, noise_scale=150, variation=.12)
    outline = [tuple(p[:2]) for p in _catmull([
        (-1.74, -1.00, 0), (-.65, -1.00, 0), (.55, -1.00, 0), (1.73, -1.00, 0),
        (1.79, -.54, 0), (1.72, .02, 0), (1.44, .52, 0), (1.01, .84, 0),
        (.77, 1.26, 0), (.70, 1.82, 0), (.47, 2.36, 0), (-.02, 2.79, 0),
        (-.71, 2.98, 0), (-1.25, 2.89, 0), (-1.64, 2.48, 0),
        (-1.79, 1.89, 0), (-1.80, .84, 0), (-1.80, -.18, 0),
    ], samples=7, closed=True)]
    inner = _piano_rim(outline, walnut, gold)
    _extrude_outline("Curved spruce soundboard inside the open rim", inner,
                     .635, .711, spruce, bevel=.012)
    _extrude_outline("Sculpted lower piano case", outline, .52, .59, walnut)
    for x in (-1.32, -.77, -.20, .42, .93):
        end_y = _tail_y(inner, x) - .18
        rod("Gold cast plate longitudinal brace", (x, -.70, .78),
            (x, end_y, .78), .042, gold, vertices=16)
    curve("Curving bass bridge", [(-1.46, 2.35, .79), (-.90, 2.45, .79),
                                  (-.20, 2.19, .79), (.46, 1.57, .79),
                                  (1.04, .53, .79)], .044, spruce)
    curve("Gold plate curved crossmember", [(-1.57, .36, .80), (-.65, .17, .80),
                                           (.28, .17, .80), (1.38, .32, .80)], .040, gold)
    string_paths = []
    for i in range(48):
        x = -1.51 + i * 2.94 / 47
        end_y = _tail_y(inner, x) - .17
        for offset in (-.009, .009):
            string_paths.append([(x + offset, -.68, .845), (x + offset, end_y, .845)])
        cylinder("Individual brass tuning pin", (x, -.71, .85), .014, .058,
                 gold, vertices=10, bevel=.003)
        sphere("String hitch pin at curved tail", (x, end_y, .85), .013,
               gold, segments=10, rings=6)
    _strokes("Ninety-six actual taut interior strings", string_paths, .0037, strings)
    for x, y, radius in ((-1.14, 1.78, .18), (-.35, 1.66, .135), (.77, .61, .10)):
        cylinder("Inset soundboard medallion shadow", (x, y, .716),
                 radius, .009, walnut, vertices=48, bevel=0)
        torus("Small brass soundboard medallion ring", (x, y, .731),
              radius * .87, .012, gold)

    cube("Projecting piano keybed", (0, -1.37, .63), (3.72, .96, .17), walnut, bevel=.043)
    cube("Dark key recess", (0, -1.42, .743), (3.39, .69, .072), ebony, bevel=.007)
    span, white_count = 3.30, 0
    white_width = span / 52
    for midi in range(21, 109):
        if midi % 12 in (0, 2, 4, 5, 7, 9, 11):
            x = -span / 2 + (white_count + .5) * white_width
            cube(f"Piano natural key MIDI {midi}", (x, -1.445, .794),
                 (white_width - .003, .645, .075), ivory, bevel=.004)
            white_count += 1
        else:
            x = -span / 2 + white_count * white_width
            cube(f"Piano raised black key MIDI {midi}", (x, -1.265, .863),
                 (white_width * .60, .346, .084), ebony, bevel=.006)
    if white_count != 52:
        raise AssertionError("An 88-key grand must have exactly 52 natural keys")
    cube("Wine felt behind all eighty-eight keys", (0, -1.11, .835),
         (3.33, .034, .036), felt, bevel=.005)
    cube("Graceful walnut fallboard", (0, -1.015, .991), (3.45, .12, .29), walnut, bevel=.047)
    cube("Walnut key slip", (0, -1.805, .758), (3.73, .10, .17), walnut, bevel=.035)
    for x in (-1.78, 1.78):
        cube("Rounded solid walnut keyboard cheek", (x, -1.39, .85),
             (.19, .84, .28), walnut, bevel=.070)
    curve("Restrained brass fallboard inlay", [(-.20, -1.082, 1.00), (0, -1.086, 1.022),
                                             (.20, -1.082, 1.00)], .007, gold)

    lid_angle = math.radians(-57)
    hinge = Vector((-1.80, 0, 1.145))
    lid_transform = Matrix.Translation(hinge) @ Euler((0, lid_angle, 0)).to_matrix().to_4x4()
    lid_transform @= Matrix.Translation(Vector((1.80, 0, 0)))
    _extrude_outline("Raised grand lid with genuine curved silhouette",
                     outline, .018, .115, walnut, transform=lid_transform, bevel=.036)
    _extrude_outline("Glowing walnut veneer under the raised lid",
                     inner, .003, .022, underside, transform=lid_transform, bevel=.018)
    lid_edge = [tuple(lid_transform @ Vector((p[0], p[1], .013))) for p in outline]
    curve("Fine gold edging on raised curved lid", lid_edge, .011, gold,
          cyclic=True, smooth=False)
    for y in (-.35, .80, 2.10):
        rod("Brass lid hinge", (-1.80, y - .16, 1.145), (-1.80, y + .16, 1.145),
            .037, gold, vertices=20)
    lid_prop_end = lid_transform @ Vector((1.15, -.05, .004))
    rod("Walnut full-length lid prop", (1.27, -.05, 1.06), lid_prop_end,
        .042, walnut, vertices=20)
    sphere("Brass lid prop socket", (1.27, -.05, 1.06), .068, gold, segments=20, rings=12)

    def desk_point(x, z):
        return x, -.56 + (z - 1.18) * .30, z
    for z in (1.18, 1.81):
        rod("Music desk polished horizontal frame", desk_point(-1.03, z),
            desk_point(1.03, z), .035, walnut)
    for x in (-1.03, 1.03):
        rod("Music desk upright frame", desk_point(x, 1.18), desk_point(x, 1.81),
            .034, walnut)
    for x in (-.70, -.23, .23, .70):
        diamond = [desk_point(x, 1.25), desk_point(x + .17, 1.49),
                   desk_point(x, 1.74), desk_point(x - .17, 1.49)]
        curve("Pierced geometric walnut music-desk fretwork", diamond,
              .019, walnut, cyclic=True, smooth=False)
    cube("Music desk narrow resting ledge", (0, -.61, 1.17),
         (2.14, .19, .065), walnut, bevel=.023)
    for x in (-.85, .85):
        rod("Music desk foot", (x, -.50, 1.02), (x, -.55, 1.19), .029, gold)

    profile = [(.60, .16), (.42, .18), (.32, .14), (.18, .13),
               (-.18, .10), (-.68, .072), (-1.19, .065), (-1.32, .105)]
    for index, center in enumerate(((-1.49, -1.30), (1.49, -1.30), (-.94, 2.36))):
        _lathe(f"Grand piano turned walnut leg {index + 1}", center, profile, walnut)
        cylinder("Brass leg collar", (center[0], center[1], .30), .148, .065, gold)
        cylinder("Brass caster socket", (center[0], center[1], -1.32), .108, .10, gold)
        torus("Suspended brass caster wheel", (center[0], center[1], -1.45),
              .105, .034, gold, rotation=(math.pi / 2, 0, 0))
    for x in (-.19, .19):
        curve("Curved walnut pedal lyre support",
              [(x, -.99, .55), (x * .80, -1.00, -.12), (x * 1.3, -1.08, -.85),
               (x * 1.8, -1.07, -1.20)], .034, walnut)
    curve("Pedal lyre curved crossbar", [(-.36, -1.07, -1.20), (0, -1.13, -1.25),
                                        (.36, -1.07, -1.20)], .052, walnut)
    for x in (-.20, 0, .20):
        rod("Brass pedal action rod", (x, -1.06, .48), (x, -1.09, -1.22), .010, gold)
        sphere("One of three gold piano pedals", (x, -1.25, -1.24),
               (.064, .22, .032), gold, segments=24, rings=12)

    root = bpy.data.objects.new("Complete gently floating grand piano", None)
    bpy.context.collection.objects.link(root)
    for obj in set(bpy.context.scene.objects) - before - {root}:
        obj.parent = root
    root.location = (0, .15, 4.48)
    root.rotation_euler = (math.radians(-8), math.radians(-7), math.radians(-23))
    root.scale = (1.20, 1.20, 1.20)
    return root


def _gold_petals(material_, seed=707):
    rng = random.Random(seed)
    verts, faces = [], []
    for i in range(58):
        t = i / 57
        angle = -1.2 + t * 8.7
        radius = 2.7 + .35 * math.sin(t * 9)
        center = Vector((radius * math.cos(angle), .25 + .66 * radius * math.sin(angle),
                         1.5 + t * 5.6))
        center += Vector((rng.uniform(-.25, .25), rng.uniform(-.23, .23), rng.uniform(-.25, .25)))
        rotate = Euler((rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 6))).to_matrix()
        size = rng.uniform(.055, .115)
        points = [(-1, 0, 0), (-.45, -.48, .12), (.50, -.38, .22),
                  (1, 0, .10), (.50, .38, .22), (-.45, .48, .12), (0, 0, -.05)]
        index = len(verts)
        verts.extend([tuple(center + rotate @ (Vector(p) * size)) for p in points])
        faces.extend([(index + j, index + (j + 1) % 6, index + 6) for j in range(6)])
    obj = mesh("Fifty-eight individually curled drifting golden petals", verts, faces,
               material_, smooth=True)
    obj.modifiers.new("Petal thin edges", "SOLIDIFY").thickness = .003


def _i_think_im_falling():
    _sky("#5C839D", "#B8C7CB", .34)
    piano = _build_grand_piano()
    silk = _silk("Weightless rose-gold silk", "#C78670")
    path = _catmull([
        (-3.15, -.9, 2.40), (-3.65, -.20, 2.65), (-3.47, .65, 3.05),
        (-2.7, 1.36, 3.73), (-1.80, 2.25, 4.78), (-.75, 3.05, 6.07),
        (.9, 2.75, 6.65), (2.64, 1.35, 6.43), (3.11, .22, 5.73),
        (3.17, -.70, 4.67), (2.76, -1.45, 3.6), (2.34, -1.68, 2.66),
        (2.52, -1.37, 2.18),
    ], samples=12)
    ribbon("One freely spiraling rose-gold silk ribbon", [tuple(p) for p in path],
           .19, silk, twist=2.1)
    petals = material("Warm gold petal faces", "#DBA358", roughness=.48,
                      metallic=.15, transmission=.06, bump=.009, noise_scale=55, variation=.16)
    _gold_petals(petals)
    _cloud_sea("Gold-rimmed blue-grey cloud abyss", "#D8E2E6", 707,
               top=.15, spread=26, abyss=True)
    _distant_cloudscape("Amber-lit silver cloud terraces beyond the piano",
                       "#DCE3E6", 717, "#FFD398")
    haze("Sunlit honey altitude atmosphere", (0, 7, 6), (70, 90, 28),
         density=.001, color="#BBC6CE")
    area("Broad honey sun across raised walnut lid", (-6, 5, 12), (0, .5, 4.8),
         power=4300, color="#FFD08C", size=3.2)
    area("Soft peach keyboard and interior fill", (4, -6, 10), (0, -.2, 4.7),
         power=650, color="#C9DCEE", size=4)
    area("Amber silhouette rim through clouds", (-2, 9, 9), (0, .4, 4),
         power=5200, color="#FFC477", size=3.4)
    area("Cloud-top golden bounce", (0, -1, 1.5), (0, .4, 5),
         power=110, color="#AAC2D7", size=6)
    _sun("Golden sun carving joyful silver cloud billows", (-10, 14, 18), (0, 0, 2),
         energy=2.65, color="#FFDCA8", angle=.065)
    scene_camera = camera((7.8, -11.6, 11.5), (0, .4, 5.6), lens=62)
    _reserve_title(scene_camera, piano.children)
    return {
        "concept": "A detailed black-walnut grand piano floats joyfully above honey-lit cloud, trailing rose-gold silk.",
        "alt": "A gently tilted grand piano hangs weightlessly above amber clouds: its curved raised lid, exposed brass strings, eighty-eight keys, pierced music desk, three turned legs and pedals are visible. Rose-gold silk and golden petals drift around it. No people.",
        "title_position": "bottom",
        "title_color": "#F4E5CA",
        "exposure": -.50,
    }


def build(track_id):
    if bpy.app.version < (4, 5, 0):
        raise RuntimeError("The Possibility scene materials require Blender 4.5 or newer")
    builders = {5: _tell_me_everything, 6: _this_is_getting_serious, 7: _i_think_im_falling}
    if track_id not in builders:
        raise ValueError(f"The Possibility only owns tracks 5, 6 and 7; got {track_id!r}")
    return builders[track_id]()
