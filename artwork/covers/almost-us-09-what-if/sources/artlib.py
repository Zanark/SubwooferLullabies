"""Original scene-building primitives for the Almost Us cinematic artwork."""
import math
import random

import bpy
from mathutils import Vector, noise


def rgba(value):
    if isinstance(value, str):
        value = value.lstrip("#")
        rgb = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb) + (1,)
    return tuple(value[:3]) + (value[3] if len(value) == 4 else 1,)


def material(name, color, roughness=.45, metallic=0, transmission=0, emission=None,
             strength=1, bump=0, noise_scale=7, variation=.15):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = rgba(color)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes.get("Principled BSDF")
    base = rgba(color)
    shader.inputs["Base Color"].default_value = base
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Transmission Weight"].default_value = transmission
    shader.inputs["IOR"].default_value = 1.45
    if emission:
        shader.inputs["Emission Color"].default_value = rgba(emission)
        shader.inputs["Emission Strength"].default_value = strength
    if variation or bump:
        tex = nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise_scale
        tex.inputs["Detail"].default_value = 4
        tex.inputs["Roughness"].default_value = .7
        if variation:
            ramp = nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].position = .12
            ramp.color_ramp.elements[1].position = .88
            ramp.color_ramp.elements[0].color = tuple(v * (1 - variation) for v in base[:3]) + (1,)
            ramp.color_ramp.elements[1].color = tuple(min(1, v * (1 + variation)) for v in base[:3]) + (1,)
            links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
            links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
        if bump:
            node = nodes.new("ShaderNodeBump")
            node.inputs["Strength"].default_value = .32
            node.inputs["Distance"].default_value = bump
            links.new(tex.outputs["Fac"], node.inputs["Height"])
            links.new(node.outputs["Normal"], shader.inputs["Normal"])
    return mat


def assign(obj, mat):
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


