"""Turns sculpted or tailored pieces into one light skinned mesh with painted textures. Runs inside Blender."""
import math, os, time
from types import SimpleNamespace
import bpy, cv2
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import bake, glb
from bake import layers, mix, noise, raster, ridges, save, spread, step, tilt, unit, wrap

IMPORT = """[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://assets/textures/entities/%s"

[params]

compress/mode=2
compress/high_quality=%s
compress/normal_map=%d
mipmaps/generate=true
mipmaps/preserve_alpha_test_coverage=%s
mipmaps/alpha_test_threshold=0.5
detect_3d/compress_to=0
"""


# The scene takes its materials from files, so that they show in the editor and load along with it.
SCENE = """[remap]

importer="scene"
type="PackedScene"

[deps]

source_file="res://assets/models/entities/%s.glb"

[params]

meshes/generate_lods=true
meshes/create_shadow_meshes=true
%s
"""
OUTSIDE = '_subresources={"materials": {"body": {"use_external/enabled": true, "use_external/path": "res://assets/models/entities/%s.tres"}, "hair": {"use_external/enabled": true, "use_external/path": "res://assets/models/entities/hair.tres"}}}'
MATERIAL = """[gd_resource type="ShaderMaterial" format=3]

[ext_resource type="Shader" path="res://assets/shaders/body.gdshader" id="1"]
[ext_resource type="Texture2D" path="res://assets/textures/entities/%(name)s_c.webp" id="2"]
[ext_resource type="Texture2D" path="res://assets/textures/entities/%(name)s_n.webp" id="3"]
[ext_resource type="Texture2D" path="res://assets/textures/entities/%(name)s_r.webp" id="4"]

[resource]
resource_name = "body"
render_priority = 0
shader = ExtResource("1")
shader_parameter/albedo_map = ExtResource("2")
shader_parameter/normal_map = ExtResource("3")
shader_parameter/surface_map = ExtResource("4")
%(rest)s"""
HAIR = """[gd_resource type="ShaderMaterial" format=3]

[ext_resource type="Shader" path="res://assets/shaders/hair.gdshader" id="1"]
[ext_resource type="Texture2D" path="res://assets/textures/entities/hair_h.webp" id="2"]

[resource]
resource_name = "hair"
render_priority = 0
shader = ExtResource("1")
shader_parameter/strands = ExtResource("2")
"""


def describe(models, name, colours, extra):
    """The files that tell Godot how a body is dressed: its material, its choice of colours and where they belong."""
    lines = ["shader_parameter/%s = %s\n" % (k, v) for k, v in extra.items()]
    tint = lambda c: "%.4g, %.4g, %.4g, 1" % tuple(c)
    lines += ["shader_parameter/%s_tint = Color(%s)\n" % (k, tint(c[0])) for k, c in colours.items()]
    lines += ["metadata/%s_choices = PackedColorArray(%s)\n" % (k, ", ".join(tint(x) for x in c)) for k, c in colours.items()]
    write = lambda file, text: open(os.path.join(models, file), "w", newline="\n").write(text)
    if not name.endswith("_long"):
        write(name + ".tres", MATERIAL % dict(name=name, rest="".join(lines)))
    write("hair.tres", HAIR)
    note, outside = os.path.join(models, name + ".glb.import"), OUTSIDE % name.replace("_long", "")
    if os.path.exists(note):
        text = open(note, encoding="utf8").read()
        start = text.index("_subresources=")
        end = text.find("\ngltf/", start)
        write(name + ".glb.import", text[:start] + outside + (text[end:] if end > 0 else "\n"))
    else:
        write(name + ".glb.import", SCENE % (name, outside))


class Rig:
    """Our bones. Each one rests without any turn, so that one motion library drives every body."""

    def __init__(self, bones):
        self.bones = bones                       # (name, parent, position)
        self.names = [b[0] for b in bones]

    def one(self, name, n):
        w = np.zeros((n, len(self.names)))
        w[:, self.names.index(name)] = 1
        return w

    def at(self, name):
        return np.array(self.bones[self.names.index(name)][2])


