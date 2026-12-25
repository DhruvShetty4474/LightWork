"""The customers. Ordinary people of the neighbourhood, none of them anybody in particular."""
import glob, os
import cv2
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
import hair as hairdo
from bake import Picture, layers, mix, noise, ridges, step, tilt, unit, wrap
from body import Piece, from_map, human_rig, normals, read, triangles, worn
from human import Human, turn

LUM = np.array([.3, .59, .11])
WAX = 1.45e-4            # depth of a pore, metres


def region(h, *names):
    """A soft mask over the base mesh: wherever a MakeHuman target would move the skin."""
    w = np.zeros(len(h.verts))
    for name in names:
        for n in ([name.replace("*", s) for s in "lr"] if "*" in name else [name]):
            i, d = h.lib.target(n)
            m = np.linalg.norm(d, axis=1)
            w[i] = np.maximum(w[i], m / m.max())
    return w


def look_up(h, w):
    """Per-vertex values as something a texel can ask for."""
    f, _ = triangles(*h.faces())
    return lambda c: np.einsum("nk,nk->n", c.bary, w[c.corner])


class Skin:
    """Photographed skin with the depth, shine and colour a photograph leaves out."""

    def __init__(self, h, photo, tone=(1, 1, 1), lips=None, lip_shine=.4, blush=.12, moles=5, stubble=0.0, goatee=0.0, scalp=None, tired=.15, seed=1, flush=(.9, .42, .38), brow=(1.0, .9, .1), sallow=.16):
        self.h, self.photo, self.seed, self.brow, self.sallow = h, Picture(photo), seed, brow, sallow
        self.eyes = [h.joint("eye." + n, True) for n in "LR"]
        self.photo.full = self.without_brows(self.photo.full[..., :3])
        grey = self.photo.full @ LUM.astype(np.float32)
        # Dark lines in the photograph are creases: use them as depth.
        fine = grey - cv2.GaussianBlur(grey, (0, 0), 5)
        self.depth = Picture(np.dstack([np.clip(fine * 2.2 + .5, 0, 1)] * 3))
        self.tone, self.lips, self.lip_shine, self.blush, self.moles, self.stubble, self.goatee, self.scalp, self.tired, self.flush = np.array(tone), lips, lip_shine, blush, moles, stubble, goatee, scalp, tired, np.array(flush)
        self.masks = dict(lips=region(h, "mouth/mouth-upperlip-volume-incr", "mouth/mouth-lowerlip-volume-incr"), cheek=region(h, "cheek/*-cheek-volume-incr"),
                          nose=region(h, "nose/nose-volume-incr", "nose/nose-point-width-incr"), ear=region(h, "ears/*-ear-scale-incr"), bag=region(h, "eyes/*-eye-bag-incr"),
                          chin=region(h, "chin/chin-prominent-incr"))
        self.mouth = h.verts[np.nonzero(self.masks["lips"] > .6)[0]].mean(0)

    def without_brows(self, im, size=1024):
        """The photographs come with eyebrows. Fills them in with the skin around, so that each face can have its own."""
        v, (f, ft) = self.h.verts, self.h.faces()
        near = np.zeros(len(v))
        for e, s in zip(self.eyes, (-1, 1)):
            x, z = (v[:, 0] - e[0]) * s, v[:, 2] - e[2]
            u = (x + .0195) / .0465
            near = np.maximum(near, (u > -.25) & (u < 1.25) & (z > .0125) & (z < .031) & (v[:, 1] > e[1] - .02))
        hole = np.zeros((size, size), np.uint8)
        for q in ft[near[f].sum(1) > 2]:
            cv2.fillConvexPoly(hole, np.round(self.h.lib.vt[q] * (size, -size) + (0, size)).astype(np.int32), 255)
        small = cv2.resize(im, (size, size), interpolation=cv2.INTER_AREA)
        fixed = cv2.inpaint((small * 255).astype(np.uint8), cv2.dilate(hole, np.ones((5, 5), np.uint8)), 9, cv2.INPAINT_TELEA).astype(np.float32) / 255
        fixed = cv2.GaussianBlur(fixed, (0, 0), 4)
        soft = cv2.GaussianBlur(cv2.dilate(hole, np.ones((5, 5), np.uint8)).astype(np.float32) / 255, (0, 0), 3)
        big = lambda a: cv2.resize(a, im.shape[1::-1], interpolation=cv2.INTER_LINEAR)
        k = big(soft)[..., None]
        return (im * (1 - k) + big(fixed) * k).astype(np.float32)

    def piece(self, rig, keep, room=1.0):
        f, ft = triangles(*self.h.faces())
        ok = keep(f)
        self.f = f[ok]
        mid = self.h.verts[self.f].mean(1)
        tint = np.zeros((len(self.h.verts), 4))
        if self.scalp is not None:
            tint[:, 2] = step(-.004, .012, self.scalp.hairline(self.h.verts)) * (self.h.lib.w[:, [i for i, b in enumerate(self.h.lib.order) if b.startswith(("head", "neck"))]].sum(1) > .4)
        p = Piece(self.h.verts, self.f, self.h.lib.w @ rig.map, self, self.h.lib.vt[ft[ok]], None, "body", room(mid) if callable(room) else room, tint, self.h.shapes)
        p.corner, p.masks = self.f, self.masks
        return p

    def __call__(self, c):
        c.corner = c.piece.corner[c.tri]
        m = c.m = {k: np.einsum("nk,nk->n", c.bary, w[c.corner]) for k, w in c.piece.masks.items()}
        col = read(c, self.photo)[:, :3]
        # The photographs are a little too orange for people seen under shop lamps.
        col = mix(col, (col @ LUM)[:, None] * np.array((1.04, .985, .95)), self.sallow) * self.tone
        p, s = c.p, self.seed
        # Blood under the skin, and the unevenness that make-up usually hides
        red = np.clip(m["cheek"] * 1.1 + m["nose"] * .8 + m["ear"] * .9, 0, 1) * (.6 + .8 * layers(p, 45, s))
        col = mix(col, col * self.flush * 1.25, np.clip(red * self.blush, 0, .8))
        col = col * (1 + (layers(p, 60, s + 3) - .5) * .10)[:, None] * (1 + (noise(p, 900, s + 4) - .5) * .06)[:, None]
        eye = np.minimum(*[np.linalg.norm((p - e) * (1, 1, 1.25), axis=1) for e in self.eyes])
        col = mix(col, col * (.78, .66, .68), np.clip(m["bag"] * self.tired * 2 + step(.027, .014, eye) * .22, 0, 1))
        for k in range(self.moles):
            r = np.random.default_rng(s * 100 + k)
            i = r.choice(np.nonzero((self.masks["cheek"] > .08) | (self.masks["chin"] > .2))[0])
            d = np.linalg.norm(p - self.h.verts[i] - r.normal(0, .004, 3), axis=1)
            col = mix(col, np.array((.24, .14, .1)), step(1, .55, d / r.uniform(.0006, .0014)) * r.uniform(.4, .85))
        lip = step(.10, .62, m["lips"] + (noise(p, 700, s + 21) - .5) * .12) * step(.036, .024, np.abs(p[:, 0]))
        if self.lips is not None:
            # Tint sits in the middle of the lips and fades out at the edges.
            col = mix(col, np.array(self.lips) * (.45 + .55 * (col @ LUM) / .5)[:, None], lip * (.22 + .5 * m["lips"] ** 1.3))
        if self.stubble:
            jaw = np.clip(step(-.012, -.035, p[:, 2] - self.mouth[2] - .02) + step(.03, .012, np.abs(p[:, 0])) * step(.022, .012, np.abs(p[:, 2] - self.mouth[2] - .012)), 0, 1) * step(-.05, .0, p[:, 1] - self.mouth[1] + .06) * step(-.085, -.06, p[:, 2] - self.mouth[2]) * (1 - lip)
            dots = wrap(p, c.n, "pores", .042, 0)[0]
            col = mix(col, col * (.5, .5, .53), jaw * self.stubble * (.4 + .6 * step(.1, -.35, dots)))
        if self.goatee:
            x, z = np.abs(p[:, 0]), p[:, 2] - self.mouth[2]
            low = step(.020, .012, np.abs(z + .034) - .006) * step(.022, .012, x) * (p[:, 1] > self.mouth[1] - .05)
            top = step(.0055, .002, np.abs(z - .0125 + x * .22)) * step(.029, .022, x) * (p[:, 1] > self.mouth[1] - .03)
            hairs = step(.38, .7, noise(p, (900, 900, 170), s + 51))
            col = mix(col, (.12, .1, .095), np.clip(np.maximum(low, top) * self.goatee * (.25 + .75 * hairs) * (1 - lip), 0, 1))
        if self.brow:
            col = mix(col, (.1, .075, .065), self.brows(p) * .88)
        rough = .54 - .1 * m["nose"] - .05 * m["cheek"] + (layers(p, 160, s + 6) - .5) * .16
        rough = rough + (self.lip_shine - rough) * lip
        rough -= .1 * step(.021, .015, eye)
        head = step(self.mouth[2] - .1, self.mouth[2] - .06, p[:, 2])
        hairy = np.einsum("nk,nk->n", c.bary, c.piece.tint[c.piece.f[c.tri]][..., 2])
        if self.scalp is not None and hairy.max() > 0:
            inside = self.scalp.hairline(p) + (noise(p, (420, 420, 120), s + 11) - .5) * .014 + (noise(p, 90, s + 12) - .5) * .008
            hairy = step(-.001, .007, inside) * (hairy > 0)
            col = mix(col, (.16 + .3 * noise(p, (1500, 1500, 260), s + 13))[:, None] * np.ones(3), hairy * .93)
        else:
            hairy = np.zeros(len(p))
        smooth = np.clip(m["lips"] * 1.5, 0, 1)
        deep = WAX * (1 - hairy) * (.45 + .55 * head) * (1 - smooth) * (1 + .7 * m["nose"])
        n = tilt(c.n, wrap(p, c.n, "pores", .058, deep)[1], wrap(p, c.n, "wrinkles", .035, 1.6e-4 * smooth)[1])
        n = from_map_depth(c, self.depth, 7e-4, n)
        return dict(col=np.clip(col, 0, 1), rough=np.clip(rough + hairy * .1, .2, 1), flesh=1 - hairy * .8, nrm=n, ao=1)


    def brows(self, p):
        """Hairs of the eyebrows: thickness, darkness and lift are what tells one face from another."""
        thick, dark, lift = self.brow
        out = np.zeros(len(p))
        for e, s in zip(self.eyes, (-1, 1)):
            x, z = (p[:, 0] - e[0]) * s, p[:, 2] - e[2]
            u = (x + .0195) / .0465
            line = .0185 + lift * .012 * u - (.004 + lift * .02) * np.maximum(u - .55, 0) ** 1.5 * 2.4
            half = .0043 * thick * (np.interp(u, [0, .12, .5, 1], [.75, 1.0, .85, .22]))
            soft = np.clip(1.25 - np.abs(z - line) / half, 0, 1) * step(-.03, .1, u) * step(1.02, .86, u) * (p[:, 1] > e[1] - .012)
            a = np.radians(np.interp(u, [0, .3, 1], [68, 32, -8]))
            q = np.stack([(x * np.cos(a) + z * np.sin(a)) * 210, (-x * np.sin(a) + z * np.cos(a)) * 2100, np.zeros(len(x))], 1)
            hairs = step(.28, .62, noise(q, 1, self.seed + 40)) * .62 + .38
            out = np.maximum(out, soft ** .9 * hairs * dark * (.55 + .45 * step(0, .3, u)))
        return out


