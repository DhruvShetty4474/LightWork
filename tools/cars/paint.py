"""Paints the skin of every car in shapes.py: colour, relief, and how shiny each part is.

    python tools/cars/paint.py <repo> [names]
"""
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapes import CARS, SIZE, smooth  # noqa: E402

K = 2  # drawn this much larger, then scaled down
FONT = "C:/Windows/Fonts/malgunbd.ttf"
GLASS, TRIM, RUBBER, CHROME, LENS, RED, AMBER = (9, 12, 14), (13, 13, 14), (17, 17, 18), (176, 178, 180), (150, 156, 160), (120, 6, 8), (170, 74, 8)


class Skin:
    def __init__(self, car):
        n = SIZE * K; self.car = car
        self.color, self.gloss, self.metal, self.relief = Image.new("RGB", (n, n), car.paint), Image.new("L", (n, n), 84), Image.new("L", (n, n), int(car.metal * 255)), Image.new("L", (n, n), 128)
        self.pens = [ImageDraw.Draw(i) for i in (self.color, self.gloss, self.metal, self.relief)]

    def at(self, face, p):
        x, y = self.car.pixel(face, *p); return (x * K, y * K)

    def three(self, face, p):
        """2D to 3D: side takes (x, y), top (x, z), front and back (z, y)."""
        return (p[0], p[1], 0) if face == "side" else (p[0], 0, p[1]) if face == "top" else (0, p[1], p[0])

    def poly(self, face, pts, color=None, gloss=None, metal=None, relief=None, both=False):
        for flip in (1, -1) if both else (1,):
            q = [self.at(face, self.three(face, (p[0] * flip, p[1]))) for p in pts]
            for pen, v in zip(self.pens, (color, gloss, metal, relief)):
                if v is not None: pen.polygon(q, fill=v)

    def line(self, face, pts, w=.006, color=(3, 3, 3), gloss=200, metal=0, relief=30, both=False):
        for flip in (1, -1) if both else (1,):
            q = [self.at(face, self.three(face, (p[0] * flip, p[1]))) for p in pts]; px = max(int(w * self.car.scale * K), 2)
            for pen, v in zip(self.pens, (color, gloss, metal, relief)):
                if v is not None: pen.line(q, fill=v, width=px, joint="curve")

    def mat(self, face, pts, kind, relief=None, both=False):
        color, gloss, metal = {"glass": (GLASS, 10, 0), "trim": (TRIM, 60, 0), "rubber": (RUBBER, 170, 0), "chrome": (CHROME, 34, 255), "lens": (LENS, 14, 120), "red": (RED, 18, 0), "amber": (AMBER, 18, 0), "white": ((190, 194, 196), 16, 40), "dark": ((6, 6, 7), 120, 0)}[kind]
        self.poly(face, pts, color, gloss, metal, relief, both)