def human_rig(h, extra=False):
    """The bones for a MakeHuman figure, and how much of each of its own bones goes to ours."""
    j = lambda b: h.joint(b, True)
    hips = (j("upperleg01.L") + j("upperleg01.R")) / 2
    bones = [("Hips", None, hips), ("Chest", "Hips", j("spine03")), ("Head", "Chest", j("neck02")), ("Jaw", "Head", j("jaw")),
             ("EyeL", "Head", j("eye.L")), ("EyeR", "Head", j("eye.R")), ("Eyes", "Head", (j("eye.L") + j("eye.R")) / 2)]
    for n in "LR":
        bones += [("Arm" + n, "Chest", j("upperarm01." + n)), ("Fore" + n, "Arm" + n, j("lowerarm01." + n)),
                  ("Leg" + n, "Hips", j("upperleg01." + n)), ("Shin" + n, "Leg" + n, j("lowerleg01." + n)), ("Foot" + n, "Shin" + n, j("foot." + n))]
        if extra:
            bones.append(("Extra" + n, "Fore" + n, j("lowerarm02." + n)))
    rig = Rig(bones)
    lib, rig.map = h.lib, np.zeros((len(h.lib.order), len(bones)))
    for i, b in enumerate(lib.order):
        name, _, side = b.partition(".")
        up, a = [], b
        while a:
            up.append(a)
            a = lib.bones[a]["parent"]
        to = {"Head": 1.0}
        if name in ("root", "pelvis", "spine05", "spine04"):
            to = {"Hips": 1.0}
        elif name.startswith(("spine", "clavicle", "shoulder", "breast")):
            to = {"Chest": 1.0}
        elif name in ("neck01", "neck02", "neck03"):
            k = {"1": .15, "2": .5, "3": .85}[name[-1]]
            to = {"Head": k, "Chest": 1 - k}
        elif name.startswith("upperarm"):
            to = {"Arm" + side: 1.0}
        elif extra and (name in ("lowerarm02", "wrist") or name.startswith(("metacarpal", "finger"))):
            to = {"Extra" + side: 1.0}
        elif name.startswith(("lowerarm", "wrist", "metacarpal", "finger")):
            to = {"Fore" + side: 1.0}
        elif name.startswith("upperleg"):
            to = {"Leg" + side: 1.0}
        elif name.startswith("lowerleg"):
            to = {"Shin" + side: 1.0}
        elif name.startswith(("foot", "toe")):
            to = {"Foot" + side: 1.0}
        elif name == "eye":
            to = {"Eye" + side: 1.0}
        elif "jaw" in up:
            to = {"Jaw": 1.0}
        for k, x in to.items():
            rig.map[i, rig.names.index(k)] = x
    return rig


def triangles(f, ft=None):
    """Quads to triangles. A repeated last corner marks a triangle."""
    a, b = f[:, [0, 1, 2]], f[:, [0, 2, 3]]
    real = f[:, 2] != f[:, 3]
    if ft is None:
        return np.concatenate([a, b[real]])
    return np.concatenate([a, b[real]]), np.concatenate([ft[:, [0, 1, 2]], ft[real][:, [0, 2, 3]]])


def normals(v, f):
    n = np.zeros_like(v)
    c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3):
        np.add.at(n, f[:, i], c)
    return unit(n)


class Piece:
    """A bit of surface: points, triangles, bone weights, and a function that says what it looks like up close."""

    def __init__(self, v, f, w, shade, uv=None, n=None, surface="body", room=1.0, tint=(0, 0, 0, 0), shapes=None):
        used, inv = np.unique(f, return_inverse=True)
        self.v, self.f, self.w = np.asarray(v)[used], inv.reshape(f.shape), np.asarray(w)[used]
        self.n = normals(self.v, self.f) if n is None else np.asarray(n)[used]
        self.uv, self.shade, self.surface = uv, shade, surface       # uv: per corner, triangles x 3 x 2
        self.room = np.broadcast_to(room, len(f)).astype(float)      # share of the texture, per triangle
        self.tint = np.broadcast_to(np.asarray(tint, float), (len(v), 4))[used]
        self.shapes = {k: np.asarray(d)[used] for k, d in (shapes or {}).items()}