def from_map_depth(c, picture, depth, base):
    """The slope of a height picture laid out like the piece's own UVs."""
    e = np.maximum(c.zoom, 1 / picture.full.shape[1])[:, None]
    at = lambda du, dv: picture.at(c.uv + np.array([[du, dv]]) * e, c.zoom * picture.full.shape[1])[:, 0]
    gu, gv = (at(1, 0) - at(-1, 0)) / 2 * depth / e[:, 0], (at(0, 1) - at(0, -1)) / 2 * depth / e[:, 0]
    p, f = c.piece, c.piece.f[c.tri]
    e1, e2 = p.v[f[:, 1]] - p.v[f[:, 0]], p.v[f[:, 2]] - p.v[f[:, 0]]
    d1, d2 = p.uv[c.tri, 1] - p.uv[c.tri, 0], p.uv[c.tri, 2] - p.uv[c.tri, 0]
    det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    det = np.where(np.abs(det) < 1e-14, 1e-14, det)[:, None]
    tu, tv = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det, (e2 * d1[:, :1] - e1 * d2[:, :1]) / det
    # Slopes per metre along the skin
    lu, lv = np.maximum(np.linalg.norm(tu, axis=1), 1e-6), np.maximum(np.linalg.norm(tv, axis=1), 1e-6)
    return unit(base - tu / lu[:, None] * (gu / lu)[:, None] - tv / lv[:, None] * (gv / lv)[:, None])


