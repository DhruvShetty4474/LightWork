"""Everything outside: the building's skin, the forecourt, the road and what lies beyond. Runs after shop.py.

The shop floor and the walkway are at 0. The forecourt lies LOW, a kerb below them.
"""
LOW = -.12
PUMPS = [(-7.5, 8.2), (-7.5, 12.8), (-.5, 8.2), (-.5, 12.8)]


def skin(b, axis, at, lo, hi, side, holes=(), base=1.0, top=2.8):
    """Outside of a wall: brick below, concrete panels above, cut around the openings."""
    cuts = sorted(set([lo, hi, *(v for h in holes for v in h[:2])]))
    for a, c in zip(cuts, cuts[1:]):
        gaps = [(h[2], h[3]) for h in holes if h[0] < (a + c) / 2 < h[1]]
        for y0, y1, mat in ((LOW - .1, base, "brick"), (base, top, "panel")):
            spans = [(y0, y1)]
            for g0, g1 in gaps: spans = [s for y, z in spans for s in ((y, min(z, g0)), (max(y, g1), z)) if s[1] - s[0] > .01]
            for y, z in spans:
                p = {"x": [(at, y, a), (at, y, c), (at, z, c), (at, z, a)], "z": [(a, y, at), (c, y, at), (c, z, at), (a, z, at)]}[axis]
                b.face(p if (side < 0) == (axis == "x") else p[::-1], mat)


def kerbed(b, poly, h=.15, top="grass", w=.15, y=LOW, hit=True):
    """A raised island with a kerb around it. poly runs counter-clockwise seen from above, as (x, z)."""
    n = len(poly); cx, cz = sum(p[0] for p in poly) / n, sum(p[1] for p in poly) / n
    def inset(k):
        a, p, c = Vector(poly[k - 1]), Vector(poly[k]), Vector(poly[(k + 1) % n]); u, v = (p - a).normalized(), (c - p).normalized(); m = Vector((u.y + v.y, -u.x - v.x)); m = m / max(m.length_squared / 2, .2)
        q = p + m * w; r = p - m * w; return tuple(q if (q - Vector((cx, cz))).length < (r - Vector((cx, cz))).length else r)
    inner = [inset(k) for k in range(n)]; e = .025
    for k in range(n):
        (x0, z0), (x1, z1), (u1, v1), (u0, v0) = poly[k], poly[(k + 1) % n], inner[(k + 1) % n], inner[k]
        q = [(x0, y - .05, z0), (x1, y - .05, z1), (x1, y + h - e, z1), (x0, y + h - e, z0)]; f = lambda x, z, X, Z, t: (x + (X - x) * t, z + (Z - z) * t)
        (a0, c0), (a1, c1) = f(x0, z0, u0, v0, .2), f(x1, z1, u1, v1, .2)
        for g in (q, [(x0, y + h - e, z0), (x1, y + h - e, z1), (a1, y + h, c1), (a0, y + h, c0)], [(a0, y + h, c0), (a1, y + h, c1), (u1, y + h, v1), (u0, y + h, v0)]): b.face(g, "kerb")
    b.face([(x, y + h - (.01 if top == "grass" else 0), z) for x, z in inner], top)
    if hit:
        x0, x1, z0, z1 = min(p[0] for p in poly), max(p[0] for p in poly), min(p[1] for p in poly), max(p[1] for p in poly)
        b.solid(((x0 + x1) / 2, y + h / 2, (z0 + z1) / 2), (x1 - x0, h, z1 - z0), "Grass" if top == "grass" else "Paved", "ramp")


def rounded(x0, z0, x1, z1, r=.6, n=5):
    """A rectangle with round corners, counter-clockwise from above."""
    out = []
    for cx, cz, a in ((x1 - r, z1 - r, 0), (x1 - r, z0 + r, 1), (x0 + r, z0 + r, 2), (x0 + r, z1 - r, 3)):
        for k in range(n + 1): t = math.pi / 2 * (1 - a + 0) - math.pi / 2 * k / n; out.append((cx + r * math.cos(t), cz + r * math.sin(t)))
    return out


def paint(b, pts, mat="paint", y=LOW + .006):
    b.face([(x, y, z) for x, z in pts], mat)


def stripe(b, x0, z0, x1, z1, w=.1, mat="paint", y=LOW + .006):
    d = Vector((x1 - x0, z1 - z0)).normalized(); nx, nz = -d.y * w / 2, d.x * w / 2
    paint(b, [(x0 + nx, z0 + nz), (x1 + nx, z1 + nz), (x1 - nx, z1 - nz), (x0 - nx, z0 - nz)], mat, y)


def arrow(b, x, z, yaw, s=1.0):
    c, q = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); put = lambda u, v: (x + (u * c + v * q) * s, z + (-u * q + v * c) * s)
    paint(b, [put(-1.2, .16), put(.3, .16), put(.3, -.16), put(-1.2, -.16)]); paint(b, [put(.3, .5), put(1.3, 0), put(.3, -.5)])


def bollard(b, x, z, y=0.0, mat="line_paint"):
    b.cyl((x, y, z), (x, y + .86, z), .065, mat, 14); b.lathe((x, y + .86, z), [(.065, 0), (.05, .035), (0, .05)], mat, 14); b.cyl((x, y + .66, z), (x, y + .74, z), .067, "white_metal", 14, caps=False); b.cyl((x, y, z), (x, y + .02, z), .11, "steel", 12); b.solid((x, y + .45, z), (.16, .9, .16), "Outside")


def wall_lamp(b, x, y, z, dx, dz):
    b.box((x + dx * .03, y, z + dz * .03), (.12, .12, .12), "black", .01); b.pipe([(x + dx * .06, y, z + dz * .06), (x + dx * .22, y + .05, z + dz * .22), (x + dx * .26, y, z + dz * .26)], .014, "black", 7)
    b.lathe((x + dx * .26, y - .16, z + dz * .26), [(.13, 0), (.12, .03), (.05, .13), (.03, .17)], "black", 14); b.lathe((x + dx * .26, y - .158, z + dz * .26), [(0, 0), (.115, 0)], "warm_lit", 12)


