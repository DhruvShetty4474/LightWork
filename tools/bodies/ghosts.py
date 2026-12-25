"""The ghosts, after the ones people in Korea tell stories about.

window_woman: a cheonyeo gwishin, a woman who died before she could marry. White burial hanbok, hair never put up
because only wives wore it up, no feet, and a grudge.
wet_child: a mul gwishin, drowned and lonely, pulling others in after it. A child's festive jacket gone grey with silt.
"""
import numpy as np
from scipy.spatial import cKDTree
import hair as hairdo
from bake import layers, mix, noise, ridges, step, tilt, unit, wrap
from body import Piece, human_rig, normals, triangles, worn
from clothes import Fabric, sheet
from human import Human, about, turn
from people import LUM, Eye, Plain, Skin, covered, over


def carried(c, rest, slope):
    """A slope measured on the resting body, turned the way the posed one lies."""
    f, p, r = c.piece.f[c.tri], c.piece.v, rest[c.piece.corner[c.tri]]
    e1, e2 = p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]
    h1, h2 = np.einsum("ni,ni->n", slope, r[:, 1] - r[:, 0]), np.einsum("ni,ni->n", slope, r[:, 2] - r[:, 0])
    a, b, d = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1)
    det = np.maximum(a * d - b * b, 1e-16)
    return e1 * ((d * h1 - b * h2) / det)[:, None] + e2 * ((a * h2 - b * h1) / det)[:, None]


class Dead(Skin):
    """Skin with the blood gone out of it, or gone somewhere else."""

    def __init__(self, h, photo, pallor=(.86, .88, .90), grey=.75, veins=.6, socket=.8, dark=(.34, .27, .33), tips=0.0, rot=(.16, .13, .15), streaks=(), blood=(.20, .012, .016), wet=0.0, **kw):
        super().__init__(h, photo, **kw)
        self.pallor, self.grey, self.veins, self.socket, self.dark, self.tips, self.rot, self.streaks, self.blood, self.wet = np.array(pallor), grey, veins, socket, np.array(dark), tips, np.array(rot), streaks, blood, wet
        names = h.lib.order
        far = [i for i, b in enumerate(names) if b.startswith("finger") and b.split(".")[0][-1] in "23"]
        self.masks["tips"] = h.lib.w[:, far].sum(1)

    def __call__(self, c):
        under, usual, groove = getattr(c.piece, "under", None), c.n, 0
        if under:                           # bones, pressed through at every texel
            corner = c.piece.corner[c.tri]
            at = lambda a: np.einsum("nk,nk...->n...", c.bary, a[corner])
            rest, torso, e = at(under.rest), at(under.torso), 1.2e-3
            slope = np.stack([(under.bones(rest + d) - under.bones(rest - d)) / (2 * e) for d in np.eye(3) * e], 1)
            c.n = tilt(unit(at(under.smooth)), carried(c, under.rest, slope) * torso[:, None])
            groove = np.clip(-under.bones(rest) / .006, 0, 1) * torso
        out = super().__call__(c)
        c.n = usual
        p, col, s = c.p, out["col"] * (1 - .38 * groove)[:, None] if under else out["col"], self.seed
        col = mix(col, (col @ LUM)[:, None] * self.pallor, self.grey)
        v = np.maximum.reduce([ridges(p, (30, 30, 19), s + 60, .020), ridges(p, (66, 66, 40), s + 61, .026) * .7, ridges(p, (140, 140, 90), s + 67, .04) * .45]) * step(.38, .66, layers(p, 14, s + 62)) * 1.2
        col = mix(col, col * (.56, .55, .72), np.clip(v * self.veins, 0, .85))
        col = mix(col, col * (.80, .76, .84), step(.45, .75, layers(p, 16, s + 63)) * self.veins)
        eye = np.minimum(*[np.linalg.norm((p - e) * (1, .8, 1.1), axis=1) for e in self.eyes])
        ring = step(.040 + (layers(p, 60, s + 64) - .5) * .02, .011, eye)
        col = mix(col, col * self.dark, ring * self.socket)
        if self.tips:
            tip = c.m["tips"]
            col = mix(col, self.rot, np.clip(tip * 1.15 - .1 + (layers(p, 50, s + 65) - .5) * .5, 0, 1) * self.tips)
        rough = np.broadcast_to(out["rough"], len(p)).copy()
        for x, z, long, wide in self.streaks:
            wander = (noise(p * (0, 0, 1), 26, int(abs(x) * 9e3) + s) - .5) * .012 * step(0, .06, z - p[:, 2])
            t = (z - p[:, 2]) / long
            w = wide * (1 - .55 * np.clip(t, 0, 1)) * (.7 + .6 * noise(p, 120, s + 66))
            on = step(w, w * .45, np.abs(p[:, 0] - x - wander)) * step(-.02, .01, t) * step(1.0, .9, t) * (p[:, 1] > self.eyes[0][1] - .03)
            col = mix(col, self.blood, on * .93)
            rough = rough + (.22 - rough) * on
        rough = rough * (1 - .55 * self.wet)
        return dict(out, col=np.clip(col, 0, 1), rough=rough)


