"""The four monsters. Our own designs, each made out of something that belongs in the shop. Run after entities.py.

The Reacher: a starved giant with a mouth from crown to chin, and people's arms where antlers would be.
The Shelf Crawler: somebody bent over backwards, running on hands, belly open like a trap.
The Last Clerk: still in the apron, head bandaged in till roll, with more of it coming out of the mouth.
The Stockman: a pallet of people under stretch film, with a carton for a head.
"""
import math
import numpy as np

FLESH, RAW, NAIL = (.55, .46, .41), (.34, .05, .045), (.4, .33, .26)
unit = lambda v: np.array(v, float) / np.linalg.norm(v)


def turned(v, axis, a):
    v, axis = np.array(v, float), unit(axis); return v * math.cos(a) + np.cross(axis, v) * math.sin(a) + axis * (axis @ v) * (1 - math.cos(a))


def grip(w, along, palm, s=1.0, col=FLESH, side=1, curl=.5, spread=.2, reach=1.0, tip=NAIL, k=.007, thumb=True, claw=0.0):
    """A human hand at a wrist: fingers run `along`, the palm faces `palm`. side says where the thumb is."""
    w, f, n = np.array(w, float), unit(along), unit(palm); n = unit(n - f * (n @ f)); r = np.cross(f, n) * side; dk = tuple(c * .7 for c in col)
    at = lambda a, b, c: tuple(w + (f * a + r * b + n * c) * s)
    q = [cap(at(.0, 0, 0), at(.045, .004, .002), .021 * s, .03 * s, col=col, k=.012 * s), cap(at(.05, -.024, 0), at(.05, .026, 0), .019 * s, .019 * s, col=col, k=.014 * s)]
    q += [cap(at(.02, y * .5, -.014), at(.08, y, -.012), .005 * s, col=col, k=.008 * s) for y in (-.024, -.008, .009, .026)]
    for i, l in enumerate((.92, 1.06, 1.0, .76)):
        y = .027 - i * .0185; d = turned(f, n, -side * spread * (1.5 - i) * .5); p = w + (f * .078 + r * y) * s; pts = [p]
        for j, (seg, bend) in enumerate(((.043, .5), (.028, 1.0), (.022, .9))):
            d = turned(d, np.cross(d, n), curl * bend); p = p + d * seg * l * s * reach; pts.append(p)
        q += chain([tuple(v) for v in pts], [.0095 * s, .0088 * s, .0078 * s, .0062 * s], col=col, k=k * s) + [ell(tuple(v), .0104 * s, col=dk, k=.006 * s) for v in pts[1:3]]
        q.append(cap(tuple(pts[-1] - n * .003 * s), tuple(pts[-1] + d * (.007 + claw) * s - n * .002 * s), .0055 * s, .003 * s if not claw else .0008, col=tip, k=.002))
    if thumb:
        d = unit(f * .55 + r * .75 + n * .3); p = w + (f * .012 + r * .024) * s; pts = [p]
        for seg in (.042, .03, .024): p = p + d * seg * s; pts.append(p); d = unit(d * .75 + f * .35 + n * curl * .4)
        q += chain([tuple(v) for v in pts], [.013 * s, .011 * s, .0095 * s, .007 * s], col=col, k=k * s); q.append(cap(tuple(pts[-1]), tuple(pts[-1] + d * .006 * s), .006 * s, .003 * s, col=tip, k=.002))
    return q


def veins(rng, n, near, span, col=(.3, .2, .26), r=.0032):
    """Cords standing up under the skin. near(t, a) gives a point on it."""
    q = []
    for _ in range(n):
        a, t = rng.uniform(-3, 3), rng.uniform(*span); pts = []
        for _ in range(5): pts.append(near(t, a)); t += (span[1] - span[0]) * rng.uniform(.06, .14); a += rng.uniform(-.35, .35)
        q += chain(pts, [r] * 5, col=col, k=.006)
    return q


def belt(_, axis, at, half, col):
    """A dark strap painted right round, across one axis."""
    return _p(lambda p: np.abs(p[:, axis] - at) - half, (0, 0, 0), (0, 0, 0), col, "paint", .004, "body")


def molars(points, inward, size, col=(.8, .72, .54), k=.0015, seed=0):
    """Blunt human teeth along a line, each leaning its own way."""
    rng = np.random.default_rng(seed); q = []
    for p, d in zip(points, inward):
        p, d = np.array(p, float), unit(np.array(d, float) + rng.normal(0, .13, 3)); l = size * rng.uniform(1.4, 2.1); r = size * rng.uniform(.42, .55)
        shade = rng.uniform(.65, 1.05); q.append(cap(tuple(p), tuple(p + d * l), r, r * .82, col=tuple(min(c * shade, 1) for c in col), k=k)); q.append(ell(tuple(p), r * 1.5, col=(.42, .1, .1), k=.003))
    return q