@static
def exterior(b):
    skin(b, "x", -10.0, -12, .0, -1, ((-6.2, -.6, 1.02, 2.55),)); skin(b, "x", 10.0, -12, .0, 1, ((-7.3, -6.2, 0, 2.2), (-2.2, -.8, 1.9, 2.5))); skin(b, "z", -12.0, -10, 10, -1); skin(b, "z", 0.06, 5.5, 10, 1, ((6.0, 7.3, 1.9, 2.5),))
    b.box((7.75, 1.0, .07), (4.5, .06, .08), "kerb", .01); b.box((-10.02, 1.0, -9.1), (.08, .06, 5.8), "kerb", .01); b.box((10.02, 1.0, -9.7), (.08, .06, 4.6), "kerb", .01); b.box((10.02, 1.0, -3.1), (.08, .06, 6.2), "kerb", .01); b.box((0, 1.0, -12.02), (20, .06, .08), "kerb", .01)
    for x0, x1 in ((-9.95, -7.45), (-4.55, 5.5)): b.box(((x0 + x1) / 2, .14, .035), (x1 - x0, .52, .09), "brick", 0); b.box(((x0 + x1) / 2, .41, .06), (x1 - x0, .035, .16), "kerb", .008)
    for x, w in ((-9.86, .36), (-7.62, .34), (-4.38, .34), (5.42, .4), (9.86, .36)): b.box((x, 1.34, .1), (w, 2.92, .26), "brick", .0)
    b.solid((-9.86, 1.3, .12), (.36, 2.6, .26), "Building"); b.solid((-7.62, 1.3, .12), (.34, 2.6, .26), "Building"); b.solid((-4.38, 1.3, .12), (.34, 2.6, .26), "Building")
    frame(b, -7.3, -6.2, 2.2, 10.0, .12, "steel", "x")
    # The concrete band around the top, a light line along its underside
    for c, s in (((.0, 3.2, .3), (20.7, .84, .9)), ((0, 3.2, -12.05), (20.7, .84, .4)), ((-10.15, 3.2, -5.9), (.4, .84, 12.4)), ((10.15, 3.2, -5.9), (.4, .84, 12.4))): b.box(c, s, "panel", .015)
    for c, s in (((.0, 3.64, .3), (20.8, .05, 1.0)), ((0, 3.64, -12.05), (20.8, .05, .5)), ((-10.15, 3.64, -5.9), (.5, .05, 12.4)), ((10.15, 3.64, -5.9), (.5, .05, 12.4))): b.box(c, s, "fascia", .008)
    b.box((0, 2.76, .755), (20.7, .035, .04), "led_warm", 0); b.box((-10.36, 2.76, -5.7), (.03, .035, 12.6), "led_warm", 0); b.box((10.36, 2.76, -5.7), (.03, .035, 12.6), "led_warm", 0)
    for x in (-9.2, -2.6, -.6, 1.4, 3.4, 6.4, 8.6): b.cyl((x, 2.79, .42), (x, 2.768, .42), .085, "white_metal", 16); b.cyl((x, 2.768, .42), (x, 2.764, .42), .065, "warm_lit", 14)
    b.solid((0, 3.2, -5.9), (20.7, .84, 13.2), "Building")
    # Dark box over the doors with the name in lights
    b.box((-6, 3.48, .35), (5.2, 1.72, 1.3), "fascia", .02); b.box((-6, 2.6, .35), (5.1, .04, 1.2), "fascia", 0); b.sign((-6, 3.5, 1.012), 3.7, "market", mat="signs_lit"); b.box((-6, 2.63, 1.0), (5.2, .03, .04), "led_warm", 0); b.solid((-6, 3.5, .35), (5.2, 1.8, 1.3), "Building")
    for x in (-7.2, -6, -4.8): b.cyl((x, 2.59, .5), (x, 2.572, .5), .085, "white_metal", 16); b.cyl((x, 2.572, .5), (x, 2.568, .5), .065, "warm_lit", 14)
    # Outer swing doors, propped open for the night
    for x, s in ((-7.2, -1), (-4.8, 1)):
        pane(b, "x", x + s * .05, .1, 1.02, .02, 2.3, (), (1.0,), solid=True, d=.05); b.pipe([(x - s * .02, .9, .9), (x - s * .02, 1.4, .9)], .014, "chrome", 7); b.sign((x + .001 - s * .001 + s * .06, 1.5, .55), .24, "hours", "+x" if s > 0 else "-x"); b.solid((x + s * .05, .4, .56), (.08, .8, .92), "Building")
    # Roof and its plant
    b.face([(-10, 3.3, .1), (10, 3.3, .1), (10, 3.3, -12), (-10, 3.3, -12)], "roof")
    for x, z in ((-1.5, -4), (.6, -4), (6.5, -9)):
        b.box((x, 3.85, z), (1.5, .95, 1.1), "white_metal", .03); b.cyl((x, 4.32, z), (x, 4.35, z), .42, "black", 20); [b.cyl((x, 4.352, z), (x, 4.356, z), .42 - k * .09, "steel", 20, .4 - k * .09, caps=False) for k in range(4)]; [b.box((x, 3.6 + k * .1, z + .555), (1.3, .03, .02), "steel", .004) for k in range(6)]
    b.pipe([(4, 3.3, -3), (4, 4.3, -3), (4, 4.4, -3.2)], .08, "steel", 10); b.pipe([(-8.5, 3.3, -10.8), (-8.5, 4.4, -10.8)], .12, "steel", 12); b.lathe((-8.5, 4.4, -10.8), [(.2, 0), (.22, .1), (.02, .2)], "steel", 12); b.cyl((9, 3.3, -11), (9, 6.4, -11), .02, "steel", 6); [b.box((9, 5.4 + k * .3, -11), (.9 - k * .2, .015, .015), "steel", 0) for k in range(4)]
    # Walls: downpipes, meters, lamps, vents, gas bottles, a hose
    for x, z in ((-10.12, -.2), (10.12, -.2), (-10.12, -11.8), (10.12, -11.8), (-4, -12.12)): b.cyl((x, LOW, z), (x, 2.8, z), .045, "fascia", 10); [b.box((x, y, z), (.12, .03, .12), "steel", .004) for y in (.4, 1.6, 2.6)]
    for x, y, z, dx, dz in ((-10, 2.3, -8.2, -1, 0), (10, 2.45, -5.5, 1, 0), (10, 2.45, -8.0, 1, 0), (-6, 2.4, -12, 0, -1), (4.5, 2.4, -12, 0, -1), (5.42, 2.2, .24, 0, 1), (8.4, 2.3, .06, 0, 1)): wall_lamp(b, x, y, z, dx, dz)
    b.box((10.08, 1.3, -10.2), (.16, .7, .5), "steel", .015); b.cyl((10.16, 1.42, -10.2), (10.2, 1.42, -10.2), .1, "glass", 16); b.cyl((10.08, 0, -10.2), (10.08, .95, -10.2), .025, "steel", 7); b.sign((10.163, 1.12, -10.2), .2, "danger", "+x"); b.solid((10.1, .9, -10.2), (.3, 1.8, .5), "Outside")
    for x in (-2, 1): b.box((x, 2.3, -12.06), (.5, .4, .12), "steel", .01); [b.box((x, 2.15 + k * .08, -12.13), (.46, .015, .03), "black", 0) for k in range(5)]
    for k in range(3): x = -8.6 + k * .42; b.lathe((x, LOW, -12.4), [(.17, 0), (.18, .04), (.18, 1.0), (.12, 1.16), (.05, 1.2), (.05, 1.28)], "white_metal", 16); b.box((x, 1.15, -12.4), (.09, .06, .09), "brass", .01); b.pipe([(x, 1.16, -12.4), (x, 1.3, -12.2), (x, 1.3, -12.02)], .012, "rubber", 6)
    b.solid((-8.2, .5, -12.4), (1.3, 1.2, .4), "Outside")
    for x, s in ((-3.2, 1), (-2.5, .8), (-1.95, .62), (-3.0, .55)): z = -12.55 if s != .55 else -13.1; b.lathe((x, LOW, z), [(.0, 0), (.17 * s, 0), (.31 * s, .3 * s), (.3 * s, .5 * s), (.2 * s, .66 * s), (.21 * s, .7 * s), (.27 * s, .71 * s), (.12 * s, .78 * s), (.03 * s, .84 * s), (0, .84 * s)], "bottle_brown", 22)
    b.solid((-2.6, .2, -12.6), (1.7, .7, .6), "Outside")
    # Loading door on the east side: canopy, step, pallets
    b.box((10.75, 2.55, -6.75), (1.4, .06, 2.0), "fascia", .01); b.box((10.75, 2.5, -6.75), (.9, .02, .1), "warm_lit", 0); b.sign((10.012, 2.44, -7.75), .5, "service", "+x")
    pallet(b, (10.75, 0, -9.0), .9, .9); [carton(b, (10.75 + dx, .3 + y, -9.0 + dz), (.42, .34, .4), mark=k % 2 == 0) for k, (dx, y, dz) in enumerate(((-.21, 0, -.2), (.22, 0, -.2), (-.2, 0, .22), (.2, 0, .2), (-.1, .35, 0)))]; b.solid((10.75, .35, -9.0), (.9, .8, .9), "Outside")
    # In front: vending machines, ice chest, ashtray, notice board
    for x, n in ((6.45, "vend_red"), (7.5, "vend_blue")):
        b.at(x, 0, .52); b.box((0, .95, 0), (1.0, 1.86, .76), "red" if n == "vend_red" else "blue", .03); b.box((0, .03, 0), (.94, .06, .7), "black", 0); b.sign((0, .96, .383), .96, n, mat="signs_lit", h=1.74); b.box((-.12, 1.13, .39), (.72, 1.1, .01), "glass", 0); b.solid((0, .95, 0), (1.0, 1.9, .78), "Outside"); b.at()
    b.at(8.95, 0, .52); b.box((0, .92, 0), (1.5, 1.72, .72), "white_metal", .03); b.box((0, .04, 0), (1.4, .08, .6), "black", 0); b.sign((0, 1.62, .365), 1.4, "ice", mat="signs_lit", h=.26); b.solid((0, .9, 0), (1.5, 1.8, .74), "Outside")
    for s in (-1, 1): b.box((s * .36, .79, .37), (.68, 1.28, .04), "steel", .015); b.face([(s * .36 - .29, .22, .392), (s * .36 + .29, .22, .392), (s * .36 + .29, 1.36, .392), (s * .36 - .29, 1.36, .392)], "frost"); b.box((s * .08, .8, .42), (.03, .4, .05), "black", .008)
    b.at(4.4, 0, .45); [b.box((0, .42, z), (1.3, .035, .1), "wood", .008) for z in (-.14, 0, .14)]; [b.box((x, .2, 0), (.05, .4, .36), "frame", .008) for x in (-.55, .55)]; b.solid((0, .22, 0), (1.3, .44, .4), "Outside")
    b.at(-8.9, 0, .42); b.cyl((0, 0, 0), (0, .8, 0), .1, "steel", 16); b.lathe((0, .8, 0), [(.1, 0), (.14, .02), (.14, .05), (.1, .05), (.1, .02), (0, .02)], "steel", 16); b.solid((0, .4, 0), (.24, .85, .24), "Outside"); b.at()
    b.sign((5.42, 1.5, .236), .3, "nofire"); b.sign((8.0, 1.62, .063), .5, "restroom")


