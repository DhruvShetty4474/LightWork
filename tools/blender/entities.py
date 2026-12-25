"""The cast of the store. Run inside Blender: see tools/README.md."""
import math
import numpy as np

BLOOD, DARK, BONE = (.25, .02, .02), (.02, .015, .015), (.8, .75, .6)


def mirror(fn):
    return [q for s in (-1, 1) for q in fn(s)]


def tint(prims, mat):
    for q in prims:
        q["mat"] = mat
    return prims


# ---------------------------------------------------------------- ordinary people

def human_head(c, hair="short", beard=False, cap_on=False, hood=False, female=False):
    x, y, z = c
    P = lambda a, b, d: (x + a, y + b, z + d)
    sk, lip = (1, 1, 1), (.72, .45, .42)
    j = .9 if female else 1
    q = [cap(P(0, -.02, -.17), P(0, -.005, -.06), .05 * j, .048 * j, col=(.9, .9, .9)),
         ell(P(0, -.012, .03), (.076, .096, .092), k=.03),
         ell(P(0, .022, -.035), (.06 * j, .066, .08), k=.03),
         ell(P(0, .042, -.088), (.036 * j, .036, .026), k=.03),
         cap(P(-.038, .078, .021), P(.038, .078, .021), .011, k=.015),
         *mirror(lambda s: [ell(P(s * .044, .058, -.028), (.018, .016, .014), k=.02),
                            ell(P(s * .078, -.008, -.012), (.01, .02, .032), k=.008)]),
         cap(P(0, .086, .008), P(0, .106, -.03), .008, .013, k=.012),
         *mirror(lambda s: [ell(P(s * .031, .094, 0), (.018, .016, .011), col=(.55, .42, .42), op="sub", k=.01)]),
         cap(P(-.02, .084, -.064), P(.02, .084, -.064), .0065, col=lip, k=.006),
         box(P(0, .094, -.064), (.024, .012, .0016), .0005, col=(.25, .1, .1), op="paint", k=.002),
         *mirror(lambda s: [cap(P(s * .016, .092, .021), P(s * .046, .083, .023), .004, col=(.3, .25, .22), k=.004)])]
    tint(q, "skin")
    h = dict(mat="hair", col=(1, 1, 1))
    if beard:
        q += [ell(P(0, .035, -.092), (.052, .046, .036), k=.015, **h),
              cap(P(-.024, .09, -.052), P(.024, .09, -.052), .006, k=.004, **h),
              box(P(0, .096, -.066), (.018, .02, .004), .001, col=(.3, .12, .12), op="paint", k=.002)]
    if hair == "short":
        q += [ell(P(0, -.026, .046), (.083, .094, .088), k=.008, **h),
              cap(P(-.045, .066, .094), P(.05, .058, .098), .02, k=.02, **h)]
    if hair == "long":
        q += [ell(P(0, -.026, .046), (.085, .096, .088), k=.008, **h),
              *mirror(lambda s: [cap(P(s * .06, .035, .075), P(s * .08, .0, -.15), .024, .03, k=.02, **h)]),
              cap(P(0, -.075, .03), P(0, -.075, -.2), .07, .06, k=.03, **h)]
    if cap_on:
        q += [ell(P(0, -.012, .055), (.087, .102, .076), k=.004, mat="cloth", col=(.8, .8, .8)),
              box(P(0, .115, .052), (.06, .05, .006), .005, k=.01, mat="cloth", col=(.6, .6, .6), R=rot(-12))]
    if hood:
        q += [ell(P(0, -.03, .02), (.112, .118, .135), k=.01, mat="cloth", col=(.85, .85, .85)),
              ell(P(0, .1, -.012), (.072, .13, .1), op="sub", k=.012, mat="cloth", col=(.3, .3, .3))]
        q += human_head(c, hair="none") if hair != "x" else []
    return q


def human_eyes(c, r=.0135, spread=.031, out=.075):
    x, y, z = c
    return mirror(lambda s: [ell((x + s * spread, y + out, z), r, col=(.92, .9, .86), k=.001, mat="eye"),
                             ell((x + s * spread, y + out + r, z), r * .62, col=(.16, .1, .06), op="paint", k=.002),
                             ell((x + s * spread, y + out + r, z), r * .34, col=(0, 0, 0), op="paint", k=.002)])


def hand(at, s, col=(1, 1, 1), mat="skin", length=.075, r=.0085, k=.008, claw=None):
    x, y, z = at
    q = [ell((x, y, z - .04), (.017, .036, .048), col=col, mat=mat, k=.015)]
    for i in range(4):
        fy, l = y - .026 + i * .0175, length * (.85 + .15 * math.sin(i * 1.05 + .3))
        a, b, c = (x, fy, z - .075), (x - s * .004, fy + .004, z - .078 - l * .5), (x - s * .012, fy + .01, z - .078 - l)
        q += chain([a, b, c], [r, r * .95, r * .8], col=col, mat=mat, k=k)
        if claw:
            q.append(cap(c, (c[0] - s * .01, c[1] + .012, c[2] - claw), r * .75, .001, col=(.05, .04, .04), mat=mat, k=.002))
    q += chain([(x, y + .03, z - .03), (x - s * .008, y + .055, z - .062), (x - s * .012, y + .06, z - .095)],
               [r * 1.1, r, r * .8], col=col, mat=mat, k=k)
    return q