def face(at, s=1.0, yaw=0, pitch=0, roll=0, col=FLESH, gape=1.0, eyes=(.75, .74, .68), film=False):
    """A dead person's face looking along +y: brow, nose, cheekbones, milky eyes, an open mouth."""
    R, at = rot(pitch, 0, yaw) @ rot(0, roll, 0), np.array(at, float); dk = tuple(c * .5 for c in col)
    P = lambda x, y, z: tuple(at + R @ np.array((x, y, z)) * s)
    E = lambda c, r, **kw: ell(P(*c), tuple(v * s for v in r), R=R, **kw)
    C = lambda a, b, r, r1=None, **kw: cap(P(*a), P(*b), r * s, (r if r1 is None else r1) * s, **kw)
    drop = .045 * gape
    q = [E((0, -.015, .05), (.077, .092, .088), col=col, k=.02 * s), E((0, .022, -.03), (.058, .062, .07), col=col, k=.03 * s), E((0, .03, -.082 - drop), (.036, .042, .03), col=col, k=.03 * s),
         *mirror(lambda m: [C((m * .04, .045, -.05), (m * .03, .05, -.08 - drop), .017, .014, col=col, k=.02 * s), C((m * .012, .079, .034), (m * .05, .062, .036), .0115, .009, col=col, k=.012 * s), E((m * .05, .05, -.012), (.018, .018, .013), col=col, k=.016 * s)]),
         *mirror(lambda m: [E((m * .031, .084, .012), (.021, .024, .016), op="sub", col=dk, k=.009 * s), E((m * .031, .062, .012), (.0155, .0155, .0145), col=eyes, k=.001), C((m * .017, .078, .022), (m * .046, .069, .018), .0055, col=col, k=.004 * s), C((m * .018, .076, .0), (m * .046, .069, .003), .004, col=dk, k=.004 * s)]),
         C((0, .08, .02), (0, .1, -.018), .0075, .011, col=col, k=.01 * s), *mirror(lambda m: [E((m * .009, .096, -.021), (.0075, .009, .0065), col=col, k=.005 * s), E((m * .0065, .1, -.027), (.0035, .006, .003), op="sub", col=DARK, k=.002)])]
    h = .012 + drop * .85
    q += [E((0, .07, -.055 - drop * .5), (.027, .042, h), op="sub", col=(.05, .012, .012), k=.007 * s), E((0, .03, -.055 - drop * .5), (.022, .03, h), op="sub", col=DARK, k=.004 * s)]
    if gape > .3:
        q += molars([P(.0205 * math.sin(t), .055 + .024 * math.cos(t), -.055 - drop * .5 + h * .78) for t in np.linspace(-1.1, 1.1, 8)], [R @ np.array((0, 0, -1))] * 8, .0056 * s, seed=3)
        q += molars([P(.018 * math.sin(t), .053 + .022 * math.cos(t), -.055 - drop * .5 - h * .8) for t in np.linspace(-1.0, 1.0, 7)], [R @ np.array((0, 0, 1))] * 7, .005 * s, seed=4)
    return q


