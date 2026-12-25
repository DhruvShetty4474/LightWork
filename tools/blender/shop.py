"""The inside of the shop and its back rooms. Runs after kit.py and station.py.

x runs east, z runs south to the road. The building is 20 m by 12 m: x -10..10, z -12..0.
"""
CEIL = 2.96


def wall(b, axis, at, lo, hi, front, back, doors=(), windows=(), t=.1, ends="trim", group="Building", top=3.0, casing="frame"):
    """A straight wall at x or z = at, running from lo to hi. front faces +axis.
    doors: (from, to). windows: (from, to, sill, head), left open."""
    def piece(a0, a1, y0, y1):
        if a1 - a0 < .01 or y1 - y0 < .01: return
        p, q = ((at - t / 2, y0, a0), (at + t / 2, y1, a1)) if axis == "x" else ((a0, y0, at - t / 2), (a1, y1, at + t / 2))
        slab(b, p, q, front, back, axis, ends)
        b.solid([(i + j) / 2 for i, j in zip(p, q)], [j - i for i, j in zip(p, q)], group)
    cuts = sorted([(a, c, 0, 2.2) for a, c in doors] + list(windows))
    here = lo
    for a, c, y0, y1 in cuts:
        piece(here, a, 0, top); piece(a, c, 0, y0); piece(a, c, y1, top); here = c
    piece(here, hi, 0, top)
    for a, c in doors: frame(b, a, c, 2.2, at, t, casing, "z" if axis == "z" else "x")


def pane(b, axis, at, lo, hi, y0, y1, bars=(), rails=(), solid=True, w=.06, d=.1, mat="frame"):
    """Glass in a black frame."""
    put = (lambda a, y, o=0: (a, y, at + o)) if axis == "z" else (lambda a, y, o=0: (at + o, y, a))
    size = (lambda a, y, o: (a, y, o)) if axis == "z" else (lambda a, y, o: (o, y, a))
    m, h = (lo + hi) / 2, (y0 + y1) / 2
    b.box(put(m, h), size(hi - lo - .02, y1 - y0 - .02, .012), "glass", 0)
    for y in (y0 + w / 2, y1 - w / 2): b.box(put(m, y), size(hi - lo, w, d), mat, .008)
    for a in (lo + w / 2, hi - w / 2, *bars): b.box(put(a, h), size(w, y1 - y0, d), mat, .008)
    for y in rails: b.box(put(m, y), size(hi - lo, .045, d * .8), mat, .006)
    if solid: b.solid(put(m, h), size(hi - lo, y1 - y0, .08), "Glass")


def panel_light(b, x, z, w, d, mat="tube"):
    """A slim LED fitting set into the ceiling."""
    b.box((x, CEIL - .012, z), (w + .04, .03, d + .04), "white_metal", .006); b.box((x, CEIL - .028, z), (w, .01, d), mat, 0)


def vent(b, x, z):
    b.box((x, CEIL - .015, z), (.84, .03, .84), "white_metal", .01); b.box((x, CEIL - .034, z), (.42, .01, .42), "white_metal", .004)
    for s in (-1, 1): b.box((x + s * .3, CEIL - .034, z), (.09, .012, .56), "black", .004); b.box((x, CEIL - .034, z + s * .3), (.56, .012, .09), "black", .004)


def stool(b, x, z):
    b.at(x, 0, z)
    b.lathe((0, 0, 0), [(.2, 0), (.2, .012), (.05, .03), (.03, .05)], "chrome", 18); b.cyl((0, .03, 0), (0, .66, 0), .026, "chrome", 10); b.lathe((0, .66, 0), [(.1, 0), (.17, .012), (.175, .05), (.15, .075), (0, .08)], "leather", 18)
    for k in range(12): a, c = k * math.tau / 12, (k + 1) * math.tau / 12; b.cyl((.15 * math.cos(a), .24, .15 * math.sin(a)), (.15 * math.cos(c), .24, .15 * math.sin(c)), .009, "chrome", 5)
    for k in range(3): a = k * math.tau / 3; b.cyl((0, .24, 0), (.15 * math.cos(a), .24, .15 * math.sin(a)), .007, "chrome", 5)
    b.solid((0, .37, 0), (.32, .74, .32)); b.at()


def gondola(b, x, z, length=3.2):
    """Double-sided shelving along x."""
    b.at(x, 0, z)
    b.box((0, .1, 0), (length, .16, .78), "black", .01); b.box((0, .85, 0), (length, 1.34, .05), "white_metal", .004)
    for i in range(int(length / .1)): b.box((-length / 2 + .05 + i * .1, .86, 0), (.005, 1.24, .056), "steel", 0)
    for e in (-1, 1): b.box((e * (length / 2 + .01), .77, 0), (.03, 1.5, .8), "frame", .006)
    b.box((0, 1.54, 0), (length, .04, .1), "frame", .008)
    for y in (.225, .675, 1.125):
        for s in (-1, 1):
            b.box((0, y, s * .215), (length - .02, .022, .37), "white_metal", .004); b.box((0, y + .004, s * .405), (length - .02, .05, .012), "white_metal", .003); b.box((0, y + .004, s * .413), (length - .03, .038, .003), "orange", 0)
            b.box((0, y + .034, s * .398), (length - .02, .012, .006), "chrome", 0)
            if y > .3: b.box((0, y - .016, s * .36), (length - .1, .008, .02), "tube", 0)
            for i in range(4): b.box((-length / 2 + .01 + i * (length - .02) / 3, y - .04, s * .2), (.02, .06, .3), "frame", .003)
    b.solid((0, .8, 0), (length + .05, 1.6, .06)); b.solid((0, .1, 0), (length, .2, .78))
    for y in (.225, .675, 1.125): b.solid((0, y, 0), (length, .022, .8))
    b.at()


