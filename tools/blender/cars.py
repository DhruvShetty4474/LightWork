"""Bodies, wheels and trim of the cars in tools/cars/shapes.py. Run after kit.py and station.py.

The body is one smooth skin. Windows, lamps, grilles and door gaps are painted on by tools/cars/paint.py.
"""
import car_shapes as shapes  # noqa: F401  (put on the path by the caller)


def hide(b, c, pts, xs, mat, flip):
    """One face of the body. xs are the points' places along the car before the ends were shaped."""
    keep = [i for i in range(len(pts)) if all((Vector(pts[i]) - Vector(pts[j])).length > 2e-5 for j in range(i))]
    if len(keep) < 3: return
    p = [pts[i] for i in keep]; x0 = [xs[i] for i in keep]
    if flip: p, x0 = p[::-1], x0[::-1]
    n = (Vector(p[1]) - Vector(p[0])).cross(Vector(p[2]) - Vector(p[0]))
    if len(p) == 4: n = (Vector(p[2]) - Vector(p[0])).cross(Vector(p[3]) - Vector(p[1]))
    ax, ay, az = abs(n.x), n.y, abs(n.z)
    side = "side" if az >= ax * .8 and az >= abs(ay) * .8 else "top" if ay > ax else ("front" if n.x > 0 else "back")
    uv = []
    for (x, y, z), q in zip(p, x0): u, v = c.pixel(side, q if side in ("side", "top") else x, y, z); uv.append((u / shapes.SIZE, 1 - v / shapes.SIZE))
    b.face(p, mat, uv, True)


def body(b, c):
    mat = "car_" + c.name; rows, xs = [], c.slices()
    for x in xs: rows.append([(x + c.lean(x, y), y, z) for y, z in c.section(x)])
    open_bed = lambda x, k: c.bed and c.bed[0] < x < c.bed[1] and k >= len(rows[0]) - 6
    for A, B, xa, xb in zip(rows, rows[1:], xs, xs[1:]):
        for k in range(len(A) - 1):
            if open_bed((xa + xb) / 2, k): continue
            q, x = [A[k], B[k], B[k + 1], A[k + 1]], [xa, xb, xb, xa]
            hide(b, c, q, x, mat, False); hide(b, c, [(p, y, -z) for p, y, z in q], x, mat, True)
    # Rounded faces at both ends
    for ring, x, out in ((rows[0], xs[0], -1), (rows[-1], xs[-1], 1)):
        mid = (min(p[1] for p in ring) + max(p[1] for p in ring)) / 2; last = ring
        for k in (.86, .6, .3, 0):
            new = [(x + c.lean(x, mid + (p[1] - mid) * k) + out * .035 * (1 - k * k), mid + (p[1] - mid) * k, p[2] * k) for p in ring]
            for i in range(len(ring) - 1):
                q = [last[i], new[i], new[i + 1], last[i + 1]]; hide(b, c, q, [x] * 4, mat, out < 0); hide(b, c, [(p, y, -z) for p, y, z in q], [x] * 4, mat, out > 0)
            for s in (1, -1):
                q = [(last[0][0], last[0][1], s * last[0][2]), (new[0][0], new[0][1], s * new[0][2]), (new[0][0], new[0][1], 0), (last[0][0], last[0][1], 0)]
                hide(b, c, q, [x] * 4, mat, (out > 0) == (s > 0))
            last = new
    # Underneath, and the wells the wheels sit in
    b.box((0, c.floor(0) + .05, 0), (c.L - .5, .08, c.W * .7), "black", 0)
    for wx in c.wheels:
        if abs(wx) > c.h: continue
        for s in (-1, 1):
            z0, z1 = s * (c.plan(wx) - .3), s * (c.plan(wx) * .955 + c.flare); n = 18
            for k in range(n):
                a0, a1 = math.pi * k / n, math.pi * (k + 1) / n; p = [(wx + c.arch * math.cos(a), c.r + c.arch * math.sin(a)) for a in (a0, a1)]
                q = [(p[0][0], p[0][1], z0), (p[1][0], p[1][1], z0), (p[1][0], p[1][1], z1), (p[0][0], p[0][1], z1)]; b.face(q if s < 0 else q[::-1], "black", None, True)
            f = [(wx + c.arch * math.cos(math.pi * k / n), c.r + c.arch * math.sin(math.pi * k / n), z0) for k in range(n + 1)]; b.face(f if s > 0 else f[::-1], "black")