def worn(h, rig, path, shade, keep=None, surface="body", room=1.0, tint=(0, 0, 0, 0), flip=False):
    """A piece of MakeHuman clothing, hair, teeth or an eye, fitted to a figure."""
    c = path if isinstance(path, dict) else h.wear(path)
    f, ft = triangles(c["f"], c["ft"])
    if keep is not None:
        ok = keep(c["verts"][f].mean(1))
        f, ft = f[ok], ft[ok]
    room = room(c["verts"][f].mean(1)) if callable(room) else room
    tint = tint(c["verts"]) if callable(tint) else tint
    return Piece(c["verts"], f, c["w"] @ rig.map, shade, c["vt"][ft], None, surface, room, tint, {k: c["carry"](d) for k, d in h.shapes.items()})


def unwrap(pieces, margin):
    """One Blender mesh with every island laid out in one square."""
    first = np.cumsum([0] + [len(p.v) for p in pieces])
    v, f = np.concatenate([p.v for p in pieces]), np.concatenate([p.f + a for p, a in zip(pieces, first)])
    n, room = np.concatenate([p.n for p in pieces]), np.concatenate([p.room for p in pieces])
    owner = np.concatenate([np.full(len(p.f), i) for i, p in enumerate(pieces)])
    me = bpy.data.meshes.new("body")
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", v.astype(np.float32).ravel())
    me.loops.add(len(f) * 3)
    me.loops.foreach_set("vertex_index", f.astype(np.int32).ravel())
    me.polygons.add(len(f))
    me.polygons.foreach_set("loop_start", np.arange(0, len(f) * 3, 3, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    layer = me.uv_layers.new(name="UV")
    uv = np.zeros((len(f), 3, 2))
    for i, p in enumerate(pieces):
        if p.uv is not None:
            uv[owner == i] = p.uv
    layer.data.foreach_set("uv", uv.astype(np.float32).ravel())
    ob = bpy.data.objects.new("body", me)
    bpy.context.scene.collection.objects.link(ob)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bare = np.isin(owner, [i for i, p in enumerate(pieces) if p.uv is None])
    me.polygons.foreach_set("select", bare)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    if bare.any():
        bpy.ops.uv.smart_project(angle_limit=math.radians(58), island_margin=0.0, area_weight=.3)
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    flat = np.empty(len(f) * 6, np.float32)
    layer.data.foreach_get("uv", flat)
    uv = flat.reshape(-1, 3, 2).astype(float)
    # Faces and hands get more than their share.
    label = islands(f, uv)
    size = np.bincount(label, room * 1.0) / np.bincount(label)
    middle = np.stack([np.bincount(label, uv.mean(1)[:, k]) / np.bincount(label) for k in (0, 1)], 1)
    uv = (uv - middle[label][:, None]) * size[label][:, None, None] + middle[label][:, None]
    layer.data.foreach_set("uv", uv.astype(np.float32).ravel())
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="CARDINAL", scale=True, margin_method="FRACTION", margin=margin, shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")
    me.normals_split_custom_set_from_vertices(n.astype(np.float32).tolist())
    me.calc_tangents(uvmap="UV")
    get = lambda k, d: (lambda a: (me.loops.foreach_get(k, a), a.reshape(-1, 3, d) if d > 1 else a.reshape(-1, 3))[1])(np.empty(len(f) * 3 * d, np.float32))
    layer = me.uv_layers["UV"]
    layer.data.foreach_get("uv", flat)
    out = SimpleNamespace(v=v, f=f, owner=owner, uv=flat.reshape(-1, 3, 2).astype(float), n=get("normal", 3), t=get("tangent", 3), s=get("bitangent_sign", 1), islands=int(label.max()) + 1)
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.meshes.remove(me)
    return out


def islands(f, uv):
    key = np.concatenate([f.reshape(-1, 1).astype(float), np.round(uv.reshape(-1, 2) * 65536)], 1)
    _, corner = np.unique(key, axis=0, return_inverse=True)
    c = corner.reshape(-1, 3)
    n = c.max() + 1
    a, b = np.concatenate([c[:, 0], c[:, 1]]), np.concatenate([c[:, 1], c[:, 2]])
    label = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n)), directed=False)[1][c[:, 0]]
    return np.unique(label, return_inverse=True)[1]


