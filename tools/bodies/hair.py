"""Grows hair as flat strips that follow the head and hang from it. One small picture of strands serves everybody."""
import math
import cv2
import numpy as np
from scipy.spatial import cKDTree
from bake import noise, save, step, unit
from body import Piece, triangles

STRIPS = 9           # upright strips of strands in the left three quarters of the picture
LEFT = .75


def picture(path, brows, lashes, size=1024, seed=4):
    """Grey strands with see-through gaps, plus eyebrows and eyelashes down the right hand side."""
    rng = np.random.default_rng(seed)
    big = size * 2
    shade, cover = np.zeros((big, big), np.float32), np.zeros((big, big), np.float32)
    w = int(big * LEFT / STRIPS)
    #          strands  how far down they start to end, thickness, fringe
    kinds = [(130, .9, 2.5), (120, .82, 2.3), (105, .7, 2.2), (92, .74, 2.1), (78, .6, 2.0), (60, .52, 1.9), (40, .5, 1.8), (22, .45, 1.7), (9, .4, 1.6)]
    for s, (n, full, thick) in enumerate(kinds):
        for i in range(n):
            x = .05 + .9 * (rng.beta(2.3, 2.3) if rng.random() < .75 else rng.random())
            end = min(rng.uniform(full * .72, 1.02), 1) if rng.random() < .8 else rng.uniform(full * .45, full)
            y = np.linspace(rng.uniform(0, .045), end, 40)
            drift = rng.normal(0, .035) * y ** 2 + .012 * np.sin(y * rng.uniform(4, 11) + rng.uniform(0, 6)) * y
            # Strands gather towards the end of the strip.
            px = (x + (.5 - x) * .28 * y ** 2 + drift).clip(.03, .97) * w + s * w
            pts = np.stack([px, y * big], 1)
            value = rng.uniform(.42, 1) * (.75 if rng.random() < .3 else 1)
            for a, b, t in zip(pts, pts[1:], y):
                k = max(1, int(round(thick * (1 - .55 * max(t - .5, 0) * 2) * rng.uniform(.8, 1.2))))
                p, q = tuple(int(v * 8) for v in a), tuple(int(v * 8) for v in b)
                cv2.line(shade, p, q, float(value * (.8 + .2 * math.sin(t * 9 + i))), k, cv2.LINE_AA, 3)
                cv2.line(cover, p, q, 1.0, k, cv2.LINE_AA, 3)
    edge = int(big * LEFT)
    cell = big - edge
    for row, (file, squash) in enumerate([(b, 1) for b in brows] + [(lashes, 1)]):
        im = cv2.imdecode(np.fromfile(file, np.uint8), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
        im = cv2.resize(im, (cell, cell), interpolation=cv2.INTER_AREA)
        grey = im[..., :3].mean(-1)
        grey = .35 + .5 * grey / max(np.percentile(grey[im[..., 3] > .3], 90), .05)
        y = row * cell
        if y + cell > big:
            break
        shade[y:y + cell, edge:], cover[y:y + cell, edge:] = grey, im[..., 3]
    shade, cover = (cv2.resize(a, (size, size), interpolation=cv2.INTER_AREA) for a in (shade, cover))
    # Colour bleeds past the strands so that their edges don't go dark.
    blur = cv2.GaussianBlur(shade * cover, (0, 0), 6) / np.maximum(cv2.GaussianBlur(cover, (0, 0), 6), 1e-3)
    shade = np.where(cover > .4, shade / np.maximum(np.where(cover > 0, 1, 1), 1), blur)
    save(path, np.dstack([shade] * 3 + [np.clip(cover * 1.15, 0, 1)]), 95)


def shorter(piece, h, share):
    """Lashes this much of their full length."""
    f, _ = triangles(*h.faces())
    used = np.unique(f)
    root = h.verts[used][cKDTree(h.verts[used]).query(piece.v)[1]]
    piece.v = root + (piece.v - root) * share
    return piece


def small(piece, row):
    """Moves an eyebrow or eyelash onto its place in the shared picture."""
    uv = np.clip(piece.uv, 0, 1)
    piece.uv = np.stack([LEFT + uv[..., 0] * (1 - LEFT), 1 - (row + 1 - uv[..., 1]) * (1 - LEFT)], -1)
    piece.surface = "hair"
    return piece


class Head:
    """Where hair can grow on a figure, and what it has to lie on."""

    def __init__(self, h, obstacles=(), hats=()):
        lib = h.lib
        self.h = h
        self.only = None                 # a rule for where hair is worth growing
        self.hat = cKDTree(np.concatenate(hats)) if len(hats) else None
        f, _ = triangles(*h.faces())
        from body import normals
        n = normals(h.verts, f)
        used = np.unique(f)
        pts, nrm = [h.verts[used]], [n[used]]
        for v, m in obstacles:
            pts.append(v)
            nrm.append(m)
        self.p, self.n = np.concatenate(pts), np.concatenate(nrm)
        self.tree = cKDTree(self.p)
        self.eyes = (h.joint("eye.L", True) + h.joint("eye.R", True)) / 2
        head = used[lib.w[used][:, [i for i, b in enumerate(lib.order) if b == "head"]].sum(1) > .5]
        top = h.verts[head]
        self.top = top[:, 2].max()
        self.high = self.top - self.eyes[2]                       # eyes to crown
        self.back = top[top[:, 2] > self.eyes[2]][:, 1].min()
        self.front = top[(top[:, 2] > self.eyes[2] + .02)][:, 1].max()
        self.centre = np.array([0, (self.back + self.front) / 2, self.eyes[2] + self.high * .12])
        self.bare = np.zeros(len(h.verts), bool)                   # ears
        for n in "lr":
            i, d = lib.target("ears/%s-ear-scale-incr" % n)
            d = np.linalg.norm(d, axis=1)
            self.bare[i[d > .12 * d.max()]] = True
        i, d = lib.target("ears/l-ear-scale-incr")
        ear = h.verts[i[np.linalg.norm(d, axis=1) > .3 * np.linalg.norm(d, axis=1).max()]]
        self.neck = h.joint("neck02", True)
        self.ear = np.abs(ear.mean(0)) * (1, 0, 0) + ear.mean(0) * (0, 1, 1)
        self.f, self.fn, self.verts = f, normals(h.verts, f), h.verts

    def hairline(self, p):
        """How far inside the hair a point on the skin is, in metres. Negative on the face, ears and neck."""
        q = p - self.centre
        a = np.degrees(np.arctan2(np.abs(q[:, 0]), q[:, 1]))        # 0 in front, 180 behind
        k = self.high
        z = np.interp(a, [0, 22, 38, 52, 64, 76, 90, 104, 118, 140, 180], np.array([.60, .60, .56, .40, .20, -.02, .10, .06, -.45, -.72, -.8]) * k)
        return p[:, 2] - (self.eyes[2] + z)

    def outside(self, p, gap, lateral=None):
        """Pushes points out of the head and body."""
        d, i = self.tree.query(p, k=4)
        w = 1 / np.maximum(d, 1e-4) ** 2
        w /= w.sum(1, keepdims=True)
        n = unit(np.einsum("nk,nkj->nj", w, self.n[i]))
        o = np.einsum("nk,nkj->nj", w, self.p[i])
        away = np.einsum("nj,nj->n", p - o, n)
        push = np.maximum(gap - away, 0) * (d[:, 0] < .09)
        return p + n * push[:, None], n, away

    def free(self, p):
        """Not under a hat, and somewhere it can be seen."""
        ok = np.ones(len(p), bool)
        if self.hat is not None:
            d, i = self.hat.query(p)
            ok &= d > .016
            ok &= p[:, 2] < self.hat.data[self.hat.query(p * (1, 1, 0) + (0, 0, self.eyes[2]))[1]][:, 2] + .02
        if self.only is not None:
            ok &= self.only(p)
        return ok

    def roots(self, rng, count, keep=lambda p: np.ones(len(p), bool)):
        """Random points on the scalp, evenly spread."""
        a, b, c = (self.verts[self.f[:, k]] for k in range(3))
        mid = (a + b + c) / 3
        ok = (self.hairline(mid) > -.012) & (mid[:, 2] > self.eyes[2] - self.high) & ~self.bare[self.f].any(1)
        area = np.linalg.norm(np.cross(b - a, c - a), axis=1) * ok
        pts = np.empty((0, 3))
        while len(pts) < count * 5:
            t = rng.choice(len(area), count * 6, p=area / area.sum())
            u, v = rng.random((2, len(t)))
            flip = u + v > 1
            u, v = np.where(flip, 1 - u, u), np.where(flip, 1 - v, v)
            p = a[t] + (b[t] - a[t]) * u[:, None] + (c[t] - a[t]) * v[:, None]
            p = p[(self.hairline(p) > 0) & keep(p) & self.free(p)]
            pts = np.concatenate([pts, p])
            if not len(p):
                break
        if not len(pts):
            return pts
        # Thin them out so that no two sit on top of each other.
        chosen, tree = [], pts
        best = np.full(len(pts), 9.0)
        i = 0
        for _ in range(min(count, len(pts))):
            chosen.append(i)
            best = np.minimum(best, np.linalg.norm(tree - tree[i], axis=1))
            i = int(best.argmax())
        return pts[chosen]


def grow(head, rng, roots, comb, length, steps=9, lift=0.0, gap=.003, volume=0.0, weight=1.0, stiff=.6, width=.016, strip=(0, 5), curl=0.0, wild=.1, shade=(.8, 1.0), taper=.55, neck=True, tint=1.0, hold=True, spread=.007, crown=1.0, locks=.35, veil=False, clear=None):
    """comb(p) is the way hair is combed at a root; length a number or a function of the root. Hair that `hold`s lies on
    the head until the head curves away under it, then hangs. volume is how far it stands off halfway along. A veil may
    hang in front of the neck and face; other hair is kept to the sides. clear: the (left, right) of a gap in a veil."""
    n = len(roots)
    if n == 0:
        return None
    l = length(roots) if callable(length) else np.full(n, float(length))
    l = np.maximum(l, .004) * rng.uniform(.86, 1.08, n)
    _, normal, _ = head.outside(roots, 0)
    way = unit(comb(roots))
    # Neighbours lean the same way, which is what makes locks.
    lean = np.stack([noise(roots, 38, 31 + k) for k in range(3)], 1) - .5
    way = unit(way + lean * locks * 2 + rng.normal(0, wild, (n, 3)))
    flat = lambda d, m: unit(d - m * np.einsum("nj,nj->n", d, m)[:, None])
    d = unit(flat(way, normal) + normal * lift) if hold else unit(way + normal * lift)
    p, line, out = roots - normal * .001, [roots - normal * .001], [normal]
    # Short steps over the head, long ones where it only hangs.
    share = (np.arange(1, steps + 1) / steps) ** (1.55 if steps > 9 else 1.0)
    share = np.diff(np.concatenate([[0], share]))
    layer = gap + rng.random(n) ** 1.4 * spread
    phase = rng.uniform(0, 6.28, n)
    stuck = np.full(n, hold)
    down = np.array([0, 0, -1.])
    for k in range(1, steps + 1):
        t = k / steps
        off = layer + volume * float(step(0, .4, t)) * crown
        d = unit(d * stiff + way * (1 - stiff) * max(1 - t * .8, 0) + down * weight * (1 - stiff) * (.5 + t) + rng.normal(0, wild * .25, (n, 3)))
        q = p + d * (l * share[k - 1])[:, None]
        moved, m, away = head.outside(q, off)
        pull = np.where(stuck, np.clip(off - away, -.02, .03), np.maximum(off * .6 - away, 0) * (away < .05))
        q = q + m * pull[:, None]
        if curl:
            side = unit(np.cross(d, m))
            q = q + (side * np.sin(phase + t * 17)[:, None] + m * np.cos(phase + t * 17)[:, None]) * curl * t
        d = unit(d * .35 + unit(q - p) * .65)
        stuck &= ~((m[:, 2] < -.12) & (q[:, 2] < head.eyes[2] + head.high * .1))
        p = q
        line.append(p)
        close = np.where(stuck, 1.0, np.clip(1 - away / .05, 0, 1) * .5)[:, None]
        radial = unit((p - head.centre) * (1, 1, .1))
        out.append(unit(m * close + radial * (1 - close)))
    line, out = np.stack(line, 1), np.stack(out, 1)               # n x steps+1 x 3
    if steps > 4 and curl < .003:
        for _ in range(3):                                        # no corners where it leaves the head
            line[:, 2:-1] = line[:, 1:-2] * .25 + line[:, 2:-1] * .5 + line[:, 3:] * .25
        line[:, 2:] = head.outside(line[:, 2:].reshape(-1, 3), gap * .7)[0].reshape(n, -1, 3)
        out[:, 1:-1] = unit(out[:, :-2] + 2 * out[:, 1:-1] + out[:, 2:])
    if neck and not veil:
        front = (line[..., 2] < head.eyes[2] - head.high * .9) & (np.abs(line[..., 0]) < .055) & (line[..., 1] > head.neck[1] + .01)
        ok = ~front.any(1)
        line, out, l, layer, phase = line[ok], out[ok], l[ok], layer[ok], phase[ok]
        n = len(line)
    if clear and n:
        z, y = line[..., 2] - head.eyes[2], line[..., 1]
        # Ragged, and wider lower down
        a, b = clear[0] + rng.normal(0, .009, n)[:, None] + z * .10, clear[1] + rng.normal(0, .009, n)[:, None] - z * .10
        there = (line[..., 0] > a) & (line[..., 0] < b) & (z < head.high * .42) & (z > -head.high * 1.45) & (y > head.centre[1] + .02)
        ok = ~there.any(1)
        line, out, l, layer, phase = line[ok], out[ok], l[ok], layer[ok], phase[ok]
        n = len(line)
    along = unit(np.gradient(line, axis=1))
    t = np.concatenate([[0], np.cumsum(share)])
    yaw = (rng.normal(0, .2, n)[:, None] * (.4 + 1.6 * t[None]))[..., None]
    side = unit(np.cross(along, out))
    side = unit(side * np.cos(yaw) + out * np.sin(yaw))
    wide = (width * rng.uniform(.7, 1.25, n) * (1 - .35 * step(.011, .001, np.abs(head.hairline(line[:, 0])))))[:, None] * (1 - taper * np.clip((t - .45) / .55, 0, 1) ** 1.5)[None] * np.interp(t, [0, .12], [.75, 1])[None]
    a, b = line - side * wide[..., None] / 2, line + side * wide[..., None] / 2
    v = np.stack([a, b], 2).reshape(-1, 3)
    face = unit(np.cross(side, along))
    face = unit(np.where((face * out).sum(-1, keepdims=True) < 0, -face, face) * .35 + out * .85)
    s = rng.integers(strip[0], strip[1], n)
    # Along the hairline hair is finer and thinner, and starts here and there.
    edge = step(.011, .001, np.abs(head.hairline(line[:, 0])))
    thin = rng.random(n) < edge * .9
    s = np.where(thin, rng.integers(5, 9, n), s)
    mirror = rng.random(n) < .5
    base = np.arange(n)[:, None] * (steps + 1) * 2 + np.arange(steps) * 2
    f = np.concatenate([np.stack([base, base + 1, base + 3], -1), np.stack([base, base + 3, base + 2], -1)]).reshape(-1, 3)
    u0, u1 = (s + .02) * LEFT / STRIPS, (s + .98) * LEFT / STRIPS
    u0, u1 = np.where(mirror, u1, u0), np.where(mirror, u0, u1)
    uv = np.stack([np.stack([np.repeat(u0[:, None], steps + 1, 1), np.repeat(u1[:, None], steps + 1, 1)], 2).reshape(-1), np.repeat(np.tile(1 - t * .995 - .002, n), 2)], 1)
    # Shaded down among the roots and in the layers underneath.
    deep = np.clip((layer - gap) / max(spread, 1e-4), 0, 1)
    c = (rng.uniform(*shade, n) * (.6 + .4 * deep))[:, None] * (.55 + .45 * np.clip(t * 4, 0, 1))[None]
    colour = np.zeros((len(v), 4))
    colour[:, 0] = np.repeat(c.reshape(-1), 2)
    colour[:, 1] = np.repeat(np.clip((l[:, None] * t[None] - .07) / .75, 0, 1).reshape(-1) ** 1.4, 2)          # how freely it swings
    colour[:, 2] = tint
    # What hangs below the chin rests on the body, not on the turning head.
    z = v[:, 2]
    fall = step(head.eyes[2] - head.high * .9, head.eyes[2] - head.high * 2.3, z) if neck else np.zeros(len(z))
    return dict(v=v, f=f, uv=uv[f], n=np.repeat(face.reshape(-1, 3), 2, 0), c=colour, fall=fall)


def piece(rig, parts):
    """All the strips of a head as one piece."""
    parts = [p for p in parts if p is not None and len(p["v"])]
    first = np.cumsum([0] + [len(p["v"]) for p in parts])
    cat = lambda k: np.concatenate([p[k] for p in parts])
    w = rig.one("Head", first[-1])
    fall = cat("fall")
    w[:, rig.names.index("Head")] = 1 - fall
    w[:, rig.names.index("Chest")] = fall
    f = np.concatenate([p["f"] + a for p, a in zip(parts, first)])
    return Piece(cat("v"), f, w, None, cat("uv"), cat("n"), "hair", 1.0, cat("c"))


# ---------------------------------------------------------------- hairstyles

everywhere = lambda p: np.ones(len(p), bool)


def parted(head, x=0.0, frame=.25):
    """Combed away from a line on top of the head: sideways in front, straight down behind."""
    def comb(p):
        s = np.where(p[:, 0] > x, 1.0, -1.0)
        ahead = step(head.centre[1] - .05, head.front - .01, p[:, 1])
        near = step(.0, .03, np.abs(p[:, 0] - x))
        return np.stack([s * (.18 + .95 * ahead) * (.35 + .65 * np.maximum(near, ahead)), -.55 + .3 * ahead + frame * ahead, -.35 - .4 * near], 1)
    return comb


def long_hair(head, rig, rng, x=0.0, length=.5, bangs=None, curl=0.0, count=250, volume=.006, frame=.25, wild=.06):
    """Down past the shoulders, parted at x. bangs: None, "thin" or "full"."""
    comb = parted(head, x, frame)
    reach = lambda p: length * np.interp(p[:, 2], [head.eyes[2] - head.high * .7, head.top], [.66, 1.0])
    keep = (lambda p: ~((p[:, 1] > head.front - .045) & (np.abs(p[:, 0]) < .036))) if bangs else everywhere
    parts = [grow(head, rng, head.roots(rng, count * 2 // 3, keep), comb, lambda p: reach(p) * .94, 12, 0, .0015, volume * .5, 1.1, .6, .027, (0, 3), curl, wild * .6, (.55, .75), .35, spread=.003),
             grow(head, rng, head.roots(rng, count, keep), comb, reach, 13, 0, .004, volume, 1.1, .62, .019, (0, 6), curl, wild, (.75, 1.0)),
             grow(head, rng, head.roots(rng, count // 5, keep), comb, lambda p: reach(p) * 1.02, 13, 0, .007, volume * 1.1, 1.05, .64, .015, (5, 9), curl * 1.5, wild * 1.5, (.85, 1.0), spread=.004)]
    if bangs:
        parts += fringe(head, rng, bangs)
    return piece(rig, parts)


def fringe(head, rng, kind="thin", low=.012, half=.046, sweep=0.0):
    """Hair combed forward over the forehead, ending `low` above the eyes."""
    near = lambda p: (p[:, 1] > head.front - .055) & (np.abs(p[:, 0]) < half) & (p[:, 2] > head.eyes[2] + head.high * .5)
    comb = lambda p: np.stack([p[:, 0] * 7 + sweep, np.full(len(p), 1.0), np.full(len(p), -.35)], 1)
    long = lambda p: (p[:, 2] - head.eyes[2] - low) * 1.06 + np.maximum(head.front - p[:, 1], 0) * .85 + (np.abs(p[:, 0]) / half) ** 2 * .022
    parts = [grow(head, rng, head.roots(rng, 34, near), comb, long, 9, .1, .004, .006, 1.0, .62, .013, (5, 9), 0, .05, (.8, 1.0), .3, False, locks=.12)]
    if kind == "full":
        parts += [grow(head, rng, head.roots(rng, 60, near), comb, long, 9, .1, .003, .006, 1.0, .62, .015, (0, 5), 0, .04, (.7, 1.0), .3, False, locks=.12)]
    return parts


def bob(head, rig, rng, x=.012, length=.27, bangs=None):
    return long_hair(head, rig, rng, x, length, bangs, 0.0, 260, .012, .12, .045)


def short_hair(head, rig, rng, top="part", length=.085, side=.026, x=-.03, thick=1.0, wild=.1, volume=.012, hem=.3):
    """A two-block cut: short and flat at the sides, longer on top. top: part, fringe, up or back."""
    k = head.high
    above = lambda p: step(hem * k, (hem + .3) * k, p[:, 2] - head.eyes[2] + (noise(p, 60, 5) - .5) * .02)
    front = lambda p: step(head.centre[1] - .03, head.front - .005, p[:, 1])
    s = lambda p: np.where(p[:, 0] > x, 1.0, -1.0)
    combs = {"part": lambda p: np.stack([np.where(p[:, 0] > x, 1.0, -.5), np.where(p[:, 0] > x, .35, -.25) * front(p) - .5, np.where(p[:, 0] > x, .15, -.35) + .55 * front(p)], 1),
             "fringe": lambda p: np.stack([p[:, 0] * 6 + .3, .25 + front(p), np.full(len(p), -.2)], 1),
             "up": lambda p: np.stack([p[:, 0] * 5 + .12, .35 + .3 * front(p), np.full(len(p), 1.0)], 1),
             "back": lambda p: np.stack([p[:, 0] * 2, np.full(len(p), -1.0), .3 * front(p)], 1)}
    comb = combs[top]
    ear = lambda p: np.stack([np.sign(p[:, 0]) * .05, np.full(len(p), -.55), np.full(len(p), -1.0)], 1)
    long = lambda p: (side * 1.3 + (length - side) * above(p)) * (.8 + .3 * front(p))
    low, high = lambda p: above(p) < rng.random(len(p)) * .75 + .1, lambda p: above(p) > .35
    free = top == "up"
    n = lambda c: int(c * thick)
    parts = [grow(head, rng, head.roots(rng, n(520), low), ear, lambda p: side * (.65 + .6 * above(p)), 3, .04, .0008, 0, .3, .75, .0085, (0, 5), 0, .12, (.6, .9), .35, False, spread=.0035, locks=.15),
             grow(head, rng, head.roots(rng, n(190), high), comb, lambda p: long(p) * .75, 5, .1, .002, volume * .5, .3, .7, .016, (0, 4), 0, wild * .6, (.55, .8), .4, False, spread=.004),
             grow(head, rng, head.roots(rng, n(250), high), comb, long, 7, .15 if not free else .5, .003, volume, .35 if not free else -.05, .7, .0125, (1, 6), 0, wild, (.7, 1.0), .5, False, hold=not free, spread=.007),
             grow(head, rng, head.roots(rng, n(70), high), comb, lambda p: long(p) * 1.05, 7, .25, .005, volume * 1.15, .4 if not free else 0, .72, .011, (5, 9), 0, wild * 2, (.85, 1.0), .5, False, hold=not free, spread=.008)]
    return piece(rig, parts)


def coils(head, rng, roots, radius, width, turns=1.35, gap=.002, steps=10, shade=(.6, 1.0)):
    """Curls set on rollers: strips wound round an axis that lies along the head."""
    _, n, _ = head.outside(roots, 0)
    k = len(roots)
    r = radius * rng.uniform(.7, 1.25, k)
    axis = unit(np.cross(n, unit(np.stack([rng.normal(0, .5, k), rng.normal(0, .5, k), -np.ones(k)], 1))))
    along = np.cross(axis, n)
    centre = roots + n * (r + gap)[:, None]
    t = np.linspace(0, 1, steps + 1)
    a = -np.pi / 2 + rng.choice([-1, 1], k)[:, None] * t[None] * turns * 2 * np.pi
    round_ = along[:, None] * np.cos(a)[..., None] + n[:, None] * np.sin(a)[..., None]
    line = centre[:, None] + round_ * (r[:, None] * (1 - .25 * t))[..., None] + axis[:, None] * ((t - .5) * width * .7)[None, :, None]
    side = axis[:, None] * np.ones((1, steps + 1, 1))
    wide = (width * rng.uniform(.8, 1.2, k))[:, None, None]
    v = np.stack([line - side * wide / 2, line + side * wide / 2], 2).reshape(-1, 3)
    out = unit(round_ + n[:, None] * .6)
    s = rng.integers(0, 6, k)
    base = np.arange(k)[:, None] * (steps + 1) * 2 + np.arange(steps) * 2
    f = np.concatenate([np.stack([base, base + 1, base + 3], -1), np.stack([base, base + 3, base + 2], -1)]).reshape(-1, 3)
    u0, u1 = (s + .02) * LEFT / STRIPS, (s + .98) * LEFT / STRIPS
    uv = np.stack([np.stack([np.repeat(u0[:, None], steps + 1, 1), np.repeat(u1[:, None], steps + 1, 1)], 2).reshape(-1), np.repeat(np.tile(.98 - t * .75, k), 2)], 1)
    c = np.zeros((len(v), 4))
    c[:, 0] = np.repeat((rng.uniform(*shade, k)[:, None] * (.62 + .38 * np.sin(a).clip(0, 1))).reshape(-1), 2)
    c[:, 2] = 1
    return dict(v=v, f=f, uv=uv[f], n=np.repeat(out.reshape(-1, 3), 2, 0), c=c, fall=np.zeros(len(v)))


def perm(head, rig, rng, count=520):
    """Tight curls all over, the way grandmothers wear it."""
    comb = lambda p: unit(p - head.centre) * (.6, .6, .2) + (0, -.35, -.55)
    parts = [grow(head, rng, head.roots(rng, 260), comb, .03, 5, .05, .001, .004, .4, .6, .018, (0, 3), 0, .2, (.4, .6), .2, False, spread=.003),
             coils(head, rng, head.roots(rng, count), .0085, .015, 1.3, .001, shade=(.5, .8)),
             coils(head, rng, head.roots(rng, count * 3 // 4), .0095, .013, 1.45, .010, shade=(.7, 1.0))]
    return piece(rig, parts)


def tied(head, rig, rng, x=.02, tail=.32, loose=True, high=.62):
    """Pulled back to a ponytail, with a few strands that got away."""
    knot = np.array([0, head.back + .012 + .022 * high, head.eyes[2] + head.high * high])

    def comb(p):
        ahead = step(head.centre[1], head.front, p[:, 1])
        return unit(knot - p) + np.stack([np.where(p[:, 0] > x, 1.0, -1.0) * .75 * ahead * step(head.high * .2, head.high * .8, p[:, 2] - head.eyes[2]), np.zeros(len(p)), np.zeros(len(p))], 1)
    reach = lambda p: np.linalg.norm(knot - p, axis=1) * 1.25
    parts = [grow(head, rng, head.roots(rng, 330), comb, reach, 9, 0, .001, .002, 0, .55, .018, (0, 5), 0, .03, (.6, 1.0), .5, False, spread=.004, locks=.12),
             grow(head, rng, head.roots(rng, 50), comb, reach, 9, .1, .005, .004, 0, .6, .013, (5, 9), 0, .1, (.8, 1.0), .4, False)]
    at = knot + rng.normal(0, 1, (90, 3)) * (.012, .006, .01)
    parts.append(grow(head, rng, at, lambda p: np.tile([0, -1.0, .55], (len(p), 1)), tail, 13, 0, .006, 0, 1.2, .74, .018, (0, 6), .002, .12, (.65, 1.0), hold=False))
    if loose:
        near = lambda p: (p[:, 1] > head.centre[1] + .025) & (np.abs(p[:, 0]) > .040) & (head.hairline(p) < .020)
        parts.append(grow(head, rng, head.roots(rng, 26, near), parted(head, x, .3), .17, 11, .25, .006, .008, 1.0, .65, .0075, (5, 9), .002, .12, (.8, 1.0)))
    return piece(rig, parts)