def rim_part(b, x, y, z, s, a, prof, w0, w1, mat, cut=.018):
    """A spoke: prof is [(radius, depth)], widening from w0 to w1."""
    ca, sa = math.cos(a), math.sin(a); put = lambda r, t, d: (x + r * ca - t * sa, y + r * sa + t * ca, z - s * d)
    n = len(prof) - 1
    for (r0, d0), (r1, d1), i in zip(prof, prof[1:], range(n)):
        a0, a1 = w0 + (w1 - w0) * i / n, w0 + (w1 - w0) * (i + 1) / n
        for q in ([put(r0, -a0 * .7, d0), put(r1, -a1 * .7, d1), put(r1, a1 * .7, d1), put(r0, a0 * .7, d0)], [put(r0, a0 * .7, d0), put(r1, a1 * .7, d1), put(r1, a1, d1 + cut), put(r0, a0, d0 + cut)], [put(r0, -a0, d0 + cut), put(r1, -a1, d1 + cut), put(r1, -a1 * .7, d1), put(r0, -a0 * .7, d0)],
                  [put(r0, a0, d0 + cut), put(r1, a1, d1 + cut), put(r1, a1, d1 + .05), put(r0, a0, d0 + .05)], [put(r0, -a0, d0 + .05), put(r1, -a1, d1 + .05), put(r1, -a1, d1 + cut), put(r0, -a0, d0 + cut)]):
            b.face(q if s > 0 else q[::-1], mat)


def tyre(b, x, z, s, r, kind, w=.21):
    """A wheel at (x, z) facing side s: tyre, rim, spokes, nuts, and the brake behind them."""
    y, R = r, r * (.7 if kind in ("ten", "five") else .64); n = 40
    def ring(prof, mat, m=n):
        for (r0, d0), (r1, d1) in zip(prof, prof[1:]):
            for k in range(m):
                a, c = k * math.tau / m, (k + 1) * math.tau / m; q = [(x + r0 * math.cos(a), y + r0 * math.sin(a), z - s * d0), (x + r1 * math.cos(a), y + r1 * math.sin(a), z - s * d1), (x + r1 * math.cos(c), y + r1 * math.sin(c), z - s * d1), (x + r0 * math.cos(c), y + r0 * math.sin(c), z - s * d0)]
                q = [p for i, p in enumerate(q) if all((Vector(p) - Vector(o)).length > 1e-5 for o in q[:i])]
                if len(q) > 2: b.face(q if s > 0 else q[::-1], mat, None, True)
    ring([(R, .012), (R + .012, .002), (R + (r - R) * .45, -.004), (r - .03, .002), (r - .008, .014), (r, .032)], "rubber")
    for k in range(3): d0 = .032 + k * (w - .064) / 3; d1 = d0 + (w - .064) / 3; ring([(r, d0), (r, d1 - .008), (r - .007, d1 - .007), (r - .007, d1 - .001), (r, d1)], "rubber")
    ring([(r, w - .032), (r - .02, w - .005), (R, w)], "rubber"); ring([(.0, w - .02), (R, w - .02)], "black", 16)
    if kind in ("ten", "five"):
        ring([(R - .03, .17), (R - .022, .03), (R - .006, .008), (R, .012)][::-1], "alloy"); ring([(0, .1), (R * .66, .1), (R * .66, .12)], "steel", 24); b.box((x + R * .42, y + R * .3, z - s * .088), (.09, .16, .04), "red" if kind == "ten" else "steel", .015)
        spokes = 5 if kind == "ten" else 6
        for k in range(spokes):
            a = k * math.tau / spokes + math.pi / 2; prof = [(R * .12, .034), (R * .4, .02), (R * .74, .016), (R * .97, .026)]
            for d in ((-.15, .15) if kind == "ten" else (0,)): rim_part(b, x, y, z, s, a + d, prof, .026 if kind == "ten" else .042, .015 if kind == "ten" else .03, "alloy")
        ring([(0, .026), (R * .13, .026), (R * .2, .036), (R * .21, .06)], "alloy", 20); ring([(0, .02), (R * .1, .021), (R * .12, .028)], "black", 16); hub = .13
    elif kind == "wire":
        ring([(R - .035, .15), (R - .03, .05), (R - .012, .01), (R, .012)][::-1], "chrome"); ring([(0, .1), (R * .7, .1)], "steel", 20); ring([(0, -.012), (.022, -.01), (.03, .0), (.034, .03), (.034, .1)], "chrome", 14)
        for a in (0, math.pi / 2): b.box((x, y, z + s * .008), (.13 if a == 0 else .022, .022 if a == 0 else .13, .014), "chrome", .004)
        for k in range(40):
            a = k * math.tau / 40; lap = .32 * (1 if k % 2 else -1); d = .012 if k % 4 < 2 else .075; b.cyl((x + .033 * math.cos(a + lap * 2.2), y + .033 * math.sin(a + lap * 2.2), z - s * (d + .01)), (x + (R - .03) * math.cos(a), y + (R - .03) * math.sin(a), z - s * .045), .0032, "chrome", 4, caps=False)
        return
    else:
        mat = "alloy" if kind == "cover" else "steel_wheel"
        ring([(0, .02), (R * .2, .018), (R * .32, .03), (R * .62, .034), (R * .84, .012), (R * .95, .008), (R, .014)], mat)
        m = 9 if kind == "cover" else 8
        for k in range(m):
            a = k * math.tau / m; q = [(x + rr * math.cos(a + t), y + rr * math.sin(a + t), z - s * dd) for rr, t, dd in ((R * .48, -.13, .029), (R * .72, -.13, .02), (R * .72, .13, .02), (R * .48, .13, .029))]; b.face(q if s > 0 else q[::-1], "black")
        hub = .2
    for k in range(5): a = k * math.tau / 5 + .6; p = (x + R * hub * math.cos(a), y + R * hub * math.sin(a)); b.cyl((*p, z - s * .036), (*p, z - s * .018), .008, "chrome", 6)


