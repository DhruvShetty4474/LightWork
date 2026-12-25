"""What can be done to a body: starve it, split its skin, take its arms and put them somewhere else."""
import math
from types import SimpleNamespace
import numpy as np
from scipy.spatial import cKDTree
from bake import layers, mix, noise, ridges, step, tilt, unit, wrap
from body import Piece, normals, triangles
from people import tube

LIMBS = ("upperarm", "lowerarm", "wrist", "metacarpal", "finger")
TORSO = ("spine", "pelvis", "root", "clavicle", "shoulder", "breast", "neck01")


def share(h, *names):
    """How much of each vertex belongs to bones that start with any of these names."""
    return h.lib.w[:, [i for i, b in enumerate(h.lib.order) if b.startswith(names)]].sum(1)


def side(h, n, *names):
    return h.lib.w[:, [i for i, b in enumerate(h.lib.order) if b.startswith(names) and b.endswith("." + n)]].sum(1)


class Bones:
    """The skeleton showing through a starved body, as a height above the skin. Works on the resting shape."""

    def __init__(self, h, amount=1.0):
        j = h.joint
        self.k, self.amount = h.scale and (h.rest[:, 2].max() / 1.75), amount
        self.top, self.low = j("clavicle.L")[2] + .012 * self.k, j("upperleg01.L")[2]
        self.tall = self.top - self.low
        line = np.array([j(b) for b in ("root", "spine05", "spine04", "spine03", "spine02", "spine01", "neck01")])
        self.line = line[np.argsort(line[:, 2])]
        self.neck = j("neck01")
        self.shoulder = abs(j("upperarm01.L")[0])

    def __call__(self, p):
        """Metres the skin stands out (or sinks) here."""
        k = self.k
        x, z = np.abs(p[:, 0]) / k, p[:, 2]
        y = (p[:, 1] - np.interp(z, self.line[:, 2], self.line[:, 1])) / k
        u, a = (self.top - z) / self.tall, np.arctan2(x, y)                    # u: 0 collarbones, 1 hips. a: 0 front, pi back
        margin = np.interp(a, [0, .35, 1.0, 1.7, 3.14], [.36, .44, .62, .66, .58])        # where the ribs end
        turn = np.interp(a, [0, .45, .9, 1.8, 3.14], [.030, .0, .006, .040, .075])
        s = ((self.top - z) / k + turn) / .0345
        rib = (.5 + .5 * np.cos(2 * np.pi * (s + .35))) ** 1.3
        plate = step(.012, .026, x) + (a > 1.6)
        back = step(2.2, 2.6, a)
        cage = step(margin + .035, margin - .02, u) * step(-.02, .07, u)
        out = cage * (rib - .55) * .0125 * np.clip(plate, 0, 1) * (1 - .45 * back)
        hollow = step(margin - .01, margin + .12, u) * step(1.02, .84, u)
        out -= hollow * (.046 * step(1.9, .25, a) + .016 * step(3.0, 1.9, a) + .010)
        out += .016 * np.exp(-((u - .80 - .10 * step(1.4, .5, a)) / .042) ** 2) * step(.25, .7, a) * step(2.4, 1.6, a)          # hip bones
        spine = step(.030, .006, x) * (a > 1.6) * step(1.05, .9, u) * (z < self.neck[2] + .06 * k)
        out += spine * (.004 + .009 * (.5 + .5 * np.cos(2 * np.pi * z / (.036 * k)))) - .007 * step(.05, .03, x) * step(.012, .028, x) * (a > 1.6) * cage
        blade = np.sqrt(((x - .085 - .03 * (u - .2)) / .052) ** 2 + ((u - .20) / .155) ** 2)
        out += .013 * step(1.0, .72, blade) * step(1.9, 2.2, a)
        # Collarbones, and the pits above them
        along = np.clip(x / (self.shoulder / k), 0, 1)
        line = self.top - z - (.012 - .034 * along ** 1.4) * k
        front = step(1.9, 1.3, a) * step(.008, .02, x) * step(1.05, .85, along)
        out += (.011 * np.exp(-(line / (.009 * k)) ** 2) - .014 * np.exp(-((line + .026 * k) / (.014 * k)) ** 2) * step(.95, .5, along)) * front
        return out * self.amount * k


