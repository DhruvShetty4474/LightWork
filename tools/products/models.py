"""Models every product for real, wrapped in its own packaging. Runs inside Blender after kit.py and products.py."""


def wrap(cell):
    cx, cy = cell % 8, cell // 8
    at = lambda px, py: ((cx * 256 + px) / 2048, 1 - (cy * 256 + py) / 2048)
    def label(u, v): return at(2 + 188 * u, 254 - 252 * v)
    def back(u, v): return at(194 + 60 * u, 126 - 124 * v)
    def flat(i): return at(208 + i % 2 * 32, 160 + i // 2 * 64)
    return label, back, flat


def pack_box(b, w, h, d, label, back, flat, bev=.003, top=0):
    q = lambda f: [f(0, 0), f(1, 0), f(1, 1), f(0, 1)]
    b.box((0, h / 2, 0), (w, h, d), "products", bev, uv={"+z": q(label), "-z": q(label), "+x": q(back), "-x": q(back),
          "+y": [flat(top)] * 4, "-y": [flat(2)] * 4, "edge": [flat(1)]})


def turned(b, prof, label, flat, n=12, zones=None):
    """zones[i] is 'L' for the label band, else the number of a plain colour."""
    lo = min(prof[i][1] for i, z in enumerate(zones) if z == "L") if "L" in zones else 0
    hi = max(prof[i + 1][1] for i, z in enumerate(zones) if z == "L") if "L" in zones else 1
    def uv(i, k, top):
        if zones[i] != "L": return flat(zones[i])
        # Printed twice round, so either side faces the aisle.
        t = (k / n * 2 + .5) % 1.0
        return label(t if not (t == 0 and False) else 1, (prof[top][1] - lo) / (hi - lo))
    for i in range(len(prof) - 1):
        for k in range(n):
            q = [(prof[i], i, k), (prof[i], i, k + 1), (prof[i + 1], i + 1, k + 1), (prof[i + 1], i + 1, k)]
            if prof[i + 1][0] < 1e-5: q.pop(3)
            elif prof[i][0] < 1e-5: q.pop(1)
            pts = [(r * math.sin((kk - .5) * math.tau / n), y, r * math.cos((kk - .5) * math.tau / n)) for (r, y), _, kk in q]
            if zones[i] == "L":
                base = (k * 2 + n // 2) % n
                us = [label((base + 2 * (kk - k)) / n, (prof[t][1] - lo) / (hi - lo)) for _, t, kk in q]
            else:
                us = [flat(zones[i])] * len(q)
            b.face(pts, "products", us, True)


def pillow(b, w, h, d, label, flat, crimp=.06, nx=5, ny=6):
    """A sealed bag: fat in the middle, pinched and crimped at both ends."""
    def at(i, j, s):
        u, v = i / nx, j / ny
        e = min(v, 1 - v)
        fat = 0 if e < 1e-6 else (.12 if e < .2 else 1) * math.sin(math.pi * min(max(v, .05), .95)) ** .5
        z = d / 2 * fat * math.sin(math.pi * u) ** .55 if 0 < i < nx else 0
        z += s * .004 * (1 if e < 1e-6 else 0)
        wob = 1 - .05 * (0 if e < 1e-6 else 1) - .02 * math.sin(v * 9)
        return ((u - .5) * w * wob, v * h, s * (z + .0015))
    for s in (1, -1):
        for i in range(nx):
            for j in range(ny):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                p = [at(a, c, s) for a, c in q]
                uv = [label(a / nx if s > 0 else 1 - a / nx, c / ny) for a, c in q]
                b.face(p if s > 0 else p[::-1], "products", uv if s > 0 else uv[::-1], True)
    for j in range(ny):
        for i, sg in ((0, -1), (nx, 1)):
            q = [at(i, j, 1), at(i, j, -1), at(i, j + 1, -1), at(i, j + 1, 1)]
            b.face(q if sg > 0 else q[::-1], "products", [flat(1)] * 4)


def build_product(p, collection):
    b = Build(p["id"])
    w, h, d = p["size"]
    label, back, flat = wrap(p["cell"])
    s, r = p["shape"], w / 2
    P = "products"
    def cyl(p0, p1, rad, c, n=8, r1=None): b.cyl(p0, p1, rad, P, n, r1, uv=flat(c))
    def block(c, size, col, bev=.003):
        b.box(c, size, P, bev, uv={k: [flat(col)] * 4 for k in ("+x", "-x", "+y", "-y", "+z", "-z")} | {"edge": [flat(col)]})
    if s == "box": pack_box(b, w, h, d, label, back, flat)
    elif s == "bag": pillow(b, w, h, d, label, flat)
    elif s == "bar": pillow(b, w, h, d, label, flat, nx=4, ny=5)
    elif s in ("can", "slimcan"):
        turned(b, [(r * .74, 0), (r, h * .06), (r, h * .9), (r * .8, h * .97), (r * .8, h), (r * .72, h * .975), (0, h * .975)], label, flat, 12, [3, "L", 3, 3, 3, 3])
        block((0, h * .982, r * .25), (.012, .003, .022), 3, .001)
    elif s in ("bottle", "widebottle"):
        k = .72 if s == "bottle" else .8
        turned(b, [(r * .8, 0), (r, h * .05), (r * .97, h * .22), (r, h * .24), (r, h * .62), (r * .95, h * .66), (r * .6, h * k * 1.12), (r * .4, h * .9), (r * .4, h * .92)], label, flat, 12, [1, 1, 1, "L", 1, 1, 1, 1])
        cyl((0, h * .9, 0), (0, h, 0), r * .46, 0, 10)
    elif s == "carton":
        q = lambda f: [f(0, 0), f(1, 0), f(1, 1), f(0, 1)]
        t = h * .78
        a, c = w / 2, d / 2
        for y, x in ((1, 0),):
            b.face([(-a, 0, c), (a, 0, c), (a, t, c), (-a, t, c)], P, q(label)); b.face([(a, 0, -c), (-a, 0, -c), (-a, t, -c), (a, t, -c)], P, q(label))
            b.face([(a, 0, c), (a, 0, -c), (a, t, -c), (a, t, c)], P, q(back)); b.face([(-a, 0, -c), (-a, 0, c), (-a, t, c), (-a, t, -c)], P, q(back))
            b.face([(-a, t, c), (a, t, c), (a, h * .92, .004), (-a, h * .92, .004)], P, [flat(1)] * 4); b.face([(a, t, -c), (-a, t, -c), (-a, h * .92, -.004), (a, h * .92, -.004)], P, [flat(1)] * 4)
            b.face([(a, t, c), (a, t, -c), (a, h * .92, 0)], P, [flat(3)] * 3); b.face([(-a, t, -c), (-a, t, c), (-a, h * .92, 0)], P, [flat(3)] * 3)
            b.face([(-a, 0, -c), (a, 0, -c), (a, 0, c), (-a, 0, c)], P, [flat(2)] * 4)
        block((0, h * .955, 0), (w, h * .09, .008), 1, .001); cyl((0, h * .84, c * .5), (0, h * .92, c * .95), .014, 0)
    elif s in ("cup", "tub"):
        turned(b, [(0, 0), (r * .76, 0), (r * .96, h * .9), (r, h * .9), (r, h), (r * .9, h), (0, h)], label, flat, 14, [2, "L", 0, 0, 0, 0])
    elif s == "cupstack":
        turned(b, [(0, 0), (r * .8, 0), (r, h * .4), (r * .9, h * .4), (r, h * .55), (r * .9, h * .55), (r, h * .7), (r * .9, h * .7), (r, h * .85), (r * .9, h * .85), (r, h), (0, h)], label, flat, 12, [3, "L", 0, 3, 0, 3, 0, 3, 0, 3, 3])
    elif s == "roll":
        turned(b, [(r * .3, 0), (r, 0), (r, h), (r * .3, h), (r * .3, h * .4)], label, flat, 14, [3, "L", 3, 2])
    elif s == "loaf":
        a, c = d / 2, w / 2
        prof = [(-c, 0), (c, 0), (c, h * .62), (c * 1.1, h * .74), (c * .8, h * .96), (0, h), (-c * .8, h * .96), (-c * 1.1, h * .74), (-c, h * .62)]
        for i, ((x0, y0), (x1, y1)) in enumerate(zip(prof, prof[1:] + prof[:1])):
            f = [(x0, y0, -a * .8), (x0, y0, a * .8), (x1, y1, a * .8), (x1, y1, -a * .8)][::-1]
            f = [(x0, y0, a * .8), (x0, y0, -a * .8), (x1, y1, -a * .8), (x1, y1, a * .8)]
            side = i in (1, 8)
            b.face(f, P, ([label(0, 0), label(1, 0), label(1, 1), label(0, 1)] if i == 1 else [label(0, 1), label(1, 1), label(1, 0), label(0, 0)][::1]) if side else [flat(1)] * 4, not side)
        b.face([(x, y, a * .8) for x, y in prof], P, [flat(3)] * 9); b.face([(x, y, -a * .8) for x, y in prof][::-1], P, [flat(1)] * 9)
        cyl((0, h * .45, a * .78), (0, h * .5, a * .92), .035, 1, 7, .01); cyl((0, h * .5, a * .92), (0, h * .52, a), .01, 0, 7, .03)
    elif s == "card":
        block((0, h / 2, -d * .3), (w, h, .004), 0, .001)
        q = [label(0, 0), label(1, 0), label(1, 1), label(0, 1)]
        for z, k in ((-d * .3 + .0024, 1), (-d * .3 - .0024, -1)):
            f = [(-k * w / 2, 0, z), (k * w / 2, 0, z), (k * w / 2, h, z), (-k * w / 2, h, z)]
            b.face(f, P, q)
        if p["id"] == "batteries":
            for i in range(4): cyl(((i - 1.5) * .019, h * .1, .004), ((i - 1.5) * .019, h * .42, .004), .0085, i % 2, 8)
        elif p["id"] == "charger":
            block((0, h * .3, .004), (.045, .05, .028), 3); b.pipe([(.0, h * .2, .012), (.035, h * .12, .012), (.03, h * .3, .012)], .003, P, 5)
        elif p["id"] in ("toothbrush", "pens"):
            for i in range(1 if p["id"] == "toothbrush" else 3):
                x = 0 if p["id"] == "toothbrush" else (i - 1) * .017
                cyl((x, h * .08, .004), (x, h * .6, .004), .005, 0, 6); block((x, h * .64, .006), (.011, .024, .012), 3, .001)
        elif p["id"] == "wiper":
            block((0, h * .5, .006), (.012, h * .86, .012), 2, .002); block((0, h * .5, .012), (.03, .03, .012), 1, .002)
        else:
            cyl((0, h * .28, .002), (0, h * .28, .016), .028, 3, 12); cyl((0, h * .08, .008), (0, h * .28, .008), .007, 2, 7)
        for f in range(len(b.faces)):
            if b.faces[f][2] is None: b.faces[f] = (b.faces[f][0], P, [flat(2)] * len(b.faces[f][0]), True)
    elif s == "torch":
        turned(b, [(0, 0), (r * .6, 0), (r * .66, h * .05), (r * .6, h * .1), (r * .6, h * .62), (r, h * .78), (r, h * .97), (r * .86, h), (r * .86, h * .97), (0, h * .92)], label, flat, 12, [0, 0, 0, "L", 1, 0, 0, 3, 3])
        block((0, h * .5, r * .62), (.012, .022, .008), 2)
    elif s == "pump":
        t = h * .72
        turned(b, [(0, 0), (r, 0), (r, t * .86), (r * .5, t), (r * .3, t)], label, flat, 12, [2, "L", 1, 1])
        cyl((0, t, 0), (0, h * .86, 0), r * .34, 0); cyl((0, h * .86, 0), (0, h * .95, 0), .005, 3, 6); block((0, h * .965, .012), (.018, h * .07, .05), 0)
    elif s == "spray":
        t = h * .66
        a, c = w / 2, d / 2
        q = [label(0, 0), label(1, 0), label(1, 1), label(0, 1)]
        b.box((0, t / 2, 0), (w, t, d), P, .014, uv={"+z": q, "-z": q} | {k: [flat(1)] * 4 for k in ("+x", "-x", "+y", "-y")} | {"edge": [flat(1)]})
        cyl((0, t, 0), (0, h * .8, 0), c * .8, 1, 8, c * .45); cyl((0, h * .78, 0), (0, h * .84, 0), c * .55, 0)
        block((.012, h * .92, 0), (.075, h * .1, .028), 0); block((-.032, h * .92, 0), (.016, .02, .02), 3); cyl((-.018, h * .88, 0), (-.03, h * .74, 0), .005, 0, 5)
    elif s in ("jug", "bigjug"):
        t = h * .8
        q = [label(0, 0), label(1, 0), label(1, 1), label(0, 1)]
        b.box((0, t / 2, 0), (w, t, d), P, .016, uv={"+z": q, "-z": q} | {k: [flat(1)] * 4 for k in ("+x", "-x", "+y", "-y")} | {"edge": [flat(1)]})
        cyl((-w * .22, t * .98, 0), (-w * .22, h * .9, 0), d * .3, 1, 8, d * .24); cyl((-w * .22, h * .88, 0), (-w * .22, h, 0), d * .32, 0, 10)
        for a, c in (((.0, t * .97), (.02, h * .93)), ((.02, h * .93), (w * .36, h * .93)), ((w * .36, h * .93), (w * .44, t * .95))): cyl((a[0], a[1], 0), (c[0], c[1], 0), .011, 1, 6)
    elif s == "tin":
        a = {"+y": [label(0, 0), label(1, 0), label(1, 1), label(0, 1)]} | {k: [flat(1)] * 4 for k in ("+x", "-x", "+z", "-z", "-y")} | {"edge": [flat(3)]}
        b.box((0, h / 2, 0), (w, h, d), P, .004, uv=a)
    elif s == "lighter":
        block((0, h * .38, 0), (w, h * .76, d), 1); block((0, h * .84, 0), (w * .9, h * .17, d * .9), 3, .002); cyl((-.006, h * .95, -.004), (-.006, h * .95, .004), .006, 2, 8); block((.007, h * .94, 0), (.01, .006, .01), 0, .001)
    elif s == "book": pack_box(b, w, h, d, label, back, flat, .001, 3)
    elif s == "umbrella":
        turned(b, [(0, 0), (.004, 0), (.006, h * .06), (r * .75, h * .12), (r, h * .5), (r * .55, h * .76), (.008, h * .79), (.008, h * .82)], label, flat, 9, [3, 3, 1, "L", 1, 0, 3])
        cyl((0, h * .8, 0), (0, h * .88, 0), .007, 3, 6)
        hook = [(0, h * .87), (0, h * .96), (.012, h * .99), (.03, h * .99), (.042, h * .955), (.042, h * .92)]
        for a, c in zip(hook, hook[1:]): cyl((a[0], a[1], 0), (c[0], c[1], 0), .009, 2, 7)
    elif s == "wedge":
        a, c = w / 2, d / 2
        tri = [(-a, 0), (a, 0), (-a, h * 1.0)]
        b.face([(x, y, c) for x, y in tri], P, [label(0, 0), label(1, 0), label(0, 1)]); b.face([(x, y, -c) for x, y in tri][::-1], P, [label(0, 1), label(1, 0), label(0, 0)])
        b.face([(-a, 0, -c), (a, 0, -c), (a, 0, c), (-a, 0, c)], P, [flat(3)] * 4); b.face([(-a, 0, -c), (-a, 0, c), (-a, h, c), (-a, h, -c)], P, [back(0, 0), back(1, 0), back(1, 1), back(0, 1)])
        b.face([(a, 0, c), (a, 0, -c), (-a, h, -c), (-a, h, c)], P, [label(0, 0), label(1, 0), label(1, 1), label(0, 1)])
    elif s == "tree":
        out = [(-.008, 0), (.008, 0), (.008, h * .1), (w * .5, h * .12), (w * .26, h * .36), (w * .42, h * .38), (w * .2, h * .6), (w * .32, h * .62), (0, h * .92), (-w * .32, h * .62), (-w * .2, h * .6), (-w * .42, h * .38), (-w * .26, h * .36), (-w * .5, h * .12), (-.008, h * .1)]
        uv = [label(x / w + .5, y / h) for x, y in out]
        c = d / 2
        b.face([(x, y, c) for x, y in out], P, uv); b.face([(x, y, -c) for x, y in out][::-1], P, uv[::-1])
        for (x0, y0), (x1, y1) in zip(out, out[1:] + out[:1]): b.face([(x0, y0, c), (x0, y0, -c), (x1, y1, -c), (x1, y1, c)], P, [flat(1)] * 4)
        cyl((0, h * .9, 0), (0, h, 0), .0015, 3, 4)
    else: raise ValueError(s)
    return b.make(collection)


def build_all(out):
    for name in ("ProductModels",):
        old = bpy.data.collections.get(name)
        if old:
            for ob in list(old.objects): bpy.data.objects.remove(ob)
        else:
            old = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(old)
    obs = [build_product(p, old) for p in load()]
    export(obs, out)
    for i, ob in enumerate(obs): ob.location = (i % 13 * .3, i // 13 * -.5, 0)
    return obs