def long_arm():
    sk, dk, br, rng = (.5, .44, .4), (.27, .21, .2), (.38, .25, .29), np.random.default_rng(5)
    skin = [grain(dk, (9, 9, 5), .56, .3), grain(br, (15, 15, 9), .68, .16, 11), grain((.62, .56, .5), (30, 30, 60), .74, .12, 6)]
    belly = lambda t, a: (.105 * math.sin(a), -.02 + .075 * math.cos(a), t)
    torso = [ell((0, -.02, 1.99), (.165, .1, .13), col=sk, k=.06), cap((-.2, -.03, 2.07), (.2, -.03, 2.07), .043, col=sk, k=.07), ell((0, -.01, 1.8), (.125, .088, .15), col=sk, k=.06),
             cap((0, -.035, 1.72), (0, -.025, 1.42), .062, .066, col=sk, k=.06), ell((0, -.01, 1.36), (.115, .07, .075), col=sk, k=.05), *mirror(lambda s: [ell((s * .09, .03, 1.4), (.035, .03, .05), col=sk, k=.025, R=rot(0, s * 25, 0))]),
             ell((0, .1, 1.56), (.09, .075, .15), op="sub", col=dk, k=.06),
             *ribs((0, -.005, 2.02), .15, .108, sk, 10, .036, .0095), *[ell((0, -.115 + .05 * (i / 13), 2.06 - i * .052), (.013, .023, .017), col=(.58, .5, .44), k=.012) for i in range(14)],
             *mirror(lambda s: [cap((s * .012, .075, 2.07), (s * .19, .02, 2.1), .013, col=sk, k=.014), ell((s * .1, -.1, 1.96), (.055, .02, .09), col=sk, k=.03, R=rot(0, 0, s * 12))]),
             *veins(rng, 12, belly, (1.4, 1.95)), *skin,
             # what has run down from the mouth
             *[cap((x, .1 + rng.uniform(-.01, .01), 2.08), (x * 1.2, .09, 2.08 - l), .012, .003, op="paint", col=(.16, .03, .03), k=.012) for x, l in ((0, .5), (.03, .3), (-.035, .38), (.07, .2), (-.06, .16))]]
    c = (0, .1, 2.34); z0 = 2.34
    seam = lambda t: (.034 * math.sin(math.pi * min(max(t, 0), 1)) ** .7, .168 - .3 * (t - .5) ** 2 * .5, z0 + .125 - t * .25)       # t runs from crown to chin
    head = [*chain([(0, -.03, 2.08), (0, .0, 2.17), (0, .05, 2.26)], [.058, .045, .046], col=sk, k=.03), *mirror(lambda s: [cap((s * .03, .03, 2.09), (s * .042, .075, 2.24), .011, col=sk, k=.012)]),
            ell((0, .06, z0 + .03), (.082, .108, .118), col=sk, k=.03), ell((0, .1, z0 - .06), (.06, .07, .08), col=sk, k=.03),
            # skin grown over where eyes should be
            *mirror(lambda s: [ell((s * .058, .135, z0 + .03), (.02, .02, .017), op="sub", col=dk, k=.02), cap((s * .043, .152, z0 + .055), (s * .075, .115, z0 + .05), .009, col=sk, k=.012), ell((s * .062, .115, z0 - .02), (.022, .03, .016), col=sk, k=.018)]), *skin,
            ell((0, .165, z0), (.05, .06, .135), op="paint", col=RAW, k=.02), ell((0, .16, z0 + .0), (.034, .085, .122), op="sub", col=(.1, .012, .012), k=.012), ell((0, .1, z0), (.026, .07, .1), op="sub", col=DARK, k=.006),
            *[q for s in (-1, 1) for q in molars([(s * (seam(t)[0] + .006), seam(t)[1] - .012, seam(t)[2]) for t in np.linspace(.1, .74, 11)], [(-s, .25, 0)] * 11, .0088, seed=int(s) + 7)],
            *[q for s in (-1, 1) for q in molars([(s * (seam(t)[0] * .8 + .004), seam(t)[1] - .045, seam(t)[2]) for t in np.linspace(.18, .7, 8)], [(-s, .4, 0)] * 8, .0075, col=(.6, .5, .36), seed=int(s) + 20)]]
    # The antlers: two bare arms growing out of the skull, a smaller one out of each elbow
    for s in (-1, 1):
        b, e, w = (s * .045, .03, 2.43), (s * .19, -.03, 2.52), (s * .235, .03, 2.69); e2, w2 = (s * .3, .03, 2.5), (s * .36, .08, 2.6)
        head += [ell(b, (.035, .035, .028), col=RAW, k=.02), *chain([b, (s * .12, -.01, 2.5), e], [.03, .027, .022], col=sk, k=.02), ell(e, .026, col=sk, k=.012), *chain([e, (s * .22, .0, 2.61), w], [.024, .024, .0145], col=sk, k=.012),
                 *chain([e, e2, w2], [.02, .017, .011], col=sk, k=.014), *grip(w, (s * .1, .18, 1), (-s * .5, 1, 0), 1.0, sk, -s, .42, .5), *grip(w2, (s * .5, .35, .8), (0, 1, -.3), .72, sk, -s, .55, .6)]
    head += [grain(dk, (10, 10, 10), .62, .2, 9)]
    jaw = [*mirror(lambda s: chain([(s * .052, .09, z0 - .06), (s * .046, .13, z0 - .105), (s * .012, .168, z0 - .135)], [.02, .021, .022], col=sk, k=.02)), ell((0, .13, z0 - .11), (.034, .045, .024), col=RAW, k=.015), *skin,
           *molars([(.033 * math.sin(t), .125 + .038 * math.cos(t), z0 - .108) for t in np.linspace(-1.3, 1.3, 8)], [(0, .05, 1)] * 8, .0085, seed=31),
           *chain([(0, .1, z0 - .09), (0, .16, z0 - .085), (.006, .185, z0 - .13), (.012, .18, z0 - .2)], [.018, .017, .013, .006], col=(.32, .06, .08), k=.008)]
    parts = [part("Torso", torso, (0, 0, 1.31), voxel=.0085, tris=4600, rough=.004, rough_scale=26), part("Head", head, (0, -.01, 2.1), "Torso", .0052, 7600, rough=.0016, rough_scale=60),
             part("Jaw", jaw, (0, .07, z0 - .05), "Head", .0045, 1300),
             # looking out from the back of the throat
             part("Eyes", mirror(lambda s: [ell((s * .0125, .128, z0 + .035), .0062, col=(1, .93, .75), mat="glow")]), c, "Head", .0016, 90, grime=0)]
    for s, n in ((-1, "L"), (1, "R")):
        a, m, e, f1, w = (s * .22, -.03, 2.06), (s * .285, -.06, 1.76), (s * .32, -.11, 1.43), (s * .335, -.02, 1.1), (s * .3, .1, .72)
        arm = lambda t, a_, s=s: (s * (.33 - .02 * t) + .036 * math.sin(a_), -.06 + .13 * t + .036 * math.cos(a_), 1.35 - .55 * t)
        parts += [part("Arm" + n, [ell(a, (.058, .062, .07), col=sk, k=.04), *chain([a, m, e], [.045, .036, .029], col=sk, k=.03), ell(e, .036, col=sk, k=.015), *skin], a, "Torso", .0085, 700, rough=.004),
                  part("Fore" + n, [*chain([e, f1, w], [.032, .034, .019], col=sk, k=.02), *veins(rng, 5, arm, (.05, .8)), *skin, ell((w[0], w[1], .55), (.13, .17, .22), op="paint", col=(.2, .12, .12), k=.16),
                                    *grip(w, (-s * .05, .06, -1), (-s, .3, 0), 2.1, (.33, .25, .23), -s, .13, .32, 1.55, (.09, .07, .06), claw=.018)], e, "Arm" + n, .0062, 2400, rough=.002)]
        h, k_, f = (s * .08, 0, 1.33), (s * .12, .09, .76), (s * .1, -.05, .1)
        parts += [part("Leg" + n, [*chain([h, (s * .11, .05, 1.08), k_], [.05, .046, .034], col=sk, k=.03), ell(k_, (.038, .042, .046), col=sk, k=.02), *skin], h, "Torso", .0105, 520, rough=.005),
                  part("Shin" + n, [*chain([k_, (s * .115, .0, .46), f], [.034, .031, .018], col=sk, k=.02), *skin, cap(f, (s * .1, .07, .04), .022, .024, col=dk, k=.02), ell((s * .1, -.08, .03), (.022, .03, .026), col=dk, k=.02),
                                    *[cap((s * .1 + (t - 2) * .016, .1, .03), (s * .1 + (t - 2) * .021, .16 - abs(t - 2) * .012, .012), .0105, .007, col=dk, k=.006) for t in range(5)]], k_, "Leg" + n, .0075, 900)]
    return parts