def box(x0, y0, x1, y1, cut=0.0):
    c = cut
    return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)] if c else [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def steps(a, b, n): return [a + (b - a) * i / n for i in range(n + 1)]


def windows(s, c):
    """The glass along the side, following the roof line, with black pillars between."""
    foot = lambda x: c.belt(x) + .035
    def roof(x): be, H = c.belt(x), c.H(x); return H - .028 - min(c.edge, (H - be) * .6) * .55 - .03
    def pane(a, b, grow=0.0):
        xs = [x for x in steps(a - grow, b + grow, 40) if roof(x) + grow > foot(x) - grow + .015]
        return [(x, foot(x) - grow) for x in xs] + [(x, roof(x) + grow) for x in reversed(xs)]
    a, b = min(g[0] for g in c.glass), max(g[1] for g in c.glass)
    s.mat("side", pane(a, b, .02), "trim", 150)
    if c.style == "roadster":  # a folding roof of black cloth
        xs = [x for x in steps(c.rear[0] - .02, c.screen[1] + .04, 40)]; q = [(x, foot(x) - .01) for x in xs]; s.poly("side", q + [(x, c.H(x) + .02) for x in reversed(xs)], (15, 15, 17), 220, 0, 136)
        s.poly("top", [(xs[0], 0)] + [(x, c.half) for x in xs] + [(xs[-1], 0)], (15, 15, 17), 220, 0, 136); [s.line("top", [(x, 0), (x, c.half)], .02, (22, 22, 24), 230, 0, 170) for x in (-.55, -.12, .3)]
        s.poly("back", [(-c.half, foot(-1) + .02), (c.half, foot(-1) + .02), (c.half, 1.4), (-c.half, 1.4)], (15, 15, 17), 220, 0, 136)
    if c.style in ("sedan", "van", "suv", "classic", "roadster"): s.line("side", [(x, foot(x) - .018) for x in steps(a - .02, b + .03, 40)], .014, CHROME, 40, 255, 170)
    if c.style in ("suv", "box", "van"):  # the pillars behind the last door are black as well
        s.mat("side", [(x, foot(x) - .0) for x in steps(a - .3, a, 10) if roof(x) > foot(x)] + [(x, roof(x)) for x in reversed(steps(a - .3, a, 10)) if roof(x) > foot(x)], "trim")
    if c.style in ("old_sedan", "old_hatch", "old_pickup", "classic"):  # older doors have painted frames
        for g0, g1 in zip(c.glass, c.glass[1:]): p = pane(g0[1] - .005, g1[0] + .005, .02); s.poly("side", p, c.paint, 84, int(c.metal * 255), 140); m = (g0[1] + g1[0]) / 2; s.line("side", [(m, foot(m) - .02), (m, roof(m) + .02)], .008)
    for g in c.glass:
        p = pane(*g)
        if len(p) < 4: continue
        s.mat("side", p, "glass", 116)
        m, e = (g[0] + g[1]) / 2, g[1] - g[0]
        if e > .6:  # a seat and its headrest behind the glass
            y = foot(m); x = m - e * .18; s.poly("side", box(x - .13, y, x + .06, y + .16, .03), (22, 23, 25), 12); s.poly("side", box(x - .12, y + .19, x + .02, y + .31, .03), (24, 25, 27), 12)


def shut_lines(s, c):
    """Gaps around the doors, bonnet and boot, handles and the fuel flap."""
    sill = lambda x: c.floor(x) + .075
    def edge(x0):
        out = []
        for y in steps(c.belt(x0) + .03, sill(x0), 24):
            x = x0 - .02 * smooth((c.belt(x0) - y) / .5)
            for wx, side in zip(c.wheels, (1, -1)):
                d = c.arch + .05
                if abs(x - wx) < d and abs(y - c.r) < d: x = wx + side * max(abs(x - wx), (d * d - (y - c.r) ** 2) ** .5)
            out.append((x, y))
        return out
    edges = [edge(x) for x in c.doors]
    for e in edges: s.line("side", e, .007)
    for a, b, i in zip(edges, edges[1:], range(9)):
        s.line("side", [a[-1], b[-1]], .007)
        x = c.doors[i] + (.2 if c.style != "van" or i else .86); y = c.belt(x) - .105
        s.poly("side", box(x - .06, y - .03, x + .1, y + .03, .025), tuple(int(v * .4) for v in c.paint), 90, None, 96)
    if c.style == "van": s.line("side", [(c.doors[0] - .02, c.belt(-1.5) - .06), (-c.h + .3, c.belt(-1.8) - .05)], .014, (8, 8, 8))
    if not c.bed and c.style != "truck": x = -c.h + .62; y = c.belt(x) - .17; s.line("side", box(x - .075, y - .075, x + .075, y + .075, .02) + [(x - .055, y - .075)], .005)
    if c.style == "truck": return
    cowl = c.screen[0]; rim = [(x, c.plan(x) * .86) for x in steps(cowl - .05, c.h - .2, 16)]; s.line("top", rim + [(c.h - .13, c.plan(c.h - .13) * .6), (c.h - .1, 0)], .007)
    if c.style in ("sedan", "old_sedan", "classic", "roadster"): b = c.rear[0]; s.line("top", [(b - .05, 0), (b - .03, c.plan(b) * .8), (-c.h + .1, c.plan(-c.h + .15) * .82)], .007)


def screens(s, c):
    """Windscreen and rear window, seen from above and head on."""
    for face, (a, b) in (("front", c.screen), ("back", c.rear)):
        if c.style == "truck" and face == "back": s.mat("back", box(-.45, 1.3, .45, 1.75, .04), "glass", 116); continue
        xs = steps(a, b, 24)
        for grow, kind, relief in ((.03, "trim", 150), (.0, "glass", 116)):
            z = lambda x: c.rail(x) - .055 + grow
            s.mat("top", [(x, 0) for x in (xs[0], xs[-1])][::-1] + [(x, z(x)) for x in xs], kind, relief)
            q = [(z(x), c.H(x) - .012) for x in xs]; q[0] = (q[0][0], q[0][1] - grow); q[-1] = (q[-1][0], q[-1][1] + grow * .6); s.mat(face, q + [(-p, y) for p, y in reversed(q)], kind, relief)
        if face == "back" and c.bed is None and c.style != "roadster":
            for k in range(6): x = xs[3] + (xs[-3] - xs[3]) * k / 5; s.line("back", [(-c.rail(x) + .1, c.H(x)), (c.rail(x) - .1, c.H(x))], .003, (30, 22, 16), 20, 0, None)
        if face == "front": s.poly("front", box(-.09, c.high - .13, .09, c.high - .05, .03), (3, 3, 3))
    if c.style == "sedan": a, b = c.rear[1] + .1, c.screen[1] - .1; s.mat("top", [(a, 0), (b, 0), (b, c.roof_in * c.half - .1), (a, c.roof_in * c.half - .1)], "glass", 122)


def lamp(s, face, pts, kind, both=True): s.mat(face, pts, "trim", 108, both); m = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)); s.mat(face, [(m[0] + (x - m[0]) * .9, m[1] + (y - m[1]) * .86) for x, y in pts], kind, 128, both)


