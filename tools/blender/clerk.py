"""The clerk the player is. Dresses a body from tools/bodies in the shop's uniform. See tools/README.md.

Runs inside Blender (its Python console, or Blender MCP). Metres, x right, y forward, z up, facing +y.
"""
import json, os, struct, sys
import bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

REPO = globals().get("REPO", "")
sys.path.insert(0, os.path.join(REPO, "tools/bodies"))
MASKED = globals().get("MASKED", False)          # The uniform comes with a mask, which hides the face
MODELS = os.path.join(REPO, "assets/models/entities")
TYPES = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
unswing = lambda v: np.stack([v[..., 0], -v[..., 2], v[..., 1]], -1).astype(float)
bump = lambda x, width: np.exp(-(x / width) ** 2)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def load(name):
    """Bones and surfaces of a .glb that glb.py wrote."""
    raw = open(os.path.join(MODELS, name + ".glb"), "rb").read()
    n = struct.unpack("<I", raw[12:16])[0]
    doc, blob = json.loads(raw[20:20 + n]), raw[28 + n:]

    def get(i):
        a = doc["accessors"][i]
        view, kind = doc["bufferViews"][a["bufferView"]], TYPES[a["componentType"]]
        at = view.get("byteOffset", 0) + a.get("byteOffset", 0)
        out = np.frombuffer(blob, kind, a["count"] * WIDE[a["type"]], at)
        return out.reshape(a["count"], -1) if WIDE[a["type"]] > 1 else out

    skin = doc["skins"][0]
    inverse = np.swapaxes(get(skin["inverseBindMatrices"]).reshape(-1, 4, 4), 1, 2)
    parent = {k: i for i, x in enumerate(doc["nodes"]) for k in x.get("children", [])}
    bones = []
    for j, node in enumerate(skin["joints"]):
        up = parent.get(node)
        bones.append((doc["nodes"][node]["name"], doc["nodes"][up]["name"] if up in skin["joints"] else None, -inverse[j][:3, 3].astype(float)))
    mesh, surfaces = doc["meshes"][0], []
    for p in mesh["primitives"]:
        a = p["attributes"]
        w = np.zeros((doc["accessors"][a["POSITION"]]["count"], len(bones)))
        np.put_along_axis(w, get(a["JOINTS_0"]).astype(int)[:, ::-1], get(a["WEIGHTS_0"]).astype(float)[:, ::-1], 1)
        t, uv = get(a["TANGENT"]), get(a["TEXCOORD_0"]).astype(float)
        surfaces.append(dict(
            name=doc["materials"][p["material"]]["name"], v=unswing(get(a["POSITION"])), n=unswing(get(a["NORMAL"])),
            t=np.concatenate([unswing(t[:, :3]), t[:, 3:]], 1), uv=np.stack([uv[:, 0], 1 - uv[:, 1]], 1), c=get(a["COLOR_0"]) / 255.0,
            w=w, f=get(p["indices"]).astype(int).reshape(-1, 3),
            shapes={k: unswing(get(x["POSITION"])) for k, x in zip(mesh.get("extras", {}).get("targetNames", []), p.get("targets", []))}))
    return bones, surfaces


def pieces_of(s):
    """Which connected piece each face belongs to, seams in the layout ignored."""
    _, same = np.unique(np.round(s["v"], 5), axis=0, return_inverse=True)
    f = same.reshape(-1)[s["f"]]
    label = np.arange(f.max() + 1)
    while True:
        low = label[f].min(1)
        new = label.copy()
        np.minimum.at(new, f.reshape(-1), np.repeat(low, 3))
        new = new[new]
        if (new == label).all():
            return label[f[:, 0]]
        label = new


def keep(s, faces):
    """The same surface with only some of its faces."""
    used, f = np.unique(s["f"][faces], return_inverse=True)
    out = {k: s[k][used] for k in ("v", "n", "t", "uv", "c", "w")}
    return dict(out, name=s["name"], f=f.reshape(-1, 3), shapes={k: d[used] for k, d in s["shapes"].items()})


