"""Sculpting with shapes that melt into and cut out of each other. The same shapes give the mesh, its colours and,
at every texel, the slope of the surface, so that nothing is lost when the mesh is made light."""
import math
import bpy, openvdb
import numpy as np
from bake import layers, mix, noise, step, tilt, unit, wrap
from body import Piece, normals

V = lambda *a: np.array(a, float)

# How each kind of surface feels: detail, metres it covers, depth, roughness, how much light it lets through
LOOKS = dict(skin=("pores", .05, 1.6e-4, .55, 1.0), hide=("hide", .055, 5e-4, .62, .8), gore=("gore", .07, 1.1e-3, .20, .9), bone=("plain", .02, 1.2e-4, .55, .3), tooth=("plain", .02, 5e-5, .28, .4),
             card=("plain", .03, 1.2e-4, .92, 0), plastic=("plain", .02, 3e-5, .38, 0), wrap=("crinkle", .30, 2.4e-3, .14, .35), paper=("plain", .06, 4e-4, .9, .2), dark=("plain", .05, 1e-4, .8, 0), cloth=("knit", .12, 4e-4, .95, 0))


def _shape(fn, lo, hi, col, op, k, look):
    return dict(fn=fn, lo=np.array(lo, float), hi=np.array(hi, float), col=np.array(col, float), op=op, k=max(k, 1e-5), look=look)


def cap(a, b, ra, rb=None, col=(.8, .8, .8), op="add", k=.02, look="skin"):
    """A rounded cone from a to b."""
    a, b = V(*a), V(*b)
    rb = ra if rb is None else rb
    ba = b - a

    def fn(p):
        h = np.clip((p - a) @ ba / max(ba @ ba, 1e-9), 0, 1)
        return np.linalg.norm(p - a - h[:, None] * ba, axis=1) - (ra + (rb - ra) * h)
    r = max(ra, rb)
    return _shape(fn, np.minimum(a, b) - r, np.maximum(a, b) + r, col, op, k, look)


def ell(c, r, col=(.8, .8, .8), op="add", k=.02, look="skin", R=None):
    """An egg."""
    c, r = V(*c), V(*(r if hasattr(r, "__len__") else (r, r, r)))

    def fn(p):
        q = p - c if R is None else (p - c) @ R
        k0, k1 = np.linalg.norm(q / r, axis=1), np.linalg.norm(q / (r * r), axis=1)
        return np.where(k1 > 1e-9, k0 * (k0 - 1) / np.maximum(k1, 1e-9), -r.min())
    m = r.max() if R is not None else r
    return _shape(fn, c - m, c + m, col, op, k, look)


def box(c, half, rnd=.01, col=(.8, .8, .8), op="add", k=.005, look="skin", R=None):
    c, half = V(*c), V(*half)

    def fn(p):
        q = np.abs(p - c if R is None else (p - c) @ R) - half + rnd
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0) - rnd
    m = np.linalg.norm(half) if R is not None else half
    return _shape(fn, c - m, c + m, col, op, k, look)


def chain(points, radii, **kw):
    return [cap(points[i], points[i + 1], radii[i], radii[i + 1], **kw) for i in range(len(points) - 1)]


def evaluate(shapes, p, colour=False, reach=.02):
    """Folds the shapes into one distance, and the colour and kind of surface that go with it."""
    d = np.full(len(p), 9.0)
    col, look, names = np.ones((len(p), 3)), np.zeros(len(p), int), []
    for q in shapes:
        on = np.nonzero(((p > q["lo"] - q["k"] - reach) & (p < q["hi"] + q["k"] + reach)).all(1))[0]
        if colour and q["look"] not in names:
            names.append(q["look"])
        if not len(on):
            continue
        e, k, was = q["fn"](p[on]), q["k"], d[on]
        if q["op"] == "add":
            h = np.clip(.5 + .5 * (was - e) / k, 0, 1)
            d[on] = was + (e - was) * h - k * h * (1 - h)
        elif q["op"] == "sub":
            h = np.clip(.5 - .5 * (was + e) / k, 0, 1)
            d[on] = was + (-e - was) * h + k * h * (1 - h)
        else:
            h = np.clip(-e / k, 0, 1)
        if colour:
            col[on] += (q["col"] - col[on]) * h[:, None]
            look[on] = np.where(h > .5, names.index(q["look"]), look[on])
    return (d, col, look, names) if colour else d


def mesh(field, lo, hi, voxel, tris):
    """The surface where the field is zero, as points and triangles."""
    lo, hi = np.array(lo) - voxel * 4, np.array(hi) + voxel * 4
    n = np.ceil((hi - lo) / voxel).astype(int)
    d = np.empty(n, np.float32)
    y, z = lo[1] + np.arange(n[1]) * voxel, lo[2] + np.arange(n[2]) * voxel
    for a in range(0, n[0], 24):
        x = lo[0] + np.arange(a, min(a + 24, n[0])) * voxel
        d[a:a + 24] = field(np.stack(np.meshgrid(x, y, z, indexing="ij"), -1).reshape(-1, 3)).reshape(len(x), n[1], n[2])
    return surface(d, lo, voxel, tris)