def person(head_kw=None, belly=0, slim=1.0, coat=False, long_arms=False):
    """A 1.75 m customer. Vertex colours are only shading; Godot tints each material."""
    c, hc = dict(mat="cloth"), (0, .012, 1.63)
    w = slim
    torso = [ell((0, 0, 1.28), (.165 * w, .11, .2), k=.05, **c),
             cap((-.13 * w, -.01, 1.42), (.13 * w, -.01, 1.42), .062, k=.06, **c),
             ell((0, .01 + belly * .3, 1.06), (.155 * w + belly * .5, .11 + belly, .16), k=.06, **c),
             cap((0, -.01, 1.44), (0, .0, 1.52), .07, .062, k=.02, col=(.75, .75, .75), **c),
             box((0, .13 + belly * 1.2, 1.2), (.004, .06, .27), .001, op="paint", k=.004, col=(.35, .35, .35)),
             *mirror(lambda s: [box((s * .09, .14 + belly, 1.07), (.045, .06, .004), .001, op="paint", k=.004, col=(.45, .45, .45))])]
    if coat:
        torso += [*mirror(lambda s: [cap((s * .06, -.005, 1.0), (s * .1, -.005, .58), .115, .13, k=.06, **c)]),
                  box((0, 0, .47), (.4, .4, .05), .001, op="sub", k=.01, col=(.4, .4, .4), **c)]
    else:
        torso += [cap((-.075, 0, .95), (.075, 0, .95), .085, k=.03, mat="trousers"),
                  cap((-.09 * w, 0, .97), (.09 * w, 0, .97), .098, k=.02, col=(.8, .8, .8), **c)]
    parts = [part("Torso", torso, (0, 0, .95), tris=700),
             part("Head", human_head(hc, **(head_kw or {})), (0, -.01, 1.49), "Torso", .0065, 1100, grime=.15),
             part("Eyes", human_eyes(hc), (0, .05, 1.63), "Head", .0025, 260, grime=0)]
    ax = .185 * w
    for s, n in ((-1, "L"), (1, "R")):
        sh, el, wr = (s * ax, -.01, 1.41), (s * (ax + .045), -.02, 1.13), (s * (ax + .06), .03, .885)
        if long_arms:      # one joint too many
            wr2, end = (s * (ax + .058), -.005, .74), (s * (ax + .06), .035, .5)
            parts += [part("Arm" + n, [cap(sh, el, .056, .046, **c)], sh, "Torso", tris=170),
                      part("Fore" + n, [cap(el, wr2, .046, .037, **c)], el, "Arm" + n, tris=170),
                      part("Extra" + n, [cap(wr2, end, .038, .034, **c), *hand(end, s, length=.12)], wr2, "Fore" + n, .0065, 420, grime=.1)]
        else:
            parts += [part("Arm" + n, [cap(sh, el, .056, .046, **c)], sh, "Torso", tris=170),
                      part("Fore" + n, [cap(el, wr, .046, .036, **c), *hand(wr, s)], el, "Arm" + n, .0065, 420, grime=.1)]
        t = dict(mat="trousers")
        hp, kn, an = (s * .085, 0, .93), (s * .09, .008, .5), (s * .09, -.02, .1)
        parts += [part("Leg" + n, [cap(hp, kn, .082, .058, **t)], hp, "Torso", tris=170),
                  part("Shin" + n, [cap(kn, an, .058, .05, **t), cap((s * .09, -.03, .045), (s * .1, .11, .035), .044, .036, col=(.3, .3, .3), k=.01, **t),
                                    box((s * .095, .03, -.02), (.09, .2, .021), .001, op="sub", k=.002, col=(.2, .2, .2))], kn, "Leg" + n, .009, 260)]
    return parts


# ---------------------------------------------------------------- the others

def limb(points, radii, col, k=.015, knob=0.0):
    q = chain(points, radii, col=col, k=k)
    if knob:
        q += [ell(p, r * (1 + knob), col=tuple(c * .8 for c in col), k=k) for p, r in zip(points[1:-1], radii[1:-1])]
    return q


def ribs(c, w, d, col, n=6, step=.045, r=.009):
    q = []
    for i in range(n):
        z, f = c[2] - i * step, 1 - abs(i - n * .4) * .06
        for s in (-1, 1):
            pts = [(c[0] + s * w * f * math.sin(a), c[1] - d * math.cos(a), z - .035 * a) for a in (0.3, 1.0, 1.7, 2.4, 2.85)]
            q += chain(pts, [r] * 5, col=col, k=.012)
    return q


def skull(c, col, s=1.0, socket=.022, jaw_drop=0.0, socket_col=DARK, cheeks=True, stretch=1.0):
    x, y, z = c
    P = lambda a, b, d: (x + a * s, y + b * s, z + d * s * stretch)
    sh = tuple(v * .55 for v in col)
    q = [ell(P(0, -.012, .035), (.076 * s, .096 * s, .09 * s * stretch), col=col, k=.02),
         ell(P(0, .02, -.03), (.054 * s, .062 * s, .075 * s * stretch), col=col, k=.03),
         cap(P(-.04, .076, .028), P(.04, .076, .028), .012 * s, col=col, k=.012),
         *mirror(lambda m: [ell(P(m * .031, .092, 0), (socket * s, .034 * s, socket * s * 1.15 * stretch), col=socket_col, op="sub", k=.012)]),
         ell(P(0, .094, -.03), (.008 * s, .014 * s, .014 * s), col=sh, op="sub", k=.006)]
    if cheeks:
        q += mirror(lambda m: [ell(P(m * .05, .062, -.03), .014 * s, col=col, k=.012),
                               ell(P(m * .064, .05, -.07), (.02 * s, .04 * s, .03 * s), col=sh, op="sub", k=.03)])
    return q