def beam(s, z, y, r):
    """The round reflector inside a headlamp."""
    for flip in (1, -1):
        for f, col, g, m in ((1, (60, 62, 64), 30, 200), (.8, (170, 174, 178), 12, 255), (.45, (225, 228, 230), 6, 120)): q = [(flip * z + r * f * np.cos(a), y + r * f * np.sin(a)) for a in np.linspace(0, 6.283, 28)]; s.poly("front", q, col, g, m)


def face(s, c):
    """Lamps, grille, bumpers and plates."""
    h, st = c.h, c.style; f, b = c.shoulder(h - .12), c.shoulder(-h + .12); w = c.plan(h - .1); wr = c.plan(-h + .1); lo = c.floor(h) + .02
    wide = c.half + .05
    # Lower bumpers
    if st in ("suv", "van"): s.mat("front", box(-wide, 0, wide, lo + .1), "rubber"); s.mat("back", box(-wide, 0, wide, c.floor(-h) + .14), "rubber")
    s.line("front", [(-wide, f - .33), (wide, f - .33)], .005) if st in ("old_sedan", "old_hatch") else None
    if st not in ("old_pickup", "classic", "roadster"): s.line("back", [(-wide, b - .3), (wide, b - .3)], .006); s.line("side", [(-h, b - .3), (-h + .34, b - .3), (-h + .36, b - .06)], .006); s.line("side", [(h, f - .24), (h - .4, f - .22)], .005)
    if st in ("old_sedan", "old_hatch"):  # black strips on the bumpers and doors
        for fc in ("front", "back"): y = (f if fc == "front" else b) - .36; s.mat(fc, box(-wide, y - .035, wide, y + .035), "rubber", 170)
        s.mat("side", box(-h, .5, h, .555), "rubber", 165)
    if st == "suv":
        for wx in c.wheels: s.mat("side", [(wx + (c.arch + .055) * np.cos(a), c.r + (c.arch + .055) * np.sin(a)) for a in np.linspace(-.6, 3.74, 40)], "rubber", 150)
        s.mat("side", [(x, c.floor(x) + .1) for x in steps(-h, h, 30)] + [(h, 0), (-h, 0)], "rubber", 146)
    side_front = lambda y0, y1, long: [(h - long, f - y0 - .015), (h + .02, f - y0 - .05), (h + .02, f - y1), (h - long * .55, f - y1 + .015)]
    side_back = lambda y0, y1, long: [(-h + long, b - y0), (-h - .02, b - y0), (-h - .02, b - y1), (-h + long * .8, b - y1)]
    # Headlamps and grille
    if st == "sedan":
        lamp(s, "front", [(w * 1.08, f - .06), (.4, f - .13), (.42, f - .2), (w * 1.08, f - .19)], "lens"); lamp(s, "side", side_front(.03, .16, .4), "lens", False)
        for z in (.52, .66): beam(s, z, f - .145, .05)
        s.mat("front", [(-.44, f - .13), (.44, f - .13), (.36, f - .33), (-.36, f - .33)], "dark", 90); [s.line("front", [(-.42 + k * .012, f - .15 - k * .026), (.42 - k * .012, f - .15 - k * .026)], .006, CHROME, 40, 255, 170) for k in range(7)]
        s.mat("front", box(-.5, lo + .03, .5, lo + .12, .03), "dark", 90); lamp(s, "back", [(wr * 1.1, b - .06), (.12, b - .1), (.12, b - .135), (wr * 1.1, b - .2)], "red"); s.mat("back", box(-.14, b - .132, .14, b - .103), "red"); lamp(s, "side", side_back(.04, .2, .3), "red", False)
    elif st in ("old_sedan", "old_hatch"):
        x0, x1 = .38, w * 1.1; lamp(s, "front", box(x0, f - .2, x1, f - .06, .012), "lens"); beam(s, (x0 + w * .86) / 2, f - .13, .065); s.mat("front", box(w * .92, f - .195, w * 1.1, f - .065), "amber", both=True); lamp(s, "side", side_front(.045, .19, .2), "amber", False)
        s.mat("front", box(-.35, f - .19, .35, f - .07, .015), "dark", 90); [s.line("front", [(-.34, f - .085 - k * .022), (.34, f - .085 - k * .022)], .007, (70, 71, 72), 90, 100, 160) for k in range(5)]; s.mat("front", box(-.45, lo + .03, .45, lo + .11, .02), "dark", 90)
        t = .34 if st == "old_sedan" else .5; lamp(s, "back", box(t, b - .24, wr * 1.1, b - .06, .012), "red"); s.mat("back", box(t + .03, b - .17, t + .13, b - .12), "white", both=True); s.mat("back", box(wr * .72, b - .125, wr * 1.1, b - .075), "amber", both=True); lamp(s, "side", side_back(.055, .24, .16), "red", False)
    elif st == "suv":
        lamp(s, "front", [(w * 1.1, f - .05), (.46, f - .09), (.46, f - .12), (w * 1.1, f - .1)], "white"); lamp(s, "side", side_front(.03, .08, .34), "white", False); lamp(s, "front", box(.56, f - .34, w * 1.0, f - .2, .03), "lens"); beam(s, .66, f - .27, .055); lamp(s, "side", [(h - .2, f - .2), (h, f - .2), (h, f - .34), (h - .14, f - .34)], "lens", False)
        s.mat("front", [(-.5, f - .09), (.5, f - .09), (.46, f - .36), (-.46, f - .36)], "dark", 90)
        for r in range(6):
            for k in range(-9, 10): z, y = k * .05 + (r % 2) * .025, f - .12 - r * .042; s.poly("front", [(z - .018, y), (z, y + .014), (z + .018, y), (z, y - .014)], CHROME, 40, 230, 180) if abs(z) < .46 - r * .004 else None
        lamp(s, "back", [(wr * 1.1, b - .02), (.56, b - .04), (.52, b - .16), (.62, b - .2), (wr * 1.1, b - .22)], "red"); s.mat("back", box(-.55, b - .075, .55, b - .05), "red"); lamp(s, "side", side_back(.0, .22, .26), "red", False); s.mat("back", box(-.4, lo + .02, .4, lo + .08), "chrome")
    elif st == "box":
        lamp(s, "front", box(.4, f - .24, w * 1.08, f + .0, .05), "lens"); beam(s, .52, f - .12, .085); lamp(s, "side", side_front(-.02, .22, .2), "lens", False); s.mat("front", box(-.3, f - .16, .3, f - .1, .02), "dark", 90); s.mat("front", box(-.42, lo + .05, .42, lo + .18, .03), "dark", 90)
        lamp(s, "back", box(.55, .72, .74, 1.12, .03), "red"); s.mat("back", box(.58, .84, .72, .92), "white", both=True); lamp(s, "side", [(-h + .1, 1.12), (-h - .02, 1.12), (-h - .02, .72), (-h + .1, .72)], "red", False)
    elif st == "van":
        lamp(s, "front", [(w * 1.12, f + .02), (.5, f - .08), (.5, f - .2), (w * 1.12, f - .14)], "lens"); beam(s, .62, f - .11, .055); beam(s, .75, f - .08, .05); lamp(s, "side", side_front(-.03, .14, .42), "lens", False); s.mat("front", box(-.48, f - .3, .48, f - .09, .03), "dark", 90); [s.line("front", [(-.47, f - .125 - k * .045), (.47, f - .125 - k * .045)], .016, CHROME, 40, 255, 180) for k in range(4)]; s.mat("front", box(-.6, lo + .11, .6, lo + .2, .03), "dark", 90)
        lamp(s, "back", box(.74, .82, .94, 1.42, .03), "red"); s.mat("back", box(.77, 1.0, .93, 1.1), "white", both=True); lamp(s, "side", [(-h + .13, 1.42), (-h - .02, 1.42), (-h - .02, .82), (-h + .13, .82)], "red", False); s.mat("back", box(-.55, .98, .55, 1.03), "chrome")
    elif st == "old_pickup":  # lamps, grille and bumpers are real shapes, see classic_face() in cars.py
        s.mat("front", box(-.86, .66, .86, .96), "dark", 100); s.line("side", [(-h, .93), (h, .93)], .03, CHROME, 60, 235, 175); s.line("side", [(-h, .93), (h, .93)], .014, (12, 12, 12), 150, 0, 120)
        s.line("side", [(-h, .62), (h, .62)], .008, tuple(int(v * .5) for v in c.paint), 100, None, 60); s.line("back", box(-.8, .62, .8, 1.09), .008); s.poly("back", box(-.62, .72, .62, .98, .03), tuple(int(v * .82) for v in c.paint), 100, None, 104)
        s.line("side", [(c.bed[1] + .02, .45), (c.bed[1] + .02, 1.2)], .014)
    elif st == "classic":
        oval = [(.4 * np.cos(a) * (1 - .12 * np.sin(a)), .47 + .105 * np.sin(a)) for a in np.linspace(0, 6.283, 48)]; s.mat("front", [(x * 1.06, .47 + (y - .47) * 1.16) for x, y in oval], "chrome", 176); s.mat("front", oval, "dark", 80)
        s.line("top", [(1.0, .2), (1.75, .13), (1.75, 0)], .012, tuple(int(v * .55) for v in c.paint), 90, None, 190); s.line("side", [(1.0, .52), (.8, .52)], .05, (5, 5, 5), 140, 0, 60); s.line("side", [(1.02, .52), (.78, .52)], .009, CHROME, 40, 255, 180); s.line("side", [(-.75, .235), (.8, .235)], .03, CHROME, 50, 255, 170)
    elif st == "roadster":
        lamp(s, "front", box(.38, .575, w * 1.0, .735, .012), "lens"); [beam(s, z, .655, .062) for z in (.47, .63)]; s.mat("front", box(w * .955, .575, w * 1.12, .735), "amber", both=True); lamp(s, "side", [(h - .2, .73), (h, .73), (h, .57), (h - .16, .57)], "amber", False)
        s.mat("front", box(-.36, .56, .36, .75, .01), "chrome", 170); s.mat("front", box(-.34, .575, .34, .735, .01), "dark", 80); lamp(s, "back", box(.42, .6, wr * 1.1, .78, .012), "red"); s.mat("back", box(.62, .6, .68, .78), "white", both=True); [s.line("back", [(.42 * f, .63 + k * .03), (.86 * f, .63 + k * .03)], .006, (60, 3, 4), 60, 0, 170) for k in range(5) for f in (1, -1)]; lamp(s, "side", side_back(.0, .17, .16), "red", False)
        s.line("side", [(-h, .47), (h, .47)], .04, (14, 14, 15), 140, 0, 160); s.line("side", [(-h, .492), (h, .492)], .009, CHROME, 40, 255, 180); [s.line("top", [(1.0, z), (2.08, z * .92)], .012, tuple(int(v * .7) for v in c.paint), 84, None, 180) for z in (.24, .56)]
    elif st == "truck":
        s.mat("front", box(-1, .3, 1, .56), "rubber", 160); lamp(s, "front", box(.42, .6, .8, .78, .03), "lens"); beam(s, .53, .69, .065); s.mat("front", box(.66, .61, .8, .77), "amber", both=True); lamp(s, "side", [(h - .12, .78), (h, .78), (h, .6), (h - .1, .6)], "amber", False)
        s.mat("front", box(-.36, .62, .36, .76, .02), "dark", 90); [s.line("front", [(-.35, .645 + k * .033), (.35, .645 + k * .033)], .008, (90, 91, 92), 90, 120, 160) for k in range(4)]; s.line("front", [(-.8, .88), (.8, .88)], .006); s.mat("front", box(-.7, .95, .7, 1.0), "trim")
        s.mat("side", [(x, c.floor(x) + .07) for x in steps(-h, h, 10)] + [(h, 0), (-h, 0)], "rubber")
    # Plates
    font = ImageFont.truetype(FONT, 40 * K)
    for fc, y in (("front", {"truck": .43, "old_pickup": .48, "classic": .36, "roadster": .36}.get(st, lo + .17 if st != "van" else lo + .24)), ("back", {"sedan": .5, "suv": .74, "box": .52, "van": .78, "old_pickup": .56, "classic": .56, "roadster": .69}.get(st, b - .16))):
        if fc == "back" and st == "truck": continue
        wd = .165 if st in ("old_sedan", "old_hatch", "old_pickup", "classic", "roadster") else .24; s.poly(fc, box(-wd - .008, y - .058, wd + .008, y + .058), (10, 10, 11), 100, 0, 150); s.poly(fc, box(-wd, y - .05, wd, y + .05), (204, 160, 30) if st == "taxi" or "33아" in c.plate or st in ("truck", "old_pickup") else (208, 210, 206), 90, 0, 160)
        x0, y0 = s.at(fc, (0, y + .05, -wd if fc == "back" else wd)); x1, y1 = s.at(fc, (0, y - .05, wd if fc == "back" else -wd)); x0, x1 = min(x0, x1), max(x0, x1)
        t = Image.new("L", (1200, 130), 0); d = ImageDraw.Draw(t); d.text((8, -2), c.plate, font=font, fill=255); t = t.crop(t.getbbox()); t = t.resize((int((x1 - x0) * .9), int((y1 - y0) * .66)), Image.LANCZOS); s.color.paste((16, 18, 30), (int(x0 + (x1 - x0) * .05), int(y0 + (y1 - y0) * .17)), t)