# The vest's pictures lie side by side: the front as seen from in front, then the back. Below them is the mask.
PATCH, FLOOR = .75, .80                     # metres one picture covers, and the height it starts at
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def refine(v, w, f, times):
    """Splits every triangle in four."""
    for _ in range(times):
        e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
        e, back = np.unique(e, axis=0, return_inverse=True)
        a, b, c = (back.reshape(3, -1) + len(v))
        v, w = np.concatenate([v, v[e].mean(1)]), np.concatenate([w, w[e].mean(1)])
        f = np.concatenate([np.stack(q, 1) for q in ((f[:, 0], a, c), (a, f[:, 1], b), (c, b, f[:, 2]), (a, b, c))])
    return v, w, f


def relax(x, f, times, hold=None):
    """Evens values out over a mesh. The edge only evens out along itself."""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    key, count = np.unique(np.sort(e, 1), axis=0, return_counts=True)
    rim = key[count == 1]
    edge = np.zeros(len(x), bool)
    edge[rim] = True
    inner = key[~(edge[key[:, 0]] & edge[key[:, 1]])]
    for _ in range(times):
        out, n = np.zeros_like(x), np.zeros(len(x))
        for pairs, to_edge in ((inner, False), (rim, True)):
            for a, b in (pairs.T, pairs.T[::-1]):
                on = edge[a] == to_edge
                np.add.at(out, a[on], x[b[on]])
                np.add.at(n, a[on], 1)
        mean = out / np.maximum(n, 1).reshape((-1,) + (1,) * (x.ndim - 1))
        x = np.where((n > 0).reshape((-1,) + (1,) * (x.ndim - 1)), x * .5 + mean * .5, x)
    return x


def cut(v, w, f, inside):
    """Keeps the side of the mesh where inside > 0, with a clean edge right along 0."""
    v, w, out, made = list(v), list(w), [], {}

    def between(a, b):
        k = (min(a, b), max(a, b))
        if k not in made:
            t = inside[k[0]] / (inside[k[0]] - inside[k[1]])
            made[k] = len(v)
            v.append(v[k[0]] * (1 - t) + v[k[1]] * t)
            w.append(w[k[0]] * (1 - t) + w[k[1]] * t)
        return made[k]

    for tri in f.tolist():
        ring = []
        for a, b in zip(tri, tri[1:] + tri[:1]):
            if inside[a] > 0:
                ring.append(a)
            if (inside[a] > 0) != (inside[b] > 0):
                ring.append(between(a, b))
        out += [[ring[0], ring[i], ring[i + 1]] for i in range(1, len(ring) - 1)]
    f = np.array(out)
    used, f = np.unique(f, return_inverse=True)
    return np.array(v)[used], np.array(w)[used], f.reshape(-1, 3)


def facing(v, f):
    n = np.zeros_like(v)
    face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3):
        np.add.at(n, f[:, i], face)
    return unit(n)


def surface(v, f, uv, w, n, right):
    """right is which way the picture's right side points, for each vertex."""
    t = unit(right - n * (right * n).sum(1, keepdims=True))
    return dict(name="uniform", v=v, n=n, t=np.concatenate([t, np.ones((len(v), 1))], 1), uv=uv, c=np.zeros((len(v), 4)), w=w, f=f, shapes={"Blink": np.zeros_like(v)})


def join(parts):
    first = np.cumsum([0] + [len(p["v"]) for p in parts])
    out = {k: np.concatenate([p[k] for p in parts]) for k in ("v", "n", "t", "uv", "c", "w")}
    return dict(out, name=parts[0]["name"], f=np.concatenate([p["f"] + a for p, a in zip(parts, first)]), shapes={k: np.concatenate([p["shapes"][k] for p in parts]) for k in parts[0]["shapes"]})


def thicken(v, f, w, n, deep):
    """A lining behind the cloth, and a strip that closes the edge."""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    _, at, count = np.unique(np.sort(e, 1), axis=0, return_index=True, return_counts=True)
    rim, k = e[at[count == 1]], len(v)
    a, b = rim.T
    side = np.concatenate([np.stack([b, a, a + k], 1), np.stack([b, a + k, b + k], 1)])
    return np.concatenate([v, v - n * deep]), np.concatenate([f, f[:, ::-1] + k, side]), np.concatenate([w, w])