def teeth(c, width, count, h, depth=.012, col=BONE, up=False, curve=.5, jag=0.0, thick=1.0):
    q = []
    for i in range(count):
        t = (i / (count - 1) - .5) * 2
        x, y = c[0] + t * width, c[1] - curve * width * t * t
        l = h * (1 + jag * math.sin(i * 7.3)) * (1 if not up else -1)
        q.append(cap((x, y, c[2]), (x * .97, y + .002, c[2] - l), width / count * .85 * thick, width / count * (.65 if not jag else .15), col=col, k=.0015))
    return q


def last_clerk():
    sk, sh, ap = (.62, .68, .66), (.32, .4, .42), (.55, .5, .36)
    torso = [ell((0, 0, 1.27), (.15, .095, .2), col=sh, k=.05), cap((-.14, -.02, 1.4), (.14, -.02, 1.4), .05, col=sh, k=.05),
             ell((0, -.01, 1.05), (.12, .08, .16), col=sh, k=.05), cap((-.07, 0, .95), (.07, 0, .95), .08, col=(.12, .13, .15), k=.03),
             # apron, stained
             box((0, .085, 1.06), (.125, .02, .28), .015, col=ap, k=.01), box((0, .1, .74), (.15, .012, .14), .01, col=ap, k=.02),
             *mirror(lambda s: [cap((s * .1, .09, 1.32), (s * .06, .02, 1.46), .011, col=ap, k=.005)]),
             ell((.03, .12, .98), (.07, .05, .1), op="paint", col=BLOOD, k=.03), ell((-.05, .12, .74), (.05, .05, .13), op="paint", col=(.2, .05, .04), k=.03),
             box((.06, .118, 1.24), (.035, .006, .014), .002, col=(.85, .85, .8), k=.002),
             box((.06, .125, 1.24), (.028, .006, .003), .001, op="paint", col=DARK, k=.002, R=rot(0, 12))]
    c = (.035, .06, 1.6)
    head = [*chain([(0, -.02, 1.42), (-.02, -.01, 1.5), (.02, .03, 1.53)], [.042, .034, .036], col=sk, k=.015),
            ell((-.035, .005, 1.49), .018, col=(.4, .3, .35), k=.01),            # the break in the neck
            *skull(c, sk, socket=.027), ell((c[0], c[1] - .03, c[2] + .05), (.08, .085, .08), col=(.1, .09, .08), k=.006),
            *mirror(lambda s: [cap((c[0] + s * .031, .15, c[2] - .02), (c[0] + s * .035, .14, c[2] - .1), .008, .003, op="paint", col=DARK, k=.004)]),
            ell((c[0], c[1] + .065, c[2] - .085), (.028, .04, .028), op="sub", col=BLOOD, k=.01),
            *teeth((c[0], c[1] + .072, c[2] - .062), .022, 7, .009)]
    jaw = [*chain([(c[0] - .05, .06, c[2] - .07), (c[0] - .03, .12, c[2] - .145), (c[0] + .03, .12, c[2] - .15), (c[0] + .05, .06, c[2] - .07)], [.011, .014, .014, .011], col=sk),
           ell((c[0], .1, c[2] - .148), (.034, .035, .015), col=sk), *teeth((c[0], .126, c[2] - .132), .022, 6, .009, up=True)]
    parts = [part("Torso", torso, (0, 0, .95), tris=900), part("Head", head, (0, -.02, 1.44), "Torso", .006, 1300),
             part("Jaw", jaw, (c[0], .06, c[2] - .07), "Head", .005, 350),
             part("Eyes", mirror(lambda s: [ell((c[0] + s * .031, c[1] + .062, c[2]), .006, col=(.75, .95, 1), mat="glow")]), c, "Head", .0018, 90, grime=0)]
    for s, n in ((-1, "L"), (1, "R")):
        sh_, el, wr = (s * .17, -.02, 1.39), (s * .215, -.02, 1.11), (s * .2, .09, .87)
        parts += [part("Arm" + n, [cap(sh_, el, .045, .038, col=sh), cap((s * .2, -.02, 1.2), el, .03, .024, col=sk)], sh_, "Torso", tris=220),
                  part("Fore" + n, [cap(el, wr, .027, .018, col=sk), *hand(wr, s, sk, "body", .095, .0075)], el, "Arm" + n, .006, 460),
                  part("Leg" + n, [cap((s * .08, 0, .93), (s * .08, .01, .5), .07, .045, col=(.12, .13, .15))], (s * .08, 0, .93), "Torso", tris=170),
                  part("Shin" + n, [cap((s * .08, .01, .5), (s * .07, -.03, .1), .045, .03, col=(.12, .13, .15)), cap((s * .07, -.03, .09), (s * .07, .05, .015), .03, .018, col=(.08, .07, .07))], (s * .08, .01, .5), "Leg" + n, .01, 220)]
    return parts