def trim(b, c):
    """What stands proud of the skin: mirrors, handles, wipers, aerial, roof rails, exhaust."""
    cab = max(g[1] for g in c.glass); mat = "car_" + c.name
    dab = c.pixel("top", (c.wheels[0] + .0) if c.style != "truck" else -.2, 0, c.half * .4 if not c.bed else .3); dab = (dab[0] / shapes.SIZE, 1 - dab[1] / shapes.SIZE)
    if c.style == "suv" or c.style in ("sedan",): dab = c.pixel("side", c.wheels[1] - .75, c.belt(.6) - .2, 0); dab = (dab[0] / shapes.SIZE, 1 - dab[1] / shapes.SIZE)
    painted = {k: [dab] * 4 for k in ("+x", "-x", "+y", "-y", "+z", "-z")}; painted["edge"] = [dab]
    for s in (-1, 1):
        x = cab - .06; y = c.belt(x) + .06; z = c.plan(x) * .93; big = 1.5 if c.style in ("truck", "van", "old_pickup") else 1.0
        b.cyl((x, y - .02, s * (z - .03)), (x - .01, y + .03, s * (z + .07)), .02, "black", 8)
        shiny = c.style in ("classic", "roadster", "old_pickup")
        b.box((x - .02, y + .055 * big, s * (z + .13)), (.1, .13 * big, .19), "chrome" if shiny else mat if c.style not in ("truck", "old_hatch") else "black", .034, uv=painted if not shiny and c.style not in ("truck", "old_hatch") else None); b.box((x - .072, y + .055 * big, s * (z + .13)), (.006, .1 * big, .155), "mirror", .002)
        for i in range(len(c.doors) - 1):
            hx = c.doors[i] + (.22 if c.style != "van" or i else .88); hy = c.belt(hx) - .105; hz = c.plan(hx) * .966
            b.box((hx, hy + .006, s * (hz + .012)), (.15, .022, .02), mat if c.style in ("sedan", "suv", "minicar") else "chrome" if shiny or c.style == "van" else "black", .007, uv=painted if c.style in ("sedan", "suv", "minicar") else None)
        if c.style in ("suv", "van"): a, e = (-1.6, .1) if c.style == "suv" else (-2.0, .7); zr = c.rail(0) * .97; b.pipe([(a, c.H(a) - .03, s * zr), (a + .1, c.H(a + .1) + .025, s * zr), (e - .1, c.H(e - .1) + .025, s * zr), (e, c.H(e) - .03, s * zr)], .013, "alloy", 7)
    if c.style != "truck":
        cowl = c.screen[0]
        for z0, z1 in ((-.55, .05), (.02, .6)): b.pipe([(cowl - .0, c.H(cowl) + .012, z0), (cowl - .16, c.H(cowl - .16) + .012, z0 + .1), (cowl - .2, c.H(cowl - .2) + .014, z1)], .007, "black", 5)
        if c.bed is None: b.cyl((-c.h + .9, c.H(-c.h + .9) - .02, 0), (-c.h + .72, c.H(-c.h + .9) + .1, 0), .012, "black", 7, .004)
        b.cyl((-c.h + .15, c.floor(-c.h) + .01, c.half * .55), (-c.h - .02, c.floor(-c.h) + .01, c.half * .55), .034, "chrome", 14); b.cyl((-c.h - .021, c.floor(-c.h) + .01, c.half * .55), (-c.h - .02, c.floor(-c.h) + .01, c.half * .55), .028, "black", 12)