def starve(h, amount=1.0, limbs=.34):
    """Thins the limbs between their joints, and returns the skeleton to paint and press through the skin."""
    lib, v = h.lib, h.rest
    for n in "LR":
        for a, b, names, k in (("upperarm01", "lowerarm01", ("upperarm",), 1.0), ("lowerarm01", "wrist", ("lowerarm",), 1.0), ("upperleg01", "lowerleg01", ("upperleg",), 1.15), ("lowerleg01", "foot", ("lowerleg",), 1.0)):
            p, q = h.joint(a + "." + n), h.joint(b + "." + n)
            d = q - p
            t = np.clip((v - p) @ d / (d @ d), 0, 1)
            on = side(h, n, *names) * np.sin(np.pi * np.clip(t * .92 + .05, 0, 1)) ** .7 * limbs * k * amount
            v += (p + d * t[:, None] - v) * on[:, None]
    h.verts = v.copy()
    return Bones(h, amount)


# ---------------------------------------------------------------- skin that can be cut

class Flesh:
    """A copy of a figure's skin, to be cut, refined and pulled about before it is painted."""

    def __init__(self, h, skin, keep=None):
        f, ft = triangles(*h.faces())
        ok = np.ones(len(f), bool) if keep is None else keep[f].all(1) if keep.dtype == bool and len(keep) == len(h.verts) else keep
        self.h, self.skin, self.f, self.uv = h, skin, f[ok], h.lib.vt[ft[ok]]
        self.smooth = normals(h.verts, f)
        self.a = dict(v=h.verts.copy(), rest=h.rest.copy(), w=h.lib.w.copy(), smooth=self.smooth, **{"m_" + k: m for k, m in skin.masks.items()})
        self.edges = {}

    v = property(lambda self: self.a["v"], lambda self, x: self.a.__setitem__("v", x))
    rest = property(lambda self: self.a["rest"])

    def refine(self, near):
        """Splits the triangles that lie wholly where `near` is true, and fits their neighbours to them."""
        near = near(self) if callable(near) else near
        f = self.f
        e = np.sort(np.stack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1), 2)          # triangles x edges x ends
        cut = near[e].all(2)
        pairs, inv = np.unique(e[cut], axis=0, return_inverse=True)
        mid = np.full(cut.shape, -1)
        mid[cut] = len(self.v) + inv.ravel()
        for k, a in self.a.items():
            self.a[k] = np.concatenate([a, (a[pairs[:, 0]] + a[pairs[:, 1]]) / 2])
        self.a["smooth"] = unit(self.a["smooth"])
        half = (self.uv + np.roll(self.uv, -1, 1)) / 2
        times, F, U = cut.sum(1), [f[cut.sum(1) == 0]], [self.uv[cut.sum(1) == 0]]
        t = np.nonzero(times == 3)[0]
        a, b, c, x, y, z = *f[t].T, *mid[t].T
        A, B, C, X, Y, Z = *(self.uv[t][:, i] for i in range(3)), *(half[t][:, i] for i in range(3))
        for q, r in (((a, x, z), (A, X, Z)), ((x, b, y), (X, B, Y)), ((z, y, c), (Z, Y, C)), ((x, y, z), (X, Y, Z))):
            F.append(np.stack(q, 1))
            U.append(np.stack(r, 1))
        for i in range(3):
            t = np.nonzero((times == 1) & cut[:, i])[0]
            a, b, c, x = f[t, i], f[t, (i + 1) % 3], f[t, (i + 2) % 3], mid[t, i]
            A, B, C, X = self.uv[t, i], self.uv[t, (i + 1) % 3], self.uv[t, (i + 2) % 3], half[t, i]
            F += [np.stack((a, x, c), 1), np.stack((x, b, c), 1)]
            U += [np.stack((A, X, C), 1), np.stack((X, B, C), 1)]
        self.f, self.uv = np.concatenate(F), np.concatenate(U)
        return self

    def press(self, bones, mask):
        """Pushes the skin out over the bones."""
        self.bones, self.a["torso"] = bones, mask if len(mask) == len(self.v) else np.concatenate([mask, np.zeros(len(self.v) - len(mask))])
        self.v = self.v + self.a["smooth"] * (bones(self.rest) * self.a["torso"])[:, None]
        return self

    def slit(self, inside):
        """Cuts along the middle where `inside(rest)` is true. Returns the two edges, left and right, as vertex numbers."""
        mid = np.nonzero((np.abs(self.rest[:, 0]) < 3e-4) & inside(self.rest))[0]
        copy = np.arange(len(self.v))
        copy[mid] = len(self.v) + np.arange(len(mid))
        right = self.rest[self.f].mean(1)[:, 0] > 0
        for k, a in self.a.items():
            self.a[k] = np.concatenate([a, a[mid]])
        self.f = np.where(right[:, None], copy[self.f], self.f)
        self.right = np.zeros(len(self.v), bool)
        self.right[np.unique(self.f[right])] = True
        return mid, copy[mid]

    def drop(self, gone):
        """Removes triangles by a rule on their middles or corners."""
        ok = ~gone(self)
        self.f, self.uv = self.f[ok], self.uv[ok]
        return self

    def rim(self, near=None):
        """The open edges, as rings or lines of vertex numbers."""
        e = np.concatenate([self.f[:, [0, 1]], self.f[:, [1, 2]], self.f[:, [2, 0]]])
        key = np.sort(e, 1)
        _, first, times = np.unique(key, axis=0, return_index=True, return_counts=True)
        nxt = {}
        for a, b in e[first[times == 1]]:
            if near is None or (near[a] and near[b]):
                nxt[int(a)] = int(b)
        out = []
        while nxt:
            start = next((a for a in nxt if a not in set(nxt.values())), next(iter(nxt)))
            line = [start]
            while line[-1] in nxt:
                line.append(nxt.pop(line[-1]))
                if line[-1] == start:
                    break
            out.append(line)
        return [np.array(r) for r in out if len(r) > 2]

    def piece(self, rig, room=1.0, tint=None, weigh=None):
        v, f = self.v, self.f
        t = np.zeros((len(v), 4))
        if self.skin.scalp is not None:
            t[:, 2] = step(-.004, .012, self.skin.scalp.hairline(v)) * (self.a["w"][:, [i for i, b in enumerate(self.h.lib.order) if b.startswith(("head", "neck"))]].sum(1) > .4)
        p = Piece(v, f, self.a["w"] @ rig.map if weigh is None else weigh(v), self.skin, self.uv, None, "body", room(v[f].mean(1)) if callable(room) else room, t if tint is None else tint)
        p.corner, p.masks = f, {k[2:]: a for k, a in self.a.items() if k.startswith("m_")}
        if hasattr(self, "bones"):
            p.under = SimpleNamespace(bones=self.bones, rest=self.a["rest"], torso=self.a["torso"], smooth=self.a["smooth"])
        return p