def surface(d, lo, voxel, tris):
    grid = openvdb.FloatGrid(voxel * 3)
    grid.copyFromArray(np.clip(d, -voxel * 3, voxel * 3).astype(np.float32))
    v, q = grid.convertToQuads(isovalue=0.0)
    v = np.asarray(v, float) * voxel + lo
    q = np.asarray(q, int)[:, ::-1]
    v, f = lighter(v, np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]), tris)
    # Outwards is where the field grows.
    i = np.clip(np.round((v[f].mean(1) + normals(v, f)[f].mean(1) * voxel * 1.5 - lo) / voxel).astype(int), 0, np.array(d.shape) - 1)
    return (v, f[:, ::-1]) if np.median(d[tuple(i.T)]) < 0 else (v, f)


def lighter(v, f, tris):
    if len(f) <= tris:
        return v, f
    me = bpy.data.meshes.new("d")
    me.from_pydata(v.tolist(), [], f.tolist())
    ob = bpy.data.objects.new("d", me)
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new("d", "DECIMATE")
    m.ratio = tris / len(f)
    low = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    low.calc_loop_triangles()
    a, b = np.empty(len(low.vertices) * 3, np.float32), np.empty(len(low.loop_triangles) * 3, np.int32)
    low.vertices.foreach_get("co", a)
    low.loop_triangles.foreach_get("vertices", b)
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.meshes.remove(me)
    bpy.data.meshes.remove(low)
    return a.reshape(-1, 3).astype(float), b.reshape(-1, 3)


class Sculpt:
    """A lump made of shapes. `piece` meshes it, and it paints itself."""

    def __init__(self, shapes, voxel=.004, tris=3000, rough=0.0, scale=30, seed=1, grime=.25, wet=0.0, stains=()):
        self.shapes, self.voxel, self.tris, self.rough, self.scale, self.seed, self.grime, self.wet, self.stains = shapes, voxel, tris, rough, scale, seed, grime, wet, stains

    def field(self, p):
        d = evaluate(self.shapes, p, reach=self.voxel * 4)
        return d + (layers(p, self.scale, self.seed, 3) - .5) * self.rough if self.rough else d

    def piece(self, rig, weigh, room=1.0, tint=(0, 0, 0, 0)):
        solid = [q for q in self.shapes if q["op"] == "add"]
        v, f = mesh(self.field, np.min([q["lo"] for q in solid], 0), np.max([q["hi"] for q in solid], 0), self.voxel, self.tris)
        w = weigh(v) if callable(weigh) else rig.one(weigh, len(v))
        return Piece(v, f, w, self, None, self.slope(v, self.voxel), "body", room, tint)

    def slope(self, p, e):
        """The way out of the surface, from four probes around each point."""
        k = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1.]])
        return unit(sum(a * self.field(p + a * e)[:, None] for a in k))

    def __call__(self, c):
        # Back onto the real surface, which the light mesh only follows roughly.
        p = c.p - c.n * np.clip(self.field(c.p), -self.voxel * 2, self.voxel * 2)[:, None]
        n = self.slope(p, max(self.voxel * .35, 6e-4))
        n = unit(np.where((n * c.n).sum(1, keepdims=True) < .1, c.n, n))
        _, col, look, names = evaluate(self.shapes, p, True, self.voxel * 4)
        rough, flesh, lean = np.full(len(p), .6), np.zeros(len(p)), np.zeros((len(p), 3))
        for i, name in enumerate(names):
            on = look == i
            if not on.any():
                continue
            kind, width, depth, r, thin = LOOKS[name]
            h, lean[on] = wrap(p[on], n[on], kind, width, depth)
            rough[on], flesh[on] = r, thin
            shade = col[on] * (.80 + .30 * h)[:, None]
            if name in ("skin", "hide", "gore"):
                blotch = layers(p[on], 34, self.seed + 3)
                shade = mix(shade, shade * (1.05, .74, .70), step(.42, .72, blotch) * .6)
            if name == "card":                      # the ribs inside corrugated board show through
                shade = shade * (1 + .05 * np.sin(p[on] @ V(1, .4, 0) * 900))[:, None] * (.92 + .16 * noise(p[on], (90, 90, 9), 4))[:, None]
            col[on] = shade
        for q in self.stains:
            col, rough = q(p, col, rough)
        dirt = self.grime * noise(p, 14, self.seed + 5) * noise(p, 45, self.seed + 9) * 1.8
        col = col * (1 - np.clip(dirt, 0, .9))[:, None]
        if self.wet:
            rough = rough * (1 - .6 * self.wet)
        return dict(col=np.clip(col, 0, 1), rough=np.clip(rough + (noise(p, 260, 5) - .5) * .1, .06, 1), flesh=flesh, nrm=tilt(n, lean), ao=1)