# ---------------------------------------------------------------- sewing

def refine(v, f, uv, w):
    """Splits every triangle in four, so that cloth has something to fold with."""
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
    u, inv = np.unique(e, axis=0, return_inverse=True)
    m = len(v) + inv.reshape(3, -1).T
    q = (uv + uv[:, [1, 2, 0]]) / 2
    cut = lambda a, b: np.concatenate([np.stack(x, 1) for x in ((a[:, 0], b[:, 0], b[:, 2]), (b[:, 0], a[:, 1], b[:, 1]), (b[:, 2], b[:, 1], a[:, 2]), (b[:, 0], b[:, 1], b[:, 2]))])
    middle = lambda a: np.concatenate([a, (a[u[:, 0]] + a[u[:, 1]]) / 2])
    return middle(v), cut(f, m), cut(uv, q), middle(w)


def relax(v, f, times, amount=1.0):
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    n = np.bincount(e.ravel(), minlength=len(v))[:, None]
    amount = np.asarray(amount, float).reshape(-1, 1) if np.ndim(amount) else amount
    for _ in range(times):
        total = np.zeros_like(v)
        np.add.at(total, e[:, 0], v[e[:, 1]])
        np.add.at(total, e[:, 1], v[e[:, 0]])
        v = v + (total / np.maximum(n, 1) - v) * amount * .6 * (n > 0)
    return v


def spline(points, n):
    """A smooth curve through the points, evenly paced."""
    p = np.array(points, float)
    q = np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    out = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]
        a, b, c, d = q[i - 1], q[i], q[i + 1], q[i + 2]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.concatenate(out + [p[-1:]])
    l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))])
    at = np.linspace(0, l[-1], n)
    return np.stack([np.interp(at, l, out[:, k]) for k in range(3)], 1)


class Surface:
    """Something for ribbons and collars to lie on."""

    def __init__(self, *parts):
        self.p, self.n = np.concatenate([v for v, _ in parts]), np.concatenate([n for _, n in parts])
        self.tree = cKDTree(self.p)

    def lay(self, p, gap, stick=True):
        d, i = self.tree.query(p, k=8)
        w = 1 / np.maximum(d, 2e-3) ** 2
        w /= w.sum(1, keepdims=True)
        n, o = unit(np.einsum("nk,nkj->nj", w, self.n[i])), np.einsum("nk,nkj->nj", w, self.p[i])
        away = np.einsum("nj,nj->n", p - o, n)
        return p + n * ((gap - away) if stick else np.maximum(gap - away, 0))[:, None], n


def ribbon(rig, surface, points, width, shade, weigh, gap=.004, thick=.0045, steps=44, cols=6, stick=True, room=1.0, ripple=0.0, seed=0, tint=(0, 0, 0, 0)):
    """A strip of cloth along a path, lying on whatever is under it."""
    p = spline(points, steps)
    for _ in range(2):
        p, n = surface.lay(p, gap, stick)
        p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
    side = unit(np.cross(unit(np.gradient(p, axis=0)), n))
    side = unit(np.stack([np.convolve(np.pad(side[:, k], 3, mode="edge"), np.ones(7) / 7, "valid") for k in range(3)], 1))
    wide = np.broadcast_to(width, steps)[:, None, None]
    g = p[:, None] + side[:, None] * np.linspace(-.5, .5, cols)[None, :, None] * wide
    g = surface.lay(g.reshape(-1, 3), gap, stick)[0].reshape(g.shape)
    if ripple:
        t = np.linspace(0, 1, steps)[:, None]
        g = g + n[:, None] * ((np.sin(np.linspace(0, 1, cols)[None] * 5 + t * 9 + seed) * .5 + .5) * ripple * step(0, .3, t))[..., None]
    v, f, uv = sheet(g, thick=thick, out=p - n * .05)
    return Piece(v, f, weigh(v), shade, uv, None, "body", room, tint)