@static
def walkway(b):
    """The raised path along the front and round to the loading door."""
    b.face([(-10.5, 0, 1.75), (11.5, 0, 1.75), (11.5, 0, 0), (-10.5, 0, 0)], "pavement"); b.face([(10, 0, 0), (11.35, 0, 0), (11.35, 0, -9.6), (10, 0, -9.6)], "pavement"); b.face([(-7.4, .001, 0), (-4.6, .001, 0), (-4.6, .001, -.13), (-7.4, .001, -.13)], "stone")
    for i in range(11): b.box((-9.5 + i * 2, -.05, 1.83), (1.985, .14, .17), "kerb", .025)
    for i in range(5): b.box((11.43, -.05, .75 - i * 2 - 1.0 + (0 if i else 0)), (.17, .14, 1.985), "kerb", .025)
    b.box((11.43, -.05, 1.33), (.17, .14, 1.17), "kerb", .025)
    b.solid((.5, -.1, .95), (22.0, .2, 1.9), "Paved", "ramp"); b.solid((10.75, -.1, -4.8), (1.5, .2, 9.8), "Paved", "ramp")
    for k in range(9): b.box((-7.35 + k * .3 + .15, .004, 1.45), (.29, .01, .29), "line_paint", .002); [b.cyl((-7.35 + k * .3 + .15 + dx * .09, .008, 1.45 + dz * .09), (-7.35 + k * .3 + .15 + dx * .09, .013, 1.45 + dz * .09), .02, "line_paint", 6) for dx in (-1, 0, 1) for dz in (-1, 0, 1)]
    for x in (-9.6, -8.3, -3.7, -1.9, -.1, 1.7, 3.5): bollard(b, x, 1.55)