def vest(shirt, bones):
    names = [b[0] for b in bones]
    _, first, same = np.unique(np.round(shirt["v"], 5), axis=0, return_index=True, return_inverse=True)
    v, w, f = refine(shirt["v"][first], shirt["w"][first], same.reshape(-1)[shirt["f"]], 2)
    arm = relax(w[:, [i for i, n in enumerate(names) if n.startswith(("Arm", "Fore"))]].sum(1), f, 14)
    front = v[:, 1] > .0
    x, z = np.abs(v[:, 0]), v[:, 2]
    # The armhole follows the sleeve below, and leaves a strap over the shoulder.
    hole = np.minimum((.40 - arm) * .16, .158 - x + .5 * np.maximum(1.33 - z, 0))
    collar = np.where(front, np.hypot(x / .104, (z - 1.535) / .150), np.hypot(x / .104, (z - 1.535) / .055)) - 1
    v, w, f = cut(v, w, f, np.minimum(hole, collar * .09))
    label = pieces_of(dict(v=v, f=f))
    f = f[label == np.bincount(label).argmax()]
    used, f = np.unique(f, return_inverse=True)
    v, w, f = v[used], w[used], f.reshape(-1, 3)
    n = facing(v, f)
    skin, out = v, relax(n, f, 3)
    v = relax(v + n * .017, f, 10) + n * .003
    # The straps lie on the shoulders instead of standing off them.
    off = ((v - skin) * out).sum(1)
    flat = smooth(1.34, 1.42, skin[:, 2])
    v += out * ((np.clip(off, .008, .011) - off) * flat)[:, None]
    v[:, 2] -= .040 * smooth(.98, .87, v[:, 2])
    v[:, :2] *= (1 + .035 * smooth(1.02, .86, v[:, 2]))[:, None]
    w = relax(w, f, 6)
    n = relax(facing(v, f), f, 2)
    n = unit(n)
    k = len(v)
    v, f, w = thicken(v, f, w, n, .006)
    n = np.concatenate([n, -n])
    # Front and back each get a flat picture. Vertices on the border between them are doubled.
    mid = v[f].mean(1)
    outward = np.concatenate([n[:k], n[:k]])
    is_front = outward[f].mean(1)[:, 1] > 0
    parts = []
    for on, way, place in ((is_front, -1.0, 0.0), (~is_front, 1.0, .5)):
        used, g = np.unique(f[on], return_inverse=True)
        p = v[used]
        uv = np.stack([place + .5 * np.clip(.5 + way * p[:, 0] / PATCH, .002, .998), .5 + .5 * np.clip((p[:, 2] - FLOOR) / PATCH, .002, .998)], 1)
        parts.append(surface(p, g.reshape(-1, 3), uv, w[used], n[used], np.tile([way, 0, 0], (len(p), 1))))
    return join(parts)