@static
def shop_shell(b):
    # Floor and ceiling. The part west of the cold store runs all the way back
    for x0, x1, z0, z1 in ((-10, 5.5, -8.9, 0), (-10, -3.85, -12, -8.9)):
        b.face([(x0, 0, z1), (x1, 0, z1), (x1, 0, z0), (x0, 0, z0)], "floor_tile"); b.face([(x0, CEIL, z0), (x1, CEIL, z0), (x1, CEIL, z1), (x0, CEIL, z1)], "ceiling")
    # LED lines over the aisles, panels everywhere else
    for z in (-1.25, -3.35, -5.45, -7.5):
        for x in (-1.1, 2.1): panel_light(b, x, z, 3.0, .1)
    for x, z, w, d in ((-5.6, -4.6, 1.2, .3), (-5.6, -7.45, 2.4, .12), (-5.6, -2.6, 1.2, .3), (-8.0, -10.2, 1.2, .3), (-5.6, -10.2, 1.2, .3), (4.75, -3.3, .1, 3.6), (-8.2, -7.6, .3, 1.2)): panel_light(b, x, z, w, d)
    for z in (-1.7, -3.4, -5.1):  # lamps over the noodle bar
        b.cyl((-9.45, CEIL, z), (-9.45, 2.05, z), .006, "black", 5); b.lathe((-9.45, 1.86, z), [(.13, 0), (.12, .07), (.045, .17), (.03, .2)], "black", 16); b.lathe((-9.45, 1.862, z), [(0, 0), (.12, 0)], "warm_lit", 14)
    for x, z in ((-7.4, -4.6), (.5, -4.4), (-7, -9)): vent(b, x, z)
    for x, z in ((-8, -3), (-3.2, -3), (.5, -2.3), (3.9, -5), (.5, -6.5), (-5, -9.4)): b.cyl((x, CEIL, z), (x, 2.9, z), .012, "chrome", 6); b.cyl((x, 2.9, z), (x, 2.893, z), .03, "chrome", 8)
    for x, z in ((-3.6, -5.6), (3.3, -7.2)): b.cyl((x, CEIL, z), (x, 2.92, z), .07, "white_metal", 14); b.cyl((x + .04, 2.918, z), (x + .04, 2.914, z), .006, "red_lit", 5)
    # Outer walls from inside. Their outsides are in yard.py
    wall(b, "x", -9.95, -12, 0, "wall", None, windows=((-6.2, -.6, 1.02, 2.55),), t=.1); wall(b, "z", -11.95, -9.9, -3.8, "wall", None, t=.1)
    pane(b, "x", -9.95, -6.2, -.6, 1.02, 2.55, bars=(-4.33, -2.47))
    # Partitions to the back rooms
    wall(b, "x", -3.85, -11.9, -8.9, "cold_wall", "wall", doors=((-10.9, -9.8),)); wall(b, "z", -8.9, -3.85, 4.15, "wall", "cold_wall", windows=((-2.5, .7, 0, 2.13),))
    wall(b, "x", 4.15, -8.9, -7.7, "wall", "wall"); wall(b, "z", -7.7, 4.15, 5.5, "wall", "wall", doors=((4.25, 5.35),)); wall(b, "x", 5.5, -7.65, 0, "back_wall", "wall", doors=((-7.3, -6.2),))
    # Dark skirting and the brand band under the ceiling
    for x0, x1, z in ((-9.9, -3.9, -11.885), (-3.8, -2.6, -8.835)): b.box(((x0 + x1) / 2, .05, z), (x1 - x0, .1, .02), "black", .004)
    for z0, z1, x in ((-11.9, -.1, -9.885), (-6.1, -.1, 5.435)): b.box((x, .05, (z0 + z1) / 2), (.02, .1, z1 - z0), "black", .004)
    b.box((5.43, 2.72, -3.8), (.03, .34, 7.2), "brand", .004); b.box((5.425, 2.53, -3.8), (.034, .03, 7.2), "led_warm", 0); b.box((.75, 2.72, -8.83), (9.2, .34, .03), "brand", .004); b.box((.75, 2.53, -8.825), (9.2, .03, .034), "led_warm", 0)
    # Shop front: low brick, tall glass in black frames
    for x0, x1, bars in ((-9.9, -7.45, (-8.67,)), (-4.55, 5.45, (-2.88, -1.22, .45, 2.12, 3.78))):
        b.box(((x0 + x1) / 2, .2, -.05), (x1 - x0, .4, .1), "wall", 0, hit="Building"); pane(b, "z", 0, x0, x1, .4, 2.6, bars, (2.05,)); b.box(((x0 + x1) / 2, .41, -.09), (x1 - x0, .03, .16), "stone", .006)
    b.box((-2.2, 2.8, -.05), (15.4, .42, .1), "wall", 0); b.solid((-2.2, 2.8, 0), (15.4, .4, .2), "Building")
    # The lobby: glass on both sides, sliding doors inside, swing doors propped open outside
    for x in (-7.45, -4.55): pane(b, "x", x, -1.35, 0, .08, 2.6, (), (1.05,)); b.box((x, .04, -.68), (.1, .08, 1.35), "frame", .01); b.solid((x, .2, -.7), (.1, .4, 1.4), "Building")
    for x0, x1 in ((-7.45, -7.12), (-4.88, -4.55)): pane(b, "z", -1.35, x0, x1, .0, 2.6); b.solid(((x0 + x1) / 2, .4, -1.35), (x1 - x0, .8, .1), "Building")
    b.box((-6, 2.5, -1.35), (2.2, .2, .12), "frame", .01); b.box((-6, 2.78, -1.35), (2.9, .36, .1), "wall", 0); b.solid((-6, 2.7, -1.35), (2.9, .56, .1), "Building")
    for x in (-7.45, -4.55): b.box((x, 2.78, -.7), (.1, .36, 1.3), "wall", 0)
    b.box((-6, .006, -.7), (2.6, .012, 1.15), "rubber", .004); [b.box((-6, .013, -1.2 + i * .1), (2.5, .005, .045), "dark_plastic", .001) for i in range(11)]
    b.box((-6, .006, -2.15), (2.2, .012, 1.0), "rubber", .004); b.sign((-6, .0135, -2.15), 1.1, "brand", "+y")
    b.sign((-6, 2.76, -1.405), .6, "exit", "-z", mat="signs_lit")
    # Neon and posters on the glass
    for x, y, n, w in ((-3.7, 1.75, "n_coffee", .7), (-.4, 1.75, "n_ramen", .72), (1.3, 1.72, "open24", .86)):
        b.sign((x, y, .05), w, n, mat="signs_lit"); b.box((x, y, .035), (w + .02, w / SIGNS[n][4] + .02, .015), "black", .004)
        b.box((x, y, -.02), (w + .02, w / SIGNS[n][4] + .02, .02), "black", .004)
    for x, n in ((-9.4, "p_slush"), (-8.9, "p_missing"), (3.1, "p_hotdog"), (4.9, "p_coffee"), (4.4, "p_lotto")): b.sign((x, 1.3, .012), .42, n); b.box((x, 1.3, .004), (.42, .585, .004), "paper", 0)
    b.sign((-4.72, 1.5, -1.29), .22, "hours")
    # Signs over the back doors
    b.sign((4.8, 2.4, -7.64), .5, "staff"); b.sign((5.44, 2.4, -6.75), .5, "restroom", "-x"); b.sign((-3.905, 2.4, -10.35), .5, "coldroom", "-x"); b.sign((5.44, 2.4, -7.02), .001, "exit", "-x")
    # Convex mirrors, extinguisher, clock, emergency lamp
    for x, z, sx, sz in ((5.2, -.4, -1, -1), (3.95, -7.95, -1, 1)):
        for r0, r1, h0, h1 in ((.3, .24, 0, .05), (.24, .13, .05, .085), (.13, 0, .085, .1)): b.cyl((x + sx * h0, 2.3, z + sz * h0), (x + sx * h1, 2.3, z + sz * h1), r0, "mirror", 18, r1, caps=False)
        b.cyl((x - sx * .02, 2.3, z - sz * .02), (x, 2.3, z), .315, "orange", 18)
    b.at(5.38, 0, -5.95); b.cyl((0, .15, 0), (0, .55, 0), .075, "red", 14); b.cyl((0, .55, 0), (0, .62, 0), .075, "red", 14, .02); b.box((0, .66, 0), (.03, .06, .1), "black"); b.pipe([(0, .64, .04), (-.08, .58, .04), (-.09, .28, .04)], .01, "black", 5); b.sign((.055, 1.0, 0), .16, "fire", "-x"); b.at()
    b.cyl((-3.3, 2.2, -8.85), (-3.3, 2.2, -8.81), .15, "black", 20); b.cyl((-3.3, 2.2, -8.81), (-3.3, 2.2, -8.807), .13, "paper", 20); b.box((-3.3, 2.24, -8.802), (.012, .08, .004), "black", 0); b.box((-3.27, 2.2, -8.802), (.08, .01, .004), "red", 0)
    b.box((5.4, 2.25, -.9), (.1, .13, .34), "white_metal"); [b.cyl((5.36, 2.23, -.9 + s * .1), (5.3, 2.21, -.9 + s * .1), .045, "chrome", 10, .055) for s in (-1, 1)]