def long_arm():
    sk, bk = (.6, .55, .5), (.09, .085, .09)
    torso = [*chain([(0, -.02, 1.32), (0, -.08, 1.6), (0, -.09, 1.85), (0, -.02, 2.14)], [.075, .06, .085, .07], col=bk, k=.05),
             *ribs((0, 0, 2.08), .135, .12, (.13, .12, .13), 8, .05, .012), cap((-.19, -.03, 2.14), (.19, -.03, 2.14), .04, col=bk, k=.05),
             *[ell((0, -.13 - .02 * math.sin(i), 1.5 + i * .075), (.016, .024, .02), col=(.16, .14, .14), k=.012) for i in range(9)],
             cap((-.08, 0, 1.31), (.08, 0, 1.31), .062, col=bk, k=.04)]
    c = (0, .11, 2.44)
    head = [*chain([(0, -.03, 2.14), (0, .0, 2.26), (0, .07, 2.36)], [.045, .032, .038], col=bk, k=.03),
            *skull(c, sk, 1.12, socket=.03, stretch=1.3),
            # the smile: ear to ear, split past the cheeks
            *chain([(-.088, c[1] + .012, c[2] - .03), (-.055, c[1] + .075, c[2] - .078), (0, c[1] + .095, c[2] - .092), (.055, c[1] + .075, c[2] - .078), (.088, c[1] + .012, c[2] - .03)], [.012, .022, .026, .022, .012], op="sub", col=BLOOD, k=.006),
            *teeth((0, c[1] + .083, c[2] - .074), .07, 15, .02, curve=.75, thick=1.1), *teeth((0, c[1] + .08, c[2] - .118), .062, 14, .02, up=True, curve=.75, thick=1.1),
            *[cap((x, c[1] + .06, c[2] + .1), (x * 1.5, c[1] - .05, c[2] - .12 - abs(x)), .007, .003, col=DARK, k=.004) for x in (-.06, -.045, .05, .065)]]
    parts = [part("Torso", torso, (0, 0, 1.31), tris=1700, rough=.006), part("Head", head, (0, -.02, 2.2), "Torso", .006, 2000),
             part("Eyes", mirror(lambda s: [ell((s * .035, c[1] + .07, c[2]), .009, col=(1, .97, .85), mat="glow")]), c, "Head", .0025, 90, grime=0)]
    for s, n in ((-1, "L"), (1, "R")):
        a, b, e, w = (s * .2, -.03, 2.14), (s * .33, -.12, 1.42), (s * .33, -.12, 1.42), (s * .3, .1, .62)
        claws = [ell((w[0], w[1], w[2] - .06), (.022, .05, .075), col=bk, k=.02)]
        for i in range(5):
            y, o = w[1] - .05 + i * .026, (i - 2) * .02
            claws += limb([(w[0], y, w[2] - .1), (w[0] + s * .012, y + o * .6, w[2] - .25), (w[0] - s * .02, y + o + .02, w[2] - .4), (w[0] - s * .05, y + o + .05, w[2] - .52)], [.013, .012, .01, .002], (.2, .17, .17), .006, .35)
        parts += [part("Arm" + n, limb([a, (s * .28, -.07, 1.78), b], [.04, .03, .034], bk), a, "Torso", tris=300, rough=.004),
                  part("Fore" + n, limb([e, (s * .33, -.01, 1.0), w], [.034, .025, .022], bk) + claws, e, "Arm" + n, .0085, 1000)]
        h, k_, f = (s * .08, 0, 1.31), (s * .13, .09, .72), (s * .1, -.05, .06)
        parts += [part("Leg" + n, limb([h, (s * .12, .05, 1.0), k_], [.055, .042, .038], bk), h, "Torso", tris=250),
                  part("Shin" + n, limb([k_, (s * .12, .0, .4), f], [.038, .028, .022], bk) + [cap(f, (s * .12, .17, .02), .024, .014, col=bk)], k_, "Leg" + n, tris=300)]
    return parts