@static
def forecourt(b):
    b.face([(-17, LOW, 18.6), (17, LOW, 18.6), (17, LOW, 1.7), (-17, LOW, 1.7)], "asphalt"); b.face([(11.3, LOW, 1.7), (17, LOW, 1.7), (17, LOW, -14.5), (11.3, LOW, -14.5)], "asphalt")
    b.face([(-11.6, LOW + .004, 15.6), (3.6, LOW + .004, 15.6), (3.6, LOW + .004, 5.4), (-11.6, LOW + .004, 5.4)], "forecourt")
    for k in range(4): b.box((-11.6 + (k + 0) * 5.0667, LOW + .004, 10.5), (.03, .006, 10.2), "black", 0)
    for z in (5.4, 8.8, 12.2, 15.6): b.box((-4, LOW + .004, z), (15.2, .006, .03), "black", 0)
    b.box((-4, LOW + .006, 10.5), (13, .01, .16), "steel", .002); [b.box((-10.4 + k * .3, LOW + .012, 10.5), (.05, .004, .13), "black", 0) for k in range(43)]
    # Lane arrows, crossings, edge lines, manholes
    for x, z, yaw in ((-13.4, 15.2, 90), (-15.2, 14.8, -90), (-13.4, 8.4, 90), (-13.6, 3.6, 0), (8.4, 9.6, 180), (4.6, 15.2, 90), (6.6, 14.8, -90), (8.2, 4.4 + 5, 180)): arrow(b, x, z, yaw, .85)
    for x0, n in ((-16.1, 9), (3.4, 8)):
        for k in range(n): paint(b, [(x0 + k * .52, 18.0), (x0 + k * .52 + .3, 18.0), (x0 + k * .52 + .3, 16.6), (x0 + k * .52, 16.6)])
    stripe(b, -16.5, 2.6, -16.5, 16.2); stripe(b, -11.9, 5.1, 3.9, 5.1, .08, "line_paint"); stripe(b, -11.9, 15.9, 3.9, 15.9, .08, "line_paint")
    for x, z, r in ((-13, 11.2, .38), (6.2, 12.2, .38), (.8, 3.4, .32), (13.2, .4, .38)): b.cyl((x, LOW, z), (x, LOW + .008, z), r, "plate", 24); b.cyl((x, LOW, z), (x, LOW + .007, z), r + .05, "black", 24)
    # Six parking stalls, the last for wheelchairs
    for k in range(7): x = 3.9 + k * 2.05 + (.0 if k < 6 else .35); stripe(b, x, 2.2, x, 7.0)
    stripe(b, 3.9, 2.25, 16.55, 2.25)
    for k in range(6): x = 4.92 + k * 2.05; b.box((x, LOW + .05, 2.75), (1.5, .1, .14), "kerb", .02); [b.box((x + d, LOW + .055, 2.75), (.12, .102, .145), "line_paint", .02) for d in (-.6, -.2, .2, .6)]
    for k in range(9): stripe(b, 16.6, 2.4 + k * .55, 16.95, 2.75 + k * .55, .09)
    b.sign((15.2, LOW + .008, 5.0), 1.3, "disabled", "+y", 1.3)
    # Pump islands, their columns, hoop bollards, bins
    for i, (x, z) in enumerate(PUMPS):
        kerbed(b, rounded(x - 1.7, z - .55, x + 1.7, z + .55, .5), .15, "kerb", .1); top = LOW + .15
        b.box((x, top + .003, z), (3.2, .006, .9), "forecourt", 0)
        c = x - 1.02; b.box((c, 2.35, z), (.36, 4.62, .36), "kerb", .03); b.box((c, .28, z), (.42, .5, .42), "orange", .02); b.solid((c, 2.3, z), (.38, 4.6, .38), "Outside")
        for s, to in ((1, "+z"), (-1, "-z")): b.box((c, 2.45, z + s * .185), (.3, .38, .02), "orange", .006); b.sign((c, 2.45, z + s * .197), .28, f"no{i + 1}", to, .36)
        b.sign((c, 1.35, z + .1835), .3, "nofire"); b.sign((c, 1.35, z - .1835), .3, "nofire", "-z")
        for e in (-1, 1):  # yellow hoops at both ends
            q = x + e * 1.52; b.pipe([(q, top, z - .36), (q, top + .6, z - .36), (q, top + .72, z - .26), (q, top + .72, z + .26), (q, top + .6, z + .36), (q, top, z + .36)], .042, "line_paint", 12); b.solid((q, top + .36, z), (.1, .74, .8), "Outside")
        q = x + 1.0; b.box((q, top + .4, z), (.42, .8, .42), "dark_plastic", .03); b.box((q, top + .84, z), (.45, .09, .45), "black", .03); [b.box((q, top + .68, z + s * .213), (.28, .12, .01), "black", .003) for s in (-1, 1)]; b.sign((q, top + .4, z + .213), .3, "r_general"); b.solid((q, top + .45, z), (.44, .9, .44), "Outside")
        b.lathe((x + .62, top, z + .1), [(0, 0), (.1, 0), (.125, .28), (.115, .28), (.1, .1), (0, .1)], "orange", 14); b.cyl((x + .62, top + .05, z + .08), (x + .69, top + .66, z + .1), .012, "steel", 6); b.box((x + .695, top + .68, z + .1), (.22, .04, .03), "black", .008)
    # Canopy, 14 by 9
    b.box((-4, 4.98, 10.5), (14, .3, 9), "panel", .02); b.box((-4, 4.84, 10.5), (13.7, .04, 8.7), "white_metal", 0)
    for k in range(13): b.box((-10.4 + k * 1.0667, 4.815, 10.5), (.02, .012, 8.6), "steel", 0)
    for z, s, to in ((15.03, 1, "+z"), (5.97, -1, "-z")):
        b.box((-4, 5.02, z - s * .06), (14.14, .8, .12), "fascia", .015); b.box((-4, 5.46, z - s * .1), (14.3, .1, .3), "white_metal", .02); b.box((-4, 4.66, z + s * .012), (14.14, .045, .03), "led_warm", 0); b.sign((-4 + (3.2 if s > 0 else -3.2) * 0, 5.05, z + s * .008), 5.6, "canopy", to, .66, "signs_lit")
    for x, s, to in ((3.03, 1, "+x"), (-11.03, -1, "-x")):
        b.box((x - s * .06, 5.02, 10.5), (.12, .8, 9.14), "fascia", .015); b.box((x - s * .1, 5.46, 10.5), (.3, .1, 9.3), "white_metal", .02); b.box((x + s * .012, 4.66, 10.5), (.03, .045, 9.14), "led_warm", 0); b.sign((x + s * .008, 5.05, 10.5), 5.6, "canopy", to, .66, "signs_lit")
    for x in (-9.6, -7.5, -5.4, -2.6, -.5, 1.6):
        for z in (7.2, 9.4, 11.6, 13.8): b.box((x, 4.812, z), (.5, .02, .5), "steel", .006); b.box((x, 4.8, z), (.4, .01, .4), "warm_lit", 0)
    b.solid((-4, 5.05, 10.5), (14.2, .8, 9.2), "Building")
    # Two-post price sign by the road
    kerbed(b, rounded(-11.2, 16.75, 3.0, 18.4, .7), .16)
    b.at(-9.4, LOW, 17.55, 12)
    for x in (-1.02, 1.02): b.box((x, 3.15, 0), (.16, 6.3, .2), "fascia", .01); b.solid((x, 3, 0), (.2, 6, .24), "Outside")
    b.box((0, 3.95, 0), (1.9, 4.65, .22), "white_metal", .02); b.sign((0, 3.95, .114), 1.8, "price", "+z", 4.56, "signs_lit"); b.sign((0, 3.95, -.114), 1.8, "price", "-z", 4.56, "signs_lit"); b.at()
    # Planted islands: west edge, by the parking, east driveway
    kerbed(b, rounded(-17.6, 6.6, -16.7, 18.3, .4), .16); kerbed(b, [(3.4, 2.05), (.6, 2.05), (2.2, 5.0), (3.0, 5.6), (3.4, 5.3)][::-1], .16); kerbed(b, rounded(8.3, 16.9, 17.6, 18.4, .6), .16)
    # Terrace with a parasol, the way they stand outside every shop
    kerbed(b, rounded(11.0, 12.4, 17.4, 16.6, .5), .12, "pavement", .16)
    for x, z in ((12.7, 14.5), (15.4, 14.3)):
        b.at(x, 0, z, 20 if x < 14 else -30); b.lathe((0, .7, 0), [(0, 0), (.42, 0), (.43, .02), (.42, .035), (0, .035)], "white_metal", 24); b.cyl((0, 0, 0), (0, 2.3, 0), .022, "steel", 9); b.lathe((0, 0, 0), [(.26, 0), (.26, .06), (.05, .1)], "black", 16); b.solid((0, .37, 0), (.8, .74, .8), "Outside")
        for k in range(8):
            a, c = k * math.tau / 8, (k + 1) * math.tau / 8; p, q = (1.15 * math.cos(a), 1.98, 1.15 * math.sin(a)), (1.15 * math.cos(c), 1.98, 1.15 * math.sin(c)); m = "blue" if k % 2 else "white_metal"; b.face([(0, 2.36, 0), q, p], m); b.face([(0, 2.35, 0), p, q], m); b.face([p, q, (q[0], 1.86, q[2]), (p[0], 1.86, p[2])], m); b.face([q, p, (p[0], 1.86, p[2]), (q[0], 1.86, q[2])], m)
        for k in range(3): a = k * 2.094 + .5; b.at(x + .85 * math.cos(a), 0, z + .85 * math.sin(a), 90 - math.degrees(a)); b.box((0, .43, 0), (.42, .03, .42), "red", .02); b.box((0, .68, .2), (.4, .42, .025), "red", .02); [b.cyl((px * 1.1, 0, pz * 1.1), (px, .43, pz), .017, "red", 7) for px in (-.17, .17) for pz in (-.17, .17)]; b.solid((0, .35, .05), (.4, .7, .42), "Outside")
        b.at()
    b.lathe((12.8, .735, 14.4), [(0, 0), (.045, 0), (.062, .1), (.066, .105), (.058, .105), (.044, .02), (0, .02)], "red", 14); b.lathe((12.55, .735, 14.62), [(.03, 0), (.032, .14), (.012, .2), (.012, .23), (0, .23)], "bottle_green", 12)
    # Recycling on the west edge
    b.box((-16.5, LOW + .05, 4.3), (1.2, .12, 3.6), "kerb", .02); b.box((-16.95, 1.0, 4.3), (.06, 2.0, 3.6), "wood", .01); b.box((-16.45, 2.05, 4.3), (1.3, .06, 3.8), "fascia", .01); [b.box((-15.95, 1.0, z), (.06, 2.1, .06), "fascia", .006) for z in (2.55, 6.05)]; b.solid((-16.5, .9, 4.3), (1.2, 2.1, 3.7), "Outside")
    for k, (n, m) in enumerate((("r_general", "dark_plastic"), ("r_plastic", "blue"), ("r_cans", "orange"), ("r_paper", "green_metal"))):
        z = 2.95 + k * .9; b.box((-16.4, .5, z), (.62, .96, .72), m, .04); b.box((-16.4, 1.02, z), (.66, .1, .76), "black", .03); b.sign((-16.086, .7, z), .56, n, "+x"); b.box((-16.085, .92, z), (.01, .1, .4), "black", .003)
    # Skip and bags by the loading yard
    b.at(15.9, LOW, -8.6); b.box((0, .62, 0), (1.36, 1.05, 2.1), "green_metal", .03); [b.box((0, .62, z), (1.42, 1.0, .07), "green_metal", .01) for z in (-.9, -.3, .3, .9)]; b.box((-.02, 1.18, 0), (1.44, .08, 2.2), "green_metal", .015)
    for z in (-.55, .55): b.box((-.02, 1.245, z), (1.46, .05, 1.06), "rubber", .015)
    b.at(); [b.lathe((14.7 - (i % 2) * .4, LOW, -7.6 - i * .35), [(.0, 0), (.2, .02), (.27, .16), (.2, .32), (.06, .4), (.09, .47), (0, .45)], "bin_bag", 12) for i in range(3)]
    # Charger for electric cars
    b.at(17.35, LOW, 4.4, -90); b.box((0, .08, 0), (.8, .16, .6), "kerb", .02); b.box((0, 1.0, 0), (.6, 1.7, .36), "white_metal", .05); b.box((0, 1.25, .182), (.44, .7, .01), "black", .02); b.sign((0, 1.32, .19), .34, "ev", mat="signs_lit"); b.pipe([(.31, 1.1, .05), (.42, .9, .12), (.4, .3, .16), (.36, .22, .1), (.34, .6, .06), (.33, .9, .05)], .02, "rubber", 8); b.box((.33, 1.0, .06), (.06, .2, .07), "black", .01); b.box((0, 1.88, 0), (.56, .03, .32), "teal_lit", 0); b.solid((0, .9, 0), (.7, 1.9, .5), "Outside"); b.at()
    # A lamp for the car park
    b.cyl((17.35, LOW, 1.5), (17.35, 5.6, 1.5), .06, "fascia", 10, .045); b.cyl((17.35, LOW, 1.5), (17.35, LOW + .3, 1.5), .13, "kerb", 12); b.pipe([(17.35, 5.5, 1.5), (16.9, 5.75, 1.9), (16.1, 5.8, 2.6)], .03, "fascia", 8); b.at(15.9, 5.76, 2.8, 48); b.box((0, 0, 0), (.7, .07, .26), "fascia", .02); b.box((0, -.04, 0), (.5, .015, .18), "tube", 0); b.at(); b.solid((17.35, 2.5, 1.5), (.18, 5.4, .18), "Outside")
    # Chain-link fence behind the yard
    for x0, z0, x1, z1 in ((-17.4, -14.7, 17.4, -14.7), (17.5, -14.7, 17.5, 1.0), (-17.5, -14.7, -17.5, 2.0)):
        n = int(max(abs(x1 - x0), abs(z1 - z0)) / 2.4)
        for k in range(n + 1): t = k / n; b.cyl((x0 + (x1 - x0) * t, LOW - .1, z0 + (z1 - z0) * t), (x0 + (x1 - x0) * t, 1.7, z0 + (z1 - z0) * t), .025, "steel", 6)
        for y in (.05, .85, 1.66): b.cyl((x0, y, z0), (x1, y, z1), .014, "steel", 5)