@static
def shop_furniture(b):
    for z in (-6.5, -4.4, -2.3):
        for x in (-1.12, 2.12): gondola(b, x, z)
        for x, s in ((-2.79, -1), (3.79, 1)):  # wooden end caps with a tray
            b.box((x, .78, z), (.06, 1.56, .82), "wood", .01, hit="Fittings"); b.box((x + s * .15, .45, z), (.24, .02, .7), "wood", .004); b.box((x + s * .265, .48, z), (.012, .08, .7), "wood", .003); b.sign((x + s * .032, 1.2, z), .6, "p_coffee" if z == -2.3 else "p_slush" if z == -6.5 else "p_hotdog", "+x" if s > 0 else "-x", .6)
    for n, z in (("aisle1", -6.5), ("aisle2", -4.4), ("aisle3", -2.3)):
        for x in (-2.2, 3.2):
            for s, to in ((.022, "+x"), (-.022, "-x")): b.sign((x + s, 2.3, z), 1.15, n, to)
            b.box((x, 2.3, z), (.04, .33, 1.18), "brand", .008); [b.cyl((x, 2.46, z + d), (x, CEIL, z + d), .005, "chrome", 5) for d in (-.45, .45)]
    # Over the coolers
    b.box((.7, 2.33, -8.56), (6.5, .4, .62), "brand", .01, hit="Fittings"); b.sign((.7, 2.34, -8.245), 5.2, "cold", mat="signs_lit", h=.36); b.box((.7, 2.15, -8.24), (6.4, .02, .02), "led_warm", 0)
    for x in (-2.56, 3.96): b.box((x, 1.27, -8.55), (.1, 2.54, .62), "frame", .01, hit="Fittings")
    # Cash machine beside them
    b.at(-3.25, 0, -8.55)
    b.box((0, .42, 0), (.6, .84, .5), "dark_plastic", .02); b.box((0, 1.27, -.06), (.6, .86, .38), "dark_plastic", .02); b.box((0, .87, .12), (.56, .05, .26), "steel", .01); b.solid((0, .85, 0), (.62, 1.7, .52))
    b.sign((0, 1.25, .135), .4, "atm_screen", mat="signs_lit"); b.box((0, 1.25, .13), (.46, .35, .02), "black", .006); b.sign((0, .902, .15), .2, "keypad", "+y", .16); b.box((.2, 1.02, .14), (.1, .03, .02), "chrome", .003); b.box((0, .68, .255), (.3, .06, .02), "black", .004); b.sign((0, 1.6, .14), .56, "atm", mat="signs_lit"); b.at()
    # Crisp rack and car goods along the east wall
    b.at(5.44, 0, -4.4, -90)
    b.box((0, .95, .03), (2.3, 1.92, .05), "frame", .006)
    for x in (-1.13, 0, 1.13): b.box((x, .95, .2), (.025, 1.9, .3), "frame", .005)
    for y in (.14, .59, 1.04, 1.49): b.box((0, y, .2), (2.26, .02, .32), "white_metal", .003); b.box((0, y + .03, .365), (2.26, .06, .01), "orange", .003); b.solid((0, y, .2), (2.26, .02, .32))
    b.solid((0, .95, .03), (2.3, 1.9, .06)); [b.solid((x, .95, .2), (.03, 1.9, .32)) for x in (-1.13, 1.13)]; b.sign((0, 2.1, .06), 1.6, "aisle2"); b.at()
    b.at(5.44, 0, -2.05, -90)
    b.box((0, .95, .03), (1.64, 1.92, .05), "steel", .006); b.solid((0, .95, .03), (1.64, 1.9, .06))
    for i in range(12):
        for j in range(12): b.box((-.72 + i * .13, .25 + j * .14, .058), (.03, .012, .004), "black", 0)
    for y in (.11, .61, 1.11, 1.59): b.box((0, y, .225), (1.6, .022, .34), "white_metal", .004); b.box((0, y + .005, .398), (1.6, .05, .012), "orange", .003); [b.box((x, y - .05, .19), (.02, .08, .26), "frame", .003) for x in (-.76, .76)]; b.solid((0, y, .225), (1.6, .022, .36))
    b.sign((0, 2.1, .06), 1.5, "auto"); b.at()
    # Under the front window: magazines, then the ice cream chest
    b.at(-1.0, 0, -.4)
    b.box((0, .38, .08), (2.5, .76, .06), "frame", .006); b.solid((0, .4, 0), (2.5, .8, .4))
    for x in (-1.25, 1.25): b.box((x, .4, -.03), (.03, .8, .32), "frame", .006)
    for i, (y, z) in enumerate(((.19, -.15), (.54, -.07))):
        b.box((0, y, z), (2.5, .015, .16), "steel", .003); b.box((0, y + .04, z - .08), (2.5, .06, .008), "chrome", .002)
        for k in range(10):
            a = -1.12 + k * .249; m = (k * 3 + i * 5) % 8; x0, y0, x1, y1, _ = SIGNS["mags"]; u0, u1 = x0 + (x1 - x0) * m / 8, x0 + (x1 - x0) * (m + 1) / 8
            b.face([(a + .105, y + .012, z - .05), (a - .105, y + .012, z - .05), (a - .105, y + .29, z + .06), (a + .105, y + .29, z + .06)], "signs", [(u0, 1 - y1), (u1, 1 - y1), (u1, 1 - y0), (u0, 1 - y0)])
    b.at(2.3, 0, -.53)
    b.box((0, .25, 0), (1.6, .46, .65), "white_metal", .03); b.box((0, .05, 0), (1.5, .1, .56), "black", 0); b.box((0, .62, -.31), (1.6, .3, .03), "white_metal", .008); b.box((0, .62, .31), (1.6, .3, .03), "white_metal", .008); [b.box((x, .62, 0), (.05, .3, .6), "white_metal", .008) for x in (-.775, .775)]
    b.face([(-.74, .5, .29), (.74, .5, .29), (.74, .5, -.29), (-.74, .5, -.29)], "frost"); b.solid((0, .25, 0), (1.6, .5, .65)); b.solid((0, .65, -.305), (1.6, .32, .05)); b.solid((0, .65, .305), (1.6, .32, .05)); [b.solid((x, .65, 0), (.05, .32, .62)) for x in (-.78, .78)]
    for z in (-.3, .3): b.box((0, .8, z), (1.6, .05, .06), "chrome", .008)
    for x in (-.77, 0, .77): b.box((x, .8, 0), (.05, .05, .6), "chrome", .008)
    b.sign((0, .38, -.33), 1.1, "ice", "-z"); b.at()
    # A stack of ramyeon cartons on offer, bin and baskets by the door
    b.at(4.35, 0, -.5); [carton(b, (0, .13 + k * .25, 0), (.5 - k * .02, .24, .42), yaw=k) for k in range(3)]; b.solid((0, .4, 0), (.5, .8, .42)); b.sign((0, .95, -.12), .3, "p_slush", "-z"); b.box((0, .95, -.115), (.31, .43, .006), "paper", 0); b.cyl((0, .7, -.11), (0, .8, -.11), .008, "steel", 5); b.at()
    b.at(-2.65, 0, -.35); b.box((0, .36, 0), (.34, .72, .34), "steel", .02); b.box((0, .74, 0), (.36, .06, .36), "brand", .015); [b.box((0, .58, s * .172), (.22, .12, .01), "black", .003) for s in (-1, 1)]; b.at()
    b.at(-3.9, 0, -8.3, 0); b.at()
    b.at(.6, 0, -7.45, 25)
    for s in (-1, 1): b.face([(-.14, 0, s * .16), (.14, 0, s * .16), (.09, .55, s * .02), (-.09, .55, s * .02)][::s], "wet_sign"); b.face([(-.14, 0, s * .16 - s * .006), (.14, 0, s * .16 - s * .006), (.09, .55, s * .02 - s * .006), (-.09, .55, s * .02 - s * .006)][::-s], "wet_sign")
    x0, y0, x1, y1, _ = SIGNS["wet"]
    for s in (-1, 1): b.face([(-.12 * s, .06, s * .146 + s * .003), (.12 * s, .06, s * .146 + s * .003), (.085 * s, .5, s * .036 + s * .003), (-.085 * s, .5, s * .036 + s * .003)], "signs", [(x0, 1 - y1), (x1, 1 - y1), (x1, 1 - y0), (x0, 1 - y0)])
    b.at()