class Cloth:
    """A garment with its own maps. Parts that take a colour in the game are turned grey here."""

    def __init__(self, garment, clean=(), rough=.88, bump=1.0, folds=0.0, tone=(1, 1, 1), level=.62, paint=None, dirt=.12, seed=3, thread=None, flat=None):
        m = garment["material"]
        im = Picture(m["diffuseTexture"]).full[..., :3].copy() if "diffuseTexture" in m else np.ones((64, 64, 3), np.float32) * .8
        if flat:                         # a print to lose altogether
            im = np.ones((64, 64, 3), np.float32) * np.array(flat, np.float32)
        for x, y, r in clean:            # a logo to lose: centre and radius, as shares of the picture
            s = im.shape[0]
            a, b, k = int(x * s), int(y * s), int(r * s * 1.6)
            box = im[max(b - k, 0):b + k, max(a - k, 0):a + k]
            hole = np.zeros(box.shape[:2], np.uint8)
            cv2.circle(hole, (min(a, k), min(b, k)), int(r * s), 1, -1)
            fixed = cv2.inpaint((box * 255).astype(np.uint8), hole, 9, cv2.INPAINT_TELEA) / 255
            box[:] = fixed + (np.random.default_rng(1).normal(0, .012, box.shape[:2])[..., None] * hole[..., None])
        self.map = Picture(im)
        self.bumps = Picture(m["normalmapTexture"]) if "normalmapTexture" in m else Picture(m["bumpTexture"]) if "bumpTexture" in m else None
        ao = m.get("aomapTexture") or next(iter(glob.glob(os.path.join(garment["folder"], "*_ao.png"))), None)
        self.ao = Picture(ao) if ao else None
        if self.bumps is None:
            n = glob.glob(os.path.join(garment["folder"], "*ormal*.png")) + glob.glob(os.path.join(garment["folder"], "*NRM*.png")) + glob.glob(os.path.join(garment["folder"], "*NORM*.png"))
            self.bumps = Picture(n[0]) if n else None
        self.rough, self.bump, self.folds, self.tone, self.level, self.paint, self.dirt, self.seed, self.mean = rough, bump, folds, np.array(tone), level, paint, dirt, seed, {}
        self.thread = thread

    def __call__(self, c):
        col = read(c, self.map)[:, :3]
        slot = np.einsum("nk,nkj->nj", c.bary, c.piece.tint[c.piece.f[c.tri]])
        grey = np.clip(slot[:, 0] + slot[:, 1], 0, 1)
        lum = col @ LUM
        for k in (0, 1):
            on = slot[:, k] > .5
            if on.any():
                self.mean.setdefault(k, float(np.median(lum[on])))
                lum = np.where(on, lum / max(self.mean[k], .02) * self.level, lum)
        col = mix(col, np.clip(lum, 0, 1.0)[:, None] * np.ones(3), grey) * self.tone
        n = from_map(c, self.bumps, self.bump) if self.bumps is not None else c.n
        if self.folds:
            n = tilt(n, wrap(c.p * (1, 1, .55), c.n, "plain", .5, self.folds)[1])
        if self.thread:
            n = tilt(n, wrap(c.p, c.n, *self.thread)[1])
        if self.paint:
            col = self.paint(c, col)
        col = col * (1 - self.dirt * (layers(c.p, 14, self.seed + 9) - .3).clip(0, 1))[:, None]
        ao = read(c, self.ao)[:, 0] if self.ao is not None else 1
        return dict(col=np.clip(col, 0, 1), rough=np.clip(self.rough + (noise(c.p, 300, 5) - .5) * .08, 0, 1), flesh=0, nrm=n, ao=ao)


