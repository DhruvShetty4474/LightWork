"""Small mesh kit used by products/models.py, station.py, shop.py and yard.py. All coordinates are Godot's: Y up, metres.

A Build collects faces with a material name each, then becomes one Blender object. Godot swaps the
material names for the ones in assets/materials when it imports the file.
"""
import json
import math
import os
import random

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# Metres covered by one repeat of the tiling texture behind each material.
REPEAT = {"floor_tile": 3, "bath_floor": 1.8, "bath_tile": 1.3, "ceiling": 3.6, "wall": 3, "back_wall": 3, "bath_wall": 3, "back_floor": 3, "back_ceiling": 3, "roof": 4,
          "kerb": 2, "brick": 1.5, "panel": 2.4, "cold_wall": 1.4, "cardboard": .9, "wood": 1.6, "door_wood": 1.4, "plywood": 1.2, "bark": 1.0,
          "shutter": 1.4, "rust": 1.5, "green_metal": 1.6, "plate": .8, "stone": 2.2}
SIGNS = {}
# What things bump into, written out for the scene: (group, shape, x, y, z, yaw, size)
SOLIDS = []


def load_signs(path):
    SIGNS.update(json.load(open(path)))


def to_blender(p):
    return (p[0], -p[2], p[1])


class Build:
    def __init__(self, name):
        self.name, self.faces = name, []
        self.offset, self.yaw = (0, 0, 0), 0

    def at(self, x=0, y=0, z=0, yaw=0):
        """Everything added next is placed here, turned by yaw degrees."""
        self.offset, self.yaw = (x, y, z), math.radians(yaw)
        return self

    def face(self, pts, mat, uv=None, smooth=False):
        c, s = math.cos(self.yaw), math.sin(self.yaw)
        o = self.offset
        self.faces.append(([(o[0] + x * c + z * s, o[1] + y, o[2] - x * s + z * c) for x, y, z in pts], mat, uv, smooth))

    def solid(self, c, size, group="Fittings", shape="box"):
        """Something to bump into. A "ramp" is a slab whose sides slope out to twice its height."""
        co, si = math.cos(self.yaw), math.sin(self.yaw)
        o = self.offset
        x, y, z = c
        SOLIDS.append([group, shape, o[0] + x * co + z * si, o[1] + y, o[2] - x * si + z * co, math.degrees(self.yaw), list(size)])

    def box(self, c, size, mat, bev=.008, skip="", uv=None, hit=None):
        """bev is the width of the chamfer that catches the light. skip lists hidden sides, like '-y'.
        hit makes it solid, as part of that collision group."""
        x, y, z = c
        if hit: self.solid(c, size, hit)
        a, b, d = (v / 2 for v in size)
        e = min(bev, a * .6, b * .6, d * .6)
        A, Bb, D = a - e, b - e, d - e
        sides = {
            "+z": [(-A, -Bb, d), (A, -Bb, d), (A, Bb, d), (-A, Bb, d)], "-z": [(A, -Bb, -d), (-A, -Bb, -d), (-A, Bb, -d), (A, Bb, -d)],
            "+x": [(a, -Bb, D), (a, -Bb, -D), (a, Bb, -D), (a, Bb, D)], "-x": [(-a, -Bb, -D), (-a, -Bb, D), (-a, Bb, D), (-a, Bb, -D)],
            "+y": [(-A, b, D), (A, b, D), (A, b, -D), (-A, b, -D)], "-y": [(-A, -b, -D), (A, -b, -D), (A, -b, D), (-A, -b, D)]}
        for k, f in sides.items():
            if k not in skip:
                self.face([(x + p, y + q, z + r) for p, q, r in f], mat, uv.get(k) if uv else None)
        if e <= 0:
            return
        def quad(p):
            n = [sum(v[i] for v in p) for i in range(3)]
            u, w = [p[1][i] - p[0][i] for i in range(3)], [p[2][i] - p[0][i] for i in range(3)]
            cr = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
            if sum(cr[i] * n[i] for i in range(3)) < 0:
                p = p[::-1]
            self.face([(x + i, y + j, z + k) for i, j, k in p], mat, uv.get("edge") and [uv["edge"][0]] * len(p) if uv else None)
        for s in (-1, 1):
            for t in (-1, 1):
                if ("-y" if s < 0 else "+y") not in skip:
                    quad([(-A, s * b, t * D), (A, s * b, t * D), (A, s * Bb, t * d), (-A, s * Bb, t * d)])
                    quad([(t * A, s * b, -D), (t * A, s * b, D), (t * a, s * Bb, D), (t * a, s * Bb, -D)])
                    for r in (-1, 1):
                        quad([(t * A, s * b, r * D), (t * a, s * Bb, r * D), (t * A, s * Bb, r * d)])
                quad([(s * A, -Bb, t * d), (s * A, Bb, t * d), (s * a, Bb, t * D), (s * a, -Bb, t * D)])

    def cyl(self, p0, p1, r, mat, n=10, r1=None, caps=True, smooth=True, uv=None):
        a, b = Vector(p0), Vector(p1)
        r1 = r if r1 is None else r1
        w = (b - a).normalized()
        u = w.orthogonal().normalized()
        v = w.cross(u)
        ring = lambda c, q: [tuple(c + (u * math.cos(i * math.tau / n) + v * math.sin(i * math.tau / n)) * q) for i in range(n)]
        A, B = ring(a, r), ring(b, r1)
        for i in range(n):
            j = (i + 1) % n
            f = [A[i], A[j], B[j], B[i]]
            if r1 < 1e-5:
                f = f[:3]
            elif r < 1e-5:
                f = [A[i], B[j], B[i]]
            self.face(f, mat, [uv] * len(f) if uv else None, smooth)
        if caps:
            if r > 1e-5: self.face(A[::-1], mat, [uv] * n if uv else None)
            if r1 > 1e-5: self.face(B, mat, [uv] * n if uv else None)

    def pipe(self, pts, r, mat, n=6):
        for a, b in zip(pts, pts[1:]):
            self.cyl(a, b, r, mat, n, caps=False)
        self.cyl(pts[0], tuple(Vector(pts[0]) + (Vector(pts[1]) - Vector(pts[0])) * .01), r, mat, n)
        self.cyl(tuple(Vector(pts[-1]) - (Vector(pts[-1]) - Vector(pts[-2])) * .01), pts[-1], r, mat, n)

    def lathe(self, c, prof, mat, n=12, uvs=None, smooth=True):
        """prof is [(radius, y)] from the bottom up. uvs(i, k) gives the UV of ring i at angle step k."""
        for i in range(len(prof) - 1):
            (r0, y0), (r1, y1) = prof[i], prof[i + 1]
            for k in range(n):
                q = [(r0, y0, i, k), (r0, y0, i, k + 1), (r1, y1, i + 1, k + 1), (r1, y1, i + 1, k)]
                if r1 < 1e-5: q.pop(3)
                elif r0 < 1e-5: q.pop(1)
                pts = [(c[0] + r * math.sin(kk * math.tau / n), c[1] + y, c[2] + r * math.cos(kk * math.tau / n)) for r, y, _, kk in q]
                self.face(pts, mat, [uvs(i, kk, top) for (_, _, top, kk) in q] if uvs else None, smooth)

    def ext(self, poly, axis, lo, hi, mat, smooth=False):
        """Extrudes a 2D outline (counter-clockwise) along x, y or z."""
        put = {"x": lambda a, b, t: (t, b, -a), "y": lambda a, b, t: (a, t, -b), "z": lambda a, b, t: (a, b, t)}[axis]
        self.face([put(a, b, hi) for a, b in poly], mat)
        self.face([put(a, b, lo) for a, b in poly][::-1], mat)
        for (a, b), (c, d) in zip(poly, poly[1:] + poly[:1]):
            self.face([put(a, b, lo), put(c, d, lo), put(c, d, hi), put(a, b, hi)], mat, None, smooth)

    def sign(self, c, w, name, to="+z", h=None, mat="signs", part=None):
        """A flat picture out of the sign atlas. h defaults to its own proportions."""
        x0, y0, x1, y1, ratio = SIGNS[name]
        if part:
            x0, x1 = x0 + (x1 - x0) * part[0], x0 + (x1 - x0) * part[1]
            ratio *= part[1] - part[0]
        h = h or w / ratio
        x, y, z = c
        u, v = w / 2, h / 2
        p = {"+z": [(-u, -v, 0), (u, -v, 0), (u, v, 0), (-u, v, 0)], "-z": [(u, -v, 0), (-u, -v, 0), (-u, v, 0), (u, v, 0)],
             "+x": [(0, -v, u), (0, -v, -u), (0, v, -u), (0, v, u)], "-x": [(0, -v, -u), (0, -v, u), (0, v, u), (0, v, -u)],
             "+y": [(-u, 0, v), (u, 0, v), (u, 0, -v), (-u, 0, -v)]}[to]
        self.face([(x + a, y + b, z + d) for a, b, d in p], mat, [(x0, 1 - y1), (x1, 1 - y1), (x1, 1 - y0), (x0, 1 - y0)])

    def split(self, limit):
        """Cuts big flat faces up, so that baked shading has vertices to live on."""
        out = []
        for pts, mat, uv, smooth in self.faces:
            if len(pts) != 4 or uv:
                out.append((pts, mat, uv, smooth)); continue
            p = [Vector(q) for q in pts]
            nu = max(1, math.ceil(max((p[1] - p[0]).length, (p[2] - p[3]).length) / limit))
            nv = max(1, math.ceil(max((p[3] - p[0]).length, (p[2] - p[1]).length) / limit))
            at = lambda i, j: tuple((p[0].lerp(p[1], i / nu)).lerp(p[3].lerp(p[2], i / nu), j / nv))
            for i in range(nu):
                for j in range(nv):
                    out.append(([at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)], mat, None, smooth))
        self.faces = out

    def make(self, collection=None):
        verts, index, polys, slots = [], {}, [], {}
        for pts, mat, uv, smooth in self.faces:
            ids = []
            for p in pts:
                k = (round(p[0], 5), round(p[1], 5), round(p[2], 5))
                if k not in index:
                    index[k] = len(verts); verts.append(to_blender(p))
                ids.append(index[k])
            if len(set(ids)) == len(ids):
                polys.append((ids, slots.setdefault(mat, len(slots)), uv, smooth, pts, mat))
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(verts, [], [p[0] for p in polys])
        for mat in slots:
            me.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
        layer = me.uv_layers.new(name="UVMap").data
        for poly, (ids, slot, uv, smooth, pts, mat) in zip(me.polygons, polys):
            poly.material_index, poly.use_smooth = slot, smooth
            if uv is None:
                n, s = poly.normal, REPEAT.get(mat, 2.0)
                gx, gy, gz = abs(n.x), abs(n.z), abs(n.y)
                if gy >= gx and gy >= gz: uv = [(p[0] / s, -p[2] / s) for p in pts]
                elif gx >= gz: uv = [(p[2] / s * (-1 if n.x > 0 else 1), p[1] / s) for p in pts]
                else: uv = [(p[0] / s, p[1] / s) for p in pts]
            for i, l in enumerate(poly.loop_indices):
                layer[l].uv = uv[i]
        me.set_sharp_from_angle(angle=math.radians(38))
        ob = bpy.data.objects.new(self.name, me)
        (collection or bpy.context.scene.collection).objects.link(ob)
        return ob