@static
def roadside(b):
    b.face([(-90, LOW - .03, 26.6), (90, LOW - .03, 26.6), (90, LOW - .03, 19.4), (-90, LOW - .03, 19.4)], "asphalt"); y = LOW - .024
    for x0, x1 in ((-90, -16.8), (-11.3, 3.1), (8.2, 90)): b.face([(x0, LOW - .03, 19.45), (x1, LOW - .03, 19.45), (x1, LOW - .03, 18.3), (x0, LOW - .03, 18.3)], "asphalt")
    b.face([(-16.8, LOW - .015, 19.45), (-11.3, LOW - .015, 19.45), (-11.3, LOW - .015, 18.3), (-16.8, LOW - .015, 18.3)], "asphalt"); b.face([(3.1, LOW - .015, 19.45), (8.2, LOW - .015, 19.45), (8.2, LOW - .015, 18.3), (3.1, LOW - .015, 18.3)], "asphalt")
    for k in range(23): stripe(b, -88 + k * 8, 23, -84.5 + k * 8, 23, .13, "line_paint", y)
    for z in (19.8, 26.2): stripe(b, -90, z, 90, z, .12, "paint", y)
    for x in (-9.5, 9.2):
        for k in range(6): z = 20.3 + k * 1.05; paint(b, [(x, z + .55), (x + 2.4, z + .55), (x + 2.4, z), (x, z)], y=y)
    # Guard rail, power line, road sign
    for k in range(46): b.box((-90 + k * 4, .1, 27.5), (.1, .8, .12), "steel", .01)
    for h in (.32, .42): b.box((0, h, 27.42), (180, .09, .04), "steel", .01)
    poles = [-76, -48, -20, 8, 36, 64]
    for x in poles:
        b.cyl((x, -.3, 28.6), (x, 9.5, 28.6), .17, "kerb", 12, .11); b.box((x, 8.9, 28.6), (.1, .12, 2.2), "steel", .01); b.box((x, 8.2, 28.6), (.1, .1, 1.5), "steel", .01)
        for z in (27.7, 28.4, 29.5): b.lathe((x, 8.96, z), [(.03, 0), (.05, .02), (.03, .05), (.05, .08), (.02, .13), (0, .14)], "porcelain", 9)
        if x in (-20, 36): b.cyl((x + .34, 6.9, 28.6), (x + .34, 7.8, 28.6), .24, "steel", 14); b.box((x + .16, 7.3, 28.6), (.1, .6, .06), "steel")
    for x0, x1 in zip(poles, poles[1:]):
        for z, h in ((27.7, 9.09), (28.4, 9.09), (29.5, 9.09), (28.0, 8.26), (29.2, 8.26)):
            pts = [(x0 + (x1 - x0) * t / 8, h - 3.2 * (t / 8) * (1 - t / 8), z) for t in range(9)]
            for p, q in zip(pts, pts[1:]): b.cyl(p, q, .016, "black", 3, caps=False)
    for x in (-24, 9.6, 44):  # street lamps on this side
        b.cyl((x, LOW - .2, 18.75), (x, 6.6, 18.75), .075, "fascia", 10, .05); b.pipe([(x, 6.55, 18.75), (x, 7.0, 19.1), (x, 7.15, 20.0)], .04, "fascia", 8); b.box((x, 7.14, 20.35), (.26, .07, .8), "fascia", .02); b.box((x, 7.1, 20.4), (.18, .015, .55), "warm_lit", 0)
    b.solid((9.6, 3, 18.75), (.2, 6.4, .2), "Outside")
    b.at(-26, LOW, 18.6); [b.cyl((x, 0, 0), (x, 3.4, 0), .04, "steel", 8) for x in (-.8, .8)]; b.box((0, 2.7, .05), (2.3, 1.6, .03), "steel", .01); b.sign((0, 2.7, .07), 2.24, "route"); b.sign((0, 2.7, .03), 2.24, "route", "-z"); b.at()


