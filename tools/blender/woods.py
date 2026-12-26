"""Things that stand in the woods around the station, and the mess the night's chores are about. Runs after station.py."""


@part
def generator(b):
    """Diesel set under a lean-to roof. It keeps the lights on when the line is down."""
    b.box((0, .06, 0), (2.2, .12, 1.3), "kerb", .02); b.box((0, .62, 0), (1.5, .8, .72), "green_metal", .03); b.box((0, 1.06, 0), (1.56, .07, .78), "black", .015)
    for k in range(8): b.box((-.52 + k * .1, .66, .365), (.05, .46, .02), "black", .004)
    b.box((.5, .72, .372), (.36, .42, .03), "steel", .008)
    for x in (.42, .58): b.cyl((x, .82, .385), (x, .82, .396), .05, "paper", 16); b.box((x, .835, .398), (.008, .04, .003), "red", 0)
    b.cyl((.5, .64, .385), (.5, .64, .41), .028, "red", 12)
    b.pipe([(-.5, 1.08, 0), (-.5, 1.5, 0), (-.5, 1.6, -.2), (-.5, 1.9, -.75)], .035, "rust", 9); b.cyl((-.2, 1.09, .1), (-.2, 1.16, .1), .05, "line_paint", 14)
    for x in (-1.05, 1.05):
        for z, h in ((.62, 2.25), (-.62, 1.95)): b.box((x, h / 2, z), (.09, h, .09), "wood", .01)
    for k in range(9): x = -1.2 + k * .3; b.face([(x, 2.36, .85), (x + .15, 2.4, .85), (x + .15, 2.0, -.85), (x, 1.96, -.85)], "rust"); b.face([(x + .15, 2.4, .85), (x + .3, 2.36, .85), (x + .3, 1.96, -.85), (x + .15, 2.0, -.85)], "rust"); b.face([(x, 1.95, -.85), (x + .15, 1.99, -.85), (x + .15, 2.39, .85), (x, 2.35, .85)], "rust"); b.face([(x + .15, 1.99, -.85), (x + .3, 1.95, -.85), (x + .3, 2.35, .85), (x + .15, 2.39, .85)], "rust")
    for x, m in ((-.95, "red"), (-.66, "red")): b.box((x + .05, .3, .95), (.24, .36, .16), m, .03); b.pipe([(x - .02, .48, .95), (x, .55, .95), (x + .1, .55, .95), (x + .12, .48, .95)], .012, m, 6)
    b.sign((0, .9, .376), .2, "danger")


@part
def water_pump(b):
    """The station's own well: a hand wheel on a pipe, a pressure tank and a gauge."""
    b.box((0, .07, 0), (1.5, .14, 1.0), "kerb", .02); b.lathe((-.35, .14, 0), [(.0, 0), (.27, .03), (.3, .12), (.3, .85), (.24, .98), (.05, 1.03), (0, 1.03)], "blue", 20)
    b.pipe([(-.06, .42, 0), (.3, .42, 0), (.3, .95, 0), (.62, .95, 0), (.62, .14, 0)], .035, "steel", 10); b.cyl((.3, .95, 0), (.3, 1.12, 0), .018, "steel", 8)
    for k in range(12): a, c = k * math.tau / 12, (k + 1) * math.tau / 12; b.cyl((.3 + .13 * math.cos(a), 1.12, .13 * math.sin(a)), (.3 + .13 * math.cos(c), 1.12, .13 * math.sin(c)), .013, "red", 6)
    for k in range(3): a = k * math.pi / 3; b.cyl((.3 - .13 * math.cos(a), 1.12, -.13 * math.sin(a)), (.3 + .13 * math.cos(a), 1.12, .13 * math.sin(a)), .008, "red", 5)
    b.cyl((.62, .72, .03), (.62, .72, .07), .06, "paper", 18); b.cyl((.62, .72, .0), (.62, .72, .065), .068, "black", 18); b.box((.63, .735, .073), (.007, .05, .003), "red", 0)


@part
def lantern_post(b):
    b.cyl((0, -.2, 0), (.03, 1.75, 0), .055, "bark", 8, .045); b.pipe([(.02, 1.66, 0), (.18, 1.78, 0), (.34, 1.74, 0)], .012, "rust", 6); b.pipe([(.34, 1.74, 0), (.34, 1.62, 0)], .005, "steel", 4)
    b.lathe((.34, 1.3, 0), [(0, 0), (.075, 0), (.08, .03), (.05, .06)], "rust", 12); b.lathe((.34, 1.35, 0), [(.045, 0), (.065, .07), (.045, .15)], "glass", 12); b.lathe((.34, 1.5, 0), [(.075, 0), (.06, .05), (.02, .1), (0, .11)], "rust", 12)
    b.box((.0, 1.15, .06), (.2, .12, .02), "line_paint", .004)


@part
def lantern_flame(b): b.lathe((0, 0, 0), [(0, 0), (.022, .025), (.014, .06), (0, .1)], "warm_lit", 9)


@part
def trail_cam(b):
    b.cyl((0, -.2, 0), (.05, 3.4, .03), .17, "bark", 10, .13); b.box((0, 1.4, .19), (.13, .18, .09), "green_metal", .015); b.cyl((0, 1.44, .235), (0, 1.44, .245), .025, "black", 12); b.box((0, 1.36, .237), (.07, .04, .005), "scan_glass", 0); b.cyl((.045, 1.47, .236), (.045, 1.47, .242), .006, "scan_beam", 6)
    for y in (1.33, 1.47): b.cyl((0, y, .02), (0, y + .02, .02), .172, "black", 12, caps=False)