def parts_of(f, n):
    """A number for each loose part of a mesh, per point."""
    a, b = np.concatenate([f[:, 0], f[:, 1]]), np.concatenate([f[:, 1], f[:, 2]])
    return connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n)), directed=False)[1]


def slots(garment, low=.0, top=1, bottom=1):
    """Which colour each loose part of a garment takes: shirts one, trousers the other."""
    f, _ = triangles(garment["f"], garment["ft"])
    n = len(garment["verts"])
    label = parts_of(f, n)
    z = garment["verts"][:, 2]
    high = np.zeros(label.max() + 1)
    np.maximum.at(high, label, z)
    upper = high[label] > low
    out = np.zeros((n, 4))
    out[:, 0], out[:, 1] = upper * top, ~upper * bottom
    return out


class Eye:
    """Whites from a photograph, irises painted: East Asian eyes are a very dark brown with a soft rim."""

    def __init__(self, photo, h, white=(1, .975, .955), iris=(.23, .135, .085), pupil=.0024, size=.0059, blood=0.0):
        self.map, self.h, self.white, self.iris, self.pupil, self.size, self.blood = Picture(photo), h, np.array(white), np.array(iris), pupil, size, blood
        self.at = [h.joint("eye." + n, True) for n in "LR"]

    def __call__(self, c):
        col = read(c, self.map)[:, :3] * self.white
        i = np.argmin([np.linalg.norm(c.p - a, axis=1) for a in self.at], 0)
        d = c.p - np.array(self.at)[i]
        r = np.linalg.norm(d[:, [0, 2]], axis=1)
        front = d[:, 1] > 0
        # The photograph's own iris goes first.
        near = np.where(front, step(.0098, .0082, r), 0)
        col = mix(col, np.array((.86, .82, .79)) * self.white, near)
        if self.blood:
            lines = np.maximum(ridges(d, (260, 200, 700), 8, .07), ridges(d, (420, 300, 1200), 9, .06) * .7)
            col = mix(col, (.55, .10, .09), np.clip(lines * self.blood * step(.004, .010, r), 0, .9))
            col = mix(col, col * (1, .68, .64), self.blood * step(.006, .012, r) * .8)
        a = np.arctan2(d[:, 2], d[:, 0])
        k = r / self.size
        q = np.stack([np.cos(a) * 9 + i * 30, np.sin(a) * 9, k * .8], 1)
        fibre = noise(q, 1, 3) * .6 + noise(q * (2.3, 2.3, 1), 1, 4) * .4
        tone = self.iris * (.55 + .9 * fibre)[:, None] * (1.25 - .75 * step(.55, 1.0, k))[:, None]
        tone = mix(tone, self.iris * 1.5 * (1, .9, .75), step(.62, .45, k) * .5 * fibre)
        on = np.where(front, step(1.05, .93, k + (noise(q, 1.7, 5) - .5) * .05), 0)
        col = mix(col, tone, on)
        col = mix(col, (.012, .010, .010), np.where(front, step(self.pupil * 1.12, self.pupil * .92, r), 0))
        # The lids shade the ball, most of all from above, and it reddens towards the corners.
        col = mix(col, col * (1, .84, .8), step(.0065, .0115, np.abs(d[:, 0])) * (1 - on) * .8)
        lid = np.clip(step(.0005, .0065, d[:, 2]) * .42 + step(.006, .0125, np.abs(d[:, 0])) * .35, 0, .7)
        return dict(col=np.clip(col * (1 - lid)[:, None], 0, 1), rough=.05 + .1 * step(.008, .013, r), flesh=0, ao=1)