def along(p, line):
    """How far along a bent line each point is, as a share, and the way there from the line."""
    line = np.array(line, float)
    d = np.diff(line, axis=0)
    l = np.linalg.norm(d, axis=1)
    start = np.concatenate([[0], np.cumsum(l)])
    best, share = np.full(len(p), 9.0), np.zeros(len(p))
    for i in range(len(d)):
        t = np.clip((p - line[i]) @ d[i] / l[i] ** 2, 0, 1)
        far = np.linalg.norm(p - line[i] - d[i] * t[:, None], axis=1)
        nearer = far < best
        best, share = np.where(nearer, far, best), np.where(nearer, (start[i] + t * l[i]) / start[-1], share)
    return share


def place(line, t):
    """The point and direction at a share of a bent line, with the bend rounded off."""
    line = np.array(line, float)
    l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    at = np.stack([np.interp(t * l[-1], l, line[:, k]) for k in range(3)], 1)
    d = unit(np.diff(line, axis=0))
    if len(d) == 1:
        return at, np.tile(d[0], (len(at), 1))
    k = step(l[1] - .05, l[1] + .05, np.asarray(t) * l[-1])[:, None]
    return at, unit(d[0] * (1 - k) + d[1] * k)


def swing(q, a, b):
    """Turns each q the way that takes its a to its b."""
    v, c = np.cross(a, b), np.einsum("ni,ni->n", a, b)[:, None]
    return q + np.cross(v, q) + np.cross(v, np.cross(v, q)) / np.maximum(1 + c, 1e-3)


def jeogori(w, h, rig, shade, hem, notch, drop=1.0, slide=1.0, room=1.0, seed=1, loose=.008):
    """The short jacket: crossed collar, and sleeves that hang in a curve under the arm. Returns its pieces and surface."""
    g = h.wear(w.find("clothes", "toigo_fisherman_sweater"))
    skin = dict(verts=h.verts, f=h.faces()[0], ft=h.faces()[1], w=h.lib.w)
    over(g, skin, loose)
    f, ft = triangles(g["f"], g["ft"])
    v, f, uv, wt = refine(g["verts"], f, g["vt"][ft], g["w"])
    sleeve = np.zeros(len(v))
    for n in "LR":
        line = [h.joint(b + "." + n, True) for b in ("upperarm01", "lowerarm01", "wrist")]
        on = wt[:, [i for i, b in enumerate(h.lib.order) if b.endswith("." + n) and b.startswith(("upperarm", "lowerarm", "wrist", "metacarpal", "finger"))]].sum(1)
        t = along(v, line)
        at, d = place(line, t)
        q = v - at
        at2, d2 = place(line, t * (1 - (1 - slide) * on))
        q = swing(q, d, d2)
        down = np.array([0, 0, -1.]) + d2 * d2[:, 2:3]
        flat = np.linalg.norm(down, axis=1)
        down = unit(down + np.array([0, -1., 0]) * np.clip(1 - flat / .4, 0, 1)[:, None])
        under = step(-.45, .75, np.einsum("ni,ni->n", unit(q), down))
        curve = np.interp(t, [0, .2, .45, .75, .93, 1], np.array([.004, .03, .085, .125, .095, .07]) * drop)
        new = at2 + q * 1.12 + down * (curve * under)[:, None]
        k = step(.35, .8, on)[:, None]
        v = v * (1 - k) + new * k
        sleeve = np.maximum(sleeve, k[:, 0])
    v = relax(v, f, 5, .25 + .6 * sleeve)
    back = h.joint("neck01", True)[1]
    mid = v[f].mean(1)
    ahead = mid[:, 1] > back + .012
    keep = ((mid[:, 2] > hem) | (sleeve[f].mean(1) > .4)) & ~(ahead & (mid[:, 2] > notch + np.abs(mid[:, 0]) * 1.9) & (sleeve[f].mean(1) < .3))
    f, uv = f[keep], uv[keep]
    body = sleeve < .4
    v[:, 2] = np.where(body, np.maximum(v[:, 2], hem), v[:, 2])
    n = normals(v, f)
    v = v + n * ((layers(v * (1, 1, .4), 34, seed, 3) - .5) * .014 * (1 + .6 * sleeve))[:, None]
    n = normals(v, f)
    pieces = [Piece(v, f, wt @ rig.map, shade, uv, None, "body", room)]
    used = np.unique(f)
    fs, _ = triangles(*h.faces())
    ns = normals(h.verts, fs)
    neck = np.unique(fs)
    neck = neck[(h.verts[neck, 2] > hem) & (np.abs(h.verts[neck, 0]) < .12)]
    surface = Surface((v[used], n[used]), (h.verts[neck], ns[neck]))
    # The collar: one band from each shoulder, crossing under the throat. Hers closes to her right.
    top = h.joint("neck02", True)
    base = h.joint("neck01", True)
    front = lambda x, z: (x, back + .16, z)
    r = .052
    weigh = lambda p: np.concatenate([wt[used], h.lib.w[neck]])[surface.tree.query(p)[1]] @ rig.map
    for s, end in ((1, [front(-.012, notch - .012), front(-.045, notch - .05)]), (-1, [front(.02, notch - .02), front(.075, notch - .085), front(.088, hem + .012)])):
        path = [(0, back - .09, base[2] + .035), (s * .042, back - .06, base[2] + .035), (s * (r + .012), back - .005, base[2] + .020), (s * .045, back + .06, base[2] - .012)] + end
        pieces.append(ribbon(rig, surface, path, .036, shade, weigh, .004 + (.004 if s < 0 else 0), .006, 54, 5, room=room))
        p = spline(path, 54)
        pieces.append(ribbon(rig, surface, p - np.array([0, 0, 1]) * 0 + np.stack([-s * np.interp(np.linspace(0, 1, 54), [0, .3, .5, 1], [0, .4, 1, .7]) * .010, np.zeros(54), np.linspace(.012, .010, 54)], 1), .012, shade, weigh, .011 + (.004 if s < 0 else 0), .003, 54, 3, room=room))
    return pieces, surface, v, f, wt