def height(x, z):
    """How high the land lies beyond the road and the yard."""
    d = max(abs(x) - 84, z - 64, -z - 24, 0)
    if d <= 0: return 0
    from mathutils import noise
    n = noise.fractal(Vector((x * .011, z * .011, 3.1)), 1.0, 2.1, 4)
    return min(d * .05, 1) * (max(d - 8, 0) ** .92 * .34 * (1 + n * .8) + n * 3) if d > 0 else 0


@static
def terrain(b):
    """Grass, paddies across the road, and mountains all round, as almost everywhere in Korea."""
    y = LOW - .06
    for x0, x1, z0, z1, m in ((-17.6, -10.05, -14.8, 1.8, "leaf_ground"), (-10.05, 11.3, -14.8, -12.0, "leaf_ground"), (10.0, 11.35, -12.0, -9.6, "leaf_ground"), (-17.6, -16.9, 1.8, 6.7, "grass")): b.face([(x0, LOW - .01, z1), (x1, LOW - .01, z1), (x1, LOW - .01, z0), (x0, LOW - .01, z0)], m)
    for x0, x1, z0, z1 in ((-90, -17.4, -30, 18.5), (17.4, 90, -30, 18.5), (-17.4, 17.4, -30, -14.7), (-90, 90, 26.5, 32)): b.face([(x0, y + .05, z1), (x1, y + .05, z1), (x1, y + .05, z0), (x0, y + .05, z0)], "grass" if z0 > 0 or abs(x0 + x1) > 40 else "leaf_ground")
    # Flooded fields with low banks between them
    b.face([(-90, y - .3, 70), (90, y - .3, 70), (90, y - .3, 31), (-90, y - .3, 31)], "field")
    for i in range(7):
        for j in range(3):
            x0, z0 = -88 + i * 25.4, 33 + j * 12.2; wet = (i * 5 + j * 3) % 4 != 1
            if wet: b.face([(x0, y - .16, z0 + 11), (x0 + 24, y - .16, z0 + 11), (x0 + 24, y - .16, z0), (x0, y - .16, z0)], "paddy")
            for c, s in (((x0 + 12, y - .1, z0 - .5), (25.4, .36, .7)), ((x0 - .6, y - .1, z0 + 5.6), (.7, .36, 12.2))): b.box(c, s, "grass", .1)
    # Mountains: a coarse grid, then a ragged tree line along the crest
    step = 9; N0 = 26
    P = lambda i, j: (i * step, height(i * step, j * step + 14) + y - .1, j * step + 14)
    for i in range(-N0, N0):
        for j in range(-N0, N0):
            x, z = (i + .5) * step, (j + .5) * step + 14; r = math.hypot(x, z - 14)
            if r > step * (N0 + .5) or (abs(x) < 82 and -20 < z < 60): continue
            q = [P(i, j + 1), P(i + 1, j + 1), P(i + 1, j), P(i, j)]; b.face(q, "hill", None, True)
    rng = random.Random(5)
    for ring, (rad, size) in enumerate(((96, 4.5), (128, 5.5), (165, 7), (205, 8))):
        for k in range(int(rad * 1.9)):
            a = k / int(rad * 1.9) * math.tau + rng.uniform(-.01, .01); r = rad + rng.uniform(-9, 9); x, z = r * math.cos(a), r * math.sin(a) + 14
            if abs(x) < 90 and -28 < z < 68: continue
            h = height(x, z) + y; s = size * rng.uniform(.6, 1.3); u, v = -math.sin(a) * s * .33, math.cos(a) * s * .33
            for t in (0, .33, .62): w = 1 - t; b.face([(x - u * w, h + s * t, z - v * w), (x + u * w, h + s * t, z + v * w), (x, h + s * (t + .52), z)], "hill"); b.face([(x + u * w, h + s * t, z + v * w), (x - u * w, h + s * t, z - v * w), (x, h + s * (t + .52), z)], "hill")
    # Somebody else is awake, far away
    for k in range(26): a = rng.uniform(.35, 2.6); r = rng.uniform(74, 92); x, z = r * math.cos(a) * 1.25, r * math.sin(a) + 14; h = height(x, z) + y + rng.uniform(1.5, 4); b.box((x, h, z), (.35, .3, .35), "far_light", 0)
    for k in range(5): x, z = -46 + k * 22, 74 + (k % 2) * 5; h = height(x, z) + y; b.box((x, h + 1.6, z), (7, 3.4, 5), "plaster_far", 0); b.ext([(-4, h + 3.2), (4, h + 3.2), (0, h + 5.2)], "z", z - 3, z + 3, "roof") if k == 9 else b.box((x, h + 3.6, z), (7.8, .5, 5.8), "roof", .2); b.box((x - 1.5, h + 1.7, z - 2.52), (.9, .8, .06), "far_light", 0) if k in (1, 4) else None