class Plain:
    """Teeth, tongues, rims, buttons: a picture or one colour."""

    def __init__(self, photo=None, colour=(1, 1, 1), rough=.4, flesh=0.0, shade=1.0):
        self.map, self.colour, self.rough, self.flesh, self.shade = Picture(photo) if photo else None, np.array(colour), rough, flesh, shade

    def __call__(self, c):
        col = (read(c, self.map)[:, :3] if self.map else np.ones((len(c.p), 3))) * self.colour
        return dict(col=np.clip(col * self.shade, 0, 1), rough=self.rough, flesh=self.flesh)


def tube(points, radius, sides=6, closed=False):
    """A bent wire. Returns points, triangles and a layout."""
    p = np.array(points, float)
    n = len(p)
    d = unit(np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else unit(np.gradient(p, axis=0))
    up = np.array([0, 0, 1.]) if np.abs(d[:, 2]).mean() < .8 else np.array([0, 1., 0])
    x = unit(np.cross(d, up))
    y = np.cross(d, x)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    r = np.broadcast_to(radius, n)[:, None, None]
    v = (p[:, None] + (x[:, None] * np.cos(a)[None, :, None] + y[:, None] * np.sin(a)[None, :, None]) * r).reshape(-1, 3)
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([p, p[:1]]), axis=0), axis=1))])
    round_ = 2 * np.pi * float(np.mean(radius)) / sides
    f, uv = [], []
    for i in range(n if closed else n - 1):
        for k in range(sides):
            q = [i * sides + k, i * sides + (k + 1) % sides, ((i + 1) % n) * sides + (k + 1) % sides, ((i + 1) % n) * sides + k]
            t = [(k * round_, along[i]), ((k + 1) * round_, along[i]), ((k + 1) * round_, along[i + 1]), (k * round_, along[i + 1])]
            f += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
            uv += [[t[0], t[1], t[2]], [t[0], t[2], t[3]]]
    return v, np.array(f), np.array(uv)