def decal(b, c, k, at, w, to):
    """Lettering from the picture's spare corner."""
    y = (c.tall + c.half + .06) * c.scale + 8 + k * 100; u0, u1, v0, v1 = (880 / 2048, 1170 / 2048, 1 - (y + 88) / 2048, 1 - y / 2048); h = w * 88 / 290; x, yy, z = at
    p = {"+z": [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], "-z": [(w / 2, -h / 2, 0), (-w / 2, -h / 2, 0), (-w / 2, h / 2, 0), (w / 2, h / 2, 0)], "+x": [(0, -h / 2, w / 2), (0, -h / 2, -w / 2), (0, h / 2, -w / 2), (0, h / 2, w / 2)], "-x": [(0, -h / 2, -w / 2), (0, -h / 2, w / 2), (0, h / 2, w / 2), (0, h / 2, -w / 2)]}[to]
    b.face([(x + i, yy + j, z + m) for i, j, m in p], "car_" + c.name, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])


def skin_x(c, y, z, e):
    """How far along the car its surface is at this height, z out from the middle, at the nose (1) or tail (-1)."""
    w = c.plan(e * c.h)
    if abs(z) < w: return e * (c.h + .035 * (1 - (z / w) ** 2)) + c.lean(e * c.h, y)
    x = c.h
    while x > 0 and c.plan(e * x) < abs(z): x -= .004
    return e * x + c.lean(e * x, y)


def ring_x(b, x, y, z, e, prof, mat, n=26):
    """A turned shape facing along the car. prof is [(radius, how far out)]."""
    for (r0, d0), (r1, d1) in zip(prof, prof[1:]):
        for k in range(n):
            a, g = k * math.tau / n, (k + 1) * math.tau / n; q = [(x + e * d, y + r * math.sin(t), z + r * math.cos(t)) for r, d, t in ((r0, d0, a), (r1, d1, a), (r1, d1, g), (r0, d0, g))]
            q = [p for i, p in enumerate(q) if all((Vector(p) - Vector(o)).length > 1e-5 for o in q[:i])]
            if len(q) > 2: b.face(q if e < 0 else q[::-1], mat, None, True)


def eye(b, c, y, z, r, out=.02):
    """A round headlamp: chrome ring, bright bowl, bulb, and a domed glass over it."""
    for s in (-1, 1):
        x = skin_x(c, y, z, 1) + out; ring_x(b, x, y, s * z, 1, [(r + .024, -.14), (r + .024, -.01), (r + .016, .008), (r + .002, .006), (r - .004, -.004)][::-1], "chrome")
        ring_x(b, x, y, s * z, 1, [(0, -.05), (r * .4, -.045), (r * .8, -.025), (r, -.002)], "mirror"); ring_x(b, x, y, s * z, 1, [(0, -.018), (r * .16, -.02), (r * .2, -.045)], "white_metal", 12); ring_x(b, x, y, s * z, 1, [(0, .022), (r * .5, .017), (r * .85, .006), (r, -.001)], "glass")