def girth(h, zs, angles, y0, bones=("spine", "pelvis", "breast", "upperleg", "lowerleg", "root", "hip")):
    """How far the body reaches in every direction, at every height."""
    fs, _ = triangles(*h.faces())
    used = np.unique(fs)
    on = h.lib.w[used][:, [i for i, b in enumerate(h.lib.order) if b.startswith(bones)]].sum(1) > .6
    v = h.verts[used[on]]
    q = v[:, :2] - (0, y0)
    a = np.arctan2(q[:, 0], q[:, 1])
    r = np.linalg.norm(q, axis=1)
    out = np.zeros((len(zs), len(angles)))
    for i, z in enumerate(zs):
        near = np.abs(v[:, 2] - z) < .03
        if near.any():
            turn_ = np.abs((a[near][:, None] - angles[None] + np.pi) % (2 * np.pi) - np.pi)
            out[i] = np.where(turn_ < .22, r[near][:, None], 0).max(0)
    for _ in range(3):
        out = np.maximum(out, (np.roll(out, 1, 1) + np.roll(out, -1, 1)) / 2)
    for _ in range(4):
        out = (np.roll(out, 1, 1) + out * 2 + np.roll(out, -1, 1)) / 4
    return out


def chima(h, rig, shade, top, bottom, flare=.24, pleats=21, seed=1, legs=0.0, rows=46, cols=150, room=1.0, deep=1.0, tatter=.05):
    """The long skirt, gathered tight under the arms and falling in folds. legs: how much it follows a step."""
    y0 = h.joint("spine03", True)[1]
    u = np.linspace(0, 1, rows) ** 1.15
    zs = top + (bottom - top) * u
    a = np.linspace(-np.pi, np.pi, cols, endpoint=False)
    r = np.maximum.accumulate(girth(h, zs, a, y0), 0)
    U, A = u[:, None], a[None]
    ring = np.stack([np.sin(a), np.cos(a)], 1)
    q = lambda k, m: noise(np.concatenate([np.repeat(ring[None], rows, 0) * k, np.broadcast_to(U[..., None] * m, (rows, cols, 1))], -1).reshape(-1, 3), 1, seed + k).reshape(rows, cols)
    phase = pleats * A / (2 * np.pi) + 1.3 * q(3, 1.2)
    fine = (.5 + .5 * np.cos(2 * np.pi * phase)) ** .8
    broad = (.5 + .5 * np.cos(2 * np.pi * (np.round(pleats * .45) * A / (2 * np.pi) + 1.1 * q(2, 1.0)))) ** .9
    r = r + .010 + flare * U ** 1.25 * (.8 + .4 * q(2, .3))
    r = r + deep * ((fine - .5) * (.008 + .022 * U ** .7 * (1 - .5 * U)) + (broad - .5) * .060 * U ** 1.3)
    z = np.repeat(zs[:, None], cols, 1)
    z[-1] += tatter * (q(9, 0)[-1] - .3)                            # an uneven, torn edge
    g = np.stack([np.sin(A) * r, y0 + np.cos(A) * r, z], -1)
    v, f, uv = sheet(g, closed=True, out=np.stack([np.zeros(rows), np.full(rows, y0), zs], 1))
    names = rig.names
    w = np.zeros((len(v), len(names)))
    hip, knee = h.joint("upperleg01.L", True)[2], h.joint("lowerleg01.L", True)[2]
    chest = step(rig.at("Chest")[2] - .05, rig.at("Chest")[2] + .06, v[:, 2])
    w[:, names.index("Chest")], w[:, names.index("Hips")] = chest, 1 - chest
    if legs:
        for s, n in ((-1, "L"), (1, "R")):
            side = step(-.10, .10, v[:, 0] * s)
            t = side * legs * step(hip + .02, hip - .16, v[:, 2])
            shin = step(knee + .06, knee - .08, v[:, 2]) * .75
            w[:, names.index("Hips")] -= t * (1 - chest)
            w[:, names.index("Leg" + n)] += t * (1 - shin)
            w[:, names.index("Shin" + n)] += t * shin
        w = np.maximum(w, 0)
    n = normals(v, f)
    return Piece(v, f, w, shade, uv, None, "body", room), (v, n)