def glasses(h, rig, kind="round", colour=(.08, .08, .09), wire=.00075, head=None):
    parts = []
    e = [h.joint("eye." + n, True) for n in "LR"]
    front = max(a[1] for a in e) + .031
    ear = head.ear
    for a, s in zip(e, (-1, 1)):
        t = np.linspace(0, 2 * np.pi, 28, endpoint=False)
        if kind == "round":
            x, z = .0225 * np.cos(t), .0215 * np.sin(t)
        else:
            k = 4
            x, z = .0240 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / k), .0158 * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / k)
        cx = a[0] + s * .001
        ring = np.stack([cx + x, front - .9 * np.maximum(np.abs(cx + x) - .012, 0) ** 1.6, a[2] - .004 + z], 1)
        parts.append(tube(ring, wire, 6, True))
        hinge = np.array([cx + s * (.0225 if kind == "round" else .0240), 0, a[2] + (.002 if kind == "round" else .008)])
        hinge[1] = front - .9 * max(abs(hinge[0]) - .012, 0) ** 1.6
        end = np.array([s * (abs(ear[0]) + .001), ear[1] + .004, ear[2] + .021])
        parts.append(tube([hinge, hinge + (s * .004, -.004, .001), (hinge + end) / 2 + (s * .004, 0, .001), end, end + (0, -.022, -.018)], wire * 1.15))
        parts.append(tube([[s * .0085, front - .004, a[2] - .008], [s * .0075, front - .009, a[2] - .014]], .0018))
    b = (e[0] + e[1]) / 2
    k = abs(e[0][0]) - (.0225 if kind == "round" else .0240) + .001
    parts.append(tube([[-k, front, b[2] + .001], [0, front + .002, b[2] + .005], [k, front, b[2] + .001]], wire * 1.1))
    first = np.cumsum([0] + [len(v) for v, *_ in parts])
    v, f = np.concatenate([v for v, *_ in parts]), np.concatenate([t + a for (_, t, _), a in zip(parts, first)])
    return Piece(v, f, rig.one("Head", len(v)), Plain(None, colour, .25), np.concatenate([u for *_, u in parts]), None, "body", .8)


class Wardrobe:
    """Where the downloads are."""

    def __init__(self, root):
        self.root = root

    def find(self, kind, name, ext="*.mhclo"):
        for pattern in ("system/%s/%s/", "*/%s/%s/", "*/%s/*%s*/"):
            hits = sorted(glob.glob(os.path.join(self.root, pattern % (kind, name), ext)))
            if hits:
                return hits[0]
        raise IOError("no %s %s" % (kind, name))

    def skin(self, name):
        return self.find("skins", name, "*iffuse*.png") if glob.glob(os.path.join(self.root, "*/skins/%s/*iffuse*.png" % name)) else self.find("skins", name, "*.png")

    def eye(self, colour="brown"):
        return os.path.join(self.root, "system/eyes/materials/%s_eye.png" % colour)