def blade(b, c, e, y, tall, out, reach=.42, mat="chrome", strip=None):
    """A bumper that follows the nose or tail and wraps round the corners."""
    line = []; w = c.plan(e * (c.h - .12)) + .03
    for k in range(33):
        a = -math.pi / 2 + math.pi * k / 32; ca, sa = math.cos(a), math.sin(a); z = w * math.copysign(abs(sa) ** .55, sa); x = c.h - reach + (reach + out) * abs(ca) ** .38; line.append((e * x, z))
    prof = [(-.035, -tall / 2), (0, -tall / 2), (.02, -tall * .3), (.026, 0), (.02, tall * .3), (0, tall / 2), (-.035, tall / 2)]
    def at(k, d, h):
        (x0, z0), (x1, z1) = line[max(k - 1, 0)], line[min(k + 1, 32)]; n = Vector((z1 - z0, 0, x0 - x1)).normalized() * e; return (line[k][0] + n.x * d, y + h, line[k][1] + n.z * d)
    for k in range(32):
        for (d0, h0), (d1, h1) in zip(prof, prof[1:]): q = [at(k, d0, h0), at(k, d1, h1), at(k + 1, d1, h1), at(k + 1, d0, h0)]; b.face(q if e > 0 else q[::-1], mat, None, True)
        if strip: q = [at(k, .028, -tall * strip), at(k, .028, tall * strip), at(k + 1, .028, tall * strip), at(k + 1, .028, -tall * strip)]; b.face(q if e > 0 else q[::-1], "rubber", None, True)
    for k in (0, 32): q = [at(k, d, h) for d, h in prof]; b.face(q if (k == 0) != (e > 0) else q[::-1], mat)


def plate(b, c, e, y, painted, tilt=0.0, out=.0):
    """A number plate of its own, showing the one painted on the body."""
    fc = "front" if e > 0 else "back"; x = e * (c.h + out); w, h = .173, .058; q, uv = [], []
    for z, v in ((-w, -h), (w, -h), (w, h), (-w, h)):
        q.append((x + e * v * tilt, y + v, z)); u, t = c.pixel(fc, 0, painted + v, z); uv.append((u / shapes.SIZE, 1 - t / shapes.SIZE))
    if e > 0: q, uv = q[::-1], uv[::-1]
    b.face(q, "car_" + c.name, uv); b.box((x - e * .008, y, 0), (.012, h * 2 + .012, w * 2 + .012), "black", .002)