@static
def noodle_bar(b):
    """The window counter with its stools, then the ramyeon cooker, microwaves and hot water. After it, the
    staff's hot food along the back wall."""
    b.box((-9.56, .985, -3.4), (.62, .05, 5.7), "wood", .012, hit="Fittings"); b.box((-9.82, .5, -3.4), (.05, .96, 5.7), "panel", 0)
    for z in (-6.1, -3.4, -.7): b.box((-9.58, .48, z), (.5, .96, .05), "wood", .006); b.solid((-9.6, .48, z), (.5, .96, .05))
    b.solid((-9.75, .5, -3.4), (.2, .96, 5.7)); b.pipe([(-9.3, .22, -.8), (-9.3, .22, -6.0)], .018, "steel", 8)
    for i in range(6): stool(b, -8.85, -1.15 - i * .92)
    for i, z in enumerate((-1.6, -3.44, -5.28)):  # chopsticks, napkins, a cup somebody left
        b.lathe((-9.72, 1.01, z), [(0, 0), (.04, 0), (.042, .11), (.038, .11), (.036, .01), (0, .01)], "chrome", 12); [b.cyl((-9.72 + .02 * math.cos(k), 1.02, z + .02 * math.sin(k)), (-9.72 + .035 * math.cos(k), 1.22, z + .035 * math.sin(k)), .003, "wood", 4) for k in range(6)]
        b.box((-9.72, 1.05, z + .16), (.12, .08, .1), "black", .008); b.box((-9.72, 1.095, z + .16), (.09, .02, .07), "paper", .002)
        b.sign((-9.45, 1.0105, z + .5), .28, "menu", "+y")
    b.lathe((-9.5, 1.01, -4.2), [(0, 0), (.045, 0), (.062, .1), (.066, .105), (.058, .105), (.044, .02), (0, .02)], "red", 14); b.cyl((-9.5, 1.09, -4.2), (-9.5, 1.092, -4.2), .055, "sausage", 14); b.cyl((-9.53, 1.09, -4.26), (-9.44, 1.2, -4.1), .004, "wood", 4)
    # Base cabinets north of the bar
    b.box((-9.57, .46, -8.15), (.6, .8, 3.5), "wood", .006); b.box((-9.6, .05, -8.15), (.54, .1, 3.5), "black", 0); b.box((-9.56, .915, -8.15), (.66, .05, 3.6), "stone", .012); b.solid((-9.57, .47, -8.15), (.66, .94, 3.6))
    for i in range(6): b.box((-9.262, .47, -9.6 + i * .58), (.02, .7, .54), "wood", .01); b.box((-9.245, .74, -9.42 + i * .58), (.02, .012, .14), "black", .003)
    b.box((-9.885, 1.42, -8.15), (.02, .96, 3.6), "bath_tile", 0)
    b.sign((-9.86, 2.3, -7.1), 1.7, "ramyeon", "+x", mat="signs_lit"); b.box((-9.885, 2.3, -7.1), (.04, .4, 1.74), "black", .006); b.sign((-9.86, 2.3, -9.05), 1.7, "cafe", "+x", mat="signs_lit"); b.box((-9.885, 2.3, -9.05), (.04, .4, 1.74), "black", .006)
    for z in (-6.7, -7.18):  # the machine that cooks a bowl by itself
        b.box((-9.62, 1.0, z), (.42, .12, .4), "white_metal", .015); b.cyl((-9.55, 1.06, z), (-9.55, 1.075, z), .13, "black", 20); b.box((-9.76, 1.24, z), (.14, .4, .4), "white_metal", .015); b.sign((-9.688, 1.3, z), .2, "cooker", "+x", mat="signs_lit"); b.pipe([(-9.7, 1.16, z), (-9.62, 1.17, z), (-9.6, 1.13, z)], .012, "chrome", 7)
    b.lathe((-9.55, 1.076, -6.7), [(0, 0), (.09, 0), (.125, .06), (.13, .062), (.12, .066), (.088, .01), (0, .01)], "tape", 18)
    for y, z in ((1.09, -7.95), (1.42, -7.95), (1.09, -8.52)): b.box((-9.65, y, z), (.36, .29, .5), "dark_plastic", .015); b.sign((-9.468, y, z), .48, "microwave", "+x", .26, "signs_lit"); b.box((-9.455, y, z - .12), (.02, .2, .02), "chrome", .004)
    b.solid((-9.65, 1.25, -8.15), (.36, .6, 1.0))
    for z in (-9.05, -9.4): b.box((-9.66, 1.16, z), (.3, .44, .26), "steel", .02); b.sign((-9.505, 1.24, z), .15, "hotwater", "+x", mat="signs_lit"); b.pipe([(-9.5, 1.08, z), (-9.46, 1.08, z), (-9.46, 1.03, z)], .012, "chrome", 7); b.box((-9.46, .952, z), (.14, .02, .2), "steel", .004)
    b.box((-9.7, 1.2, -9.76), (.34, .52, .32), "black", .015); b.sign((-9.525, 1.22, -9.76), .26, "coffee", "+x", .34, "signs_lit"); b.solid((-9.68, 1.2, -9.4), (.34, .54, 1.0))
    # Umbrella stand at the end of the bar
    b.at(-9.55, 0, -.32); b.box((0, .3, 0), (.5, .02, .3), "steel", .004); b.box((0, .02, 0), (.5, .03, .3), "steel", .006); [b.cyl((x, 0, z), (x, .55, z), .01, "steel", 6) for x in (-.24, .24) for z in (-.14, .14)]
    for k, m in enumerate(("black", "blue", "red", "black", "green_metal")): x = -.18 + k * .09; b.cyl((x, .05, 0), (x + .03, .72, .02), .012, m, 8, .034); b.pipe([(x + .03, .72, .02), (x + .035, .84, .02), (x + .065, .86, .02), (x + .07, .81, .02)], .009, "wood", 6)
    b.sign((0, .62, -.16), .001, "umbrella", "-z"); b.solid((0, .3, 0), (.5, .6, .3)); b.at()
    # Hot food along the back wall: steamer, fryer, warming case, sink
    b.box((-6.3, .46, -11.58), (4.9, .8, .58), "steel", .006); b.box((-6.3, .05, -11.62), (4.86, .1, .5), "black", 0); b.box((-6.3, .915, -11.57), (5.0, .05, .64), "steel", .01); b.solid((-6.3, .47, -11.58), (5.0, .94, .64)); b.box((-6.3, 1.45, -11.89), (5.0, 1.02, .02), "bath_tile", 0)
    for i in range(8): b.box((-8.45 + i * .612, .5, -11.285), (.58, .68, .015), "steel", .008); b.box((-8.45 + i * .612, .78, -11.27), (.3, .02, .02), "chrome", .004)
    b.sign((-6.9, 2.3, -11.86), 2.4, "hot", mat="signs_lit"); b.box((-6.9, 2.3, -11.885), (2.44, .54, .04), "black", .006); b.sign((-4.7, 1.7, -11.87), .9, "menu", mat="signs_lit"); b.box((-4.7, 1.7, -11.885), (.94, .56, .02), "black", .006)
    b.at(-8.2, .94, -11.6)  # a glass steamer full of buns
    b.box((0, .05, 0), (.62, .1, .46), "steel", .01); b.box((0, .37, 0), (.6, .52, .44), "glass", 0); [b.box((x, .37, z), (.02, .54, .02), "chrome", .004) for x in (-.3, .3) for z in (-.22, .22)]; b.box((0, .66, 0), (.64, .05, .48), "red", .012)
    for y in (.12, .29, .46):
        b.box((0, y, 0), (.58, .01, .42), "chrome", .002)
        for i in range(5):
            for j in range(3): b.lathe((-.22 + i * .11, y + .006, -.12 + j * .12), [(.035, 0), (.047, .015), (.036, .045), (.01, .058), (0, .055)], "bun", 12)
    b.solid((0, .34, 0), (.64, .68, .48))
    b.at(-7.1, .94, -11.6); b.box((0, .06, 0), (.9, .14, .52), "steel", .01); [b.box((x, .15, .02), (.38, .02, .42), "black", 0) for x in (-.21, .21)]; [b.box((x, .2, .02), (.34, .1, .36), "chrome", .004) for x in (-.21, .21)]; [b.pipe([(x, .24, .2), (x, .28, .34)], .01, "black", 6) for x in (-.21, .21)]; b.box((0, .32, -.22), (.9, .4, .06), "steel", .01); b.solid((0, .2, 0), (.9, .4, .54))
    for i in range(7): b.lathe((-.33 + (i * .13) % .3, .24, -.08 + (i * .07) % .2), [(0, 0), (.035, .01), (.03, .04), (0, .05)], "pastry", 8)
    b.at(-6.0, .94, -11.6); b.box((0, .05, 0), (.86, .1, .46), "black", .01); b.box((0, .34, 0), (.84, .46, .44), "glass", 0); b.box((0, .59, 0), (.88, .05, .48), "black", .01); b.box((0, .56, 0), (.7, .012, .06), "warm_lit", 0); [b.box((x, .34, .22), (.02, .48, .02), "chrome", .004) for x in (-.42, 0, .42)]; b.solid((0, .32, 0), (.88, .64, .48))
    for y in (.11, .33):
        b.box((0, y, 0), (.82, .012, .42), "chrome", .002)
        for i in range(7):
            c = (-.33 + i * .11, y + .03, .02)
            if (i + int(y * 10)) % 2: b.cyl((c[0], c[1], c[2] - .1), (c[0], c[1], c[2] + .1), .022, "sausage", 9); b.cyl((c[0], c[1], c[2] + .1), (c[0], c[1], c[2] + .17), .004, "wood", 5)
            else: b.lathe((c[0], c[1] - .02, c[2]), [(.03, 0), (.045, .02), (.03, .045), (0, .052)], "pastry", 10)
    b.at(-4.6, .94, -11.6); b.box((0, .005, 0), (.5, .012, .4), "chrome", .004); b.box((0, -.06, 0), (.42, .12, .32), "steel", .01, "+y"); b.pipe([(0, 0, -.2), (0, .28, -.2), (0, .32, -.14), (0, .26, -.06)], .012, "chrome", 8); b.at()
    b.at(-8.95, 0, -11.55); b.box((0, .9, 0), (.7, 1.8, .62), "steel", .015, hit="Fittings"); b.box((0, 1.35, .315), (.66, .84, .015), "steel", .008); b.box((0, .46, .315), (.66, .84, .015), "steel", .008); [b.box((.26, y, .335), (.02, .3, .025), "black", .005) for y in (1.2, .6)]; b.sign((0, 1.5, .324), .001, "danger"); b.at()