def shelf_crawler():
    sk, dk, red, rng = (.52, .48, .46), (.24, .19, .2), (.36, .045, .04), np.random.default_rng(12)
    skin = [grain(dk, (8, 8, 11), .57, .28, 2), grain((.4, .26, .32), (17, 17, 17), .69, .14, 7)]
    # On its back, belly to the ceiling. The front is +y.
    torso = [*chain([(0, .24, .5), (0, .05, .57), (0, -.16, .6), (0, -.36, .53)], [.115, .125, .1, .1], col=sk, k=.07), *mirror(lambda s: [ell((s * .15, .22, .5), (.075, .075, .07), col=sk, k=.05), ell((s * .1, -.36, .52), (.07, .08, .07), col=sk, k=.05), ell((s * .085, -.29, .6), (.03, .05, .03), col=sk, k=.02)]),
             *[ell((0, .22 - i * .066, .425 + .1 * math.sin(i / 8 * 3.1)), (.016, .024, .018), col=(.6, .55, .5), k=.014) for i in range(9)], *skin,
             # the belly has come open
             ell((0, .03, .7), (.12, .25, .15), op="paint", col=(.42, .1, .09), k=.05), ell((0, .03, .7), (.085, .215, .13), op="sub", col=red, k=.03), ell((0, .03, .64), (.05, .16, .07), op="sub", col=(.05, .008, .008), k=.02),
             *chain([(.02, .16, .6), (-.03, .09, .61), (.03, .02, .6), (-.02, -.05, .61), (.02, -.12, .61)], [.026, .03, .027, .03, .022], col=(.4, .1, .11), k=.01)]
    for i in range(7):
        y, l = .215 - i * .062, 1 - abs(i - 2.6) * .1
        for s in (-1, 1):
            j = rng.uniform(-.018, .018); torso += chain([(s * .1, y, .62), (s * .155, y + j, .7), (s * .15, y + j * 1.5 + .012, .7 + .1 * l), (s * .085, y + j * 2 + .02, .72 + .165 * l)], [.012, .0125, .0095, .0015], col=(.78, .7, .52), k=.004)
            torso.append(ell((s * .1, y, .625), .019, col=(.4, .09, .08), k=.012))
    # The head hangs upside down: chin up, crown to the floor.
    c = (0, .46, .4); up = lambda a, b, d: (a, c[1] + b, c[2] - d)
    head = [*chain([(0, .27, .5), (0, .35, .5), (0, .42, .46)], [.055, .044, .046], col=sk, k=.03), *mirror(lambda s: [cap((s * .03, .29, .54), (s * .035, .43, .5), .011, col=sk, k=.012)]),
            ell(up(0, -.01, .045), (.079, .094, .092), col=sk, k=.03), ell(up(0, .03, -.03), (.06, .06, .06), col=sk, k=.03),
            *mirror(lambda s: [cap(up(s * .01, .08, .036), up(s * .055, .06, .043), .0115, col=sk, k=.012), ell(up(s * .055, .05, -.012), (.019, .02, .014), col=sk, k=.016)]), cap(up(0, .08, .02), up(0, .102, -.02), .0075, .011, col=sk, k=.01), *skin,
            *mirror(lambda s: [ell(up(s * .034, .088, .012), (.026, .03, .023), op="sub", col=(.12, .05, .06), k=.01)]),
            # a smile that goes back to the ears
            *[ell(up(.066 * math.sin(t), .02 + .068 * math.cos(t), -.055 + .03 * (1 - math.cos(t))), (.017, .02, .015), op="sub", col=(.08, .01, .01), k=.006) for t in np.linspace(-1.45, 1.45, 13)],
            *molars([up(.06 * math.sin(t), .02 + .063 * math.cos(t), -.041 + .03 * (1 - math.cos(t))) for t in np.linspace(-1.35, 1.35, 16)], [(0, .1, 1)] * 16, .0072, seed=5)]
    hair = []
    for i in range(46):
        a = rng.uniform(-2.9, 2.9) if i > 9 else rng.uniform(-.5, .5); x, y = math.sin(a), math.cos(a); l = rng.uniform(.0, .06); r0 = .074
        hair += chain([(x * r0 * .8, c[1] - .01 + y * r0, c[2] - .07), (x * r0 * 1.05, c[1] - .01 + y * r0 * 1.1, c[2] - .15), (x * r0 * rng.uniform(.6, 1.3), c[1] + y * r0 * rng.uniform(.6, 1.3) - .03, .13), (x * .1, c[1] - .09 + y * .1 - l, .02)], [.013, .012, .009, .002], col=(.035, .03, .034), k=.006)
    head += [ell(up(0, -.02, .07), (.084, .094, .078), col=(.035, .03, .034), k=.006), *hair]
    jaw = [*mirror(lambda s: chain([up(s * .06, .015, -.06), up(s * .05, .05, -.095), up(s * .014, .085, -.112)], [.015, .016, .017], col=sk, k=.016)), ell(up(0, .04, -.09), (.038, .045, .016), col=red, k=.012), *skin,
           *molars([up(.052 * math.sin(t), .024 + .062 * math.cos(t), -.092 + .022 * (1 - math.cos(t))) for t in np.linspace(-1.2, 1.2, 14)], [(0, .1, -1)] * 14, .0068, seed=6)]
    eye = lambda s: [ell(up(s * .033, .07, .012), .0148, col=(.42, .38, .3), mat="glow"), ell(up(s * .033, .083, .012), (.0085, .006, .0085), col=(.12, .02, .015), op="paint", k=.002), ell(up(s * .033, .085, .012), .0042, col=(.01, .01, .01), op="paint", k=.001)]
    parts = [part("Torso", torso, (0, -.1, .52), voxel=.0085, tris=5200, rough=.004, rough_scale=26), part("Head", head, (0, .28, .5), "Torso", .0056, 6200, rough=.0015, rough_scale=50),
             part("Jaw", jaw, up(0, .0, -.05), "Head", .0045, 1400), part("Eyes", mirror(eye), c, "Head", .0026, 260, grime=0)]
    # Shoulders and hips turned the wrong way round, so that the palms are down
    for i, (a, e, w, ra) in enumerate((((.17, .22, .5), (.4, .3, .62), (.47, .56, .055), .043), ((.12, -.37, .52), (.36, -.44, .66), (.42, -.74, .055), .052))):
        for s, n in ((-1, "L"), (1, "R")):
            M = lambda v: (s * v[0], v[1], v[2]); mid = tuple((np.array(M(e)) * .5 + np.array(M(w)) * .5) + np.array((s * .02, 0, .015)))
            out = unit((s * .3, 1 if i == 0 else -.85, -.03)); near = lambda t, b: tuple(np.array(M(e)) * (1 - t) + np.array(M(w)) * t + np.array((.03 * math.sin(b), .03 * math.cos(b), 0)))
            parts += [part("Arm%s%d" % (n, i), [ell(M(a), ra * 1.35, col=sk, k=.03), cap(M(a), M(e), ra, ra * .7, col=sk, k=.03), ell(M(e), ra * .9, col=(.6, .54, .5), k=.012), *skin], M(a), "Torso", .0095, 620, rough=.004),
                      part("Fore%s%d" % (n, i), [*chain([M(e), mid, M(w)], [ra * .72, ra * .74, ra * .45], col=sk, k=.02), *veins(rng, 4, near, (.08, .85)), *skin, *grip(M(w), out, (0, .03, -1), 1.45 if i == 0 else 1.3, (.4, .33, .32), -s if i == 0 else s, .16, .75, 1.25, (.12, .08, .07), claw=.012)],
                           M(e), "Arm%s%d" % (n, i), .0058, 1900, rough=.002)]
    return parts