def mannequin():
    p, j, g = (.78, .75, .68), (.4, .37, .33), (.13, .1, .09)
    crack = lambda pts, r=.004: chain(pts, [r] * len(pts), op="paint", col=DARK, k=.003)
    torso = [ell((0, 0, 1.38), (.17, .105, .17), col=p, k=.06), cap((-.13, -.01, 1.48), (.13, -.01, 1.48), .055, col=p, k=.05),
             ell((0, 0, 1.12), (.115, .085, .14), col=p, k=.06), ell((0, 0, .99), (.145, .1, .095), col=p, k=.05),
             box((0, 0, 1.21), (.2, .2, .004), .001, op="sub", col=g, k=.004), ell((-.09, .11, 1.36), (.05, .05, .07), op="sub", col=g, k=.004),
             *crack([(-.05, .13, 1.38), (0, .13, 1.33), (.03, .12, 1.36), (.09, .1, 1.25)]), *crack([(-.09, .12, 1.3), (-.07, .11, 1.2), (-.02, .1, 1.1)]),
             cap((-.17, -.02, 1.545), (.17, -.02, 1.545), .05, op="paint", col=(.42, .4, .37), k=.05)]
    c = (0, .01, 1.72)
    head = [cap((0, -.01, 1.52), (0, 0, 1.64), .042, col=j, k=.004), ell((0, -.005, 1.745), (.077, .095, .1), col=p, k=.03), ell((0, .02, 1.67), (.052, .06, .075), col=p, k=.04),
            *mirror(lambda s: [ell((s * .031, .1, 1.73), (.022, .018, .016), op="sub", col=(.66, .62, .56), k=.02)]), cap((0, .085, 1.73), (0, .098, 1.69), .006, .01, col=p, k=.02),
            # a face pushing at the inside
            ell((.045, .07, 1.78), (.038, .05, .042), op="sub", col=(.03, .01, .01), k=.003),
            *crack([(.03, .1, 1.74), (.01, .11, 1.7), (.025, .1, 1.655), (.0, .09, 1.62)], .003), *crack([(.03, .08, 1.82), (-.02, .07, 1.835), (-.05, .03, 1.82)], .003)]
    parts = [part("Torso", torso, (0, 0, .99), voxel=.01, tris=900, grime=.5), part("Head", head, (0, 0, 1.56), "Torso", .006, 1000, grime=.4),
             part("Eyes", [ell((.045, .055, 1.778), .013, col=(.8, .1, .08), mat="eye"), ell((.045, .068, 1.778), .007, col=DARK, op="paint", k=.002)], c, "Head", .0025, 90, grime=0)]
    for s, n in ((-1, "L"), (1, "R")):
        sh, el, wr = (s * .2, -.01, 1.47), (s * .25, -.02, 1.19), (s * .24, .07, .94)
        parts += [part("Arm" + n, [ell(sh, .05, col=j, k=.002), cap((s * .21, -.01, 1.41), (s * .243, -.02, 1.24), .043, .034, col=p, k=.003)], sh, "Torso", .009, 280, grime=.5),
                  part("Fore" + n, [ell(el, .036, col=j, k=.002), cap((s * .25, -.01, 1.15), (s * .242, .055, .99), .035, .024, col=p, k=.003), ell(wr, .024, col=j, k=.002), *hand(wr, s, p, "body", .085, .009)], el, "Arm" + n, .0065, 520, grime=.4)]
        h, k_, a = (s * .085, 0, .93), (s * .09, .01, .52), (s * .09, -.02, .1)
        parts += [part("Leg" + n, [ell(h, .072, col=j, k=.002), cap((s * .086, 0, .86), (s * .09, .01, .59), .072, .05, col=p, k=.003)], h, "Torso", .01, 260, grime=.5),
                  part("Shin" + n, [ell(k_, .049, col=j, k=.002), cap((s * .09, .005, .46), (s * .09, -.015, .15), .05, .032, col=p, k=.003), ell(a, .033, col=j, k=.002), cap((s * .09, -.03, .04), (s * .095, .12, .025), .034, .024, col=p, k=.01)], k_, "Leg" + n, .009, 340)]
    return parts


def shelf_crawler():
    f, r, b = (.34, .17, .15), (.45, .16, .13), (.6, .5, .4)
    spine = [(0, .38, .42), (0, .15, .5), (0, -.12, .5), (0, -.38, .44), (0, -.62, .34)]
    torso = [*chain(spine, [.075, .125, .115, .09, .05], col=f, k=.05),
             *[ell((0, .34 - i * .085, .6 - .018 * abs(i - 2.5) ** 1.5), (.017, .022, .03), col=b, k=.012) for i in range(11)],
             *[q for i in range(7) for s in (-1, 1) for q in chain([(0, .3 - i * .09, .56 - .01 * abs(i - 2)), (s * .11, .3 - i * .09, .53), (s * .135, .32 - i * .09, .43), (s * .07, .34 - i * .09, .35)], [.01, .013, .012, .008], col=b if i % 3 == 1 else r, k=.012)],
             ell((0, .0, .36), (.07, .3, .045), op="sub", col=BLOOD, k=.03),
             *chain([(0, -.62, .34), (.03, -.78, .26), (-.02, -.92, .2)], [.045, .025, .006], col=f, k=.03)]
    c = (0, .6, .43)
    head = [*chain([(0, .36, .42), (0, .47, .47), (0, .55, .45)], [.06, .045, .05], col=f, k=.03), ell(c, (.085, .12, .078), col=f, k=.03), ell((0, .55, .49), (.07, .1, .05), col=r, k=.03),
            *mirror(lambda s: [ell((s * .05, .695, .465), (.024, .03, .018), op="sub", col=DARK, k=.012), ell((s * .078, .65, .45), (.014, .016, .012), op="sub", col=DARK, k=.008)]),
            ell((0, .72, .4), (.058, .1, .035), op="sub", col=BLOOD, k=.01), *teeth((0, .715, .425), .05, 11, .034, curve=.9, jag=.4)]
    jaw = [*mirror(lambda s: chain([(s * .07, .57, .4), (s * .06, .67, .355), (s * .012, .735, .35)], [.02, .017, .012], col=f, k=.01)), ell((0, .67, .345), (.05, .06, .012), col=BLOOD, k=.01), *teeth((0, .735, .352), .045, 10, .036, up=True, curve=.9, jag=.4)]
    parts = [part("Torso", torso, (0, -.1, .45), voxel=.0105, tris=2600, rough=.008, rough_scale=30), part("Head", head, (0, .42, .44), "Torso", .0065, 1400, rough=.004, rough_scale=40),
             part("Jaw", jaw, (0, .57, .4), "Head", .0055, 600),
             part("Eyes", mirror(lambda s: [ell((s * .05, .69, .465), .014, col=(1, .62, .12), mat="glow"), ell((s * .077, .652, .45), .007, col=(1, .62, .12), mat="glow")]), c, "Head", .003, 160, grime=0)]
    # human arms, used as legs
    for i, y in enumerate((.26, -.08, -.42)):
        for s, n in ((-1, "L"), (1, "R")):
            z = .45 - i * .02
            a, e, w = (s * .1, y, z), (s * .36, y + .06 - i * .06, .66 - i * .05), (s * .5, y + .12 - i * .1, .07)
            fingers = [q for t in range(4) for q in chain([w, (w[0] + s * .05, w[1] + (t - 1.5) * .035 + .03, .035), (w[0] + s * .085, w[1] + (t - 1.5) * .06 + .05, .006)], [.017, .011, .003], col=r if t % 2 else f, k=.008)]
            parts += [part("Arm%s%d" % (n, i), limb([a, ((a[0] + e[0]) / 2, (a[1] + e[1]) / 2, z + .13), e], [.042, .034, .03], f), a, "Torso", tris=230, rough=.006),
                      part("Fore%s%d" % (n, i), limb([e, ((e[0] + w[0]) / 2 + s * .02, (e[1] + w[1]) / 2, .36), w], [.03, .022, .019], f) + fingers, e, "Arm%s%d" % (n, i), .009, 420)]
    return parts