def beneath(v, n, w, g):
    """Which of these points lie under a garment, well away from its edges. They are never seen and would only poke through."""
    gf, _ = triangles(g["f"], g["ft"])
    p = g["verts"]
    used = np.unique(gf)
    pts, pw = np.concatenate([p[used], p[gf].mean(1)]), np.concatenate([g["w"][used], g["w"][gf].mean(1)])
    d, i = cKDTree(pts).query(v)
    outside = np.einsum("ni,ni->n", pts[i] - v, n)
    same = np.einsum("ni,ni->n", pw[i], w) > .08              # a hand beside a trouser leg isn't in it
    e = np.sort(np.concatenate([gf[:, [0, 1]], gf[:, [1, 2]], gf[:, [2, 0]]]), 1)
    e, times = np.unique(e, axis=0, return_counts=True)
    rim = np.unique(e[times == 1])
    hem = cKDTree(p[rim]).query(v)[0] if len(rim) else 9.0
    return (d < .030) & (outside > -.014) & same & (hem > .035)


def covered(h, g):
    """Skin with this garment lying on it."""
    f, _ = triangles(*h.faces())
    used = np.unique(f)
    out = np.zeros(len(h.verts), bool)
    neck = h.lib.w[used][:, [i for i, b in enumerate(h.lib.order) if b.startswith(("neck", "head"))]].sum(1)
    out[used] = beneath(h.verts[used], normals(h.verts, f)[used], h.lib.w[used], g) & (neck < .3)
    return out


def tuck(under, g):
    """Takes away what one garment hides of another."""
    f, _ = triangles(under["f"], under["ft"])
    gone = beneath(under["verts"], normals(under["verts"], f), under["w"], g)
    keep = ~gone[under["f"]].all(1)
    under["f"], under["ft"] = under["f"][keep], under["ft"][keep]


def over(g, under, gap=.004):
    """Lifts a garment clear of the one beneath it."""
    f, _ = triangles(under["f"], under["ft"])
    n = normals(under["verts"], f)
    pts, nrm = np.concatenate([under["verts"], under["verts"][f].mean(1)]), np.concatenate([n, unit(n[f].mean(1))])
    w = np.concatenate([under["w"], under["w"][f].mean(1)])
    mine = np.unique(g["f"])
    v = g["verts"]
    d, i = cKDTree(pts).query(v[mine])
    high = np.einsum("ni,ni->n", v[mine] - pts[i], nrm[i])
    push = np.where((d < .035) & (np.einsum("ni,ni->n", w[i], g["w"][mine]) > .08), np.maximum(gap - high, 0), 0)
    move = np.zeros_like(v)
    move[mine] = nrm[i] * push[:, None]
    e = np.concatenate([g["f"][:, [k, (k + 1) % 4]] for k in range(4)])
    e = e[e[:, 0] != e[:, 1]]
    for _ in range(3):
        total, count = np.zeros_like(v), np.zeros(len(v))
        for a, b in ((0, 1), (1, 0)):
            np.add.at(total, e[:, a], move[e[:, b]])
            np.add.at(count, e[:, a], 1)
        soft = total / np.maximum(count, 1)[:, None]
        move = np.where(np.linalg.norm(soft, axis=1, keepdims=True) > np.linalg.norm(move, axis=1, keepdims=True), soft, move)
    g["verts"] = v + move