def shadows(pieces, rays=28, reach=.22):
    """How much of the room each point can see, in every piece at once."""
    solid = [p for p in pieces if p.surface == "body"]
    first = np.cumsum([0] + [len(p.v) for p in solid])
    tree = BVHTree.FromPolygons(np.concatenate([p.v for p in solid]).tolist(), np.concatenate([p.f + a for p, a in zip(solid, first)]).tolist(), all_triangles=True)
    k = np.arange(rays) + .5
    z, a = np.sqrt(1 - k / rays), k * 2.399963
    local = np.stack([np.sqrt(k / rays) * np.cos(a), np.sqrt(k / rays) * np.sin(a), z], 1)
    out = []
    for p in pieces:
        if p.surface != "body":
            out.append(np.ones(len(p.v)))
            continue
        x = unit(np.cross(p.n, np.where(np.abs(p.n[:, 2:3]) < .9, [[0., 0, 1]], [[1., 0, 0]])))
        y = np.cross(p.n, x)
        light = np.empty(len(p.v))
        for i, (o, n) in enumerate(zip(p.v, p.n)):
            origin, total = Vector(o + n * .004), 0.0
            for d in local @ np.stack([x[i], y[i], n]):
                hit = tree.ray_cast(origin, Vector(d), reach)[3]
                total += 1 if hit is None else (hit / reach) ** .7 * .8
            light[i] = total / rays
        out.append(light)
    return out


def assemble(name, rig, pieces, models, textures, cache, size=2048, shapes=(), margin=.0025, colours={}, extra={}):
    """Lays out, paints and saves a body: <name>.glb, <name>_c/_n/_r.webp and the files around them.
    HAIR_ONLY=1 in the environment tries a haircut on a body that is already painted, and a name ending in _long is
    the same body with longer bones: both reuse the layout kept in the cache folder."""
    t0 = time.time()
    is_long = name.endswith("_long")
    kept = os.path.join(cache, name.replace("_long", "") + ".npz")
    again = (is_long or bool(os.environ.get("HAIR_ONLY"))) and os.path.exists(kept)
    assert again or not is_long, "build %s first" % name[:-5]
    light = [np.ones(len(p.v)) for p in pieces] if again else shadows(pieces)
    t1 = t2 = time.time()
    for p, a in zip(pieces, light):
        p.light = a
    surfaces, report = [], []
    for kind in ("body", "hair"):
        group = [p for p in pieces if p.surface == kind]
        if not group:
            continue
        fill = 0
        if kind == "body" and again:
            m = kept_layout(kept, group)
        elif kind == "body":
            m = unwrap(group, margin)
            np.savez(kept, f=m.f, uv=m.uv, islands=m.islands)
            t2 = time.time()
            images, filled = paint(m, group, size, size)
            fill = filled.mean()
            col, nrm, orm = spread(filled, *images)
            orm = cv2.resize(orm.astype(np.float32), (size // 2, size // 2), interpolation=cv2.INTER_AREA)
            save_all(textures, name, {"_c": col, "_n": nrm, "_r": orm})
        else:
            m = as_given(group)
        surfaces.append(finish(kind, m, group, rig, shapes))
        report.append("%s %d tris %d verts %d islands %.0f%% full" % (kind, len(m.f), len(surfaces[-1]["v"]), m.islands, fill * 100))
    glb.write(os.path.join(models, name + ".glb"), rig.bones, surfaces, shapes)
    describe(models, name, colours, extra)
    print("%s: %s, shade %.0f layout %.0f paint %.0f s" % (name, "; ".join(report), t1 - t0, t2 - t1, time.time() - t2), flush=True)


def kept_layout(path, pieces):
    """A layout made earlier, on points that may have moved since."""
    z = np.load(path)
    first = np.cumsum([0] + [len(p.v) for p in pieces])
    v, f = np.concatenate([p.v for p in pieces]), np.concatenate([p.f + a for p, a in zip(pieces, first)])
    assert f.shape == z["f"].shape and (f == z["f"]).all(), "the body has changed since its layout was made"
    n, uv = np.concatenate([p.n for p in pieces]), z["uv"]
    t, s = tangents(v, f, uv)
    return SimpleNamespace(v=v, f=f, owner=None, uv=uv, n=n[f], t=t, s=s, islands=int(z["islands"]))


def tangents(v, f, uv):
    e1, e2 = v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]
    d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    t = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) * np.sign(det)[:, None]
    return np.repeat(unit(t)[:, None], 3, 1), np.repeat(np.where(det < 0, -1., 1.)[:, None], 3, 1)


