"""Paints the textures: finds the spot on the body behind every texel and asks the piece what is there."""
import cv2
import numpy as np
from scipy.ndimage import distance_transform_edt, map_coordinates

to_linear = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
to_srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def raster(uv, w, h):
    """uv: triangles x 3 x 2 with the origin at the bottom left. Returns texel index, triangle and barycentrics."""
    p = np.stack([uv[..., 0] * w, (1 - uv[..., 1]) * h], -1) - .5
    lo = np.floor(p.min(1)).astype(int)
    size = np.ceil(p.max(1)).astype(int) - lo + 1
    span = size.max(1)
    a, b, c = p[:, 0], p[:, 1], p[:, 2]
    area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    out = []
    steps = [4, 8, 16, 32, 64, 128, 256, 512, 1024, 4096]
    for k, s in enumerate(steps):
        pick = np.nonzero((span <= s) & (span > (steps[k - 1] if k else 0)) & (np.abs(area) > 1e-9))[0]
        if not len(pick):
            continue
        gy, gx = np.mgrid[0:s, 0:s]
        gx, gy = gx.ravel(), gy.ravel()
        chunk = max(1, 4_000_000 // (s * s))
        for i in range(0, len(pick), chunk):
            t = pick[i:i + chunk]
            x, y = lo[t, 0, None] + gx, lo[t, 1, None] + gy
            A, B, C, D = a[t], b[t], c[t], area[t, None]
            u = ((B[:, 0, None] - x) * (C[:, 1, None] - y) - (C[:, 0, None] - x) * (B[:, 1, None] - y)) / D
            v = ((C[:, 0, None] - x) * (A[:, 1, None] - y) - (A[:, 0, None] - x) * (C[:, 1, None] - y)) / D
            r = 1 - u - v
            e = -1e-6
            ok = (u >= e) & (v >= e) & (r >= e) & (x >= 0) & (y >= 0) & (x < w) & (y < h)
            row, _ = np.nonzero(ok)
            out.append((y[ok] * w + x[ok], t[row], np.stack([u[ok], v[ok], r[ok]], 1)))
    pix, tri, bary = (np.concatenate(z) for z in zip(*out))
    _, first = np.unique(pix, return_index=True)
    return pix[first], tri[first], bary[first]


class Picture:
    """A texture to read from, shrunk to about the size it will be read at."""

    def __init__(self, image, raw=False):
        if isinstance(image, str):
            image = cv2.imdecode(np.fromfile(image, np.uint8), cv2.IMREAD_UNCHANGED)
            if image is None:
                raise IOError("cannot read picture")
            if image.dtype == np.uint16:
                image = (image / 257).astype(np.uint8)
            if image.ndim == 2:
                image = cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
            image = image[..., [2, 1, 0, 3]] if image.shape[2] == 4 else image[..., ::-1]
        self.full = image if raw else image.astype(np.float32) / (255 if image.dtype == np.uint8 else 1)
        self.sizes = {}

    def at(self, uv, density=None):
        """uv with the origin at the bottom left, wrapped. density: texels of this picture per texel of ours."""
        if density is None:
            return self._read(self.full, uv)
        level = np.round(np.log2(np.maximum(np.broadcast_to(density, len(uv)), 1)) * 2).clip(0, 12).astype(int)
        out = np.empty((len(uv), self.full.shape[2]), np.float32)
        for k in np.unique(level):
            if k not in self.sizes:
                f = 2 ** (-k / 2)
                self.sizes[k] = self.full if k == 0 else cv2.resize(self.full, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
            on = level == k
            out[on] = self._read(self.sizes[k], uv[on])
        return out

    def _read(self, im, uv, limit=True):
        h, w = im.shape[:2]
        x = (uv[:, 0] % 1) * w - .5
        y = ((1 - uv[:, 1]) % 1) * h - .5
        side = 512                          # remap wants a flat map, not a long one
        out = np.empty((len(x), im.shape[2]), np.float32)
        for i in range(0, len(x), side * side):
            a, b = x[i:i + side * side].astype(np.float32), y[i:i + side * side].astype(np.float32)
            n = len(a)
            rows = -(-n // side)
            a, b = (np.pad(q, (0, rows * side - n)).reshape(rows, side) for q in (a, b))
            out[i:i + n] = cv2.remap(im, a, b, cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP).reshape(-1, im.shape[2])[:n]
        return np.clip(out, 0, 1, out) if limit else out


def spread(filled, *images):
    """Carries colours out over the empty texels, so that seams don't show."""
    if filled.all():
        return images
    at = distance_transform_edt(~filled, return_distances=False, return_indices=True)
    return [im[at[0], at[1]] for im in images]


def save(path, image, quality=92):
    image = (np.clip(image, 0, 1) * 255 + .5).astype(np.uint8)
    image = image[..., [2, 1, 0, 3]] if image.shape[2] == 4 else image[..., ::-1]
    ext = path[path.rindex("."):]
    ok, data = cv2.imencode(ext, image, [cv2.IMWRITE_WEBP_QUALITY, quality] if ext == ".webp" else [cv2.IMWRITE_JPEG_QUALITY, quality] if ext == ".jpg" else [])
    assert ok
    data.tofile(path)
    return len(data)


# ---------------------------------------------------------------- noise

_volume = np.random.default_rng(77).random((64, 64, 64)).astype(np.float32)


def noise(p, scale, seed=0):
    """Smooth value noise, 0 to 1. scale: cells per metre, one number or three."""
    q = (np.asarray(p) * scale + np.array([.37, .71, .13]) * (seed * 7.3 + 1)).astype(np.float32)
    i = np.floor(q)
    f = q - i
    q = i + f * f * (3 - 2 * f)
    return map_coordinates(_volume, q.T, order=1, mode="grid-wrap", prefilter=False)


def layers(p, scale, seed=0, n=4, fade=.5):
    out, k, total = 0, 1.0, 0
    for o in range(n):
        out = out + noise(p, np.asarray(scale, float) * 2.03 ** o, seed + o * 17) * k
        total += k
        k *= fade
    return out / total


def ridges(p, scale, seed=0, width=.06):
    """Thin winding lines: veins, creases, cracks. 1 on the line, 0 away from it."""
    v = np.abs(noise(p, scale, seed) * .65 + noise(p, np.asarray(scale, float) * 2.1, seed + 5) * .35 - .5)
    return np.clip(1 - v / width, 0, 1)


def _tile_points(n, size, seed, even=.8):
    """Scattered points that wrap round, and how far every texel is from the nearest two."""
    from scipy.spatial import cKDTree
    k = int(np.sqrt(n))
    rng = np.random.default_rng(seed)
    g = (np.stack(np.meshgrid(np.arange(k), np.arange(k)), -1).reshape(-1, 2) + .5 + rng.uniform(-.5, .5, (k * k, 2)) * even) / k
    y, x = np.mgrid[0:size, 0:size]
    at = (np.stack([x, y], -1).reshape(-1, 2) + .5) / size
    d, i = cKDTree(g % 1, boxsize=1).query(at, k=2)
    return (d[:, 0] * k).reshape(size, size), (d[:, 1] * k).reshape(size, size), i[:, 0].reshape(size, size)


def _soft(size, cells, seed, n=4):
    """Layered noise that wraps round."""
    out, k, total = np.zeros((size, size), np.float32), 1.0, 0
    rng = np.random.default_rng(seed)
    for o in range(n):
        c = cells * 2 ** o
        if c > size // 2:
            break
        g = np.pad(rng.random((c, c)).astype(np.float32), 3, mode="wrap")
        big = cv2.resize(g, None, fx=size / c, fy=size / c, interpolation=cv2.INTER_CUBIC)
        a = int(3 * size / c)
        out += big[a:a + size, a:a + size] * k
        total += k
        k *= .5
    return np.clip(out / total, 0, 1)


_tiles = {}


def tile(kind):
    """A seamless patch of surface: height in its own units, and its two slopes, 1024 texels wide."""
    if kind in _tiles:
        return _tiles[kind]
    s = 1024
    y, x = (np.mgrid[0:s, 0:s] + .5) / s
    if kind == "pores":            # 60 across
        a, b, _ = _tile_points(3600, s, 1)
        h = -np.clip(1 - a / .34, 0, 1) ** 1.5 * 1.0 + .30 * np.clip((b - a) / .5, 0, 1) + .25 * _soft(s, 128, 2, 3)
    elif kind == "hide":           # creased old skin, 40 across
        a, b, i = _tile_points(1600, s, 3)
        h = np.clip((b - a) / .22, 0, 1) * .8 + .5 * _soft(s, 64, 4) + .25 * _soft(s, 16, 6)
    elif kind == "wrinkles":       # fine folds running along v
        w = _soft(s, 8, 7) * 3.0 + _soft(s, 32, 8) * .5
        h = .5 + .5 * np.sin((x * 46 + w) * 2 * np.pi)
        h = h ** .6 * (.5 + .5 * _soft(s, 12, 9))
    elif kind == "weave":          # 128 threads each way
        t = 128
        over = (np.floor(x * t) + np.floor(y * t)) % 2
        a, b = np.abs(np.sin(x * t * np.pi)), np.abs(np.sin(y * t * np.pi))
        h = np.where(over > 0, a * (.6 + .4 * b), b * (.6 + .4 * a)) + .25 * _soft(s, 64, 10)
    elif kind == "knit":           # 48 stitches across
        t = 48
        u, v = (x * t) % 1, (y * t * .8) % 1
        lean = np.abs((u - .5) * 2)
        h = np.clip(1 - np.abs(((v + lean * .55) % 1) - .5) * 2.1, 0, 1) ** .7 * np.clip(1.15 - np.abs(lean - .5) * 1.7, 0, 1)
    elif kind == "strands":        # hair running along v
        h = np.repeat(np.random.default_rng(11).random(s)[None], s, 0).astype(np.float32)
        h = cv2.GaussianBlur(np.tile(h, (1, 3)), (0, 0), 1.6)[:, s:2 * s]
        h = cv2.remap(h, ((x + .012 * np.sin(y * 2 * np.pi)) * s % s).astype(np.float32), (y * s).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        h = (h - h.min()) / np.ptp(h)
    elif kind == "crinkle":        # stretch film, foil, wrung paper
        a, b, i = _tile_points(144, s, 12, 1.0)
        lean = np.random.default_rng(13).normal(0, 1, (400, 2))[i]
        h = np.clip((b - a) / .1, 0, 1) * .15 + np.abs(np.sin((x * lean[..., 0] + y * lean[..., 1]) * 9 + i)) * .5 + .5 * _soft(s, 24, 14)
        h = cv2.GaussianBlur(np.tile(h, (3, 3)).astype(np.float32), (0, 0), 2.0)[s:2 * s, s:2 * s]
    elif kind == "gore":           # raw, stringy, wet
        w = _soft(s, 6, 15) * 2.2
        h = np.abs(np.sin((x * 22 + w + _soft(s, 20, 16)) * np.pi)) * .7 + .8 * _soft(s, 40, 17)
    else:                          # plain unevenness
        h = _soft(s, 32, 18)
    h = h.astype(np.float32)
    gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * s / 2, (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * s / 2
    _tiles[kind] = np.dstack([h, gx, gy])
    return _tiles[kind]


_small = {}
texel = None                       # metres each texel being painted covers, set by whoever paints


def shrunk(kind, level):
    """The same patch averaged over 2^level texels: threads too fine to draw turn into plain cloth, not into stripes."""
    if (kind, level) not in _small:
        s = 1024 >> level
        _small[kind, level] = cv2.resize(tile(kind), (s, s), interpolation=cv2.INTER_AREA) if level else tile(kind)
    return _small[kind, level]


def wrap(p, n, kind, width, depth, turn=None):
    """Lays a tile over a body from three sides. width: metres it covers, depth: metres it is deep (number or array).
    Returns the height, 0 to 1 or so, and the slope to hand to `tilt`."""
    if texel is not None and len(texel) == len(p):
        level = np.clip(np.round(np.log2(np.maximum(texel, 1e-9) * 1024 / width) + .5), 0, 6).astype(int)
        height, slope = np.zeros(len(p), np.float32), np.zeros((len(p), 3), np.float32)
        for k in np.unique(level):
            on = level == k
            height[on], slope[on] = _wrap(p[on], n[on], shrunk(kind, k), width, depth[on] if np.ndim(depth) else depth, turn)
        return height, slope
    return _wrap(p, n, tile(kind), width, depth, turn)


def _wrap(p, n, im, width, depth, turn):
    q = p if turn is None else p @ turn.T
    m = n if turn is None else n @ turn.T
    w = np.abs(m) ** 4
    w /= w.sum(1, keepdims=True)
    height, slope = np.zeros(len(p), np.float32), np.zeros((len(p), 3), np.float32)
    pic = Picture(im, raw=True)
    for axis, (a, b) in enumerate(((1, 2), (0, 2), (0, 1))):
        on = w[:, axis] > .02
        if not on.any():
            continue
        t = pic._read(im, q[on][:, [a, b]] / width + axis * .31, False)
        k = w[on, axis]
        height[on] += t[:, 0] * k
        slope[on, a] += t[:, 1] * k
        slope[on, b] += t[:, 2] * k
    slope *= (np.asarray(depth) / width)[..., None] if np.ndim(depth) else depth / width
    return height, slope if turn is None else slope @ turn


def tilt(n, *slopes):
    """A normal leaning against slopes measured in metres per metre."""
    s = sum(slopes)
    s = s - n * np.einsum("ni,ni->n", s, n)[:, None]
    return unit(n - s)


step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
mix = lambda a, b, t: a + (np.asarray(b) - a) * (t[:, None] if np.ndim(t) else t)