def last_clerk():
    sk, dk, ap, sh, rng = (.47, .47, .44), (.25, .2, .24), (.62, .22, .05), (.3, .32, .34), np.random.default_rng(9)
    skin = [grain(dk, (10, 10, 7), .57, .25), grain((.32, .3, .36), (18, 18, 12), .7, .12, 8)]
    torso = [ell((0, -.01, 1.27), (.15, .098, .19), col=sh, k=.05), cap((-.165, -.01, 1.42), (.165, -.01, 1.42), .05, col=sh, k=.05), ell((0, .01, 1.06), (.128, .1, .15), col=sh, k=.05), cap((0, -.02, 1.44), (0, 0, 1.49), .058, .054, col=sh, k=.02),
             cap((-.075, 0, .95), (.075, 0, .95), .09, col=(.07, .075, .09), k=.02), *[cap((s * .02, .075, 1.47), (s * .075, .055, 1.42), .013, .008, col=sh, k=.006) for s in (-1, 1)],
             # apron over the shirt, soaked down the front
             box((0, .1, 1.09), (.125, .016, .23), .014, col=ap, k=.012), box((0, .108, .8), (.165, .014, .15), .012, col=ap, k=.02), *[cap((s * .1, .1, 1.3), (s * .055, .05, 1.47), .012, col=ap, k=.005) for s in (-1, 1)], *[cap((s * .12, .1, 1.02), (s * .15, -.04, 1.04), .011, col=ap, k=.006) for s in (-1, 1)],
             *[cap((x, .118, .93), (x * 1.3, .122, .66), .007, .014, col=tuple(v * .75 for v in ap), k=.012) for x in (-.1, -.05, .01, .06, .115)],
             grain((.16, .1, .07), (12, 12, 5), .6, .3, 4), *[cap((x, .115, 1.34), (x * 1.3, .12, 1.34 - l), .022, .006, op="paint", col=(.07, .025, .02), k=.03) for x, l in ((0, .6), (.05, .35), (-.045, .45), (.09, .2))],
             box((-.066, .122, 1.24), (.036, .006, .016), .002, col=(.86, .86, .82), k=.002), box((-.066, .128, 1.236), (.028, .004, .0035), .001, op="paint", col=DARK, k=.001, R=rot(0, 9)), box((-.066, .128, 1.243), (.024, .004, .003), .001, op="paint", col=DARK, k=.001, R=rot(0, -14)),
             box((-.066, .128, 1.252), (.036, .004, .005), .001, op="paint", col=(.85, .32, .04), k=.001)]
    # The head is bandaged in till roll. It keeps coming out of the mouth.
    c = (0, .035, 1.68); P = lambda a, b, d: (a, c[1] + b, c[2] + d); T = dict(mat="paper")
    pale = lambda k: tuple(v * k for v in (.6, .58, .51))
    base = [ell(P(0, -.014, .045), (.084, .102, .1), col=sk, k=.03), ell(P(0, .028, -.04), (.062, .067, .07), col=sk, k=.03), *mirror(lambda s: [cap(P(s * .01, .08, .038), P(s * .052, .062, .038), .012, col=sk, k=.014), ell(P(s * .052, .052, -.012), (.019, .019, .014), col=sk, k=.016)]),
            cap(P(0, .078, .02), P(0, .1, -.018), .008, .0115, col=sk, k=.01)]
    skull_at = lambda q: evaluate(base, q)

    def wound(n, off, half, thick, shade):
        """One turn of paper round the head, across the direction n."""
        n = unit(n); m = np.array(P(0, .0, .0)); return _p(lambda q: np.maximum(np.abs(skull_at(q) - thick) - .0022, np.abs((q - m) @ n - off - .006 * np.sin(q[:, 0] * 31 + off * 90)) - half), (-.12, -.12, 1.52), (.12, .18, 1.86), pale(shade), "add", .0025, "paper")
    turns = [wound(*v) for v in (((.1, .1, 1), .092, .024, .004, .95), ((-.3, -.2, 1), .058, .022, .007, 1.0), ((.42, .25, 1), .04, .018, .009, .88), ((-.12, -.55, 1), .1, .022, .006, .92), ((.75, -.1, 1), -.03, .02, .008, 1.0),
                                    ((-.5, .3, 1), -.024, .013, .005, .9), ((.16, .7, 1), -.072, .017, .006, .97), ((-.8, -.15, .7), .045, .02, .010, .94), ((1, .1, .15), .02, .016, .012, .9))]

    def ribbon(points, width, side=(1, 0, 0), shade=1.0):
        """A strip of paper hanging through the points."""
        q = []
        for a, b in zip(points, points[1:]):
            a, b = np.array(a, float), np.array(b, float); d = b - a; l = np.linalg.norm(d); z = d / l; x = unit(np.array(side, float) - z * (np.array(side) @ z)); R = np.stack([x, np.cross(z, x), z], 1)
            q.append(box(tuple((a + b) / 2), (width, .0026, l / 2 + .003), .002, col=pale(shade), k=.004, R=R, **T))
        return q
    head = [cap((0, -.01, 1.44), (0, .0, 1.56), .048, .05, col=sk, k=.02), *base, *skin, *[wound((.2, .1, 1), -.15 - i * .022, .012, .004, .9) for i in range(0)],
            *mirror(lambda s: [ell(P(s * .033, .088, .012), (.025, .03, .021), op="sub", col=(.07, .03, .035), k=.01)]), *turns,
            # the wrappings are stained from underneath
            ell(P(-.036, .1, .01), (.034, .05, .04), op="paint", col=(.26, .09, .06), k=.03), ell(P(-.03, .1, -.03), (.016, .05, .06), op="paint", col=(.3, .12, .08), k=.02), grain((.42, .36, .27), (13, 13, 9), .66, .2, 3), grain((.45, .44, .41), (8, 8, 190), .66, .05, 17),
            # one eye, and the mouth, are left open
            ell(P(.034, .098, .012), (.026, .034, .019), op="sub", col=(.1, .04, .045), k=.004), ell(P(0, .1, -.068), (.036, .04, .034), op="paint", col=(.22, .08, .07), k=.016), ell(P(0, .092, -.07), (.029, .055, .031), op="sub", col=(.05, .01, .012), k=.008),
            *molars([P(.024 * math.sin(t), .068 + .018 * math.cos(t), -.044) for t in np.linspace(-1.2, 1.2, 9)], [(0, .1, -1)] * 9, .0058, col=(.62, .54, .4), seed=2),
            *ribbon([P(0, .02, -.075), P(0, .085, -.07), P(0, .125, -.085), P(.004, .14, -.14), P(.0, .135, -.24), P(-.012, .13, -.36), P(-.004, .14, -.5), P(.012, .15, -.62), P(.016, .175, -.68), P(.012, .2, -.67)], .0215),
            *ribbon([P(.008, .03, -.08), P(.01, .08, -.08), P(.02, .115, -.11), P(.03, .118, -.2), P(.026, .122, -.31), P(.034, .14, -.36)], .017, (1, .35, 0), .86), *ribbon([P(-.07, -.03, .04), P(-.1, -.02, .0), P(-.108, -.02, -.1), P(-.1, -.01, -.2), P(-.115, .0, -.26)], .015, (.2, 1, 0), .93), *ribbon([P(.06, -.07, .02), P(.09, -.09, -.05), P(.085, -.1, -.17)], .014, (.6, -1, 0), .9),
            grain((.42, .4, .37), (6, 6, 150), .7, .04, 23)]
    jaw = [*mirror(lambda s: chain([P(s * .053, .03, -.07), P(s * .043, .062, -.1), P(s * .013, .088, -.112)], [.017, .018, .019], col=sk, k=.018)), ell(P(0, .055, -.1), (.036, .04, .014), col=(.2, .05, .05), k=.012), *skin,
           *molars([P(.023 * math.sin(t), .064 + .018 * math.cos(t), -.096) for t in np.linspace(-1.2, 1.2, 8)], [(0, .1, 1)] * 8, .0056, col=(.62, .54, .4), seed=8)]
    parts = [part("Torso", torso, (0, 0, .95), voxel=.0082, tris=3400, rough=.003, rough_scale=30), part("Head", head, (0, 0, 1.47), "Torso", .0046, 6400, rough=.0014, rough_scale=70, grime=.25), part("Jaw", jaw, P(0, .02, -.06), "Head", .0042, 1100, grime=.25),
             part("Eyes", [ell(P(.034, .07, .012), .0128, col=(.5, .52, .46), mat="glow"), ell(P(.034, .082, .011), .0048, col=(.01, .01, .01), op="paint", k=.001)], c, "Head", .0018, 160, grime=0)]
    for s, n in ((-1, "L"), (1, "R")):
        a, el, w = (s * .18, -.01, 1.41), (s * .225, -.02, 1.13), (s * .21, .08, .88)
        fore = [*chain([el, (s * .222, .02, 1.02), w], [.029, .031, .019], col=sk, k=.015), *skin]
        # price stickers all up both arms
        for k in range(5): t = rng.uniform(.1, .85); q = np.array(el) * (1 - t) + np.array(w) * t; fore.append(box(tuple(q + (s * .024, .012, 0)), (.008, .014, .009), .002, col=(.88, .86, .2) if k % 2 else (.85, .85, .82), k=.001, R=rot(rng.uniform(-30, 30), 0, s * -25)))
        if s < 0:   # the scanner has grown into this hand
            d = unit((.0, .55, -.8)); g = np.array(w); at = lambda k, dn=0.: tuple(g + d * k + np.array((0, .8, .55)) * dn)
            fore += [*grip(w, (0, .35, -1), (-s, .2, 0), 1.05, sk, -s, .75, .15), cap(at(-.02), at(.1), .021, .024, col=(.07, .07, .08), k=.012), box(at(.13, .012), (.036, .034, .03), .01, col=(.07, .07, .08), k=.01, R=rot(-35)), ell(at(.05), (.035, .04, .05), op="paint", col=RAW, k=.02),
                     *chain([at(-.03), at(-.06, -.05), tuple(np.array(el) + (0, -.04, -.03))], [.006, .006, .005], col=(.05, .05, .05), k=.004), box(at(.166, .012), (.026, .006, .012), .003, col=(1, .08, .03), k=.001, mat="glow", R=rot(-55))]
        else: fore += grip(w, (0, .12, -1), (-s, .25, 0), 1.12, tuple(v * .85 for v in sk), -s, .3, .3, 1.15, (.1, .07, .07), claw=.006)
        parts += [part("Arm" + n, [ell(a, .056, col=sh, k=.03), cap(a, (s * .205, -.015, 1.27), .055, .057, col=sh, k=.02), cap((s * .2, -.015, 1.27), el, .034, .028, col=sk, k=.004), *skin[:1]], a, "Torso", .0085, 460, rough=.003), part("Fore" + n, fore, el, "Arm" + n, .0052, 1700),
                  part("Leg" + n, [cap((s * .085, 0, .93), (s * .088, .01, .5), .082, .058, col=(.07, .075, .09), k=.02)], (s * .085, 0, .93), "Torso", .012, 240, rough=.006, rough_scale=20),
                  part("Shin" + n, [cap((s * .088, .01, .5), (s * .08, -.02, .13), .058, .056, col=(.07, .075, .09), k=.02), *([cap((s * .08, -.03, .05), (s * .085, .1, .035), .042, .036, col=(.05, .05, .055), k=.02), box((s * .083, .03, .012), (.045, .13, .012), .006, col=(.5, .5, .48), k=.004)] if s > 0 else
                                    [cap((s * .08, -.03, .12), (s * .08, -.03, .05), .028, .03, col=sk, k=.01), cap((s * .08, -.04, .03), (s * .083, .06, .03), .029, .028, col=sk, k=.02), *[cap((s * .083 + (t - 2) * .015, .08, .022), (s * .083 + (t - 2) * .018, .125 - abs(t - 1.5) * .01, .014), .01, .008, col=dk, k=.006) for t in range(5)]])], (s * .088, .01, .5), "Leg" + n, .0078, 620)]
    return parts