@part
def fuel_pump(b):
    """Self-service pump, the same on both sides. Three nozzles each."""
    b.box((0, .05, 0), (.98, .1, .6), "black", .01); b.box((0, .52, 0), (.92, .86, .5), "white_metal", .02); b.box((0, 1.4, 0), (.92, .92, .44), "black", .02); b.box((0, 2.06, 0), (1.06, .34, .6), "white_metal", .04); b.box((0, 1.88, 0), (1.0, .03, .56), "led_warm", 0)
    b.box((-.5, 1.05, 0), (.06, 1.9, .54), "orange", .012); b.box((.5, 1.05, 0), (.06, 1.9, .54), "white_metal", .012)
    for s, to in ((1, "+z"), (-1, "-z")):
        b.sign((0, 2.07, s * .303), .98, "brand", to, .15, "signs_lit"); b.box((-s * .15, 1.4, s * .225), (.56, .84, .02), "dark_plastic", .008); b.sign((-s * .15, 1.4, s * .237), .52, "pump", to, .8, "signs_lit"); b.face([(-.46 * s, .1, s * .253), (.46 * s, .1, s * .253), (.46 * s, .36, s * .253), (-.46 * s, .62, s * .253)], "orange"); b.box((0, .9, s * .28), (.86, .03, .1), "steel", .006)
        for k, m in enumerate(("line_paint", "white_metal", "green_metal")):
            x = s * (.23 + k * .095)
            b.box((x, 1.3, s * .235), (.082, .5, .03), "black", .008); b.box((x, 1.36, s * .29), (.034, .15, .06), m, .012); b.box((x, 1.25, s * .3), (.026, .13, .03), "black", .008); b.pipe([(x, 1.42, s * .3), (x, 1.49, s * .3), (x, 1.53, s * .25)], .011, "chrome", 8); b.pipe([(x, 1.3, s * .32), (x, 1.24, s * .335), (x, 1.19, s * .31)], .005, "chrome", 5)
            out = .09 + k * .035; low = .46 - k * .1
            hose = [(x, 1.2, s * .31)] + [(x + s * .02 * math.sin(t * math.pi), 1.2 + (1.9 - 1.2) * t - (1.2 - low + .35) * math.sin(t * math.pi) ** 1.1, s * (.3 + out * 1.6 * math.sin(t * math.pi))) for t in (i / 14 for i in range(1, 14))] + [(x, 1.9, s * .27)]
            b.pipe(hose, .013, "rubber", 8)


@part
def air_pump(b):
    b.box((0, .08, 0), (.7, .16, .5), "kerb", .02); b.box((0, .85, 0), (.5, 1.4, .36), "red", .03); b.sign((0, 1.24, .183), .4, "air", mat="signs_lit"); b.cyl((0, .82, .18), (0, .82, .22), .09, "black", 18); b.cyl((0, .82, .22), (0, .82, .224), .075, "paper", 18); b.box((.03, .84, .227), (.06, .008, .003), "red", 0)
    for k in range(4): b.lathe((.3, .5 + k * .04, 0), [(.13, 0), (.15, .018), (.13, .036)], "rubber", 18)
    b.pipe([(.25, .3, .0), (.34, .12, .2), (.1, .1, .42), (-.2, .1, .4)], .014, "rubber", 8); b.box((0, 1.6, 0), (.54, .08, .4), "white_metal", .02)