def decals(s, c):
    """Lettering, kept apart from the body because the two sides share one picture. See DECAL in cars.py."""
    y = ((c.tall + c.half + .06) * c.scale + 8) * K; d = s.pens[0]
    rows = {"taxi": (((235, 190, 40), "택 시  TAXI", (20, 20, 20)), (c.paint, "새벽운수 1204", (240, 240, 236))), "truck": (((210, 212, 208), "해오름 영농조합", (20, 60, 40)), (c.paint, "054) 555-0142", (232, 232, 226)))}.get(c.name, ())
    for k, (back, words, ink) in enumerate(rows):
        x0, y0, x1, y1 = 880 * K, y + k * 100 * K, 1170 * K, y + (k * 100 + 88) * K; d.rectangle((x0, y0, x1, y1), fill=back); size = 60 * K
        while ImageFont.truetype(FONT, size).getlength(words) > (x1 - x0) * .92: size -= 2
        d.text(((x0 + x1) / 2, (y0 + y1) / 2), words, font=ImageFont.truetype(FONT, size), fill=ink, anchor="mm")


def finish(s, c, out):
    n = SIZE; small = lambda i: np.asarray(i.resize((n, n), Image.LANCZOS), dtype=np.float32)
    color, gloss, metal, relief = small(s.color), small(s.gloss), small(s.metal), small(s.relief)
    rng = np.random.default_rng(len(c.name)); cloud = lambda k: np.asarray(Image.fromarray((rng.random((k, k)) * 255).astype("uint8")).resize((n, n), Image.BICUBIC), dtype=np.float32) / 255
    side = c.tall * c.scale; y = np.arange(n)[:, None] / c.scale; low = np.clip(1 - (c.tall - y) / .75, 0, 1) * (np.arange(n)[:, None] < side)
    base = (c.tall + c.half + .06) * c.scale + 8; low = np.maximum(low, np.clip((np.arange(n)[:, None] - base) / (n - base), 0, 1) ** 3 * .7)
    dirt = np.clip(low * (.35 + cloud(40) * .9 + cloud(170) * .35) - .28, 0, 1) * (.55 + getattr(c, "dirt", 0) * .7) + cloud(300) * cloud(9) * .05 * (1 + 3 * getattr(c, "dirt", 0))
    dirt = np.clip(dirt, 0, .8)[..., None]
    color = color * (1 - dirt) + np.array([74, 64, 52]) * dirt * (.6 + .5 * cloud(256)[..., None]); gloss = np.clip(gloss + dirt[..., 0] * 190 + (cloud(500) - .5) * 8, 4, 255); metal = metal * (1 - dirt[..., 0])
    if getattr(c, "dirt", 0) >= 1:
        rust = np.clip(cloud(60) * cloud(180) * low[..., :] * 3.4 - 1.25, 0, 1)[..., None]; color = color * (1 - rust) + np.array([88, 42, 18]) * rust; gloss = np.maximum(gloss, rust[..., 0] * 230)
    Image.fromarray(color.clip(0, 255).astype("uint8")).save(f"{out}/{c.name}.jpg", quality=93)
    Image.fromarray(np.stack([gloss * 0 + 255, gloss, metal], -1).clip(0, 255).astype("uint8")).resize((n // 2, n // 2), Image.LANCZOS).save(f"{out}/{c.name}_m.jpg", quality=92)
    r = np.asarray(s.relief.filter(ImageFilter.GaussianBlur(2.2)).resize((n, n), Image.LANCZOS), dtype=np.float32) / 255; gy, gx = np.gradient(r); k = 9.0
    v = np.stack([-gx * k, gy * k, np.ones_like(gx)], -1); v /= np.linalg.norm(v, axis=-1, keepdims=True); Image.fromarray(((v * .5 + .5) * 255).astype("uint8")).save(f"{out}/{c.name}_n.jpg", quality=95)


MATERIAL = """[gd_resource type="StandardMaterial3D" format=3]

[ext_resource type="Texture2D" path="res://assets/textures/cars/{0}.jpg" id="1"]
[ext_resource type="Texture2D" path="res://assets/textures/cars/{0}_m.jpg" id="2"]
[ext_resource type="Texture2D" path="res://assets/textures/cars/{0}_n.jpg" id="3"]

[resource]
resource_name = "car_{0}"
vertex_color_use_as_albedo = true
albedo_texture = ExtResource("1")
metallic = 1.0
metallic_texture = ExtResource("2")
metallic_texture_channel = 2
roughness_texture = ExtResource("2")
roughness_texture_channel = 1
normal_enabled = true
normal_texture = ExtResource("3")
clearcoat_enabled = true
clearcoat = 0.7
clearcoat_roughness = 0.08
texture_filter = 5
"""
IMPORT = '[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[params]\n\ncompress/mode=2\ncompress/normal_map=%d\nmipmaps/generate=true\ndetect_3d/compress_to=0\n'

repo = sys.argv[1]; folder = repo + "/assets/textures/cars"; os.makedirs(folder, exist_ok=True)
for c in CARS.values():
    if len(sys.argv) > 2 and c.name not in sys.argv[2:]: continue
    s = Skin(c); s.mat("side", [(x, c.floor(x) + .02) for x in steps(-c.h, c.h, 30)] + [(c.h, -.02), (-c.h, -.02)], "rubber")
    face(s, c); shut_lines(s, c); windows(s, c); screens(s, c); decals(s, c); finish(s, c, folder)
    open(f"{repo}/assets/materials/car_{c.name}.tres", "w", newline="\n").write(MATERIAL.format(c.name))
    for k in ("", "_m", "_n"):
        p = f"{folder}/{c.name}{k}.jpg.import"
        if not os.path.exists(p): open(p, "w", newline="\n").write(IMPORT % (1 if k == "_n" else 2))
    print(c.name)
