"""The few garments MakeHuman's wardrobe doesn't have."""
import numpy as np
from bake import layers, mix, noise, step, tilt, unit, wrap
from body import Piece, normals


class Fabric:
    """Plain cloth: a colour, a weave and folds. A tint slot takes its colour in the game."""

    def __init__(self, colour=(.62, .62, .62), kind="knit", width=.10, depth=5e-4, folds=.010, rough=.92, dirt=.15, seed=1, paint=None):
        self.colour, self.kind, self.width, self.depth, self.folds, self.rough, self.dirt, self.seed, self.paint = np.array(colour), kind, width, depth, folds, rough, dirt, seed, paint

    def __call__(self, c):
        p = c.p
        h, a = wrap(p, c.n, self.kind, self.width, self.depth)
        b = wrap(p * (1, 1, .5), c.n, "plain", 1.1, self.folds)[1]
        col = np.tile(self.colour, (len(p), 1)) * (.86 + .22 * h)[:, None] * (1 + (layers(p, 30, self.seed) - .5) * .14)[:, None]
        if self.paint:
            col = self.paint(c, col)
        col = col * (1 - self.dirt * (layers(p, 12, self.seed + 4) - .35).clip(0, 1))[:, None]
        return dict(col=np.clip(col, 0, 1), rough=self.rough, flesh=0, nrm=tilt(c.n, a, b), ao=1)


def sheet(grid, closed=False, thick=0.0, out=None):
    """Points in rows and columns as triangles with a layout. thick adds a lining and joins it at the edges; out is a
    point (or one per row) the surface should face away from."""
    g = np.asarray(grid, float)
    n, m = g.shape[:2]
    i = np.arange(n * m).reshape(n, m)
    wide = np.concatenate([g, g[:, :1]], 1) if closed else g
    across = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(wide, axis=1), axis=-1).mean(0))])
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(g, axis=0), axis=-1).mean(1))])
    place = np.stack(np.meshgrid(across, along), -1)
    ring = np.concatenate([i, i[:, :1]], 1) if closed else i
    quad = lambda x: np.stack([x[:-1, :-1], x[:-1, 1:], x[1:, 1:], x[1:, :-1]], 2).reshape((-1, 4) + x.shape[2:])
    q, t = quad(ring), quad(place)
    f, uv = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]), np.concatenate([t[:, [0, 1, 2]], t[:, [0, 2, 3]]])
    v = g.reshape(-1, 3)
    if out is not None:
        o = np.asarray(out, float)
        o = np.repeat(o, m, 0) if o.ndim == 2 else o
        if np.einsum("ni,ni->n", normals(v, f), v - o).mean() < 0:
            f, uv = f[:, ::-1], uv[:, ::-1]
    if not thick:
        return v, f, uv
    inner, k = v - normals(v, f) * thick, n * m
    edges = {(int(p[j]), int(p[(j + 1) % 3])): tuple(u[[j, (j + 1) % 3]].tolist()) for p, u in zip(f, uv) for j in range(3)}
    side, strip = [], []
    far = across[-1] + .02
    for (s, t), (us, ut) in edges.items():
        if (t, s) in edges:
            continue
        long = np.linalg.norm(np.subtract(us, ut))
        side += [[t, s, s + k], [t, s + k, t + k]]
        at = len(side) * .001
        strip += [[(far + thick, at), (far + thick, at + long), (far, at + long)], [(far + thick, at), (far, at + long), (far, at)]]
        far += thick * 1.5
    return np.concatenate([v, inner]), np.concatenate([f, f[:, ::-1] + k, np.array(side, int).reshape(-1, 3)]), np.concatenate([uv, uv[:, ::-1] + (0, along[-1] + .02), np.array(strip, float).reshape(-1, 3, 2)])


def weights(rig, z, low, high, a="Chest", b="Head"):
    """Hangs on one bone below and another above."""
    k = step(low, high, z)
    w = np.zeros((len(z), len(rig.names)))
    w[:, rig.names.index(a)], w[:, rig.names.index(b)] = 1 - k, k
    return w