@static
def counter(b):
    """Built the way the clerk sees it from -x, then turned so that the clerk faces the doors."""
    b.at(-7.45, 0, -3.35, -90)
    b.box((-3.2, .5, -1.85), (.66, .88, 3.46), "wood", .01); b.box((-3.2, .04, -1.85), (.6, .08, 3.4), "black", 0)
    b.box((-2.862, .5, -1.85), (.02, .86, 3.46), "panel", 0); b.box((-2.85, .93, -1.85), (.02, .02, 3.46), "led_warm", 0); b.sign((-2.846, .42, -1.85), .001, "brand", "+x")
    b.box((-3.2, .965, -1.85), (.82, .05, 3.56), "stone", .014); b.solid((-3.2, .495, -1.85), (.8, .99, 3.54))
    # Clerk side: shelves and cupboard doors round the drawer
    for z in (-3.2, -2.45, -1.8): b.box((-3.538, .42, z + .1), (.02, .62, .6), "wood", .008); b.box((-3.556, .62, z - .1), (.02, .1, .02), "black", .003)
    b.box((-3.54, .78, -1.1), (.01, .24, .76), "black", 0)
    # Till base; its drawer is a part
    b.box((-3.24, 1.005, -2.12), (.46, .03, .5), "dark_plastic", .006); b.box((-3.24, 1.17, -2.12), (.44, .03, .5), "dark_plastic", .01)
    for z in (-2.36, -1.88): b.box((-3.24, 1.09, z), (.46, .15, .02), "dark_plastic", .004)
    b.box((-3.02, 1.09, -2.12), (.02, .15, .48), "dark_plastic", .004); b.box((-3.36, 1.2, -2.12), (.2, .035, .36), "black", .01); b.solid((-3.24, 1.08, -2.12), (.44, .2, .5))
    a = SIGNS["keys"]; b.face([(-3.45, 1.215, -2.28), (-3.45, 1.215, -1.96), (-3.27, 1.24, -1.96), (-3.27, 1.24, -2.28)], "signs", [(a[0], 1 - a[3]), (a[2], 1 - a[3]), (a[2], 1 - a[1]), (a[0], 1 - a[1])])
    b.cyl((-3.14, 1.18, -2.12), (-3.14, 1.27, -2.12), .03, "black", 12); b.box((-3.14, 1.4, -2.12), (.03, .28, .42), "black", .01); b.solid((-3.14, 1.36, -2.12), (.06, .36, .44))
    b.cyl((-3.06, 1.18, -2.42), (-3.06, 1.36, -2.42), .014, "black", 8); b.box((-3.06, 1.4, -2.42), (.05, .1, .24), "black", .01)
    # Scanner bed, receipt printer
    b.box((-3.3, .995, -1.36), (.36, .015, .36), "steel", .005); b.box((-3.3, 1.004, -1.36), (.17, .004, .2), "scan_glass", 0); b.box((-3.3, 1.006, -1.36), (.008, .003, .16), "scan_beam", 0)
    b.box((-3.33, 1.05, -2.53), (.2, .12, .16), "dark_plastic", .015); b.face([(-3.42, 1.11, -2.58), (-3.42, 1.11, -2.48), (-3.45, 1.2, -2.48), (-3.45, 1.2, -2.58)], "paper"); b.box((-3.4, 1.112, -2.53), (.02, .004, .12), "black", 0); b.solid((-3.33, 1.05, -2.53), (.2, .12, .16))
    # Lottery display and a jar for coins on the customer edge
    b.box((-2.95, 1.19, -.32), (.18, .4, .36), "black", .01); b.sign((-2.858, 1.19, -.32), .34, "lottery", "+x", .37); b.solid((-2.95, 1.19, -.32), (.18, .4, .36))
    b.lathe((-3.45, .99, -.5), [(.045, 0), (.05, .02), (.05, .1), (.04, .12), (.045, .13)], "glass", 14); b.lathe((-3.45, .993, -.5), [(0, 0), (.044, 0), (.044, .02), (0, .024)], "coin", 10)
    # Sweets rack under the counter lip
    b.box((-2.72, .06, -2.15), (.24, .1, 2.3), "black", .006)
    for z in (-3.29, -2.525, -1.765, -1.01): b.box((-2.72, .45, z), (.24, .82, .014), "frame", .003)
    for y in (.13, .39, .65): b.box((-2.72, y, -2.15), (.24, .012, 2.28), "white_metal", .002); b.box((-2.606, y + .02, -2.15), (.01, .05, 2.28), "orange", .002); b.solid((-2.72, y, -2.15), (.24, .012, 2.28))
    # The short leg of the L, toward the noodle bar
    b.at(-7.4, 0, -7.55); b.box((0, .5, 0), (.44, .9, 1.6), "wood", .01); b.box((-.225, .5, 0), (.02, .86, 1.6), "panel", 0); b.box((0, .965, -.02), (.56, .05, 1.72), "stone", .014); b.solid((0, .495, -.02), (.54, .99, 1.7))
    b.box((-.02, 1.2, -.45), (.34, .42, .5), "glass", 0); b.box((-.02, 1.0, -.45), (.38, .03, .54), "black", .006); b.box((-.02, 1.42, -.45), (.38, .03, .54), "black", .006); b.box((-.02, 1.4, -.45), (.05, .01, .4), "warm_lit", 0); b.solid((-.02, 1.2, -.45), (.38, .44, .54))
    for y in (1.02, 1.2):
        b.box((-.02, y, -.45), (.34, .01, .5), "chrome", 0)
        for i in range(2):
            for j in range(4): b.lathe((-.1 + i * .16, y + .006, -.63 + j * .12), [(.035, 0), (.05, .02), (.036, .045), (0, .055)], "pastry", 10)
    b.lathe((.05, .99, .3), [(0, 0), (.036, 0), (.038, .09), (.032, .09), (.03, .02), (0, .02)], "red", 12)
    # Behind the clerk: tobacco over a cupboard
    b.at(-5.85, 0, -8.25); b.box((0, .5, 0), (1.9, .95, .4), "wood", .008); b.box((0, .985, .01), (1.96, .03, .46), "stone", .008); b.solid((0, .5, 0), (1.94, 1.0, .44)); b.box((0, 1.5, -.13), (1.9, 1.7, .13), "frame", .01); b.solid((0, 1.75, -.13), (1.9, 1.5, .13))
    b.sign((0, 1.66, -.062), 1.8, "packs", h=.9); b.sign((0, 2.29, -.062), 1.86, "tobacco", mat="signs_lit"); b.box((0, 1.5, -.2), (1.88, 1.66, .01), "wood", 0)
    for i in range(3): b.box((-.62 + i * .62, .5, .207), (.58, .8, .02), "wood", .01); b.box((-.44 + i * .62, .75, .222), (.12, .02, .02), "black", .003)
    b.sign((-.6, 1.002, .05), .3, "news", "+y"); b.cyl((.75, 1, 0), (.75, 1.02, 0), .08, "white_metal", 14); b.cyl((.75, 1.02, 0), (.75, 1.2, 0), .012, "white_metal", 8); b.cyl((.75, 1.27, -.04), (.75, 1.27, .04), .11, "white_metal", 16, caps=False); [b.box((.75, 1.27, .02), (.2, .03, .005) if i else (.03, .2, .005), "white_metal", 0) for i in (0, 1)]
    b.sign((-1.0 + .042, 1.6, .02), .3, "rota", "-x"); b.at()


