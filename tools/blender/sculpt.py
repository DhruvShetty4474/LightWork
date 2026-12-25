"""Small SDF sculpting kit. Bodies are lists of primitives, meshed with OpenVDB.

Authoring space: metres, x right, y forward, z up. Exported glTF then faces -Z in Godot.
Every part is its own object with a pivot. rig.py joins them into one skinned mesh for Godot.
"""
import bpy, bmesh, logging, math, os
import numpy as np
import openvdb
from mathutils import Matrix, Euler

V = lambda *a: np.array(a, float)


def rot(x=0, y=0, z=0):
    return np.array(Euler([math.radians(a) for a in (x, y, z)]).to_matrix())


def _p(fn, lo, hi, col, op, k, mat):
    return dict(fn=fn, lo=np.array(lo, float), hi=np.array(hi, float), col=np.array(col, float), op=op, k=k, mat=mat)


def cap(a, b, ra, rb=None, col=(1, 1, 1), op="add", k=0.02, mat="body"):
    a, b = V(*a), V(*b)
    rb = ra if rb is None else rb
    ba = b - a

    def fn(p):
        h = np.clip((p - a) @ ba / max(ba @ ba, 1e-9), 0, 1)
        return np.linalg.norm(p - a - h[:, None] * ba, axis=1) - (ra + (rb - ra) * h)
    r = max(ra, rb)
    return _p(fn, np.minimum(a, b) - r, np.maximum(a, b) + r, col, op, k, mat)


def ell(c, r, col=(1, 1, 1), op="add", k=0.02, mat="body", R=None):
    c, r = V(*c), V(*(r if hasattr(r, "__len__") else (r, r, r)))

    def fn(p):
        q = p - c
        if R is not None:
            q = q @ R
        k0 = np.linalg.norm(q / r, axis=1)
        k1 = np.linalg.norm(q / (r * r), axis=1)
        return np.where(k1 > 1e-9, k0 * (k0 - 1) / np.maximum(k1, 1e-9), -r.min())
    m = r.max() if R is not None else r
    return _p(fn, c - m, c + m, col, op, k, mat)


def box(c, half, rnd=0.01, col=(1, 1, 1), op="add", k=0.005, mat="body", R=None):
    c, half = V(*c), V(*half)

    def fn(p):
        q = p - c
        if R is not None:
            q = q @ R
        q = np.abs(q) - half + rnd
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0) - rnd
    m = np.linalg.norm(half) if R is not None else half
    return _p(fn, c - m, c + m, col, op, k, mat)


def chain(points, radii, **kw):
    return [cap(points[i], points[i + 1], radii[i], radii[i + 1], **kw) for i in range(len(points) - 1)]


def noise(p, scale, seed=0):
    q = p * scale
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)

    def h(o):
        n = (i[:, 0] + o[0]) * 374761393 + (i[:, 1] + o[1]) * 668265263 + (i[:, 2] + o[2]) * 2147483647 + seed * 97531
        n = (n ^ (n >> 13)) * 1274126177
        return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0
    out = 0
    for x in (0, 1):
        for y in (0, 1):
            for z in (0, 1):
                w = np.abs(1 - x - f[:, 0]) * np.abs(1 - y - f[:, 1]) * np.abs(1 - z - f[:, 2])
                out = out + w * h((x, y, z))
    return out


def evaluate(prims, p, colour=False):
    """Folds the primitives into one field, and the colour and material that go with it."""
    d = np.full(len(p), 9.0)
    col = np.ones((len(p), 3))
    mat = np.zeros(len(p), int)
    names = []
    for q in prims:
        e, k = q["fn"](p), max(q["k"], 1e-5)
        if q["op"] == "add":
            h = np.clip(0.5 + 0.5 * (d - e) / k, 0, 1)
            d = d + (e - d) * h - k * h * (1 - h)
        elif q["op"] == "sub":
            h = np.clip(0.5 - 0.5 * (d + e) / k, 0, 1)
            d = d + (-e - d) * h + k * h * (1 - h)
        else:
            h = np.clip(-e / k, 0, 1)
        if colour:
            col = col + (q["col"] - col) * h[:, None]
            if q["mat"] not in names:
                names.append(q["mat"])
            if q["op"] == "add":
                mat = np.where(h > 0.5, names.index(q["mat"]), mat)
    return (d, col, mat, names) if colour else d