class Linen(Fabric):
    """White hemp that has been in the ground: yellowed, damp at the edges, muddy at the hem."""

    def __init__(self, h, mud=.45, mouth=None, stripes=None, **kw):
        super().__init__(kind="weave", width=.34, depth=9e-4, folds=.016, **kw)
        self.mud, self.mouth, self.stripes = mud, mouth, stripes

    def __call__(self, c):
        out = super().__call__(c)
        p, col = c.p, out["col"]
        if self.stripes:
            col = self.stripes(p, col)
        age = layers(p * (1, 1, .7), 7, self.seed + 20)
        col = mix(col, col * (.86, .76, .58), step(.48, .75, age) * .75)
        col = mix(col, col * (.62, .52, .40), step(.60, .66, age) * step(.72, .66, age) * .45)      # tide marks
        low = step(self.mud + .12, self.mud - .30, p[:, 2] + (layers(p, 9, self.seed + 21) - .5) * .5)
        col = mix(col, np.array((.24, .20, .15)) * (.7 + .6 * noise(p, 40, 3))[:, None], low * .85)
        if self.mouth is not None:
            x, z, long = self.mouth
            fall = z - p[:, 2]
            wide = .030 * (1 - .5 * np.clip(fall / long, 0, 1)) * (.5 + layers(p * (1, 0, .25), 60, self.seed + 22))
            on = step(wide, wide * .6, np.abs(p[:, 0] - x - (noise(p * (0, 0, 1), 9, 5) - .5) * .03)) * step(0, .02, fall) * step(long, long * .7, fall + (noise(p * (1, 0, 0), 110, 6) - .5) * long * .7) * (p[:, 1] > .02)
            col = mix(col, (.23, .045, .035), on * .88)
            out["rough"] = np.where(on > .5, .55, out["rough"])
        return dict(out, col=np.clip(col, 0, 1))


# ---------------------------------------------------------------- the two of them

def flesh(h, rig, skin, hide, scalp, high, w, eye, room=1.2, face=3.1):
    """Head and hands, with eyes and teeth."""
    mouth = skin.mouth
    size = lambda p: np.where(p[:, 2] > mouth[2] - .085, np.where(p[:, 1] > scalp.centre[1] + .01, face, 1.6), room)
    out = [skin.piece(rig, lambda f: ~hide[f].all(1), size)]
    out.append(worn(h, rig, w.find("eyes", "low-poly"), eye, room=2.4, tint=(0, 0, 0, 1)))
    out.append(worn(h, rig, w.find("teeth", "teeth_base"), Plain(w.find("teeth", "teeth_base", "*.png"), (.62, .54, .42), .3, .3), room=.8, keep=lambda p: p[:, 1] > mouth[1] - .034))
    out.append(worn(h, rig, w.find("tongue", "tongue01"), Plain(w.find("tongue", "tongue01", "*.png"), (.35, .22, .26), .3, .5), room=.6))
    return out