def hood_up(h, rig, head, shade, seed=1):
    """A sweatshirt's hood, pulled up over the hair."""
    chin = h.joint("jaw:tail", True) if "jaw" in h.lib.bones else head.eyes - (0, 0, head.high)
    pit = np.array([0, head.neck[1] + .022, head.eyes[2] - head.high * 1.62])
    rows, cols = 40, 52
    a = np.radians(np.linspace(60, 200, rows))                     # tips back from the face to the nape
    b = np.radians(np.linspace(-90, 90, cols))
    A, B = np.meshgrid(a, b, indexing="ij")
    d = np.stack([np.sin(B), np.cos(B) * np.cos(A), np.cos(B) * np.sin(A)], -1)
    skin = np.unique(head.f)
    of = [i for i, b in enumerate(h.lib.order) if b.startswith(("head", "neck"))]
    skull = h.verts[skin[h.lib.w[skin][:, of].sum(1) > .6]]
    q = skull - pit
    far = np.linalg.norm(q, axis=1)
    seen = d.reshape(-1, 3) @ (q / far[:, None]).T > np.cos(.16)
    r = np.where(seen, far, .062).max(1).reshape(A.shape)
    for _ in range(12):
        g = np.pad(r, 1, mode="edge")
        r = np.maximum(r, (g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]) / 4)
    g = np.pad(r, 1, mode="edge")
    r = (g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:] + 4 * r) / 8
    r += .027 + .012 * np.sin(np.clip((A - a[0]) / (a[-1] - a[0]), 0, 1) * np.pi)
    v = pit + d * r[..., None]
    # Soft folds, deeper where the cloth gathers at the neck.
    low = step(.12, .0, v[..., 2] - pit[2])
    fold = (layers(v.reshape(-1, 3) * (1, 1, .45), 15, seed, 3).reshape(r.shape) - .5) * (.022 + .035 * low)
    r = r + fold
    r[0] += .004
    v = pit + d * r[..., None]
    v[0, :, 1] += .012                                              # the hem leans forward over the brow
    v[..., 2] = np.maximum(v[..., 2], pit[2] - .02 - .02 * np.cos(B))
    v, f, uv = sheet(v, thick=.006, out=v.reshape(-1, 3).mean(0))
    return [Piece(v, f, weights(rig, v[:, 2], pit[2], pit[2] + .09), shade, uv, None, "body", .8, (1, 0, 0, 0))]


def hood_down(h, rig, head, shade, seed=2):
    """The same hood lying on the back."""
    n, m = 40, 14
    t = np.linspace(-1, 1, n)
    a = t * np.radians(136)
    base = head.eyes[2] - head.high * 1.72
    back = .5 + .5 * np.cos(a)
    p = np.stack([np.sin(a) * (.078 + .012 * back), head.neck[1] - .006 - np.cos(a) * (.070 + .022 * back), base + .012 - .052 * (1 - back) ** 1.3 - .012 * back ** 3], 1)
    out = unit(np.stack([np.sin(a), -np.cos(a) * 1.15, np.zeros(n)], 1))
    tall, deep = .015 + .034 * back ** 2.2, .013 + .030 * back ** 1.8
    s = np.linspace(0, 2 * np.pi, m, endpoint=False)
    g = np.empty((n, m, 3))
    for j, x in enumerate(s):
        # A flattened roll whose outside droops down the back
        g[:, j] = p + out * (np.cos(x) * deep + deep * .5)[:, None] + np.array([0, 0, 1.]) * (np.sin(x) * tall - .5 * tall * (np.cos(x) > 0) * np.cos(x) - .018 * back ** 2)[:, None]
    g += ((layers(g.reshape(-1, 3), 26, seed, 3) - .5) * .02).reshape(n, m, 1) * (g - p[:, None]) / np.maximum(np.linalg.norm(g - p[:, None], axis=-1, keepdims=True), 1e-6)
    # The ends taper off into the collar.
    k = step(0, .34, 1 - np.abs(t))[:, None, None] * .97 + .03
    g = p[:, None] - out[:, None] * (1 - k) * .016 + (g - p[:, None]) * k
    v, f, uv = sheet(g, closed=True, out=p)
    cords = []
    from people import tube
    for x in (-1, 1):
        top = np.array([x * .030, head.neck[1] + .072, base - .036])
        path = [top + (x * .002 * i, .012 * min(i, 3) + .002 * i, -.022 * i) for i in range(8)]
        path = [head_out(head, np.array(q), .006) for q in path]
        cords.append(tube(path, .0022, 5))
    parts = [Piece(v, f, rig.one("Chest", len(v)), shade, uv, None, "body", .8, (1, 0, 0, 0))]
    for cv, cf, cu in cords:
        parts.append(Piece(cv, cf, rig.one("Chest", len(cv)), Fabric((.86, .85, .82), "knit", .03, 2e-4, 0), cu, None, "body", .7))
    return parts


def head_out(head, p, gap):
    return head.outside(p[None], gap)[0][0]