def save_all(folder, name, files):
    for k, im in files.items():
        file = name + k + ".webp"
        save(os.path.join(folder, file), im, 93 if k == "_n" else 90)
        note = os.path.join(folder, file + ".import")
        if not os.path.exists(note):
            open(note, "w", newline="\n").write(IMPORT % (file, "true" if k in ("_c",) else "false", 1 if k == "_n" else 2, "true" if k == "_h" else "false"))


def as_given(pieces):
    """Hair lies on the strands picture everybody shares, so its layout stays as it is."""
    first = np.cumsum([0] + [len(p.v) for p in pieces])
    uv = np.concatenate([np.array(p.uv, float) for p in pieces])
    f = np.concatenate([p.f + a for p, a in zip(pieces, first)])
    v, n = np.concatenate([p.v for p in pieces]), np.concatenate([p.n for p in pieces])
    t, s = tangents(v, f, uv)
    return SimpleNamespace(v=v, f=f, owner=None, uv=uv, n=n[f], t=t, s=s, islands=0)


def paint(m, pieces, w, h):
    pix, tri, bary = raster(m.uv, w, h)
    filled = np.zeros(w * h, bool)
    filled[pix] = True
    col, nrm = np.full((w * h, 3), .5, np.float32), np.tile(np.array([.5, .5, 1], np.float32), (w * h, 1))
    orm = np.tile(np.array([1, .7, 0], np.float32), (w * h, 1))
    own = m.owner[tri]
    start = np.cumsum([0] + [len(p.f) for p in pieces])
    for i, p in enumerate(pieces):
        rows = np.nonzero(own == i)[0]
        for a in range(0, len(rows), 600000):
            r = rows[a:a + 600000]
            t, b = tri[r], bary[r]
            blend = lambda x: np.einsum("nk,nk...->n...", b, x[t])
            c = SimpleNamespace(piece=p, tri=t - start[i], bary=b, p=np.einsum("nk,nkj->nj", b, m.v[m.f[t]]), n=unit(blend(m.n)), t=unit(blend(m.t)), size=(w, h))
            local = p.f[c.tri]
            c.light = np.einsum("nk,nk->n", b, p.light[local])
            if p.uv is not None:
                c.uv = np.einsum("nk,nkj->nj", b, p.uv[c.tri])
                area = lambda q: np.abs((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 2, 0] - q[:, 0, 0]) * (q[:, 1, 1] - q[:, 0, 1]))
                c.zoom = np.sqrt(area(p.uv) / np.maximum(area(m.uv[start[i]:start[i + 1]]), 1e-12))[c.tri] / w      # their UV per texel of ours
            c.texel = np.sqrt(np.linalg.norm(np.cross(m.v[m.f[t, 1]] - m.v[m.f[t, 0]], m.v[m.f[t, 2]] - m.v[m.f[t, 0]]), axis=1)
                              / np.maximum(np.abs(np.cross(m.uv[t, 1] - m.uv[t, 0], m.uv[t, 2] - m.uv[t, 0])), 1e-12)) / w          # metres
            bake.texel = c.texel
            out = p.shade(c)
            q = pix[r]
            col[q] = out["col"]
            orm[q, 0] = np.clip(out.get("ao", 1) * (.25 + .75 * c.light), 0, 1)
            orm[q, 1], orm[q, 2] = out.get("rough", .7), out.get("flesh", 0)
            if "nrm" in out:
                n, tan = c.n, c.t
                bit = unit(np.cross(n, tan)) * np.sign(np.einsum("nk,nk->n", b, m.s[t]))[:, None]
                want = unit(out["nrm"])
                # Undo the frame the graphics card will build, which isn't quite square.
                cr = np.cross(tan, bit)
                det = np.einsum("ni,ni->n", cr, n)
                x = np.einsum("ni,ni->n", np.cross(bit, n), want) / det
                y = np.einsum("ni,ni->n", np.cross(n, tan), want) / det
                z = np.maximum(np.einsum("ni,ni->n", cr, want) / det, .08)
                nrm[q] = unit(np.stack([x, y, z], 1)) * .5 + .5
    shape = lambda a: a.reshape(h, w, -1)
    return [shape(col), shape(nrm), shape(orm)], filled.reshape(h, w)