def batten(b, x, z, w, mat="tube", axis="x"):
    s = (w + .1, .07, .14) if axis == "x" else (.14, .07, w + .1)
    t = (w, .02, .09) if axis == "x" else (.09, .02, w)
    b.box((x, 2.95, z), s, "white_metal", .01); b.box((x, 2.908, z), t, mat, .006)


def rack(b, x, z, w, d=.46, yaw=0):
    """Storage shelving. Origin: middle of the front edge, going back along -z."""
    b.at(x, 0, z, yaw)
    n = max(2, round(w / 1.6) + 1)
    for i in range(n):
        px = -w / 2 + i * w / (n - 1)
        for pz in (-.02, -d + .02): b.box((px, .99, pz), (.04, 1.98, .04), "rack_blue", .005); b.box((px, .01, pz), (.09, .02, .09), "steel", .003); [b.box((px, .2 + k * .22, pz), (.042, .012, .02), "black", 0) for k in range(8)]
        b.solid((px, .99, -d / 2), (.05, 1.98, d))
    for y in (.14, .69, 1.24, 1.78):
        b.box((0, y, -d / 2), (w, .03, d), "plywood", .004); b.solid((0, y, -d / 2), (w, .036, d))
        for pz in (-.02, -d + .02): b.box((0, y, pz), (w, .07, .03), "rack_orange", .005)
    b.solid((0, .3, -d + .02), (w, .6, .03)); b.at()