def cube(name, loc, size, mat=None, bevel=.03, rotation=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = obj.modifiers.new("Crafted edges", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        mod = obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    if rotation:
        obj.rotation_euler = rotation
    return assign(obj, mat)


def sphere(name, loc, scale, mat=None, segments=32, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale if hasattr(scale, "__len__") else (scale,) * 3
    for face in obj.data.polygons:
        face.use_smooth = True
    return assign(obj, mat)


def ico(name, loc, scale, mat=None, subdivisions=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdivisions, radius=1, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale if hasattr(scale, "__len__") else (scale,) * 3
    for face in obj.data.polygons:
        face.use_smooth = True
    return assign(obj, mat)


def cylinder(name, loc, radius, depth, mat=None, vertices=48, bevel=.02, rotation=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    obj = bpy.context.object
    obj.name = name
    if bevel:
        mod = obj.modifiers.new("Soft machined rim", "BEVEL")
        mod.width, mod.segments = bevel, 3
        obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    if rotation:
        obj.rotation_euler = rotation
    return assign(obj, mat)


def rod(name, start, end, radius, mat=None, vertices=12):
    start, end = Vector(start), Vector(end)
    obj = cylinder(name, (start + end) / 2, radius, (end - start).length, mat, vertices, min(radius * .3, .015))
    obj.rotation_euler = (end - start).to_track_quat("Z", "Y").to_euler()
    return obj


def torus(name, loc, major, minor, mat=None, rotation=None):
    bpy.ops.mesh.primitive_torus_add(major_segments=80, minor_segments=12,
                                   location=loc, major_radius=major, minor_radius=minor)
    obj = bpy.context.object
    obj.name = name
    if rotation:
        obj.rotation_euler = rotation
    for face in obj.data.polygons:
        face.use_smooth = True
    return assign(obj, mat)


def mesh(name, verts, faces, mat=None, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    if smooth:
        for face in data.polygons:
            face.use_smooth = True
    return assign(obj, mat)


def curve(name, points, radius, mat=None, cyclic=False, smooth=True):
    if len(points) < 2:
        raise ValueError("A curve requires at least two authored points")
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 16
    data.bevel_depth, data.bevel_resolution = radius, 3
    spline = data.splines.new("BEZIER" if smooth else "POLY")
    if smooth:
        spline.bezier_points.add(len(points) - 1)
        for p, co in zip(spline.bezier_points, points):
            p.co = co
            p.handle_left_type = p.handle_right_type = "AUTO"
    else:
        spline.points.add(len(points) - 1)
        for p, co in zip(spline.points, points):
            p.co = (*co, 1)
    spline.use_cyclic_u = cyclic
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    return assign(obj, mat)


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


def camera(loc, target, lens=45, ortho=None, fstop=None, shift_y=0):
    bpy.ops.object.camera_add(location=loc)
    obj = bpy.context.object
    obj.name = "Authored cinematic camera"
    obj.data.lens = lens
    obj.data.clip_end = 600
    obj.data.shift_y = shift_y
    aim(obj, target)
    if ortho:
        obj.data.type, obj.data.ortho_scale = "ORTHO", ortho
    if fstop:
        obj.data.dof.use_dof = True
        obj.data.dof.focus_distance = (Vector(target) - obj.location).length
        obj.data.dof.aperture_fstop = fstop
        obj.data.dof.aperture_blades = 9
    bpy.context.scene.camera = obj
    return obj


def area(name, loc, target, power=1000, color="#ffffff", size=5, size_y=None):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.color, data.size = power, rgba(color)[:3], size
    if size_y:
        data.shape, data.size_y = "RECTANGLE", size_y
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    return aim(obj, target)


def point(name, loc, power=100, color="#ffffff", radius=.2):
    data = bpy.data.lights.new(name, "POINT")
    data.energy, data.color, data.shadow_soft_size = power, rgba(color)[:3], radius
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    return obj


def spot(name, loc, target, power=2000, color="#ffffff", angle=.65, blend=.5):
    data = bpy.data.lights.new(name, "SPOT")
    data.energy, data.color = power, rgba(color)[:3]
    data.spot_size, data.spot_blend, data.shadow_soft_size = angle, blend, .15
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    return aim(obj, target)


def world(color="#18303e", strength=.3):
    scene = bpy.context.scene
    if not scene.world:
        scene.world = bpy.data.worlds.new("Cinematic atmosphere")
    scene.world.use_nodes = True
    node = scene.world.node_tree.nodes.get("Background")
    node.inputs["Color"].default_value = rgba(color)
    node.inputs["Strength"].default_value = strength


def haze(name, loc=(0, 0, 4), size=(50, 50, 20), density=.015, color="#bdced5", noise_scale=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    volume = nodes.new("ShaderNodeVolumePrincipled")
    volume.inputs["Color"].default_value = rgba(color)
    volume.inputs["Density"].default_value = density
    volume.inputs["Anisotropy"].default_value = .25
    if noise_scale:
        tex = nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise_scale
        tex.inputs["Detail"].default_value = 4
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = .42
        ramp.color_ramp.elements[1].position = .72
        ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
        ramp.color_ramp.elements[1].color = (density, density, density, 1)
        links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        links.new(ramp.outputs["Color"], volume.inputs["Density"])
    links.new(volume.outputs["Volume"], out.inputs["Volume"])
    return cube(name, loc, size, mat, bevel=0)


def water(name="Water", size=90, z=0, color="#244a55", roughness=.17, waves=.07):
    mat = material(name, color, roughness, metallic=.65, bump=waves, noise_scale=2.7, variation=.05)
    return cube(name, (0, 0, z - .06), (size, size, .12), mat, bevel=0)


def rock(name, loc, scale, mat, seed=1, detail=3):
    obj = ico(name, loc, scale, mat, subdivisions=detail)
    for v in obj.data.vertices:
        p = v.co * 2.7 + Vector((seed * .313, .7, 1.9))
        v.co *= .83 + .3 * noise.fractal(p, 1, 2, 3)
    return obj


def ribbon(name, points, width, mat, twist=1):
    verts = []
    for i, point in enumerate(points):
        p = Vector(point)
        tangent = Vector(points[min(i + 1, len(points) - 1)]) - Vector(points[max(0, i - 1)])
        if tangent.length < 1e-6:
            raise ValueError("Ribbon points must advance")
        tangent.normalize()
        side = tangent.cross(Vector((0, 0, 1)))
        if side.length < .01:
            side = tangent.cross(Vector((0, 1, 0)))
        side.normalize()
        phase = i / max(len(points) - 1, 1) * math.tau * twist
        other = tangent.cross(side)
        offset = (side * math.cos(phase) + other * math.sin(phase)) * width / 2
        verts.extend([tuple(p - offset), tuple(p + offset)])
    obj = mesh(name, verts, [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(points)-1)], mat, smooth=True)
    solid = obj.modifiers.new("Silk thickness", "SOLIDIFY")
    solid.thickness = .005
    return obj


def particles(name, count, bounds, mat, radius=.02, seed=1):
    rng = random.Random(seed)
    verts, faces = [], []
    for _ in range(count):
        x, y, z = [rng.uniform(*axis) for axis in bounds]
        r = radius * rng.uniform(.45, 1.8)
        n = len(verts)
        verts.extend([(x-r,y,z), (x+r,y,z), (x,y-r,z), (x,y+r,z), (x,y,z-r), (x,y,z+r)])
        faces.extend([(n,n+2,n+4),(n+2,n+1,n+4),(n+1,n+3,n+4),(n+3,n,n+4),
                      (n+2,n,n+5),(n+1,n+2,n+5),(n+3,n+1,n+5),(n,n+3,n+5)])
    return mesh(name, verts, faces, mat, smooth=True)


def tree(name, loc, height, bark, leaves, seed=1, leaf_count=1900):
    rng = random.Random(seed)
    origin = Vector(loc)
    endpoints = []
    def branch(start, direction, length, radius, depth):
        end = start + direction.normalized() * length
        mid = start.lerp(end, .55) + Vector((rng.uniform(-.12,.12),rng.uniform(-.12,.12),.1)) * length
        curve(name + " branch", [start, mid, end], radius, bark)
        if depth == 0:
            endpoints.append(end)
            return
        for i in range(3):
            angle = i * math.tau / 3 + rng.uniform(-.6,.6)
            next_dir = Vector((math.cos(angle)*.8, math.sin(angle)*.8, rng.uniform(.35,.8))) + direction * .3
            branch(end, next_dir, length*rng.uniform(.55,.73), radius*.55, depth-1)
    branch(origin, Vector((.12, .02, 1)), height*.37, height*.045, 3)
    verts, faces = [], []
    for i in range(leaf_count):
        p = rng.choice(endpoints) + Vector((rng.gauss(0,height*.095),rng.gauss(0,height*.095),rng.gauss(0,height*.07)))
        size = rng.uniform(.035,.085) * height
        theta = rng.random() * math.tau
        a = Vector((math.cos(theta),math.sin(theta),rng.uniform(-.5,.5))) * size
        b = Vector((-math.sin(theta),math.cos(theta),.2)) * size*.38
        n = len(verts)
        verts.extend([tuple(p-a),tuple(p+b),tuple(p+a),tuple(p-b),tuple(p+Vector((0,0,size*.15)))])
        faces.extend([(n,n+1,n+4),(n+1,n+2,n+4),(n+2,n+3,n+4),(n+3,n,n+4)])
    mesh(name + " individual leaves", verts, faces, leaves)