def shade(objects, reach=.9, rays=18, strength=.62, floor=.3):
    """Bakes soft contact shadows into vertex colours: what a cheap lamp can never reach stays dark."""
    verts, polys = [], []
    for ob in objects:
        base = len(verts)
        verts += [ob.matrix_world @ v.co for v in ob.data.vertices]
        polys += [[base + i for i in p.vertices] for p in ob.data.polygons if ob.data.materials[p.material_index].name not in ("glass", "strip", "frost")]
    tree = BVHTree.FromPolygons(verts, polys)
    rng = random.Random(1)
    dirs = []
    while len(dirs) < rays:
        d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0, 1)))
        if .1 < d.length < 1: dirs.append(d.normalized())
    for ob in objects:
        me, seen = ob.data, {}
        col = me.color_attributes.get("Col") or me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        for p in me.polygons:
            n, u = p.normal, p.normal.orthogonal().normalized()
            w = n.cross(u)
            for l in p.loop_indices:
                vi = me.loops[l].vertex_index
                k = (vi, round(n.x, 1), round(n.y, 1), round(n.z, 1))
                if k not in seen:
                    at = me.vertices[vi].co.lerp(p.center, .02) + n * .012
                    hit = 0
                    for d in dirs:
                        r = tree.ray_cast(at, u * d.x + w * d.y + n * d.z, reach)
                        if r[0] is not None: hit += 1 - r[3] / reach * .7
                    g = max(1 - hit / rays * strength * 1.5, floor)
                    seen[k] = (g, g, g, 1)
                col.data[l].color_srgb = seen[k]


def hand_over(path):
    """Has Godot put the project's materials on a model when it imports it."""
    script, note = 'import_script/path="res://scripts/import/apply_materials.gd"', path + ".import"
    text = open(note).read() if os.path.exists(note) else '[remap]\n\nimporter="scene"\ntype="PackedScene"\n\n[params]\n\nimport_script/path=""\n'
    if script not in text: open(note, "w", newline="\n").write(text.replace('import_script/path=""', script))


def export(objects, path):
    if "models/station" in path: hand_over(path)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_animations=False,
                              export_image_format="NONE", export_yup=True, export_vertex_color="ACTIVE", export_all_vertex_colors=False)