def classic_face(b, c):
    """The brightwork of the older cars."""
    if c.style == "classic":
        eye(b, c, .625, .575, .088, .03)
        for k in range(-11, 12): z = k * .034; hh = .105 * (1 - (z / .4) ** 2) ** .5 * .97; b.box((skin_x(c, .47, z, 1) + .004, .47, z), (.016, hh * 2, .007), "chrome", .002)
        b.box((skin_x(c, .47, 0, 1) + .012, .47, 0), (.012, .012, .76), "chrome", .003)
        for s in (-1, 1):
            ring_x(b, skin_x(c, .47, .56, 1) + .004, .47, s * .57, 1, [(0, .03), (.02, .025), (.032, 0)], "orange", 14)
            for y in (.7, .615): ring_x(b, skin_x(c, y, .5, -1) - .002, y, s * .5, -1, [(0, .034), (.024, .028), (.034, .012)], "tail_lamp", 16); ring_x(b, skin_x(c, y, .5, -1) - .002, y, s * .5, -1, [(.034, .014), (.044, .01), (.046, -.03)], "chrome", 16)
            for e, y in ((1, .38), (-1, .46)): x = e * (c.h + (.1 if e > 0 else .09)); b.box((x, y + .015, s * .3), (.05, .17, .045), "chrome", .02)
        blade(b, c, 1, .38, .075, .07, .5); blade(b, c, -1, .46, .075, .06, .5); plate(b, c, 1, .29, .36, 0, .05); plate(b, c, -1, .58, .56, -.1, .042); b.pipe([(.72, .98, .3), (.68, 1.0, .0), (.72, .98, -.3)], .004, "chrome", 5)
    elif c.style == "roadster":
        for k in range(5): y = .592 + k * .032; b.box((skin_x(c, y, 0, 1) + .003, y, 0), (.018, .009, .66), "chrome", .003)
        b.box((skin_x(c, .655, 0, 1) + .008, .655, 0), (.022, .16, .02), "chrome", .004)
        blade(b, c, 1, .455, .12, .075, .36, strip=.2); blade(b, c, -1, .47, .12, .075, .36, strip=.2); plate(b, c, 1, .5, .36, 0, .118); plate(b, c, -1, .69, .69, 0, .042)
        for s in (-1, 1):
            for e, y in ((1, .455), (-1, .47)): b.box((e * (c.h + .1), y, s * .36), (.05, .17, .05), "rubber", .015)
        b.cyl((-1.6, c.H(-1.6), .74), (-1.68, c.H(-1.6) + .75, .74), .003, "chrome", 5)
    else:
        x = c.h + .03; b.box((x, .81, 0), (.07, .31, 1.72), "steel", .02); b.box((x + .012, .81, 0), (.062, .235, 1.02), "black", .006)
        for k in range(4): b.box((x + .036, .732 + k * .052, 0), (.024, .016, 1.02), "chrome", .004)
        for k in (-1, 0, 1): b.box((x + .04, .81, k * .255), (.022, .225, .018), "chrome", .004)
        b.box((x + .03, .955, 0), (.03, .022, 1.74), "chrome", .006); b.box((x + .03, .665, 0), (.03, .022, 1.74), "chrome", .006); eye(b, c, .81, .685, .092, .075)
        for s in (-1, 1):
            b.box((x + .02, .555, s * .7), (.05, .06, .2), "orange", .01); b.box((-c.h - .012, .84, s * .87), (.05, .26, .1), "tail_lamp", .012); b.box((-c.h - .016, .76, s * .87), (.05, .05, .09), "white_metal", .006)
            b.pipe([(c.wheels[1] - .75, .43, s * .94), (c.wheels[1] - .72, .4, s * 1.0), (c.wheels[0] + 1.9, .4, s * 1.0), (c.wheels[0] + 1.87, .43, s * .94)], .032, "steel", 8); b.box((c.wheels[0], c.r + .02, s * .5), (.1, .1, .3), "black", .01)
        blade(b, c, 1, .5, .18, .13, .3); blade(b, c, -1, .52, .17, .1, .22); plate(b, c, 1, .5, .48, 0, .16); plate(b, c, -1, .52, .56, 0, .132)
        b.cyl((.9, c.H(.95), -.8), (.78, 2.05, -.82), .004, "chrome", 5); b.cyl((c.wheels[0], c.r, -.6), (c.wheels[0], c.r, .6), .07, "black", 10); b.lathe((c.wheels[0], c.r - .14, 0), [(0, 0), (.12, .04), (.14, .14), (.12, .24), (0, .28)], "rust", 12)


def whole(b, name):
    c = shapes.CARS[name]; body(b, c); trim(b, c)
    if c.style in ("classic", "roadster", "old_pickup"): classic_face(b, c)
    if name != "truck":
        for wx in c.wheels:
            for s in (-1, 1): tyre(b, wx, s * (c.plan(wx) + c.flare - .012), s, c.r, c.rim, .22)
    return c


@part
def car_sedan(b): whole(b, "sedan")
@part
def car_suv(b): whole(b, "suv")
@part
def car_minicar(b): whole(b, "minicar")
@part
def car_van(b): whole(b, "van")
@part
def car_hatch(b): whole(b, "hatch")
@part
def car_coupe(b): whole(b, "coupe")
@part
def car_roadster(b): whole(b, "roadster")


@part
def car_taxi(b):
    c = whole(b, "taxi"); y = c.H(-.1); b.box((-.1, y + .02, 0), (.12, .04, .5), "black", .01); b.box((-.1, y + .1, 0), (.11, .15, .56), "warm_lit", .03)
    for s, to in ((1, "+x"), (-1, "-x")): decal(b, c, 0, (-.1 + s * .058, y + .1, 0), .5, to)
    for s, to in ((1, "+z"), (-1, "-z")): decal(b, c, 1, (-.5, .72, s * (c.half + .012)), .5, to)