def stock_thing():
    k_, k2, fl, tp = (.5, .37, .23), (.4, .28, .17), (.38, .2, .17), (.62, .56, .42)

    def crate(c, half, R, col=k_):
        c, R = np.array(c), np.array(R)
        out = [box(c, half, .012, col=col, k=.012, R=R)]
        out.append(box(c, (.025, half[1] * 1.05, half[2] * 1.05), .001, op="paint", col=tp, k=.004, R=R))
        out.append(box(c + R @ np.array([half[0] * .4, half[1], half[2] * .5]), (half[0] * .35, .03, .012), .001, op="paint", col=DARK, k=.004, R=R))
        return out
    torso = [ell((0, 0, 1.4), (.42, .29, .44), col=fl, k=.1), ell((0, .03, 1.02), (.36, .27, .32), col=fl, k=.1), cap((-.38, -.05, 1.74), (.38, -.05, 1.74), .16, col=fl, k=.1),
             *crate((-.16, .19, 1.52), (.23, .15, .2), rot(6, 10, 12)), *crate((.22, .17, 1.22), (.2, .16, .24), rot(-8, -9, -14), k2), *crate((-.2, .15, 1.02), (.2, .16, .17), rot(4, -6, 20), k2),
             *crate((.3, -.12, 1.7), (.23, .22, .19), rot(10, 18, 5)), *crate((-.34, -.14, 1.78), (.22, .2, .16), rot(-14, -16, 25), k2), *crate((.05, -.27, 1.35), (.32, .16, .36), rot(5, 3, -4)),
             ell((.02, .33, 1.38), (.09, .2, .13), op="sub", col=BLOOD, k=.03), *teeth((.02, .285, 1.47), .07, 7, .09, curve=.3, jag=.5), *teeth((.02, .285, 1.29), .06, 6, .08, up=True, curve=.3, jag=.5)]
    c = (0, .2, 1.99)
    head = [cap((0, .02, 1.75), (0, .14, 1.93), .11, .09, col=fl, k=.05), *crate((0, .16, 2.05), (.18, .18, .17), rot(6, -7, 4)),
            box((0, .35, 2.03), (.125, .15, .1), .01, op="sub", col=(.05, .02, .02), k=.01, R=rot(6, -7, 4)), ell((0, .2, 2.0), (.09, .1, .09), col=fl, k=.02),
            ell((0, .29, 1.965), (.04, .03, .02), op="sub", col=DARK, k=.01),
            box((-.2, .3, 2.22), (.09, .1, .008), .004, col=k2, k=.01, R=rot(35, 40)), box((.2, .3, 2.2), (.09, .1, .008), .004, col=k2, k=.01, R=rot(20, -50))]
    parts = [part("Torso", torso, (0, 0, 1.0), voxel=.018, tris=2600, rough=.014, rough_scale=14, grime=.6), part("Head", head, (0, .05, 1.8), "Torso", .012, 1100, rough=.006, grime=.5),
             part("Eyes", mirror(lambda s: [ell((s * .038, .29, 2.02), .014, col=(1, .12, .06), mat="glow")]), c, "Head", .004, 90, grime=0)]
    for s, n in ((-1, "L"), (1, "R")):
        a, e, w = (s * .5, -.02, 1.68), (s * .66, 0, 1.12), (s * .62, .14, .62)
        fing = [q for t in range(4) for q in limb([(w[0], w[1] - .07 + t * .055, .55), (w[0], w[1] - .08 + t * .065, .42), (w[0] - s * .04, w[1] - .06 + t * .07, .31)], [.036, .03, .016], fl, .015, .2)]
        parts += [part("Arm" + n, [cap(a, e, .16, .12, col=fl, k=.05), *crate((s * .6, 0, 1.42), (.15, .17, .15), rot(12, s * 14, 8), k2)], a, "Torso", .018, 600, rough=.012, grime=.6),
                  part("Fore" + n, [cap(e, w, .12, .1, col=fl, k=.04), *crate((s * .65, .06, .9), (.13, .15, .13), rot(-15, s * 5, 20)), ell((w[0], w[1], .6), (.08, .12, .1), col=fl, k=.04), *fing], e, "Arm" + n, .015, 900, rough=.01, grime=.6)]
        h, kn = (s * .2, 0, .9), (s * .23, .04, .46)
        parts += [part("Leg" + n, [cap(h, kn, .17, .13, col=fl, k=.05)], h, "Torso", .02, 280, rough=.014, grime=.6),
                  part("Shin" + n, [cap(kn, (s * .23, 0, .14), .13, .11, col=fl, k=.04), *crate((s * .23, .03, .15), (.16, .2, .148), rot(0, 0, s * 8), k2)], kn, "Leg" + n, .018, 420, rough=.008, grime=.6)]
    return parts