def person(w, lib, shape, skin, clothes, hair, face={}, extras=None, eye={}, stance=1.0, curl=16, long_arms=False, blink=True, seed=1, more={}, lash=True, only=None, colours=None):
    """Everything a customer is made of. Returns the rig, the pieces and the figure. only: where hair can be seen."""
    h = Human(lib, targets=face, **shape)
    scales, usual = {}, None
    if long_arms:
        # The skin its clothes cover is worked out on the usual body, so that both share a layout.
        usual = Human(lib, targets=face, **shape).stand(curl=curl, stance=stance, more=more)
        scales = {"lowerarm01.L": 1.95, "lowerarm02.L": 1.75, "lowerarm01.R": 1.95, "lowerarm02.R": 1.75}
    h.stand(curl=curl, stance=stance, more=more, scales=scales)
    if blink:
        h.shape("Blink", {"expression/units/asian/eye-#-closure": 1.0})
    rig = human_rig(h, long_arms)
    pieces, hide, garments = [], np.zeros(len(h.verts), bool), []
    for path, kw in clothes:
        kw = dict(kw)
        hat = "on" in kw
        g = h.wear(path)
        keep, bare = kw.pop("keep", None), kw.pop("bare", False)
        if not bare:
            hide[g["hidden"]] = True
        waist = h.joint("upperleg01.L", True)[2] + .12
        if keep in ("below", "above"):                    # one half of a suit that comes as a whole
            half, keep = keep, None
            f, _ = triangles(g["f"], g["ft"])
            label = parts_of(f, len(g["verts"]))
            high = np.full(label.max() + 1, -9.0)
            np.maximum.at(high, label, g["verts"][:, 2])
            on = high[label] > waist + .06 if half == "above" else high[label] <= waist + .06
            on = on[g["f"]].all(1)
            g["f"], g["ft"] = g["f"][on], g["ft"][on]
        u = g
        if usual:
            u = dict(usual.wear(path), f=g["f"], ft=g["ft"], w=g["w"])
        for under, *_, plain in garments:
            if not hat:
                over(g, under)
                if usual:
                    over(u, plain)
                    tuck(plain, u)
                    under["f"], under["ft"] = plain["f"], plain["ft"]
                else:
                    tuck(under, g)
        if not hat:
            for figure, it in {id(g): (h, g), id(u): (usual or h, u)}.values():
                over(it, dict(verts=figure.verts, f=figure.faces()[0], ft=figure.faces()[1], w=lib.w), .0025)
        bone = kw.pop("on", None)
        tint = slots(g, waist if bone is None else 99, kw.pop("top", 1), kw.pop("bottom", 1))
        if bone:                                           # hats don't bend with the neck
            g["w"] = np.zeros_like(g["w"])
            g["w"][:, lib.order.index("head")] = 1
        hide |= covered(usual or h, u)
        garments.append((g, keep, tint, kw, hat, u))
    scalp = hairdo.Head(h, [(g["verts"], normals(g["verts"], triangles(g["f"], g["ft"])[0])) for g, *_, hat, _ in garments if not hat], [g["verts"][np.unique(g["f"])] for g, *_, hat, _ in garments if hat])
    if only:
        scalp.only = lambda p: only(scalp, p)
    s = Skin(h, scalp=scalp if hair else None, seed=seed, **skin)
    face_z = s.mouth[2] - .085
    room = lambda p: np.where(p[:, 2] > face_z, np.where(p[:, 1] > scalp.centre[1] + .01, 3.1, 1.7), 1.25)
    pieces.append(s.piece(rig, lambda f: ~hide[f].all(1), room))
    for g, keep, tint, kw, *_ in garments:
        size = kw.pop("room", 1.0)
        pieces.append(worn(h, rig, g, Cloth(g, **kw), keep, room=size, tint=tint))
    pieces.append(worn(h, rig, w.find("eyes", "low-poly"), Eye(w.eye(), h, **eye), room=2.6, tint=(0, 0, 0, 1)))
    pieces.append(worn(h, rig, w.find("teeth", "teeth_base"), Plain(w.find("teeth", "teeth_base", "*.png"), (.95, .9, .82), .25, .4), room=.8, keep=lambda p: p[:, 1] > s.mouth[1] - .034))
    pieces.append(worn(h, rig, w.find("tongue", "tongue01"), Plain(w.find("tongue", "tongue01", "*.png"), (.9, .8, .8), .3, .7), room=.6))
    if lash:
        pieces.append(hairdo.shorter(hairdo.small(worn(h, rig, w.find("eyelashes", "eyelashes02"), None), 0), h, .72 if shape["gender"] == "female" else .40))
    for p in pieces:
        if p.surface == "hair":
            p.tint[:] = (.35, 0, 0, 0)
    if hair:
        pieces.append(hair(scalp, rig, np.random.default_rng(seed * 7 + 1)))
    if extras:
        pieces += extras(h, rig, scalp, s)
    return rig, pieces, h