def follow(flesh, rig):
    """Weights for something growing out of this skin: those of the skin next to it."""
    used = np.unique(flesh.f)
    tree, w = cKDTree(flesh.v[used]), flesh.a["w"][used] @ rig.map
    return lambda p: w[tree.query(p)[1]]


def placed(piece, R, at, size=1.0, w=None, about=(0, 0, 0)):
    """A finished piece moved somewhere else. It keeps the looks it had where it was."""
    move = lambda p: (p - np.array(about, float)) @ np.array(R).T * size + np.array(at, float)
    new = Piece.__new__(Piece)
    new.__dict__.update(piece.__dict__)
    new.v, new.n = move(piece.v), piece.n @ np.array(R).T
    if w is not None:
        new.w = w(new.v) if callable(w) else w

    def shade(c):
        there = SimpleNamespace(**c.__dict__)
        there.piece = piece
        there.p, there.n, there.t = (c.p - np.array(at, float)) @ R / size + np.array(about, float), c.n @ R, c.t @ R
        there.texel = c.texel / size
        out = piece.shade(there)
        if "nrm" in out:
            out["nrm"] = out["nrm"] @ np.array(R).T
        return out
    new.shade = shade
    return new


def arm_of(h, n, skin, rig, above=.5):
    """An arm on its own, from the shoulder to the nails."""
    return Flesh(h, skin, side(h, n, *LIMBS) > above).piece(rig, tint=np.zeros((len(h.verts), 4)))