@static
def back_rooms(b):
    # Floors
    b.face([(-3.85, 0, -8.9), (.82, 0, -8.9), (.82, 0, -12), (-3.85, 0, -12)], "plate")
    for x0, x1, z0, z1 in ((.82, 4.15, -12, -8.9), (4.15, 10, -12, -7.7), (5.5, 10, -7.7, -5.85)): b.face([(x0, 0, z1), (x1, 0, z1), (x1, 0, z0), (x0, 0, z0)], "back_floor")
    b.face([(5.5, 0, 0), (10, 0, 0), (10, 0, -5.85), (5.5, 0, -5.85)], "bath_floor")
    b.face([(-3.8, 2.985, -11.9), (9.9, 2.985, -11.9), (9.9, 2.985, -8.95), (-3.8, 2.985, -8.95)], "back_ceiling"); b.face([(4.2, 2.985, -8.95), (9.9, 2.985, -8.95), (9.9, 2.985, -5.9), (4.2, 2.985, -5.9)], "back_ceiling"); b.face([(5.55, 2.96, -5.8), (9.9, 2.96, -5.8), (9.9, 2.96, -.1), (5.55, 2.96, -.1)], "ceiling")
    # Outer walls from inside
    wall(b, "z", -11.95, -3.85, .8, "cold_wall", None); wall(b, "z", -11.95, .8, 10, "back_wall", None); wall(b, "x", 9.95, -12, -5.85, None, "back_wall", doors=((-7.3, -6.2),)); wall(b, "x", 9.95, -5.85, 0, None, "bath_tile", windows=((-2.2, -.8, 1.9, 2.5),)); wall(b, "z", -.05, 5.5, 9.9, None, "bath_tile", windows=((6.0, 7.3, 1.9, 2.5),))
    pane(b, "x", 9.95, -2.2, -.8, 1.9, 2.5); pane(b, "z", -.05, 6.0, 7.3, 1.9, 2.5)
    # Partitions
    wall(b, "x", .8, -11.9, -8.95, "back_wall", "cold_wall"); wall(b, "x", 4.15, -11.9, -8.95, "back_wall", "back_wall", doors=((-10.9, -9.8),)); wall(b, "x", 7.15, -11.9, -7.75, "back_wall", "back_wall")
    wall(b, "z", -7.7, 5.5, 9.9, "back_wall", "back_wall", doors=((5.75, 6.85), (7.45, 8.55))); wall(b, "z", -5.85, 5.55, 9.9, "bath_tile", "back_wall", doors=((6.2, 7.3),))
    wall(b, "x", 5.6, -5.8, -.1, "bath_tile", None, group="None")
    # Stalls: floor to ceiling, each with a proper door
    wall(b, "x", 8.05, -5.8, -2.8, "bath_wall", "bath_tile", doors=((-5.65, -4.55), (-4.15, -3.05)), t=.08); wall(b, "z", -4.35, 8.05, 9.9, "bath_wall", "bath_wall", t=.08); wall(b, "z", -2.8, 7.55, 9.9, "bath_wall", "bath_wall", t=.08); wall(b, "x", 7.55, -2.8, -.1, "bath_wall", "bath_tile", doors=((-2.45, -1.35),), t=.08)
    # Lamps
    for x, z, w in ((-2.7, -10.4, 1.0), (-.4, -10.4, 1.0), (2.45, -10.4, 1.6), (5.6, -9.9, 1.1), (8.5, -9.9, 1.1), (7.7, -6.75, 1.6), (6.8, -3.4, .9), (9.0, -5.05, .5), (9.0, -3.55, .5), (8.8, -1.5, .9)): batten(b, x, z, w, "warm_lit" if 4.2 < x and z < -7.7 else "tube")
    # Pipes along the corridor and storage ceilings
    for z, r, m in ((-6.0, .05, "steel"), (-6.14, .03, "rust")): b.cyl((5.55, 2.8, z), (9.9, 2.8, z), r, m, 8, caps=False)
    for z, r, m in ((-11.75, .045, "rust"), (-11.62, .02, "steel")): b.cyl((.85, 2.84, z), (7.1, 2.84, z), r, m, 8, caps=False)
    # --- Cold store: open racks behind the coolers, drinks along the back, the fan unit
    for x in (-3.0, -2.5, -.1, .7): pass
    for k in range(7): b.box((-3.87 + (k % 2) * .02, 1.1, -10.82 + k * .155), (.004, 2.16, .14), "strip", 0)
    b.box((-1.9, 2.55, -11.62), (2.2, .5, .45), "white_metal", .02); b.box((-1.9, 2.31, -11.62), (2.2, .03, .5), "steel", .006)
    for x in (-2.45, -1.35):
        b.cyl((x, 2.55, -11.4), (x, 2.55, -11.37), .19, "black", 18); [b.cyl((x, 2.55, -11.365), (x, 2.55, -11.36), .19 - k * .045, "steel", 18, .18 - k * .045, caps=False) for k in range(4)]
        for a in range(5): b.box((x + .08 * math.cos(a * 1.257), 2.55 + .08 * math.sin(a * 1.257), -11.375), (.06, .06, .008), "steel", 0)
    rack(b, -1.3, -11.42, 4.1)
    for x, n, m in ((-3.35, 4, "red"),):
        for k in range(n):
            y = .02 + k * .31; z = -9.3
            b.box((x, y + .02, z), (.46, .03, .33), m, .005)
            for dz in (-.17, .17): b.box((x, y + .07, z + dz), (.48, .05, .02), m, .006); b.box((x, y + .26, z + dz), (.48, .07, .02), m, .006); [b.box((x + e * .23, y + .15, z + dz), (.02, .26, .02), m, .004) for e in (-1, -.33, .33, 1)]
            for s in (-1, 1): b.box((x + s * .235, y + .17, z), (.02, .25, .34), m, .006)
            for i in range(4):
                for j in range(3): b.lathe((x - .165 + i * .11, y + .035, z - .11 + j * .11), [(.036, 0), (.04, .1), (.034, .16), (.014, .21), (.014, .235), (0, .237)], ("bottle_green", "bottle_brown")[(i + k) % 2], 8)
        b.solid((x, .63, -9.3), (.5, 1.26, .36))
    b.sign((-3.79, 1.6, -11.3), .001, "danger", "+x")
    # --- Dry storage: racks on both sides, a stack still on its pallet, the ladder
    rack(b, 2.48, -11.42, 3.1); rack(b, 2.35, -9.42, 2.7, yaw=180)
    b.sign((4.21, 2.4, -10.35), .5, "storage", "+x"); b.sign((.862, 1.6, -10.4), .4, "p_missing", "+x")
    b.at(1.15, 0, -10.2)
    for x in (-.17, .17): b.cyl((x, 0, .0), (x, 1.75, .2), .018, "chrome", 8)
    for k in range(6): b.box((0, .25 + k * .27, .03 + k * .031), (.34, .025, .07), "chrome", .004)
    b.at()
    # --- Staff room: lockers, kitchenette, a table where nobody sits
    for i in range(5):
        x = 4.55 + i * .36; b.box((x, .95, -11.65), (.35, 1.86, .48), "blue" if i % 2 else "steel", .008); [b.box((x, 1.6 - k * .05, -11.405), (.2, .012, .006), "black", 0) for k in range(4)]; b.box((x + .12, 1.0, -11.4), (.02, .1, .02), "chrome", .003)
    b.solid((5.27, .95, -11.65), (1.8, 1.9, .48)); b.box((6.65, .46, -11.62), (.85, .86, .54), "wood", .006); b.box((6.65, .91, -11.6), (.9, .04, .6), "stone", .008); b.solid((6.65, .47, -11.6), (.9, .94, .6)); b.box((6.65, 1.85, -11.72), (.85, .6, .34), "wood", .008); b.solid((6.65, 1.85, -11.72), (.85, .6, .34))
    b.box((6.5, .935, -11.6), (.4, .012, .36), "chrome", .003); b.pipe([(6.5, .93, -11.8), (6.5, 1.2, -11.8), (6.5, 1.22, -11.68)], .011, "chrome", 7); b.lathe((6.9, .93, -11.6), [(0, 0), (.08, 0), (.085, .12), (.06, .19), (0, .2)], "steel", 14)
    b.at(6.2, 0, -9.35); b.box((0, .73, 0), (1.0, .04, .7), "wood", .01); [b.box((x, .36, z), (.045, .72, .045), "frame", .005) for x in (-.45, .45) for z in (-.3, .3)]; b.solid((0, .37, 0), (1.0, .75, .7))
    b.lathe((.2, .75, .1), [(0, 0), (.036, 0), (.038, .09), (.032, .09), (.03, .02), (0, .02)], "white_metal", 12); b.box((-.2, .76, -.05), (.21, .008, .29), "paper", 0); b.sign((-.2, .765, -.05), .2, "news", "+y", .27)
    for x, z, a in ((-.28, .62, 0), (.3, .6, 12), (-.2, -.62, 184), (.95, -.1, 110)):
        b.at(6.2 + x, 0, -9.35 + z, a); b.box((0, .45, 0), (.4, .03, .4), "wood", .01); b.box((0, .72, .19), (.4, .3, .025), "wood", .01); [b.cyl((px, 0, pz), (px * .9, .9 if pz > 0 else .45, pz), .012, "frame", 7) for px in (-.18, .18) for pz in (-.18, .19)]; b.solid((0, .4, 0), (.38, .8, .38))
    b.at(); b.sign((7.09, 1.6, -9.0), .45, "rota", "-x"); b.sign((7.09, 1.5, -9.7), .4, "calendar", "-x"); b.sign((5.6, 2.42, -7.76), .001, "office", "-z"); b.sign((4.21, 1.6, -8.6), .4, "p_wash", "+x")
    # --- Corridor
    b.sign((8.0, 2.42, -7.64), .5, "office"); b.sign((6.3, 2.42, -7.64), .5, "lounge"); b.sign((6.75, 2.42, -5.91), .5, "restroom", "-z"); b.sign((9.89, 2.42, -6.75), .6, "exit", "-x", mat="signs_lit"); b.sign((9.2, 1.6, -7.64), .4, "p_camera"); b.sign((5.9, 1.55, -5.91), .001, "p_missing", "-z")
    b.at(9.0, 0, -6.13); [b.box((.0, .16 + k * .27, 0), (.46, .26, .34), ("blue", "red", "green_metal")[k], .02) for k in range(3)]; b.solid((0, .41, 0), (.46, .82, .34)); b.at()
    # --- Office
    b.box((8.55, .745, -11.5), (1.7, .035, .72), "wood", .01); b.solid((8.55, .37, -11.5), (1.7, .76, .72)); b.box((9.15, .36, -11.51), (.43, .72, .65), "wood", .008); [b.box((9.15, .14 + k * .235, -11.18), (.38, .21, .015), "wood", .008) or b.box((9.15, .16 + k * .235, -11.165), (.12, .02, .02), "black", .003) for k in range(3)]; b.box((7.73, .36, -11.51), (.035, .72, .65), "wood", .006)
    b.box((8.5, 1.1, -11.7), (.56, .34, .025), "black", .008); b.sign((8.5, 1.1, -11.686), .53, "pc", mat="signs_lit", h=.31); b.box((8.5, .86, -11.71), (.05, .16, .03), "black", .005); b.box((8.5, .77, -11.7), (.24, .012, .18), "black", .004); b.sign((8.5, .782, -11.36), .42, "keys", "+y", .14); b.box((8.5, .772, -11.36), (.45, .02, .16), "dark_plastic", .005); b.box((8.84, .775, -11.34), (.06, .025, .1), "black", .01); b.solid((8.5, 1.0, -11.7), (.56, .5, .2))
    for i, (x, z, a) in enumerate(((7.95, -11.45, 12), (8.08, -11.35, -20), (7.88, -11.62, 40))): b.at(x, .765 + i * .003, z, a); b.box((0, 0, 0), (.21, .003, .29), "paper", 0); b.at()
    b.lathe((8.2, .762, -11.62), [(0, 0), (.036, 0), (.038, .09), (.032, .09), (.03, .02), (0, .02)], "orange", 12); b.cyl((9.2, .76, -11.6), (9.2, .78, -11.6), .07, "black", 12); b.pipe([(9.2, .78, -11.6), (9.2, 1.05, -11.62), (9.06, 1.18, -11.5)], .01, "black", 6); b.cyl((9.1, 1.2, -11.54), (8.98, 1.12, -11.44), .03, "black", 12, .08)
    b.at(8.5, 0, -10.65, 15); b.box((0, .46, 0), (.48, .09, .46), "leather", .03); b.box((0, .82, .23), (.44, .5, .08), "leather", .035); b.box((0, .55, .24), (.06, .2, .03), "black", .005); b.cyl((0, .1, 0), (0, .42, 0), .03, "chrome", 10); b.solid((0, .5, .05), (.46, 1.0, .5))
    for k in range(5): a = k * 1.257; b.cyl((0, .1, 0), (.27 * math.cos(a), .06, .27 * math.sin(a)), .022, "black", 6, .015); b.cyl((.27 * math.cos(a), .0, .27 * math.sin(a)), (.27 * math.cos(a), .06, .27 * math.sin(a)), .025, "black", 8)
    b.at(9.65, 0, -8.8, -90); b.box((0, .7, 0), (.9, 1.4, .46), "green_metal", .012); b.solid((0, .7, 0), (.9, 1.4, .5)); [b.box((0, y, .24), (.84, .42, .02), "green_metal", .01) or b.box((0, y + .1, .26), (.2, .025, .02), "chrome", .005) or b.box((0, y - .06, .253), (.1, .05, .006), "paper", 0) for y in (.28, .73, 1.18)]
    b.at(7.5, 0, -11.2); b.box((0, .35, 0), (.5, .7, .55), "dark_plastic", .02); b.box((0, .35, .285), (.42, .6, .02), "steel", .01); b.cyl((0, .4, .3), (0, .4, .33), .06, "chrome", 16); b.pipe([(.14, .28, .3), (.14, .28, .34), (.06, .28, .34)], .012, "chrome", 6); b.solid((0, .35, 0), (.5, .7, .6)); b.at()
    for y in (1.55, 1.95): b.box((8.5, y, -11.76), (1.7, .025, .26), "wood", .005); b.solid((8.5, y, -11.76), (1.7, .03, .26)); [b.box((7.75 + k * .062, y + .15, -11.77), (.05, .27, .2), ("brand", "orange", "blue", "paper", "red")[(k * 7) % 5], .004) for k in range(24) if k % 9 != 5]
    b.box((7.215, 1.6, -9.6), (.03, .8, 1.3), "wood", .012); b.box((7.235, 1.6, -9.6), (.006, .72, 1.22), "cardboard", 0)
    for z, y, n, w in ((-9.95, 1.62, "p_missing", .26), (-9.55, 1.72, "rota", .3), (-9.2, 1.6, "news", .3), (-9.56, 1.42, "receipt", .07)): b.sign((7.24, y, z), w, n, "+x"); b.cyl((7.24, y + .1, z), (7.252, y + .1, z), .008, "red", 6)
    # --- Restroom: two basins, one long mirror
    b.at(5.65, 0, -4.2, 90)
    b.box((0, .8, .27), (1.9, .06, .54), "stone", .012); b.box((0, .6, .3), (1.86, .34, .46), "wood", .01); b.solid((0, .6, .27), (1.9, .46, .54))
    for x in (-.48, .48): b.lathe((x, .83, .29), [(.0, .0), (.12, .0), (.19, .06), (.21, .12), (.2, .125), (.17, .06), (.1, .015), (0, .015)], "porcelain", 22); b.pipe([(x, .83, .06), (x, 1.05, .06), (x, 1.08, .12), (x, 1.02, .2)], .013, "chrome", 8); b.box((x + .06, 1.0, .06), (.08, .012, .014), "chrome", .003)
    b.box((0, 1.6, .012), (1.9, .9, .02), "frame", .006); b.face([(-.93, 1.17, .024), (.93, 1.17, .024), (.93, 2.03, .024), (-.93, 2.03, .024)], "mirror"); b.box((0, 2.12, .05), (1.8, .04, .06), "tube", .006); b.sign((1.25, 1.6, .004), .32, "p_wash")
    b.at(5.72, 0, -2.6); b.box((0, 1.2, 0), (.13, .36, .3), "white_metal", .015); b.box((.02, .35, .5), (.28, .7, .28), "steel", .02); b.solid((.02, .35, .5), (.28, .7, .28)); b.at()
    b.sign((8.0, 2.4, -5.1), .2, "stall1", "-x"); b.sign((8.0, 2.4, -3.6), .2, "stall2", "-x"); b.sign((7.5, 2.42, -1.9), .24, "disabled", "-x")
    for x, z, yaw in ((9.45, -5.05, -90), (9.45, -3.55, -90), (9.4, -.95, -90)):
        b.at(x, 0, z, yaw); b.lathe((0, 0, 0), [(.12, 0), (.1, .06), (.09, .18), (.17, .33), (.2, .4), (.19, .415), (.14, .4), (.1, .28), (0, .26)], "porcelain", 20); [b.cyl((.17 * math.sin(k * .449), .425, .17 * math.cos(k * .449)), (.17 * math.sin(k * .449 + .46), .425, .17 * math.cos(k * .449 + .46)), .022, "white_metal", 6) for k in range(14)]
        b.box((0, .66, -.3), (.46, .4, .2), "porcelain", .025); b.box((0, .875, -.3), (.48, .04, .22), "porcelain", .01); b.box((-.16, .78, -.19), (.06, .02, .02), "chrome", .003); b.solid((0, .4, -.1), (.44, .8, .6)); b.cyl((.36, .7, .0), (.36, .7, .12), .055, "paper", 12); b.at()
    b.pipe([(9.82, .75, -1.6), (9.7, .75, -1.6), (9.7, .75, -.4)], .018, "chrome", 8); b.pipe([(8.9, .75, -.16), (9.6, .75, -.16)], .018, "chrome", 8)


@part
def fridge_case_open(b):
    """A cooler that backs onto the cold store: no rear panel, so it can be filled from behind."""
    PARTS["fridge_case"](b)
    b.faces = [f for f in b.faces if not all(p[2] < -.59 for p in f[0]) or f[1] != "white_metal"]