def curtain(head, rng, length, sides, count, width=.017, shade=(.7, 1.0)):
    """Hair falling forward over the face, between these pairs of x."""
    parts = []
    for a, b, share, l in sides:
        near = lambda p, a=a, b=b: (p[:, 0] > a) & (p[:, 0] < b) & (p[:, 1] > head.front - .07) & (p[:, 2] > head.eyes[2] + head.high * .45)
        comb = lambda p: np.stack([p[:, 0] * 3, np.full(len(p), 1.0), np.full(len(p), -.1)], 1)
        parts.append(hairdo.grow(head, rng, head.roots(rng, int(count * share), near), comb, length * l, 15, .15, .004, .010, 1.15, .66, width, (0, 7), .0, .09, shade, .5, hold=False, spread=.010, locks=.3, veil=True))
    return parts


def woman(w, lib):
    h = Human(lib, gender="female", age={"young": 1}, weight=.16, muscle=.3, tall=1.66, targets={
        "head/head-oval": .7, "head/head-scale-vert-incr": .25, "cheek/*-cheek-volume-decr": .9, "cheek/*-cheek-bones-incr": .5, "eyes/*-eye-scale-incr": .35, "chin/chin-triangle": .4, "chin/chin-width-decr": .4,
        "expression/units/asian/eye-#-opened-up": .55, "expression/units/asian/eyebrows-#-inner-up": .7, "mouth/mouth-angles-down": .6, "expression/units/asian/mouth-open": .22, "armslegs/*-hand-fingers-length-incr": .9, "armslegs/*-hand-fingers-diameter-decr": .6})
    turns = {}
    for s, n in ((-1, "L"), (1, "R")):
        turns.update(h.arm(n, (s * .55, .62, -.62), (-s * .16, .62, .78), (s * .10, .16, 1), (0, 1, .1), (4, 6, 3, 5, 9), 7))
    turns["neck02"], turns["head"] = turn(4, 0, 0), turn(0, 5, 0)
    h.stand(more=turns).lift(.14)
    rig = human_rig(h)
    skin = Dead(h, w.skin("young_asian_female"), grey=.80, veins=.75, socket=.85, tips=.9, lips=(.24, .05, .07), lip_shine=.3, blush=0, moles=0, tired=1.0, brow=(.9, .9, -.15), seed=61,
                streaks=(), scalp=hairdo.Head(h))
    m, e = skin.mouth, skin.eyes
    skin.streaks = ((m[0] + .013, m[2] - .002, .085, .0032), (m[0] - .004, m[2] - .006, .055, .0022), (e[1][0] - .004, e[1][2] - .006, .075, .0017), (e[0][0] + .002, e[0][2] - .006, .05, .0013))
    linen = Linen(h, colour=(.86, .845, .80), seed=5, mouth=(m[0] + .012, m[2] - .06, .34))
    chest = h.joint("spine02", True)[2]
    jacket, surface, jv, jf, jw = jeogori(w, h, rig, linen, chest - .055, h.joint("neck01", True)[2] - .075, 1.0, .80, seed=7)
    skirt, under = chima(h, rig, linen, chest - .02, .0, .25, seed=9)
    # Ribbons tied over the breastbone, long ends down the skirt
    lie = Surface((surface.p, surface.n), under)
    y = h.joint("spine02", True)[1] + .2
    knot = np.array([.052, y, chest - .012])
    hang = lambda p: np.where((p[:, 2] > chest - .06)[:, None], rig.one("Chest", len(p)), rig.one("Hips", len(p)))
    down = lambda x, l: [knot + (0, 0, .004)] + [knot + (x * i / 6 + .008 * np.sin(i * 1.7), 0, -l * i / 6) for i in range(1, 7)]
    ties = [ribbon(rig, lie, down(.030, .62), .046, linen, hang, .007, .003, 46, 5, ripple=.012, seed=1), ribbon(rig, lie, down(-.022, .47), .044, linen, hang, .010, .003, 40, 5, ripple=.014, seed=4),
            ribbon(rig, lie, [knot + (.004, 0, .006), knot + (-.045, .02, .020), knot + (-.095, .03, .004), knot + (-.105, .03, -.022), knot + (-.060, .02, -.020), knot + (.002, 0, -.006)], .034, linen, hang, .012, .003, 34, 4),
            ribbon(rig, lie, [knot + (-.012, .01, .020), knot + (.004, .022, .002), knot + (.010, .012, -.018)], .030, linen, hang, .017, .006, 14, 5)]
    hide = np.zeros(len(h.verts), bool)
    names = lib.order
    hide |= lib.w[:, [i for i, b in enumerate(names) if b.startswith(("pelvis", "root", "spine05", "spine04", "spine03", "upperleg", "lowerleg", "foot", "toe"))]].sum(1) > .5
    for n in "LR":
        hide |= (lib.w[:, [i for i, b in enumerate(names) if b in ("upperarm01." + n, "upperarm02." + n, "clavicle." + n, "shoulder01." + n)]].sum(1) > .6)
    head = hairdo.Head(h, [(jv, normals(jv, jf))])
    rng = np.random.default_rng(71)
    comb = hairdo.parted(head, .004, .5)
    long = lambda p: .80 * np.interp(p[:, 2], [head.eyes[2] - head.high * .7, head.top], [.75, 1.0])
    grow = lambda count, l, steps, *a, **k: hairdo.grow(head, rng, head.roots(rng, count), comb, l, steps, *a, **dict(dict(veil=True, clear=(-.026, .060)), **k))
    hair = [grow(180, lambda p: long(p) * .94, 13, 0, .0015, .004, 1.1, .6, .028, (0, 3), 0, .06, (.5, .7), .35, spread=.003), grow(250, long, 15, 0, .004, .008, 1.1, .62, .020, (0, 6), 0, .10, (.7, 1.0), locks=.55),
            grow(70, lambda p: long(p) * 1.05, 15, .05, .007, .014, 1.05, .64, .014, (5, 9), .0012, .2, (.85, 1.0), spread=.008, locks=.7)]
    hair += curtain(head, rng, .62, ((-.070, -.024, .42, 1.0), (.052, .078, .2, .9), (-.016, .004, .07, .5)), 60)
    pieces = flesh(h, rig, skin, hide, head, m, w, Eye(w.eye(), h, white=(.90, .84, .80), iris=(.42, .42, .40), pupil=.0011, size=.0052, blood=.9))
    return rig, pieces + jacket + [skirt] + ties + [hairdo.piece(rig, hair)], h