# ---------------------------------------------------------------- small hard things

class Enamel:
    """Teeth and nails. The second layout coordinate runs from the root to the tip."""

    def __init__(self, colour=(.80, .71, .53), root=(.33, .17, .11), rough=.24, seed=1, dirty=.6):
        self.colour, self.root, self.rough, self.seed, self.dirty = np.array(colour), np.array(root), rough, seed, dirty

    def __call__(self, c):
        t = np.clip(c.uv[:, 1] % 1.0, 0, 1)
        own = noise(np.floor(c.uv[:, :1]) * np.array([[1, 0, 0]]) + .5, 1.7, self.seed)
        col = self.colour * (.72 + .45 * own)[:, None] * (.9 + .2 * noise(c.p, (500, 500, 120), self.seed))[:, None]
        col = mix(col, self.root, step(.42, .02, t + (noise(c.p, 260, self.seed + 1) - .5) * .3) * .9)
        crack = ridges(c.p, (160, 160, 60), self.seed + 2, .03) * step(.4, .6, layers(c.p, 90, self.seed + 3))
        col = mix(col, self.root * .6, np.clip(crack + step(.60, .75, layers(c.p, 140, self.seed + 4)) * .6, 0, 1) * self.dirty)
        return dict(col=np.clip(col, 0, 1), rough=self.rough + .3 * step(.4, 0, t), flesh=.35, nrm=tilt(c.n, wrap(c.p, c.n, "plain", .012, 5e-5)[1]))


