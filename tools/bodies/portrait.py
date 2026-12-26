"""The clerk's own face: its shape, and where hair grows on it. Used by tools/blender/clerk.py and uniform.py.

Points are in metres from between the eyes: x right, y forward, z up.
"""
import numpy as np

EYE = .0313                                                        # from the middle to a pupil
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
bump = lambda x, width: np.exp(-(x / width) ** 2)


def shape(p, is_eyeball=False):
    """Moves the skin: a higher, narrower nose, a stronger brow, eyes more open, a leaner jaw."""
    p = p.copy()
    x, y, z = p.T.copy()
    front = smooth(-.03, .0, y)
    bridge = bump(x, .0085) * smooth(-.050, -.020, z) * smooth(.022, .004, z) * front
    p[:, 1] += .0055 * bridge
    nose = smooth(-.060, -.050, z) * smooth(.004, -.012, z) * smooth(.030, .018, np.abs(x)) * front
    p[:, 0] -= x * .05 * nose
    p[:, 1] += .0022 * nose * bump(x, .008)
    p[:, 1] += .0030 * bump(z - .018, .008) * smooth(.060, .040, np.abs(x)) * front
    if not is_eyeball:
        for side in (-1, 1):
            p[:, 2] += z * .30 * bump(x - side * EYE, .013) * bump(z, .010) * front
    lips = smooth(1.5, .8, np.hypot(x / .026, (z + .0790) / .0125)) * front
    p[:, 2] -= (z + .0790) * .20 * lips                            # thinner
    p[:, 1] -= .0014 * lips
    low = smooth(-.045, -.100, z)
    p[:, 0] -= x * .035 * low * front
    p[:, 1] += .0030 * low * bump(x, .022) * front                 # chin
    return p


def beard(p):
    """How thickly the beard grows, 0 to 1."""
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    line = np.interp(x, [.0, .026, .040, .054, .064, .070, .080], [-.098, -.076, -.078, -.060, -.030, .004, .010])
    jaw = -.131 + (.018 - y).clip(0) * .50
    edge = np.interp(z, [-.085, -.060, -.035, .010], [.030, -.012, -.038, -.054])       # how far forward it comes
    grown = smooth(.004, -.008, z - line) * smooth(-.006, .004, z - jaw) * smooth(.004, -.006, y - edge)
    grown = np.maximum(grown, smooth(-.090, -.100, z) * smooth(-.006, .004, z - jaw))
    ear = smooth(-.074, -.066, y - (z + .02).clip(-.05, 0) * .35) * smooth(.0785, .0755, x)
    upper = np.interp(x, [0, .008, .016, .024, .032], [-.0590, -.0565, -.0590, -.0640, -.0730])
    lip = np.interp(x, [0, .003, .010, .020, .027], [-.0700, -.0690, -.0695, -.0745, -.0800])
    moustache = smooth(-.0015, .0005, z - lip) * smooth(.0012, -.0022, z - upper) * smooth(.0325, .0285, x) * (1 - .35 * bump(x, .0025)) * smooth(-.03, -.01, y)
    corner = bump(x - .0290, .0050) * smooth(-.066, -.074, z) * smooth(-.112, -.100, z)
    patch = bump(x, .0065) * smooth(-.0925, -.0955, z) * smooth(-.112, -.104, z)
    mouth = smooth(1.06, .92, np.hypot(x / .0250, (z + .0795) / .0103))
    return np.clip(np.maximum.reduce([grown, moustache, corner * .9, patch * .85]) * (1 - mouth), 0, 1) * ear


def brow(p):
    """The same for the eyebrows: thick, nearly straight and close to the eyes."""
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    middle = np.interp(x, [.010, .022, .038, .055], [.0150, .0180, .0210, .0150])
    half = np.interp(x, [.009, .014, .034, .056], [.0022, .0044, .0043, .0008])
    return smooth(1.25, .65, np.abs(z - middle) / half) * smooth(.0085, .0165, x) * smooth(.0570, .0520, x) * smooth(-.05, -.03, y)


def grow(v, f, w, rng):
    """Strips of real strands: (points, normals, layout, colours, weights, faces). They stand off the skin a little."""
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    face = np.cross(b - a, c - a)
    area = np.linalg.norm(face, axis=1)
    out = [[], [], [], [], [], []]
    count = 0
    for kind, density, number in (("beard", beard, 60000), ("brow", brow, 60000)):
        pick = rng.choice(len(f), number, p=area / area.sum())
        k = rng.random((number, 2))
        k = np.where(k.sum(1, keepdims=True) > 1, 1 - k, k)
        k = np.concatenate([1 - k.sum(1, keepdims=True), k], 1)
        p = np.einsum("nk,nkj->nj", k, v[f[pick]])
        share = density(p)
        on = rng.random(number) < share ** 1.5 * (.42 if kind == "beard" else .75)
        p, n, share = p[on], face[pick][on] / area[pick][on, None], share[on]
        weight = np.einsum("nk,nkj->nj", k[on], w[f[pick][on]])
        side = np.sign(p[:, 0]) * np.clip(np.abs(p[:, 0]) / .006, 0, 1)
        m, zero = len(p), np.zeros(len(p))
        if kind == "beard":
            above = p[:, 2] > -.068
            near = np.abs(p[:, 0]) < .033
            lip = above & near
            go = np.stack([side * np.where(lip, .95, .15), zero + .1, np.where(lip, -.55, -1)], 1) + n * np.where(lip, .16, .42)[:, None] + rng.normal(0, .16, (m, 3))
            long = np.where(lip, .0062, .0045 + .0060 * smooth(-.085, -.115, p[:, 2])) * rng.uniform(.75, 1.2, m)
            wide = rng.uniform(.0018, .0030, m)
        else:
            up = np.interp(np.abs(p[:, 0]), [.010, .018, .036, .055], [1.1, .45, .0, -.45]) - (p[:, 2] - np.interp(np.abs(p[:, 0]), [.010, .022, .038, .055], [.0150, .0180, .0210, .0150])) * 60
            go = np.stack([np.sign(p[:, 0]), zero, up], 1) + n * .10 + rng.normal(0, .10, (m, 3))
            long, wide = rng.uniform(.0050, .0078, m), rng.uniform(.0012, .0020, m)
        go -= n * np.minimum((go * n).sum(1, keepdims=True) - .06, 0)
        go /= np.linalg.norm(go, axis=1, keepdims=True)
        across = np.cross(go, n)
        across /= np.maximum(np.linalg.norm(across, axis=1, keepdims=True), 1e-6)
        column = rng.uniform(.02, .30, m)
        shade = rng.uniform(.38, .62, m)
        for t in (0.0, .5, 1.0):
            q = p - n * .0006 + go * (long * t)[:, None] - n * (long * .16 * t * t)[:, None]
            for s in (-.5, .5):
                out[0].append(q + across * (wide * s * (1 - .35 * t))[:, None])
                out[1].append(n)
                out[2].append(np.stack([column + wide * 7.0 * s, np.full(m, .96 - .94 * t)], 1))
                out[3].append(np.stack([shade * (.75 + .25 * t), zero, zero + 1, zero], 1))
                out[4].append(weight)
        i = np.arange(m) + count
        for r in range(2):
            j = [i + m * (2 * r + o) for o in range(4)]
            out[5] += [np.stack([j[0], j[1], j[3]], 1), np.stack([j[0], j[3], j[2]], 1)]
        count += m * 6
    return [np.concatenate(o) for o in out]