def child(w, lib):
    """Small, soaked, and with arms made for reaching up out of the water."""
    h = Human(lib, gender="female", age={"child": 1}, weight=.45, muscle=.4, tall=1.12, targets={
        "head/head-round": .5, "eyes/*-eye-scale-incr": .5, "expression/units/asian/eye-#-opened-up": .5, "expression/units/asian/mouth-open": .18, "mouth/mouth-angles-down": .4, "armslegs/*-hand-fingers-length-incr": 1.0, "cheek/*-cheek-volume-incr": .3})
    long = {"%s.%s" % (b, n): k for b, k in (("lowerarm01", 1.55), ("lowerarm02", 1.5), ("upperarm01", 1.12), ("upperarm02", 1.12)) for n in "LR"}
    h.stand(out=9, curl=30, more={"neck02": turn(-3, 0, 0), "head": turn(-1, 0, 0)}, scales=long)
    rig = human_rig(h)
    skin = Dead(h, w.skin("young_asian_female"), pallor=(.74, .81, .82), grey=.86, veins=.9, socket=.95, dark=(.22, .20, .30), tips=.95, rot=(.10, .10, .14), lips=(.20, .16, .26), lip_shine=.15, blush=0, moles=0, tired=.8, brow=(.8, .5, 0), wet=.9, seed=83, scalp=hairdo.Head(h))
    m = skin.mouth
    shoulder = {n: [h.joint(b + "." + n, True) for b in ("upperarm01", "lowerarm01", "wrist")] for n in "LR"}
    bright = np.array([(.27, .115, .105), (.34, .275, .135), (.135, .185, .145), (.37, .36, .33), (.115, .145, .205), (.285, .165, .20)])

    def stripes(p, col):
        """Sleeves sewn from bands of colour, as for a first birthday."""
        n = np.where(p[:, 0] < 0, 0, 1)
        t = np.where(n == 0, along(p, shoulder["L"]), along(p, shoulder["R"]))
        k = np.floor(np.clip(t, 0, .999) * 13).astype(int)
        band = np.where((np.abs(p[:, 0]) > np.abs(shoulder["R"][0][0]) * .88)[:, None], bright[k % 6], (.30, .285, .205))
        return band * (col @ LUM)[:, None] * 1.25 * np.where((t * 13) % 1 < .04, .6, 1)[:, None]
    silt = dict(mud=.62)
    top = Linen(h, colour=(.80, .79, .76), seed=15, stripes=stripes, rough=.55, **silt)
    red = Linen(h, colour=(.215, .075, .085), seed=16, rough=.5, **silt)
    chest = h.joint("spine02", True)[2]
    jacket, surface, jv, jf, jw = jeogori(w, h, rig, top, chest - .045, h.joint("neck01", True)[2] - .05, .62, .74, seed=17, loose=.005)
    knee = h.joint("lowerleg01.L", True)[2]
    skirt, under = chima(h, rig, red, chest - .015, .13, .10, 15, 19, 1.0, 34, 110, deep=.75, tatter=.06)
    lie = Surface((surface.p, surface.n), under)
    y = h.joint("spine02", True)[1] + .2
    knot = np.array([.036, y, chest - .012])
    hang = lambda p: np.where((p[:, 2] > chest - .04)[:, None], rig.one("Chest", len(p)), rig.one("Hips", len(p)))
    tie = Linen(h, colour=(.20, .07, .085), seed=18, rough=.5, **silt)
    down = lambda x, l: [knot + (0, 0, .004)] + [knot + (x * i / 6 + .005 * np.sin(i * 1.7), 0, -l * i / 6) for i in range(1, 7)]
    ties = [ribbon(rig, lie, down(.02, .33), .032, tie, hang, .005, .003, 34, 4, ripple=.005), ribbon(rig, lie, down(-.014, .25), .030, tie, hang, .007, .003, 30, 4, ripple=.005, seed=3),
            ribbon(rig, lie, [knot + (.004, 0, .005), knot + (-.035, .01, .012), knot + (-.066, .015, -.006), knot + (-.04, .01, -.016), knot + (0, 0, -.005)], .024, tie, hang, .009, .003, 26, 4)]
    names = lib.order
    hide = lib.w[:, [i for i, b in enumerate(names) if b.startswith(("pelvis", "root", "spine05", "spine04", "spine03"))]].sum(1) > .5
    for n in "LR":
        hide |= (lib.w[:, [i for i, b in enumerate(names) if b in ("upperarm01." + n, "clavicle." + n, "shoulder01." + n)]].sum(1) > .6)
    head = hairdo.Head(h, [(jv, normals(jv, jf))])
    rng = np.random.default_rng(91)
    comb = hairdo.parted(head, -.004, .6)
    far = lambda p: .43 * np.interp(p[:, 2], [head.eyes[2] - head.high * .7, head.top], [.7, 1.0])
    grow = lambda count, l, steps, *a, **k: hairdo.grow(head, rng, head.roots(rng, count), comb, l, steps, *a, **dict(dict(veil=True, clear=(-.012, .056)), **k))
    # Wet hair lies flat and hangs in ropes.
    hair = [grow(170, lambda p: far(p) * .9, 12, 0, .001, .001, 1.2, .58, .024, (0, 3), 0, .04, (.45, .65), .5, spread=.002), grow(150, far, 14, 0, .0025, .002, 1.25, .6, .017, (3, 8), 0, .08, (.6, .95), .75, spread=.004, locks=.8),
            grow(50, lambda p: far(p) * 1.12, 14, 0, .005, .003, 1.25, .62, .010, (6, 9), 0, .12, (.7, 1.0), .7, spread=.004, locks=.9)]
    hair += curtain(head, rng, .33, ((-.062, -.010, .5, 1.0), (.046, .066, .26, .95), (.004, .020, .09, .6)), 56, .013, (.55, .9))
    pieces = flesh(h, rig, skin, hide, head, m, w, Eye(w.eye(), h, white=(.80, .88, .90), iris=(.60, .68, .70), pupil=.0009, size=.0050, blood=.25), 1.3)
    return rig, pieces + jacket + [skirt] + ties + [hairdo.piece(rig, hair)], h


def ghosts(w, lib):
    out = {"window_woman": lambda: woman(w, lib), "wet_child": lambda: child(w, lib)}
    extra = {"wet_child": {"wetness": .32}}
    black = {"hair": [(.12, .11, .115)]}
    for k, f in out.items():
        f.colours, f.extra = black, extra.get(k, {})
    return out