def teeth(rig, roots, ways, size, weigh, kind="blunt", seed=1, lean=.14, room=1.6, **look):
    """A tooth at every root, growing its way. size: width in metres, one number or one each. kind: blunt or fang."""
    rng = np.random.default_rng(seed)
    n = len(roots)
    size = np.broadcast_to(size, n) * rng.uniform(.82, 1.15, n)
    ways = unit(np.array(ways, float) + rng.normal(0, lean, (n, 3)))
    m, rows = 7, 6
    t = np.linspace(0, 1, rows)
    wide = np.array([.78, .98, 1.08, 1.04, .82, .30]) if kind == "blunt" else np.array([.9, .85, .68, .48, .26, .03])
    long = 1.9 if kind == "blunt" else 3.6
    V, F, U = [], [], []
    around = np.roll(np.array(roots, float), -1, 0) - np.roll(np.array(roots, float), 1, 0)
    a = np.linspace(0, 2 * np.pi, m, endpoint=False)
    for i in range(n):
        x = unit(np.cross(np.cross(ways[i], around[i] + 1e-6), ways[i]))
        y = np.cross(ways[i], x)
        l = size[i] * long * rng.uniform(.8, 1.25)
        curve = (0 if kind == "blunt" else .16 * l) * t ** 2
        ring = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .75 * .5, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .75 * (.36 if kind == "blunt" else .45)
        v = (np.array(roots[i]) + (ways[i] * (t * l)[:, None])[:, None] + (x[None, None] * ring[0][None, :, None] + y[None, None] * ring[1][None, :, None]) * (wide * size[i])[:, None, None] + (y * curve[:, None])[:, None]).reshape(-1, 3)
        q = np.arange(rows - 1)[:, None] * m + np.arange(m)
        r = np.arange(rows - 1)[:, None] * m + (np.arange(m) + 1) % m
        f = np.concatenate([np.stack([q, r, r + m], -1).reshape(-1, 3), np.stack([q, r + m, q + m], -1).reshape(-1, 3), np.stack([np.full(m - 2, (rows - 1) * m), (rows - 1) * m + np.arange(1, m - 1), (rows - 1) * m + np.arange(2, m)], 1)])
        col, row = np.meshgrid(np.arange(m), t)
        place = lambda corner, over: np.stack([i + .02 + .96 * ((corner % m) + over) / m, .02 + .96 * t[corner // m]], -1)
        wrapped = np.concatenate([np.zeros((q.size, 3)), np.zeros((q.size, 3)), np.zeros((m - 2, 3))])
        last = np.tile(np.arange(m) == m - 1, rows - 1)
        wrapped[:q.size][last] = (0, m, m)
        wrapped[q.size:2 * q.size][last] = (0, m, 0)
        V.append(v)
        F.append(f + i * rows * m)
        U.append(place(f, wrapped))
    v, f, uv = np.concatenate(V), np.concatenate(F), np.concatenate(U)
    if np.einsum("ni,ni->n", normals(v, f), v - np.repeat(np.array(roots) + ways * (size * long / 2)[:, None], rows * m, 0)).mean() < 0:
        f, uv = f[:, ::-1], uv[:, ::-1]
    # The layout only sizes the islands; the unwrapper needs them in metres.
    return Piece(v, f, weigh(v) if callable(weigh) else rig.one(weigh, len(v)), Enamel(seed=seed, **look), uv, None, "body", room)


def claws(h, rig, weigh, length=.03, width=.011, colour=(.11, .085, .075), sides="LR", bend=.35):
    """Nails that never stopped growing."""
    out = []
    for n in sides:
        for f in range(1, 6):
            tip, root = h.joint("finger%d-3.%s:tail" % (f, n), True), h.joint("finger%d-3.%s" % (f, n), True)
            i = h.lib.order.index("finger%d-3.%s" % (f, n))
            palm = h.moves[i][:3, :3] @ h.palm(n)
            d = unit(tip - root)
            t = np.linspace(-.25, 1, 9)
            path = tip - palm * .004 * h.scale + d * (t * length)[:, None] + palm * (bend * length * np.maximum(t, 0) ** 2)[:, None]
            r = width * .5 * np.interp(t, [-.25, 0, .3, 1], [.75, 1, .85, .06])
            v, fc, uv = tube(path, r, 7)
            flat = (v - np.repeat(path, 7, 0)) @ palm
            v = v - palm * (flat * .45)[:, None]
            uv = np.stack([uv[..., 0] / max(np.ptp(uv[..., 0]), 1e-9) * .96 + f * 1.0 + (5 if n == "R" else 0), uv[..., 1] / uv[..., 1].max() * .96 + .02], -1)
            out.append(Piece(v, fc, weigh(v), Enamel(colour, (.16, .07, .06), .32, f), uv, None, "body", 1.2))
    return out


class Raw:
    """Torn meat: wet, stringy and dark."""

    def __init__(self, colour=(.30, .035, .03), seed=1, rough=.2, fat=.35):
        self.colour, self.seed, self.rough, self.fat = np.array(colour), seed, rough, fat

    def __call__(self, c):
        h, a = wrap(c.p, c.n, "gore", .06, 1.3e-3)
        col = self.colour * (.5 + .8 * h)[:, None]
        col = mix(col, (.60, .42, .26), step(.60, .72, layers(c.p, 70, self.seed)) * self.fat)
        col = mix(col, col * .25, step(.55, .75, layers(c.p, 30, self.seed + 1)) * .7)
        return dict(col=np.clip(col, 0, 1), rough=self.rough + .15 * noise(c.p, 200, 2), flesh=.9, nrm=tilt(c.n, a))


def seam(rig, path, radius, weigh, seed=1, sides=7, shade=None, closed=False):
    """A torn edge: a lumpy cord of raw flesh along a line."""
    p = np.array(path, float)
    r = radius * (.55 + .9 * layers(p, 60, seed, 3))
    v, f, uv = tube(p, r, sides, closed)
    v = v + (np.stack([layers(v, 90, seed + 3 + i, 2) for i in range(3)], 1) - .5) * radius * .9
    return Piece(v, f, weigh(v) if callable(weigh) else rig.one(weigh, len(v)), shade or Raw(seed=seed), uv, None, "body", 1.0)