@part
def car_pickup(b):
    c = whole(b, "pickup"); x0, x1 = c.bed; m = (x0 + x1) / 2; L = x1 - x0; top = c.H(m) - .01; w = .72; uv = c.pixel("side", c.wheels[1] - .75, .9, 0); uv = [(uv[0] / 2048, 1 - uv[1] / 2048)] * 4
    b.box((m, .66, 0), (L, .04, w * 2), "plate", 0)
    for s in (-1, 1): q = [(x0, .66, s * w), (x1, .66, s * w), (x1, top, s * w), (x0, top, s * w)]; b.face(q if s < 0 else q[::-1], "rubber"); b.box((m, top + .006, s * (w + .06)), (L, .025, .16), "black", .008); b.box((c.wheels[0], .8, s * .6), (.98, .3, .24), "car_pickup", .05, uv={k: uv for k in ("+x", "-x", "+y", "-y", "+z", "-z")} | {"edge": uv[:1]})
    b.face([(x1, .66, w), (x1, .66, -w), (x1, top + .02, -w), (x1, top + .02, w)][::-1], "rubber"); b.face([(x0, .66, -w), (x0, .66, w), (x0, top, w), (x0, top, -w)][::-1], "rubber")
    carton(b, (-1.2, .86, .38), (.5, .36, .46)); b.box((-1.9, .78, -.3), (.7, .2, .5), "green_metal", .03); b.lathe((-1.35, .68, -.4), [(0, 0), (.2, .02), (.22, .16), (.06, .34), (0, .36)], "bin_bag", 12)


@part
def car_truck(b):
    """A one-tonne farm truck: the cab stands over the front wheels, with a drop-side bed behind."""
    b.yaw = 0; off = 1.52; c = shapes.CARS["truck"]; b.offset = (off, 0, 0); body(b, c); trim(b, c); decal(b, c, 1, (-.05, .86, c.half * .985 + .004), .5, "+z"); decal(b, c, 1, (-.05, .86, -c.half * .985 - .004), .5, "-z"); b.at()
    for s in (-1, 1): tyre(b, off + .26, s * .8, s, .33, "steel"); [tyre(b, -1.35, s * (.78 - k * .2), s, .33, "steel", .18) for k in range(2)]; b.box((-.65, .52, s * .4), (4.0, .14, .07), "black", .01)
    b.box((-1.35, .4, 0), (.12, .12, 1.3), "black", .02); b.cyl((-.3, .48, -.62), (.35, .48, -.62), .2, "steel", 20); b.box((-.1, .5, .62), (.5, .28, .34), "black", .02)
    x0, x1, y, w = -2.42, .58, .82, .86; m, L = (x0 + x1) / 2, x1 - x0; b.box((m, y - .04, 0), (L, .08, w * 2), "steel", .01); b.box((m, y + .006, 0), (L - .04, .02, w * 2 - .06), "plywood", 0)
    for s in (-1, 1):
        b.box((m, y + .19, s * w), (L, .38, .035), "rack_blue", .008)
        for k in range(5): x = x0 + .1 + k * (L - .2) / 4; b.box((x, y + .19, s * (w + .024)), (.06, .37, .02), "rack_blue", .006)
        for k in range(3): x = x0 + .5 + k * 1.0; b.box((x, y - .02, s * (w + .03)), (.05, .14, .03), "chrome", .006)
        b.box((-1.35, .74, s * .8), (.9, .03, .32), "rubber", .01); b.box((-2.3, .5, s * .8), (.015, .36, .3), "rubber", 0); b.box((x0 - .02, .6, s * .62), (.04, .11, .32), "tail_lamp", .008)
    b.box((x0, y + .19, 0), (.035, .38, w * 2), "rack_blue", .008); b.box((x1, y + .36, 0), (.04, .72, w * 2), "rack_blue", .008); [b.box((x1 + .02, y + .75 + k * .16, 0), (.04, .04, w * 1.9), "black", .008) for k in range(3)]; [b.box((x1 + .02, y + .72, s * w * .92), (.04, .78, .04), "black", .008) for s in (-1, 0, 1)]
    decal(b, c, 0, (x0 - .022, y + .2, 0), .9, "-x"); b.box((x0 - .02, .5, 0), (.05, .1, 1.5), "steel", .01)
    # Sacks and crates under a tarp's worth of dust
    for i, (x, h, z) in enumerate(((-1.9, 0, -.4), (-1.9, 0, .35), (-1.3, 0, -.4), (-1.3, 0, .38), (-1.6, .2, 0))): b.box((x, y + .12 + h, z), (.56, .2, .7), "bag_paper", .07)
    for i in range(3): b.box((-.35 + i * .42 - .3, y + .17, .4), (.38, .3, .56), "blue" if i % 2 else "red", .02)
    b.box((.2, y + .22, -.35), (.5, .4, .6), "cardboard", .015)