def mask(head, bones):
    """A stiff white mask, stretched from the bridge of the nose to under the chin, and its two elastics."""
    names = [b[0] for b in bones]
    at = {b[0]: b[2] for b in bones}
    tree = BVHTree.FromPolygons([Vector(p) for p in head["v"]], head["f"].tolist())
    eye = at["Eyes"][2]

    def reach(a, z):
        """How far out the skin is from the middle of the head, in one direction."""
        d = Vector((np.sin(a), np.cos(a), 0))
        hit = tree.ray_cast(Vector((0, .035, z)) + d * .3, -d)
        return .3 - hit[3] if hit[0] else 0.0

    rows, cols = 33, 49
    s, r = np.linspace(-1, 1, cols), np.linspace(0, 1, rows)
    A = np.tile(s * np.radians(76), (rows, 1))
    top = eye - .019 - .016 * np.abs(s) ** 1.5 + .004 * np.exp(-(s / .16) ** 2)
    low = eye - .132 + .034 * np.abs(s) ** 1.8
    Z = top + (low - top) * r[:, None]
    R = np.array([[reach(a, z) for a, z in zip(p, q)] for p, q in zip(A, Z)])
    # Cloth spans the hollows, and stays with the chin where the neck falls away.
    for _ in range(60):
        g = np.pad(R, 1, mode="edge")
        R = np.maximum(R, (g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]) / 4)
    for _ in range(3):
        g = np.pad(R, 1, mode="edge")
        R = (g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:] + 4 * R) / 8
    middle = 1 - smooth(.62, .95, np.abs(s))
    # Stiff enough to stand off the mouth
    R += .0045 + .011 * np.sin(np.pi * np.clip(r * 1.08, 0, 1))[:, None] ** .8 * middle
    v = np.stack([np.sin(A) * R, .035 + np.cos(A) * R, Z], -1).reshape(-1, 3)
    i = np.arange(rows * cols).reshape(rows, cols)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    n = facing(v, f)
    if (n * (v - [0, .035, eye])).sum(1).mean() < 0:
        f, n = f[:, ::-1], -n
    k = len(v)
    uv = np.stack([.02 + .46 * (1 - np.tile((s + 1) / 2, rows)), .48 - .46 * np.repeat(r, cols)], 1)
    on = np.zeros((1, len(names)))
    on[0, names.index("Head")] = 1
    V, F, _ = thicken(v, f, np.zeros((k, 1)), n, .002)
    parts = [surface(V, F, np.tile(uv, (2, 1)), np.repeat(on, len(V), 0), np.concatenate([n, -n]), np.tile([-1.0, 0, 0], (len(V), 1)))]
    for col in (0, cols - 1):
        for row, up in ((1, .010), (rows - 2, -.004)):
            a0, z0, r0 = A[row, col], Z[row, col], R[row, col]
            t = np.linspace(0, 1, 9)
            a, z = a0 + np.sign(a0) * np.radians(21) * t, z0 + (eye - .028 + up - z0) * t
            far = np.array([max(reach(p, h) + .002, r0 * (1 - u)) for p, h, u in zip(a, z, t)])
            line = np.stack([np.sin(a) * far, .035 + np.cos(a) * far, z], 1)
            along = unit(np.gradient(line, axis=0))
            out = unit(np.stack([np.sin(a), np.cos(a), a * 0], 1))
            across = unit(np.cross(along, out))
            ring = np.linspace(0, 2 * np.pi, 6, endpoint=False)
            N = (np.cos(ring)[None, :, None] * out[:, None] + np.sin(ring)[None, :, None] * across[:, None])
            P = (line[:, None] + N * .0015).reshape(-1, 3)
            j = np.arange(len(P)).reshape(len(t), 6)
            u = np.roll(j, -1, 1)
            G = np.stack([j[:-1], u[:-1], u[1:], j[1:]], -1).reshape(-1, 4)
            G = np.concatenate([G[:, [0, 1, 2]], G[:, [0, 2, 3]]])
            N = N.reshape(-1, 3)
            if (facing(P, G) * N).sum() < 0:
                G = G[:, ::-1]
            parts.append(surface(P, G, np.tile([.75, .25], (len(P), 1)), np.repeat(on, len(P), 0), N, np.tile([0, 0, 1.0], (len(P), 1))))
    return join(parts)


def portrait(body, kind, label, bones):
    """Turns the borrowed head into the clerk's own."""
    from portrait import shape
    eye = next(b[2] for b in bones if b[0] == "Eyes")
    head = np.unique(body["f"][kind == "head"])
    balls = head[body["c"][head, 3] > .5]
    was = body["v"].copy()
    body["v"][head] = shape(body["v"][head] - eye) + eye
    body["v"][balls] = shape(was[balls] - eye, True) + eye
    # New shape, new shading. Seams in the layout share one normal.
    _, first, same = np.unique(np.round(was, 5), axis=0, return_index=True, return_inverse=True)
    same = same.reshape(-1)
    skin = np.setdiff1d(head, balls)
    old, new = facing(was[first], same[body["f"]])[same], facing(body["v"][first], same[body["f"]])[same]
    body["n"][skin] = unit(body["n"][skin] + new[skin] - old[skin])