def mesh_part(name, prims, pivot, voxel, tris, rough=0.0, rough_scale=18, grime=0.3, seed=1):
    solid = [q for q in prims if q["op"] == "add"]
    lo = np.min([q["lo"] for q in solid], axis=0) - voxel * 4
    hi = np.max([q["hi"] for q in solid], axis=0) + voxel * 4
    n = np.ceil((hi - lo) / voxel).astype(int)
    ax = [lo[i] + np.arange(n[i]) * voxel for i in range(3)]
    p = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
    d = evaluate(prims, p)
    if rough:
        d = d + (noise(p, rough_scale, seed) - 0.5) * rough
    grid = openvdb.FloatGrid(voxel * 3)
    grid.copyFromArray(np.clip(d, -voxel * 3, voxel * 3).reshape(n).astype(np.float32))
    verts, quads = grid.convertToQuads(isovalue=0.0)
    verts = verts * voxel + lo
    me = bpy.data.meshes.new(name)
    me.from_pydata((verts - V(*pivot)).tolist(), [], [tuple(int(i) for i in f[::-1]) for f in quads])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    count = len(quads) * 2
    if count > tris:
        mod = ob.modifiers.new("d", "DECIMATE")
        mod.ratio = tris / count
        dg = bpy.context.evaluated_depsgraph_get()
        low = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        ob.modifiers.clear()
        ob.data = low
        bpy.data.meshes.remove(me)
        me = low
        me.name = name
    me.validate()      # decimation can leave doubled faces
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    w = co.reshape(-1, 3) + V(*pivot)
    nr = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("normal", nr)
    nr = nr.reshape(-1, 3)
    _, col, mat, names = evaluate(prims, w, True)
    ao = np.clip(evaluate(prims, w + nr * 0.05) / 0.05, 0, 1) * 0.6 + 0.4
    dirt = 1 - grime * noise(w, 14, seed + 5) * noise(w, 45, seed + 9) * 1.8
    col = np.clip(col * (ao * np.clip(dirt, 0, 1))[:, None], 0, 1)
    lin = np.where(col <= 0.04045, col / 12.92, ((col + 0.055) / 1.055) ** 2.4)
    attr = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    attr.data.foreach_set("color", np.c_[lin, np.ones(len(lin))].ravel().astype(np.float32))
    me.color_attributes.active_color = attr
    for m in names:
        me.materials.append(material(m))
    for f in me.polygons:
        ids = [mat[v] for v in f.vertices]
        f.material_index = int(max(set(ids), key=ids.count))
        f.use_smooth = True
    return ob


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Col"
    nt.links.new(vc.outputs[0], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.85
    if name in ("eye", "glow"):
        nt.links.new(vc.outputs[0], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 3.0 if name == "glow" else 0.0
    return m


def part(name, prims, pivot, parent=None, voxel=0.012, tris=500, **kw):
    return dict(name=name, prims=prims, pivot=pivot, parent=parent, voxel=voxel, tris=tris, **kw)


def build(model, parts, at=(0, 0, 0)):
    """Meshes every part under one root empty and returns the root."""
    for ob in [o for o in bpy.data.objects if o.get("model") == model]:
        bpy.data.objects.remove(ob, do_unlink=True)
    root = bpy.data.objects.new(model, None)
    bpy.context.scene.collection.objects.link(root)
    root["model"] = model
    done, pivots = {None: root}, {None: V(0, 0, 0)}
    for spec in parts:
        s = dict(spec)
        name, prims, pivot, parent = (s.pop(x) for x in ("name", "prims", "pivot", "parent"))
        ob = mesh_part(name, prims, pivot, **s)
        ob["model"], ob["part"] = model, name
        ob.parent = done[parent]
        ob.location = V(*pivot) - pivots[parent]
        done[name], pivots[name] = ob, V(*pivot)
    root.location = at
    return root


def export(model, folder):
    obs = [o for o in bpy.data.objects if o.get("model") == model]
    root = next(o for o in obs if o.parent is None)
    old, names = root.location.copy(), {o: o.name for o in obs}
    root.location = (0, 0, 0)
    for o in obs:                      # free the plain part names for this file
        if "part" in o:
            clash = bpy.data.objects.get(o["part"])
            if clash and clash != o:
                clash.name = o["part"] + "_x"
            o.name = o["part"]
    bpy.context.view_layer.update()
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    path = os.path.join(folder, model + ".glb")
    logging.getLogger("io_scene_gltf2").setLevel(logging.ERROR)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, use_active_scene=True, export_animations=False,
                              export_vertex_color="ACTIVE", export_texcoords=False, export_yup=True)
    root.location = old
    tris = sum(len(p.vertices) - 2 for o in obs if o.type == "MESH" for p in o.data.polygons)
    return "%s: %d tris, %d KB" % (model, tris, os.path.getsize(path) // 1024)