def stock_thing():
    fl, gy, rng = (.56, .42, .37), (.4, .37, .37), np.random.default_rng(21); k1, k2, strap = (.5, .36, .22), (.41, .28, .16), (.05, .05, .055)
    W = dict(mat="wrap"); tone = lambda: tuple(np.array((fl, gy, (.6, .5, .42), (.42, .3, .27), (.5, .4, .42))[rng.integers(5)]) * rng.uniform(.85, 1.1))
    # A pallet's worth of people. Everything soft here is limbs under film.
    torso = [box((0, -.02, 1.36), (.33, .2, .43), .1, col=fl, k=.04, **W), ell((0, -.02, .98), (.27, .2, .16), col=gy, k=.08, **W)]
    for i in range(24):   # arms and legs folded into it
        side = rng.integers(3); z = rng.uniform(1.02, 1.74); a = rng.uniform(-.6, .6)
        if side == 0: p, d = np.array((rng.uniform(-.2, .2), .18, z)), np.array((math.cos(a), rng.uniform(-.1, .1), math.sin(a)))
        else: s = 1 if side == 1 else -1; p, d = np.array((s * .31, rng.uniform(-.1, .1), z)), np.array((rng.uniform(-.08, .08), math.cos(a), math.sin(a)))
        l = rng.uniform(.13, .22); r = rng.uniform(.03, .055); bend = p + d * l * .1 + np.array((0, .025 if side == 0 else 0, 0)); c = tone(); torso += chain([tuple(p - d * l), tuple(bend), tuple(p + unit(d + np.array((0, 0, rng.uniform(-1, 1)))) * l)], [r * .8, r * 1.1, r * .7], col=c, k=.018, **W)
    for x, z, s, y in ((-.17, 1.66, 1, 14), (.2, 1.2, 1.05, -8)): torso += tint(face((x, .17, z), s, y, 6, rng.uniform(-35, 35), gy, .9, (.55, .53, .5)), "wrap")       # these two never got out
    for w, d in (((-.05, .235, 1.42), (.3, 0, 1)), ((.09, .24, 1.55), (-.5, 0, .9)), ((-.2, .22, 1.12), (.2, 0, -1)), ((.3, .1, 1.62), (0, .3, 1))): torso += tint(grip(w, d, (0, 1, 0), 1.0, tone(), 1, .08, .5), "wrap")
    torso += [grain((.3, .12, .12), (7, 7, 7), .62, .2, 4), grain((.76, .74, .72), (5, 5, 44), .69, .06, 13), *[belt(0, 2, z, .011, strap) for z in (1.08, 1.58)], *[belt(0, 0, x, .011, strap) for x in (-.19, .16)],
              *[box((x, .205, z), (.024, .012, .02), .003, col=(.5, .5, .5), k=.003) for x in (-.19, .16) for z in (1.08, 1.58)]]
    crate = lambda c, half, R, col=k1: [box(c, half, .008, col=col, k=.006, R=R), box(c, (.03, half[1] * 1.03, half[2] * 1.03), .001, op="paint", col=(.66, .58, .42), k=.003, R=R), grain((.33, .2, .11), 11, .66, .2, 6)]
    torso += [*crate((-.25, -.12, 1.83), (.17, .15, .11), rot(6, 9, 18)), *crate((.27, -.1, 1.82), (.15, .16, .12), rot(-5, -12, -14), k2), *crate((0, -.29, 1.3), (.24, .1, .26), rot(4, 3, 3)), *crate((-.36, .05, 1.24), (.07, .15, .13), rot(0, -7, 5), k2)]
    # The head is a carton with its flaps up. The rest of it is inside.
    c = (0, .13, 2.06); R0 = rot(-6, 4, 0); P = lambda a, b, d: tuple(np.array(c) + R0 @ np.array((a, b, d))); hx, hy, hz = .185, .17, .15
    head = [*chain([(0, -.02, 1.72), (0, .02, 1.86), (0, .08, 1.95)], [.14, .1, .09], col=fl, k=.05), *veins(rng, 7, lambda t, a: (.1 * math.sin(a), .02 + .1 * math.cos(a), t), (1.74, 1.92), RAW, .006),
            box(P(0, 0, 0), (hx, hy, hz), .008, col=k1, k=.006, R=R0), box(P(0, -.01, 0), (.03, hy * 1.02, hz * 1.03), .001, op="paint", col=(.66, .58, .42), k=.003, R=R0), grain((.33, .2, .11), 11, .66, .2, 6), box(P(-hx, .01, .02), (.006, .07, .045), .001, op="paint", col=(.12, .1, .1), k=.002, R=R0),
            box(P(0, .05, .0), (hx - .013, hy, hz - .013), .006, op="sub", col=(.1, .055, .03), k=.004, R=R0), ell(P(0, -.02, 0), (.15, .1, .115), col=(.2, .035, .04), k=.02), ell(P(0, .06, -.005), (.1, .1, .07), op="sub", col=(.03, .004, .004), k=.02),
            box(P(0, hy + .035, hz + .055), (hx, .006, .07), .003, col=k2, k=.003, R=R0 @ rot(-34)), *[box(P(s * (hx + .05), hy + .035, 0), (.064, .006, hz - .01), .003, col=k2, k=.003, R=R0 @ rot(0, 0, s * 32)) for s in (-1, 1)],
            ell(P(0, .1, -.12), (.2, .16, .05), op="paint", col=(.17, .03, .03), k=.05)]
    rows = [P((i / 9 - .5) * .3, hy - .008, hz - .016) for i in range(10)]; head += molars(rows, [R0 @ np.array((0, .15, -1))] * 10, .0165, seed=14)
    for s in (-1, 1): head += molars([P(s * (hx - .015), hy - .01, z) for z in (.075, .035, -.005, -.045, -.085)], [R0 @ np.array((-s, .15, 0))] * 5, .015, seed=15 + s)
    head += [q for s in (-1, 1) for q in grip(P(s * .1, hy - .03, -hz + .02), R0 @ np.array((s * .2, .8, -.5)), (0, -.4, -1), .8, gy, -s, .7, .3)]       # somebody trying to get out
    jaw = [box(P(0, hy + .04, -hz - .03), (hx - .01, .006, .062), .003, col=k2, k=.003, R=R0 @ rot(38)), *molars([P((i / 8 - .5) * .29, hy - .0, -hz + .008) for i in range(9)], [R0 @ np.array((0, .2, 1))] * 9, .0155, seed=18), box(P(0, hy - .02, -hz + .006), (hx - .02, .03, .006), .003, col=RAW, k=.01, R=R0)]
    parts = [part("Torso", torso, (0, 0, 1.0), voxel=.0115, tris=7200, rough=.004, rough_scale=np.array((12., 12., 60.)), grime=.35), part("Head", head, (0, .02, 1.8), "Torso", .0062, 4400, rough=.0012, rough_scale=40, grime=.2), part("Jaw", jaw, P(0, hy - .02, -hz + .01), "Head", .0055, 900),
             part("Eyes", [e for x, y, z, r in ((-.055, .0, .03, .013), (.06, -.005, .022, .015), (.0, -.01, .062, .008)) for e in (ell(P(x, y + .075, z), r, col=(.95, .8, .5), mat="glow"), ell(P(x, y + .075 + r, z), r * .35, col=DARK, op="paint", k=.001))], c, "Head", .003, 260, grime=0)]
    # Four who tore through the film. They lean out on what is left of their necks.
    necks = (((-.24, .04, 1.62), (-.4, .16, 1.76), (-.47, .33, 1.86), 16, -2, 1.0, 14), ((.24, .06, 1.5), (.38, .22, 1.58), (.44, .4, 1.66), -16, -4, 1.0, -22), ((-.12, .16, 1.34), (-.22, .33, 1.32), (-.27, .5, 1.4), 12, 2, .95, -30), ((.08, .16, 1.06), (.17, .36, 1.0), (.2, .54, 1.07), -10, 8, 1.0, 38))
    for i, (a, m, t, yaw, pitch, s, roll) in enumerate(necks):
        col = (fl, gy, (.6, .52, .46), (.46, .36, .36))[i]; back = np.array(t) - rot(pitch, 0, yaw) @ np.array((0, .06, .03))
        parts += [part("Neck%d" % i, [*chain([a, tuple((np.array(a) + m) / 2), m], [.085, .062, .05], col=col, k=.03), ell(a, (.1, .09, .1), op="paint", col=RAW, k=.05), *[cap(tuple(np.array(a) + (.05 * math.sin(b), .04, .05 * math.cos(b))), tuple(np.array(m) * .8 + np.array(a) * .2 + (.045 * math.sin(b), 0, .045 * math.cos(b))), .009, .005, col=col, k=.008) for b in (.5, 1.9, 3.4, 5)]], a, "Torso", .0082, 620, grime=.3),
                  part("Face%d" % i, [*chain([m, tuple(back)], [.05, .052], col=col, k=.03), *face(t, s * 1.06, yaw, pitch, roll, col, 1.0 + .5 * (i % 2)), grain(tuple(v * .55 for v in col), (16, 16, 12), .6, .2, i), grain(RAW, (22, 22, 9), .74, .1, i + 9)], m, "Neck%d" % i, .0048, 2300, rough=.0012, rough_scale=60, grime=.25)]
    for s, n in ((-1, "L"), (1, "R")):
        a, e, w = (s * .4, -.04, 1.66), (s * .56, -.03, 1.2), (s * .5, .12, .8); a, e, w = map(np.array, (a, e, w))
        arm, fore = [ell(tuple(a), .12, col=fl, k=.05, **W)], []
        for k in range(3):   # three arms wound together, three hands at the end
            o = np.array((math.sin(k * 2.1), math.cos(k * 2.1), 0)); o2 = np.array((math.sin(k * 2.1 + 1.6), math.cos(k * 2.1 + 1.6), 0)); col = (fl, gy, (.6, .5, .42))[k]
            arm += chain([tuple(a + o * .04), tuple((a + e) / 2 + o2 * .05), tuple(e + o * .042)], [.06, .058, .048], col=col, k=.016, **W); fore += chain([tuple(e + o * .042), tuple((e + w) / 2 + o2 * .045), tuple(w + o * .03)], [.048, .044, .027], col=col, k=.014)
            fore += grip(tuple(w + o * .03), (o[0] * .5, o[1] * .5 + .1, -1), (-s, .4, 0), 1.35, tuple(v * .8 for v in col), -s, .35, .4, 1.25, (.12, .08, .07), claw=.008)
        arm += [grain((.76, .74, .72), (5, 5, 44), .69, .06, 13), belt(0, 2, (a[2] + e[2]) / 2, .011, strap)]; fore += [grain((.3, .12, .12), 9, .64, .2, 4)]
        h, kn = (s * .17, 0, .9), (s * .2, .04, .48)
        parts += [part("Arm" + n, arm, tuple(a), "Torso", .0115, 1000, grime=.35), part("Fore" + n, fore, tuple(e), "Arm" + n, .0072, 2400, grime=.3),
                  part("Leg" + n, [*chain([h, kn], [.13, .095], col=gy, k=.05, **W), *chain([(s * .1, .07, .86), (s * .15, .1, .62), kn], [.05, .05, .04], col=fl, k=.02, **W), *chain([(s * .25, .02, .9), (s * .28, .05, .68), kn], [.05, .045, .04], col=(.6, .5, .42), k=.02, **W), grain((.76, .74, .72), (5, 5, 44), .69, .06, 13)], h, "Torso", .0135, 700, rough=.006, grime=.3),
                  part("Shin" + n, [cap(kn, (s * .21, 0, .22), .085, .075, col=gy, k=.04), *crate((s * .21, .03, .13), (.13, .18, .125), rot(0, 0, s * 8), k2), box((s * .21, .03, .255), (.1, .14, .012), .003, op="paint", col=(.1, .05, .03), k=.02), ell((s * .21, .02, .26), (.09, .09, .03), op="paint", col=RAW, k=.03)], kn, "Leg" + n, .0125, 700, grime=.4)]
    return parts


CAST.update(last_clerk=last_clerk, long_arm=long_arm, shelf_crawler=shelf_crawler, stock_thing=stock_thing)