def dead_channel():
    w, d, k = (.9, .9, .94), (.3, .3, .35), (0, 0, 0)
    torso = [*chain([(0, 0, .98), (0, -.02, 1.18), (0, -.01, 1.42)], [.06, .05, .075], col=w, k=.05), cap((-.17, -.03, 1.5), (.17, -.03, 1.5), .03, col=w, k=.05),
             *ribs((0, 0, 1.47), .125, .1, w, 7, .042, .01), cap((-.07, 0, .97), (.07, 0, .97), .055, col=w, k=.03), ell((0, .07, 1.12), (.05, .05, .09), op="sub", col=d, k=.03)]
    c = (.02, .05, 1.76)
    head = [*chain([(0, -.03, 1.48), (-.01, 0, 1.58), (.015, .03, 1.68)], [.03, .024, .028], col=w), *skull(c, w, 1.05, socket=.031, socket_col=k, stretch=1.35),
            ell((c[0], .125, 1.635), (.03, .06, .075), op="sub", col=k, k=.008),                       # a jaw that kept opening
            *chain([(-.03, .09, 1.68), (-.025, .105, 1.56), (.02, .115, 1.535), (.06, .105, 1.56), (.07, .09, 1.68)], [.012, .013, .014, .013, .012], col=w, k=.012),
            *teeth((c[0], .128, 1.7), .026, 8, .016, col=(.7, .7, .75), jag=.3),
            *[cap((c[0] + x, .15, 1.74), (c[0] + x * 1.3, .13, 1.6), .0035, .001, op="paint", col=k, k=.003) for x in (-.04, -.028, .03, .043)]]
    parts = [part("Torso", torso, (0, 0, .98), voxel=.01, tris=1600, grime=.35), part("Head", head, (0, -.01, 1.54), "Torso", .006, 1500, grime=.25),
             part("Eyes", mirror(lambda s: [ell((c[0] + s * .033, .1, c[2]), .005, col=(1, 1, 1), mat="glow")]), c, "Head", .0016, 90, grime=0)]
    for s, n in ((-1, "L"), (1, "R")):
        a, e, wr = (s * .18, -.03, 1.5), (s * .215, -.03, 1.08), (s * .2, .03, .68)
        h, kn, f = (s * .07, 0, .97), (s * .085, .015, .52), (s * .08, -.02, .06)
        parts += [part("Arm" + n, limb([a, e], [.027, .021], w), a, "Torso", tris=150, grime=.3), part("Fore" + n, [cap(e, wr, .022, .014, col=w), *hand(wr, s, w, "body", .19, .0065, claw=.03)], e, "Arm" + n, .006, 460, grime=.3),
                  part("Leg" + n, limb([h, kn], [.045, .032], w), h, "Torso", tris=160, grime=.3), part("Shin" + n, [cap(kn, f, .032, .018, col=w), cap(f, (s * .085, .13, .012), .018, .01, col=w)], kn, "Leg" + n, .009, 240, grime=.3)]
    return parts


def strands(rng, n, top, r0, z0, z1, front, back, width, col=(.03, .03, .035), rad=.011):
    q = []
    for i in range(n):
        a = rng.uniform(front, back) * rng.choice([-1, 1])
        x, y = math.sin(a), math.cos(a)
        zz = z1 + rng.uniform(-.05, .06)
        q += chain([(top[0] + x * r0 * .5, top[1] + y * r0 * .55, top[2]), (top[0] + x * r0, top[1] + y * r0 * 1.12, (z0 * 2 + top[2]) / 3), (top[0] + x * width * rng.uniform(.8, 1.1), top[1] + y * width * rng.uniform(.8, 1.05), zz)],
                   [rad * 1.6, rad * 1.4, rad * .25], col=col, k=.008)
    return q


def wet_child():
    sk, dr, rng = (.58, .66, .68), (.4, .48, .5), np.random.default_rng(3)
    wet = (.18, .24, .27)
    torso = [ell((0, 0, .72), (.1, .072, .12), col=dr, k=.04), cap((-.075, -.01, .79), (.075, -.01, .79), .034, col=dr, k=.04), cap((0, 0, .68), (0, 0, .3), .09, .15, col=dr, k=.05),
             *[cap((.13 * math.sin(a), .13 * math.cos(a), .4), (.155 * math.sin(a), .155 * math.cos(a), .2 + .035 * math.sin(a * 5)), .016, .005, col=wet, k=.02) for a in np.linspace(0, 6.28, 15)[:-1]],
             cap((0, 0, .34), (0, 0, .14), .2, op="paint", col=wet, k=.08), ell((0, 0, .17), (.13, .13, .07), op="sub", col=DARK, k=.02)]
    c = (0, .03, .95)
    head = [cap((0, -.01, .78), (0, .01, .87), .027, col=sk), *skull(c, sk, .92, socket=.026, cheeks=False), ell((0, c[1] + .07, c[2] - .07), (.017, .03, .013), op="sub", col=(.05, .06, .08), k=.008),
            ell((0, .005, .985), (.082, .098, .088), col=(.03, .03, .035), k=.004), *strands(rng, 30, (0, .01, 1.04), .083, .95, .66, .55, 3.1, .1),
            *strands(rng, 7, (0, .015, 1.04), .086, .95, .78, .02, .42, .09)]
    parts = [part("Torso", torso, (0, 0, .5), tris=1100), part("Head", head, (0, 0, .81), "Torso", .0062, 2400),
             part("Eyes", mirror(lambda s: [ell((s * .029, c[1] + .066, c[2]), .009, col=(.75, .95, 1), mat="glow")]), c, "Head", .0025, 90, grime=0)]
    for s, n in ((-1, "L"), (1, "R")):
        a, e, w = (s * .1, -.01, .79), (s * .135, 0, .62), (s * .13, .06, .48)
        parts += [part("Arm" + n, [cap(a, e, .03, .026, col=dr), cap((s * .125, 0, .66), e, .019, .018, col=sk)], a, "Torso", .008, 160),
                  part("Fore" + n, [cap(e, w, .018, .013, col=sk), *hand((w[0], w[1], w[2] + .02), s, (.4, .45, .5), "body", .05, .0065)], e, "Arm" + n, .0055, 380),
                  part("Leg" + n, [cap((s * .05, 0, .42), (s * .05, .005, .2), .035, .024, col=sk)], (s * .05, 0, .42), "Torso", .01, 90),
                  part("Shin" + n, [cap((s * .05, .005, .2), (s * .05, -.01, .04), .024, .018, col=sk), cap((s * .05, -.01, .025), (s * .055, .06, .014), .019, .013, col=(.35, .4, .45))], (s * .05, .005, .2), "Leg" + n, .007, 170)]
    return parts