def clump(b, rng, c, r, n, mat, size):
    """Leaf cards facing every way around a point."""
    for _ in range(n):
        d = Vector((rng.gauss(0, 1), rng.gauss(0, .7), rng.gauss(0, 1))).normalized(); o = Vector(c) + Vector((d.x * r, d.y * r * .6, d.z * r)) * rng.uniform(.35, 1); u = d.cross(Vector((rng.uniform(-.4, .4), 1, rng.uniform(-.4, .4)))).normalized(); v = (u.cross(d) * -1 + d * .5).normalized(); s = size * rng.uniform(.75, 1.25)
        if v.y < 0: v = -v
        b.face([tuple(o - u * s / 2 - v * s * .4), tuple(o + u * s / 2 - v * s * .4), tuple(o + u * s / 2 + v * s * .6), tuple(o - u * s / 2 + v * s * .6)], mat, [(0, 0), (1, 0), (1, 1), (0, 1)], True)


def red_pine(b, seed, tall):
    """Korean red pine: a crooked trunk with its needles in flat clouds near the top."""
    rng = random.Random(seed); pts = [Vector((0, -.2, 0))]; lean = Vector((rng.uniform(-.1, .1), 0, rng.uniform(-.1, .1)))
    for i in range(1, 9): lean += Vector((rng.uniform(-.07, .07), 0, rng.uniform(-.07, .07))); pts.append(pts[-1] + Vector((lean.x, 1, lean.z)) * tall / 8)
    for i, (p, q) in enumerate(zip(pts, pts[1:])): r = lambda k: tall * .021 * (1 - k / 9.5); b.cyl(tuple(p), tuple(q), r(i), "bark", 8, r(i + 1), caps=False)
    for i in range(12):
        t = .5 + .5 * i / 11; k = t * 8 - .01; p = pts[int(k)].lerp(pts[int(k) + 1], k % 1); a = i * 2.4 + rng.uniform(-.4, .4); l = tall * .27 * (1.15 - t * .75) * rng.uniform(.7, 1.15); e = p + Vector((math.cos(a) * l, l * rng.uniform(.05, .35), math.sin(a) * l))
        b.cyl(tuple(p), tuple(e), tall * .008, "bark", 5, tall * .003, caps=False); clump(b, rng, e, l * .42 + .25, 7, "needles", tall * .17); clump(b, rng, p.lerp(e, .6), l * .3 + .2, 4, "needles", tall * .14)
    clump(b, rng, pts[-1], tall * .1, 8, "needles", tall * .16)


def broadleaf(b, seed, tall):
    rng = random.Random(seed); b.cyl((0, -.2, 0), (.1, tall * .4, 0), tall * .024, "bark", 8, tall * .016, caps=False); top = Vector((.1, tall * .4, 0))
    for i in range(9):
        a = i * 2.4; up = rng.uniform(.35, 1.0); l = tall * .34 * rng.uniform(.75, 1.1); e = top + Vector((math.cos(a) * l * (1.2 - up), l * up * 1.5, math.sin(a) * l * (1.2 - up)))
        b.cyl(tuple(top), tuple(e), tall * .012, "bark", 5, tall * .003, caps=False); clump(b, rng, e, tall * .13, 9, "leaves", tall * .19); clump(b, rng, top.lerp(e, .6), tall * .1, 5, "leaves", tall * .16)


@part
def pine_a(b): red_pine(b, 3, 9.5)
@part
def pine_b(b): red_pine(b, 8, 7.2)
@part
def tree_a(b): broadleaf(b, 5, 7.0)
@part
def bush(b): clump(b, random.Random(2), (0, .4, 0), .45, 14, "leaves", .8)


@part
def grass_tuft(b):
    for k in range(3): a = k * math.pi / 3; c, s = math.cos(a) * .22, math.sin(a) * .22; b.face([(-c, -.03, -s), (c, -.03, s), (c, .34, s), (-c, .34, -s)], "grass_blades", [(0, 0), (1, 0), (1, 1), (0, 1)], True)


# --- Which piece of the map a face belongs to. Lamps and the view then only pay for what they touch.
def room(x, z):
    if z < -8.9 and -3.85 < x < .8: return "cold"
    if z < -8.9 and .8 <= x < 4.15: return "storage"
    if z < -7.7 and 4.15 <= x < 7.15: return "staff"
    if z < -7.7 and x >= 7.15: return "office"
    if x > 5.5: return "hall" if z < -5.85 else "toilet"
    return "a" if x < -3.4 else "b" if x < 1 else "c"


OUTSIDE = {"exterior": 7, "walkway": 12, "forecourt": 9, "roadside": 45, "terrain": 60}


def chunks(b):
    parts = {}
    for f in b.faces:
        n = len(f[0]); x, y, z = (sum(p[i] for p in f[0]) / n for i in range(3))
        key = room(x, z) if b.name not in OUTSIDE else "%d_%d" % (math.floor(x / OUTSIDE[b.name]) + 20, math.floor(z / OUTSIDE[b.name]) + 20)
        parts.setdefault(key.replace("-", "m"), []).append(f)
    for key, faces in parts.items():
        piece = Build(f"{b.name}_{key}"); piece.faces = faces
        yield piece


def build_station(out, only=None, solids=None):
    """only: names to rebuild. solids: where to write what things bump into."""
    col = bpy.data.collections.get("Station") or bpy.data.collections.new("Station")
    if col.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(col)
    for ob in list(col.objects):
        if only is None or ob.name in only or ob.get("piece") in only: bpy.data.objects.remove(ob)
    SOLIDS.clear(); world = {}
    for name, f in STATIC.items():
        b = Build(name); f(b)
        if only and name not in only: continue
        b.split({"roadside": 9, "forecourt": 2.2, "walkway": 1.5, "terrain": 30, "exterior": .9}.get(name, .6))
        world[name] = [piece.make(col) for piece in chunks(b)]
        for ob in world[name]: ob["piece"] = name
    if solids: json.dump(SOLIDS, open(solids, "w"))
    if world:
        shade([ob for name, pieces in world.items() if name != "terrain" for ob in pieces])
        for name, pieces in world.items(): export(pieces, f"{out}/{name}.glb")
    for i, (name, f) in enumerate(PARTS.items()):
        if only and name not in only: continue
        b = Build(name); f(b); ob = b.make(col)
        if not name.startswith(("pine", "tree", "bush", "grass")): shade([ob], .35, 14, .55)
        export([ob], f"{out}/{name}.glb"); ob.location = (24 + i % 8 * 5, i // 8 * 5 - 14, 0)
    return {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in col.objects}