def haircut(hair, eye, skull, bones):
    """Short at the sides, longer on top and swept across; with the beard and the eyebrows."""
    from portrait import grow
    names = [b[0] for b in bones]
    here = next(b[2] for b in bones if b[0] == "Eyes")
    v = hair["v"] - eye
    tree = BVHTree.FromPolygons([Vector(p) for p in skull["v"] - here], skull["f"].tolist())
    middle = np.array([0, -.075, .030])

    def skin_at(d):
        """From the middle of the head to the scalp, along each direction."""
        hits = [tree.ray_cast(Vector(middle + q * .3), Vector(-q)) for q in d]
        return np.array([.3 - h[3] if h[0] else .1 for h in hits])

    # It was parted in the middle. Both halves become one, combed over from the right to the left.
    label = pieces_of(hair)
    far = np.linalg.norm(v - middle, axis=1)
    d = (v - middle) / far[:, None]
    off = far - skin_at(d)
    on_top = np.zeros(len(v), bool)
    for l in np.unique(label):
        i = np.unique(hair["f"][label == l])
        if v[i, 2].mean() > .070 and v[i, 1].mean() > -.150:
            on_top[i] = True
            flip = np.sign(v[i, 0].mean())
            flat = np.hypot(d[i, 0], d[i, 2])
            angle = np.arctan2(d[i, 0] * flip, d[i, 2])
            angle = np.radians(35) - angle * 1.55 + np.sin(l * 7.13) * .10
            d[i] = np.stack([np.sin(angle) * flat, d[i, 1], np.cos(angle) * flat], 1)
    lean = np.arctan2(d[:, 0], d[:, 2])
    high = np.interp(lean, np.radians([-75, -45, 0, 30, 60]), [.30, .65, 1.0, 1.0, .45])
    off = np.where(on_top, .003 + off.clip(0) * high, np.minimum(off, .0035 + off * .22))
    v = middle + d * (skin_at(d) + off)[:, None]
    hair = dict(hair, v=v + here)
    p, n, uv, c, w, f = grow(skull["v"] - here, skull["f"], skull["w"], np.random.default_rng(7))
    t = unit(np.cross(n, [0, 0, 1.0]) + 1e-6)
    strands = dict(name="hair", v=p + here, n=n, t=np.concatenate([t, np.ones((len(p), 1))], 1), uv=uv, c=c, w=w, f=f, shapes={"Blink": np.zeros_like(p)})
    print("beard and brows:", len(f), "faces")
    return join([hair, strands])


def dress():
    """The whole clerk, and what they see of themselves: no head."""
    bones, (body, _) = load("customer_hood")
    names = [b[0] for b in bones]
    other, (_, hair) = load("customer_man")
    label = pieces_of(body)
    mine = lambda l: body["f"][label == l]
    kinds = {}
    for l in np.unique(label):
        i = np.unique(mine(l))
        p, red, bone = body["v"][i], body["c"][i, 0].mean() > .5, names[body["w"][i].sum(0).argmax()]
        # The hood is the only cloth that starts above the chest.
        kinds[l] = "hood" if red and p[:, 2].min() > 1.4 else "shirt" if red else "head" if bone in ("Head", "Jaw", "EyeL", "EyeR", "Eyes") else "cuff" if bone.startswith("Shin") and p[:, 2].max() < .3 else "rest"
    kind = np.array([kinds[l] for l in label])
    # The turn-ups of the jeans go clear round the outside of the legs.
    cuffs = np.unique(body["f"][kind == "cuff"])
    body["v"][cuffs, :2] += body["n"][cuffs, :2] * .009
    # And nothing of the leg inside them shows through.
    low = body["v"][body["f"]][:, :, 2].max(1) < .19
    legs = (kind == "rest") & low & np.isin(label, [l for l in kinds if np.ptp(body["v"][np.unique(mine(l)), 2]) > .5])
    kind[legs] = "hood"
    portrait(body, kind, label, bones)
    skull = keep(body, (kind == "head") & (label == max((l for l in kinds if kinds[l] == "head"), key=lambda l: (label == l).sum())))
    where = lambda b, n: next(x[2] for x in b if x[0] == n)
    hair = haircut(hair, where(other, "Eyes"), skull, bones)
    cloth = vest(keep(body, kind == "shirt"), bones)
    return bones, dict(clerk=[keep(body, kind != "hood"), hair, join([cloth, mask(skull, bones)]) if MASKED else cloth],
                       clerk_eyes=[keep(body, (kind == "shirt") | (kind == "rest") | (kind == "cuff")), cloth])


def show(name, surfaces, x=0.0):
    """Puts it in the open scene to look at."""
    for s in surfaces:
        me = bpy.data.meshes.new(name + "_" + s["name"])
        me.from_pydata((s["v"] + (x, 0, 0)).tolist(), [], s["f"].tolist())
        layer = me.uv_layers.new(name="UV")
        layer.data.foreach_set("uv", s["uv"][s["f"].reshape(-1)].reshape(-1))
        me.normals_split_custom_set_from_vertices(s["n"].tolist())
        paint = me.color_attributes.new("Slots", "FLOAT_COLOR", "POINT")
        paint.data.foreach_set("color", s["c"].reshape(-1))
        ob = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(ob)
        yield ob, s["name"]


def make():
    import glb
    bones, looks = dress()
    for name, surfaces in looks.items():
        glb.write(os.path.join(MODELS, name + ".glb"), bones, surfaces, ("Blink",))
    return bones, looks