def window_woman():
    sk, dr, rng = (.74, .75, .75), (.8, .8, .77), np.random.default_rng(8)
    torso = [ell((0, 0, 1.36), (.125, .085, .17), col=dr, k=.04), cap((-.13, -.01, 1.49), (.13, -.01, 1.49), .038, col=dr, k=.05), ell((0, 0, 1.12), (.1, .075, .12), col=dr, k=.05),
             cap((0, 0, 1.05), (0, 0, .2), .11, .24, col=dr, k=.05),
             *[cap((.14 * math.sin(a), .14 * math.cos(a), .95), (.255 * math.sin(a), .255 * math.cos(a), .06 + .05 * math.sin(a * 7)), .014, .02, col=(.66, .65, .6), k=.03) for a in np.linspace(0, 6.28, 19)[:-1]],
             cap((0, 0, .3), (0, 0, -.05), .33, op="paint", col=(.28, .22, .17), k=.16), ell((.03, .1, 1.3), (.08, .09, .22), op="paint", col=(.42, .1, .08), k=.05)]
    c = (0, .035, 1.7)
    head = [cap((0, -.01, 1.48), (0, .01, 1.62), .035, col=sk), *skull(c, sk, 1, socket=.028), ell((0, c[1] + .06, c[2] - .095), (.022, .04, .045), op="sub", col=DARK, k=.01),
            ell((0, .0, 1.735), (.085, .1, .092), col=(.03, .03, .035), k=.004), *strands(rng, 44, (0, .005, 1.8), .09, 1.7, 1.12, .45, 3.1, .16, rad=.013), *strands(rng, 11, (0, .01, 1.8), .097, 1.7, 1.3, .06, .4, .13, rad=.011)]
    parts = [part("Torso", torso, (0, 0, 1.05), voxel=.014, tris=1500, grime=.5), part("Head", head, (0, 0, 1.52), "Torso", .0078, 3000),
             part("Eyes", mirror(lambda s: [ell((s * .031, c[1] + .07, c[2]), .009, col=(1, 1, 1), mat="glow")]), c, "Head", .0025, 90, grime=0)]
    for s, n in ((-1, "L"), (1, "R")):          # palms flat against the glass
        a, e, w = (s * .15, 0, 1.48), (s * .27, .12, 1.3), (s * .2, .36, 1.5)
        fing = [q for t in range(4) for q in limb([(w[0] + (t - 1.5) * .022, .385, 1.56), (w[0] + (t - 1.5) * .034, .393, 1.65), (w[0] + (t - 1.5) * .045, .4, 1.745)], [.009, .0085, .003], sk, .006, .25)]
        palm = [ell((w[0], .38, 1.53), (.042, .016, .05), col=sk, k=.012), *chain([(w[0] - s * .03, .38, 1.52), (w[0] - s * .075, .392, 1.56), (w[0] - s * .09, .4, 1.61)], [.011, .009, .003], col=sk, k=.008)]
        parts += [part("Arm" + n, [cap(a, e, .045, .05, col=dr, k=.03)], a, "Torso", tris=200), part("Fore" + n, [cap(e, (w[0] + s * .02, .27, 1.42), .05, .062, col=dr, k=.02), cap(e, w, .025, .018, col=sk, k=.004), *palm, *fing], e, "Arm" + n, .0075, 700)]
    return parts


CUSTOMERS = {"customer_man": dict(), "customer_woman": dict(head_kw=dict(hair="long", female=True), slim=.84, coat=True),
             "customer_trucker": dict(head_kw=dict(hair="none", beard=True, cap_on=True), belly=.055, slim=1.1), "customer_hood": dict(head_kw=dict(hair="none", hood=True), slim=.95)}
CAST = {k: (lambda kw=kw: person(**kw)) for k, kw in CUSTOMERS.items()}
CAST.update({k + "_long": (lambda kw=kw: person(long_arms=True, **kw)) for k, kw in CUSTOMERS.items()})
CAST.update(last_clerk=last_clerk, long_arm=long_arm, mannequin=mannequin, shelf_crawler=shelf_crawler, stock_thing=stock_thing, dead_channel=dead_channel, wet_child=wet_child, window_woman=window_woman)
