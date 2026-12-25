"""Models the whole gas station. Runs inside Blender after kit.py; see tools/README.md.

STATIC pieces are built in world position and only need dropping into the scene. PARTS are things that
move or repeat, built around their own origin. Sizes match the collision shapes in Godot.
"""
STATIC, PARTS = {}, {}


def static(f): STATIC[f.__name__] = f; return f
def part(f): PARTS[f.__name__] = f; return f


def slab(b, lo, hi, front, back=None, axis="z", ends="trim"):
    """A wall between two corners, with a different finish on each side. front faces +axis."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    F = {"+z": ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]), "-z": ([(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)]),
         "+x": ([(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)]), "-x": ([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)]),
         "+y": ([(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)]), "-y": ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)])}
    for k, pts in F.items():
        mat = front if k == "+" + axis else (back or front) if k == "-" + axis else ends
        if mat: b.face(pts, mat)


def frame(b, x0, x1, top, z, depth, mat="trim", axis="z"):
    """Door casing around an opening in a wall."""
    w = .07
    put = (lambda a, y, d: (a, y, z + d)) if axis == "z" else (lambda a, y, d: (z + d, y, a))
    size = (lambda a, y, d: (a, y, d)) if axis == "z" else (lambda a, y, d: (d, y, a))
    for x in (x0 - w / 2 + .02, x1 + w / 2 - .02): b.box(put(x, top / 2, 0), size(w, top, depth + .05), mat)
    b.box(put((x0 + x1) / 2, top + w / 2 - .02, 0), size(x1 - x0 + w * 2 - .04, w, depth + .05), mat)


def carton(b, c, s, tape="tape", yaw=0, mark=True):
    x, y, z = c
    b.box(c, s, "cardboard", .012)
    b.box((x, y + s[1] / 2, z), (.055, .003, s[2] * 1.002), tape, 0)
    for k in (-1, 1): b.box((x, y + s[1] / 2 - .05, z + k * s[2] / 2), (.055, .1, .003), tape, 0)
    if mark: b.sign((x + s[0] * .2, y - s[1] * .1, z + s[2] / 2 + .002), min(s[0] * .4, .22), "sku")


def pallet(b, c, w, d):
    x, y, z = c
    for i in range(5): b.box((x, y + .11, z + (i - 2) * d / 5), (w, .02, d / 6.5), "plywood", .003)
    for i in (-1, 0, 1): b.box((x + i * w * .42, y + .05, z), (.08, .1, d * .98), "plywood", .003)


@part
def door(b):
    b.box((.55, 1.1, 0), (1.08, 2.16, .045), "door_wood", .006)
    for s in (-1, 1):
        for y, h in ((1.62, .82), (.62, .82)): b.box((.55, y, s * .024), (.78, h, .012), "door_wood", .012)
        b.box((.55, .16, s * .026), (1, .24, .006), "chrome", .002); b.box((.98, 1.05, s * .027), (.07, .24, .012), "chrome", .004); b.cyl((.98, 1.08, s * .03), (.98, 1.08, s * .08), .012, "chrome", 7); b.box((.935, 1.08, s * .085), (.13, .022, .018), "chrome", .006)
    for y in (.25, 1.1, 1.95): b.cyl((0, y - .05, .02), (0, y + .05, .02), .012, "chrome", 6)


@part
def door_steel(b):
    b.box((.55, 1.1, 0), (1.08, 2.16, .05), "green_metal", .008)
    for s in (-1, 1):
        b.box((.55, .9, s * .045), (.84, .05, .04), "chrome", .01); [b.box((x, .9, s * .035), (.06, .1, .04), "black", .006) for x in (.13, .97)]; b.box((.55, .16, s * .027), (1, .24, .006), "chrome", .002)
        b.box((.55, 1.6, s * .026), (.26, .5, .008), "black", .004); b.box((.55, 1.6, s * .028), (.2, .44, .008), "cooler_glow", 0)
    for y in (.25, 1.1, 1.95): b.cyl((0, y - .05, .02), (0, y + .05, .02), .014, "chrome", 6)


@part
def slide_leaf(b):
    b.box((0, 0, 0), (1, 2.16, .012), "glass", 0)
    for x in (-.52, .52): b.box((x, 0, 0), (.06, 2.3, .06), "steel", .008)
    b.box((0, 1.11, 0), (.98, .08, .06), "steel", .008); b.box((0, -1.08, 0), (.98, .14, .06), "steel", .008); b.box((0, -.08, 0), (.98, .05, .05), "steel", .006)
    for s, to in ((.012, "+z"), (-.012, "-z")): b.sign((0, .42, s), .3, "hours", to)
    for s in (-1, 1): b.box((.42, .2, s * .05), (.03, .5, .03), "chrome", .006)


@part
def slide_track(b):
    b.box((0, 2.36, 0), (4.4, .14, .14), "steel", .012); b.box((0, 2.36, .075), (.16, .06, .03), "black", .01); b.cyl((0, 2.35, .088), (0, 2.35, .096), .014, "scan_beam", 8)


@part
def fridge_case(b):
    b.box((0, .1, -.33), (.8, .2, .58), "black", .01); [b.box((0, .05 + k * .035, -.035), (.7, .012, .01), "steel", 0) for k in range(4)]
    for x in (-.39, .39): b.box((x, 1.16, -.315), (.022, 1.92, .57), "dark_plastic", .004)
    b.box((0, 2.115, -.315), (.8, .03, .57), "dark_plastic", .004); b.box((0, 1.16, -.6), (.78, 1.92, .012), "white_metal", 0); b.box((0, 2.07, -.07), (.74, .035, .05), "cooler_glow", .004)
    for y in (.212, .603, .993, 1.383, 1.742): b.box((0, y, -.33), (.756, .014, .5), "chrome", .002); b.box((0, y + .01, -.078), (.756, .045, .008), "white_metal", .002)


@part
def fridge_door(b):
    b.box((.39, .96, 0), (.68, 1.8, .012), "glass", 0)
    for x in (.025, .755): b.box((x, .96, 0), (.05, 1.92, .045), "dark_plastic", .008)
    b.box((.39, 1.89, 0), (.68, .06, .045), "dark_plastic", .008); b.box((.39, .03, 0), (.68, .06, .045), "dark_plastic", .008)
    b.pipe([(.72, .66, .02), (.72, .68, .065), (.72, 1.23, .065), (.72, 1.25, .02)], .012, "chrome", 7)


@part
def drawer_tray(b):
    b.box((0, 0, .02), (.72, .22, .04), "plywood", .012); b.box((0, 0, .042), (.62, .13, .008), "plywood", .008); b.pipe([(-.1, .01, .04), (-.1, .01, .075), (.1, .01, .075), (.1, .01, .04)], .008, "chrome", 6)
    b.box((0, -.09, -.21), (.66, .015, .42), "wood", 0); [b.box((x, -.03, -.21), (.018, .13, .42), "wood", .003) for x in (-.32, .32)]; b.box((0, -.03, -.415), (.66, .13, .015), "wood", .003)
    # What the last clerk left behind
    b.cyl((-.24, -.075, -.1), (-.16, -.075, -.22), .006, "orange", 6); b.box((.25, -.075, -.12), (.05, .02, .08), "black", .006); [b.cyl((.24 + k * .02, -.08, -.3 + k * .013), (.24 + k * .02, -.076, -.3 + k * .013), .012, "coin", 8) for k in range(3)]


@part
def rule_book(b):
    b.box((0, -.02, 0), (.25, .008, .33), "book_leather", .003); b.box((0, .02, 0), (.25, .008, .33), "book_leather", .003); b.box((-.122, 0, 0), (.012, .045, .33), "book_leather", .005); b.box((.004, 0, 0), (.232, .034, .315), "old_paper", .002)
    for x in (-1, 1):
        for z in (-1, 1): b.box((x * .108, .022, z * .148), (.034, .01, .034), "brass", .003)
    b.box((.128, 0, .02), (.008, .03, .05), "brass", .003); b.box((.04, .024, 0), (.012, .003, .335), "red", 0); b.box((.04, -.0, .18), (.012, .002, .05), "red", 0)
    b.lathe((0, .0245, -.03), [(.052, 0), (.05, .003), (.036, .003), (.034, 0)], "brass", 12); b.lathe((0, .0245, -.03), [(.016, 0), (.012, .004), (0, .005)], "red", 8)


@part
def bell(b):
    b.lathe((0, 0, 0), [(.075, 0), (.078, .012), (.07, .02), (.03, .022)], "black", 14); b.lathe((0, .022, 0), [(.066, 0), (.068, .008), (.06, .03), (.036, .052), (.01, .06), (0, .06)], "brass", 16); b.cyl((0, .08, 0), (0, .098, 0), .009, "chrome", 8); b.lathe((0, .096, 0), [(.014, 0), (.016, .006), (0, .012)], "chrome", 10)


@part
def breaker(b):
    b.box((0, 0, .05), (.4, .56, .1), "steel", .012); b.sign((0, -.02, .102), .33, "breaker", h=.48); b.box((.0, .04, .125), (.05, .05, .05), "black", .008); b.box((0, .09, .155), (.035, .14, .035), "red", .01); b.pipe([(.1, .28, .05), (.1, 1.5, .03)], .02, "steel", 6); b.pipe([(-.08, .28, .05), (-.08, 1.5, .03)], .014, "steel", 6)


@part
def cctv_camera(b):
    b.box((0, 0, .08), (.1, .1, .24), "white_metal", .015); b.box((0, .058, .06), (.13, .012, .3), "white_metal", .005); b.cyl((0, 0, -.04), (0, 0, -.075), .038, "black", 10); b.cyl((0, 0, -.074), (0, 0, -.078), .026, "scan_glass", 10); b.cyl((.032, -.03, -.041), (.032, -.03, -.046), .006, "scan_beam", 6); b.pipe([(0, .05, .1), (0, .14, .14), (0, .24, .2)], .015, "steel", 6)


@part
def monitor(b):
    b.box((0, .32, .06), (.8, .62, .26), "dark_plastic", .03); b.box((0, .33, -.12), (.6, .46, .16), "dark_plastic", .06); b.box((0, .02, .02), (.5, .05, .34), "dark_plastic", .01)
    for x, y, w, h in ((0, .605, .78, .04), (0, .035, .78, .04), (-.375, .32, .04, .56), (.375, .32, .04, .56)): b.box((x, y, .198), (w, h, .025), "black", .008)
    [b.cyl((.2 + k * .045, .036, .21), (.2 + k * .045, .036, .218), .011, "steel", 8) for k in range(4)]; b.cyl((-.33, .036, .21), (-.33, .036, .216), .007, "scan_beam", 6)
    [b.box((0, .616 + .012, -.02 + k * .03), (.5, .006, .012), "black", 0) for k in range(4)]


@part
def till_drawer(b):
    """Slides toward the clerk, along +z. Cups are 0.075 wide."""
    b.box((0, 0, 0), (.46, .12, .03), "dark_plastic", .008); b.cyl((0, .02, .015), (0, .02, .022), .012, "chrome", 8); b.box((0, -.052, -.2), (.44, .008, .4), "black", 0)
    for x in (-.218, .218): b.box((x, -.025, -.2), (.008, .05, .4), "black", .002)
    for k in range(4): b.box((-.11 + k * .11 if k < 3 else .218, -.03, -.2), (.006, .045, .38), "black", .001)
    b.box((0, -.03, -.2), (.43, .045, .006), "black", .001)


def bill(b, mark):
    for k in range(5): b.box((.0015 * (k % 2), k * .0022, .001 * (k % 3)), (.088, .002, .17), "bill" if k < 4 else mark, 0)
    b.box((0, .0105, 0), (.05, .001, .05), "paper", 0)


@part
def money_10(b): bill(b, "bill_10")
@part
def money_5(b): bill(b, "bill_5")
@part
def money_1(b): bill(b, "bill_1")


@part
def scanner(b):
    b.box((0, .06, .02), (.034, .13, .045), "black", .01); b.box((0, .14, -.02), (.06, .05, .12), "orange", .014); b.box((0, .14, -.082), (.046, .03, .006), "scan_glass", .002); b.box((0, .1, -.012), (.014, .03, .012), "red", .003); b.pipe([(0, 0, .02), (0, -.03, .06), (.03, -.04, .12)], .006, "black", 5)


@part
def card_terminal(b):
    b.box((0, .035, 0), (.09, .05, .17), "dark_plastic", .014); b.box((0, .063, -.045), (.064, .006, .045), "cooler_glow", .001); b.sign((0, .0615, .03), .062, "keypad", "+y", .07); b.box((0, .03, .088), (.06, .008, .01), "black", 0)


@part
def basket(b):
    r = "red"
    for y, w, d in ((.0, .26, .17), (.17, .34, .24)):
        for z in (-d / 2, d / 2): b.box((0, y, z), (w, .014, .01), r, .003)
        for x in (-w / 2, w / 2): b.box((x, y, 0), (.01, .014, d), r, .003)
    for k in range(9):
        t = k / 8 - .5
        for s in (-1, 1): b.cyl((t * .26, 0, s * .085), (t * .34, .17, s * .12), .004, r, 4, caps=False)
    for k in range(7):
        t = k / 6 - .5
        for s in (-1, 1): b.cyl((s * .13, 0, t * .17), (s * .17, .17, t * .24), .004, r, 4, caps=False)
    b.box((0, -.002, 0), (.26, .006, .17), r, 0); b.pipe([(-.17, .17, 0), (-.13, .3, 0), (.13, .3, 0), (.17, .17, 0)], .006, "chrome", 6)


@part
def paper_bag(b):
    w, h, d = .24, .34, .14
    b.box((0, .004, 0), (w, .008, d), "cardboard", 0)
    for s in (-1, 1): b.face([(-w / 2 * s, 0, s * d / 2), (w / 2 * s, 0, s * d / 2), (w / 2 * s, h, s * d / 2), (-w / 2 * s, h, s * d / 2)], "bag_paper"); b.face([(w / 2 * s, 0, s * d / 2 - s * .003), (-w / 2 * s, 0, s * d / 2 - s * .003), (-w / 2 * s, h, s * d / 2 - s * .003), (w / 2 * s, h, s * d / 2 - s * .003)], "bag_paper")
    for s in (-1, 1):
        for u in (0, 1): p = [(s * w / 2, 0, s * d / 2), (s * w / 2, 0, -s * d / 2), (s * (w / 2 - .012), h * .5, -s * .0), (s * w / 2, h, -s * d / 2), (s * w / 2, h, s * d / 2)]; b.face([p[0], p[1], p[2]] if u == 0 else [p[2], p[1], p[0]], "bag_paper"); b.face([p[1], p[3], p[2]] if u == 0 else [p[2], p[3], p[1]], "bag_paper"); b.face([p[3], p[4], p[2]] if u == 0 else [p[2], p[4], p[3]], "bag_paper"); b.face([p[4], p[0], p[2]] if u == 0 else [p[2], p[0], p[4]], "bag_paper")
    b.sign((0, .17, d / 2 + .002), .2, "brand")


def crate(b, opened):
    w, h, d = .38, .26, .29
    t = .006
    for x in (-1, 1): b.box((x * (w / 2 - t / 2), h / 2, 0), (t, h, d), "cardboard", .002)
    for z in (-1, 1): b.box((0, h / 2, z * (d / 2 - t / 2)), (w, h, t), "cardboard", .002)
    b.box((0, t / 2, 0), (w, t, d), "cardboard", 0)
    b.sign((-.115, .06, d / 2 + .001), .09, "sku"); b.sign((.115, .06, -d / 2 - .001), .09, "sku", "-z")
    if opened:
        for s in (-1, 1):
            b.face([(-w / 2, h, s * d / 2), (w / 2, h, s * d / 2), (w / 2, h - .07, s * (d / 2 + .1)), (-w / 2, h - .07, s * (d / 2 + .1))][::s], "cardboard"); b.face([(-w / 2, h - .004, s * d / 2), (w / 2, h - .004, s * d / 2), (w / 2, h - .074, s * (d / 2 + .1)), (-w / 2, h - .074, s * (d / 2 + .1))][::-s], "cardboard")
            b.face([(s * w / 2, h, d / 2), (s * w / 2, h, -d / 2), (s * (w / 2 + .1), h - .05, -d / 2), (s * (w / 2 + .1), h - .05, d / 2)][::s], "cardboard"); b.face([(s * w / 2, h - .004, d / 2), (s * w / 2, h - .004, -d / 2), (s * (w / 2 + .1), h - .054, -d / 2), (s * (w / 2 + .1), h - .054, d / 2)][::-s], "cardboard")
    else:
        for z in (-1, 1): b.box((0, h - .003, z * d / 4), (w, .006, d / 2 - .002), "cardboard", .001)
        b.box((0, h + .001, 0), (w * 1.002, .002, .05), "tape", 0); [b.box((x * w / 2, h - .035, 0), (.002, .07, .05), "tape", 0) for x in (-1, 1)]


@part
def box_closed(b): crate(b, False)
@part
def box_open(b): crate(b, True)


@part
def mop(b):
    b.cyl((0, .08, 0), (0, 1.3, 0), .013, "plywood", 7); b.box((0, .08, 0), (.16, .04, .05), "brand", .01)
    for k in range(18): a = k * .349; b.pipe([(.05 * math.cos(a), .08, .015 * math.sin(a)), (.08 * math.cos(a), .04, .06 * math.sin(a)), (.13 * math.cos(a), .008, .12 * math.sin(a))], .009, "old_paper", 4)


@part
def mop_bucket(b):
    b.box((0, .24, 0), (.36, .3, .28), "line_paint", .03, "+y"); b.box((0, .3, 0), (.31, .02, .23), "dirty_water", 0); b.box((.1, .42, 0), (.14, .12, .26), "line_paint", .015); b.pipe([(.12, .46, -.1), (.2, .7, -.1)], .01, "steel", 6)
    for x in (-.13, .13):
        for z in (-.1, .1): b.cyl((x, .04, z - .012), (x, .04, z + .012), .04, "black", 9)


@part
def phone_booth(b):
    for x in (-.45, .45):
        for z in (-.45, .45): b.box((x, 1.15, z), (.07, 2.3, .07), "steel", .008)
    b.box((0, .05, 0), (1, .1, 1), "kerb", .02); b.box((0, 2.42, 0), (1.04, .28, 1.04), "brand", .025)
    for z, to in ((.523, "+z"), (-.523, "-z")): b.sign((0, 2.42, z), .98, "phone", to, .22, "signs_lit")
    for x, to in ((.523, "+x"), (-.523, "-x")): b.sign((x, 2.42, 0), .98, "phone", to, .22, "signs_lit")
    b.box((0, 1.2, -.46), (.84, 2, .012), "glass", 0); b.box((-.46, 1.2, 0), (.012, 2, .84), "glass", 0); b.box((.46, 1.2, 0), (.012, 2, .84), "glass", 0)
    for y in (.35, 1.3): b.box((0, y, -.46), (.86, .05, .04), "steel"); [b.box((x, y, 0), (.04, .05, .86), "steel") for x in (-.46, .46)]
    b.box((0, 1.45, -.38), (.34, .56, .14), "black", .02); b.sign((.05, 1.42, -.308), .16, "keypad"); b.box((.05, 1.62, -.308), (.18, .06, .01), "chrome", .003); b.pipe([(-.12, 1.6, -.29), (-.13, 1.5, -.27), (-.12, 1.4, -.29)], .022, "rubber", 7); b.pipe([(-.12, 1.4, -.29), (-.1, 1.1, -.24), (0, 1.0, -.26), (.08, 1.18, -.31)], .008, "chrome", 5); b.box((0, 1.05, -.36), (.6, .03, .2), "steel"); b.box((.1, 1.1, -.36), (.2, .06, .15), "old_paper", .004); b.box((0, 2.27, 0), (.5, .02, .5), "warm_lit", 0)