def finish(kind, m, pieces, rig, shapes):
    """One vertex for every corner that differs."""
    key = np.concatenate([m.f.reshape(-1, 1).astype(float), np.round(m.uv.reshape(-1, 2) * 1e6), np.sign(m.s.reshape(-1, 1))], 1)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    t = np.zeros((len(first), 3))
    np.add.at(t, inv, m.t.reshape(-1, 3))
    vi = m.f.reshape(-1)[first]
    cat = lambda k: np.concatenate([getattr(p, k) for p in pieces])[vi]
    s = dict(name=kind, v=m.v[vi], n=unit(m.n.reshape(-1, 3)[first]), t=np.concatenate([unit(t), np.sign(m.s.reshape(-1))[first, None]], 1), uv=m.uv.reshape(-1, 2)[first],
             c=cat("tint"), w=cat("w"), f=inv.reshape(-1, 3))
    s["shapes"] = {k: np.concatenate([p.shapes.get(k, np.zeros_like(p.v)) for p in pieces])[vi] for k in shapes}
    return s


# ---------------------------------------------------------------- ways to look

def from_map(c, picture, strength=1.0, flip=False):
    """A normal map laid out like the piece's own UVs, as a direction on the body."""
    q = picture.at(c.uv, c.zoom * picture.full.shape[1])[:, :3] * 2 - 1
    q[:, :2] *= strength
    if flip:
        q[:, 1] *= -1
    p, f = c.piece, c.piece.f[c.tri]
    e1, e2 = p.v[f[:, 1]] - p.v[f[:, 0]], p.v[f[:, 2]] - p.v[f[:, 0]]
    d1, d2 = p.uv[c.tri, 1] - p.uv[c.tri, 0], p.uv[c.tri, 2] - p.uv[c.tri, 0]
    det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    s = np.where(np.abs(det) < 1e-14, 1, np.sign(det))[:, None]
    t = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) * s
    b = (e2 * d1[:, :1] - e1 * d2[:, :1]) * s
    t = unit(t - c.n * np.einsum("ni,ni->n", t, c.n)[:, None])
    b = unit(b - c.n * np.einsum("ni,ni->n", b, c.n)[:, None])
    return unit(t * q[:, :1] + b * q[:, 1:2] + c.n * np.maximum(q[:, 2:3], .1))


def read(c, picture):
    return picture.at(c.uv, c.zoom * picture.full.shape[1])