@part
def hide(b):
    """A hunter's high seat. Nobody has a permit for one here."""
    for x in (-.6, .6):
        for z in (-.55, .55): b.cyl((x * 1.35, -.1, z * 1.35), (x, 2.7, z), .05, "bark", 7)
    b.box((0, 2.7, 0), (1.5, .07, 1.4), "plywood", .008)
    for s in (-1, 1): b.box((s * .72, 3.15, 0), (.04, .85, 1.36), "plywood", .008)
    b.box((0, 3.15, -.66), (1.46, .85, .04), "plywood", .008); b.box((0, 3.0, .66), (1.46, .5, .04), "plywood", .008); b.box((0, 4.35, 0), (1.8, .05, 1.7), "rust", .008)
    for x in (-.7, .7):
        for z in (-.62, .62): b.box((x, 3.5, z), (.06, 1.66, .06), "wood", .006)
    for x in (-.22, .22): b.cyl((x, -.1, 1.25), (x, 2.8, .7), .028, "bark", 6)
    for k in range(8): t = (k + 1) / 9; b.cyl((-.26, 2.9 * t - .1, 1.25 - .55 * t), (.26, 2.9 * t - .1, 1.25 - .55 * t), .02, "bark", 6)


@part
def fire_pit(b):
    rng = random.Random(4)
    for k in range(11): a = k * math.tau / 11; b.lathe((.55 * math.cos(a), -.03, .55 * math.sin(a)), [(0, 0), (.13, .02), (.15, .1), (.09, .2 + rng.uniform(-.03, .04)), (0, .22)], "stone", 7)
    b.lathe((0, 0, 0), [(.45, .015), (.2, .05), (0, .06)], "black", 12)
    for k in range(5): a = k * 1.25; b.cyl((.3 * math.cos(a), .05, .3 * math.sin(a)), (-.06 * math.cos(a), .24, -.06 * math.sin(a)), .035, "bark", 7)


@part
def log_seat(b):
    b.cyl((-.8, .2, 0), (.8, .22, .06), .2, "bark", 12, .18); [b.cyl((s * .803, .21, 0 if s < 0 else .06), (s * .806, .21, 0 if s < 0 else .06), .17, "plywood", 12) for s in (-1, 1)]


@part
def leaf_pile(b):
    rng = random.Random(9); b.lathe((0, -.01, 0), [(.5, 0), (.38, .06), (.18, .13), (0, .16)], "leaf_ground", 14)
    for k in range(46): a, r = rng.uniform(0, math.tau), .62 * math.sqrt(rng.random()); y = max(.015, .17 * (1 - r / .5)); s = rng.uniform(.05, .09); t = rng.uniform(0, math.tau); u, v = s * math.cos(t), s * math.sin(t); x, z = r * math.cos(a), r * math.sin(a); b.face([(x - u, y, z - v), (x + v, y + .012, z - u), (x + u, y + .02, z + v), (x - v, y + .008, z + u)], "bark" if k % 3 else "rust")


@part
def dirty_dishes(b):
    for k in range(4): b.lathe((-.16, k * .022, 0), [(0, 0), (.06, 0), (.11, .018), (.105, .021), (.055, .006), (0, .006)], "porcelain", 20)
    b.lathe((-.16, .089, 0), [(0, 0), (.05, .001), (.07, .003)], "sausage", 12)
    for x, z, m in ((.05, .08, "white_metal"), (.13, -.04, "red"), (.02, -.09, "porcelain")): b.lathe((x, 0, z), [(0, 0), (.034, 0), (.037, .09), (.031, .09), (.03, .015), (0, .012)], m, 14); b.pipe([(x + .036, .07, z), (x + .058, .065, z), (x + .056, .03, z), (x + .036, .02, z)], .005, m, 5)
    b.lathe((.22, 0, .06), [(0, 0), (.09, 0), (.12, .08), (.115, .082), (.085, .008), (0, .008)], "steel", 18); b.cyl((.18, .03, .05), (.34, .12, .1), .005, "chrome", 5)


@part
def clean_dishes(b):
    b.box((0, .012, 0), (.44, .012, .28), "chrome", .003)
    for k in range(5): b.cyl((-.17 + k * .035, .13, 0), (-.165 + k * .035, .13, 0), .105, "porcelain", 20)
    for x, z, m in ((.06, .07, "white_metal"), (.15, .07, "red"), (.06, -.06, "porcelain")): b.lathe((x, .02, z), [(.0, .09), (.034, .09), (.037, 0), (.031, 0)], m, 14)


@part
def grime(b):
    """A sticky ring, crumbs and a crushed cup: what people leave on a table."""
    b.lathe((0, .0015, 0), [(.036, 0), (.044, .0004)], "bark", 18); b.lathe((.09, .0015, .05), [(0, 0), (.05, .0004)], "sausage", 11); rng = random.Random(3)
    for k in range(14): b.box((rng.uniform(-.16, .16), .004, rng.uniform(-.1, .1)), (.008, .006, .007), "pastry", .001)
    b.cyl((-.12, .03, -.04), (-.04, .034, -.06), .03, "paper", 10, .036)


@part
def rubbish_bag(b): b.lathe((0, 0, 0), [(0, 0), (.17, .02), (.23, .16), (.17, .3), (.05, .38), (.08, .45), (0, .43)], "bin_bag", 14)
