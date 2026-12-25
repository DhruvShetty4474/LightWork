"""The lines of every car, shared by paint.py (its picture) and tools/blender/cars.py (its body).

x runs from the tail (-) to the nose (+), y is up, z is half the width. Metres. No real maker's car.
"""
import bisect
import math

SIZE = 2048  # of the painted picture


def curve(points):
    """A smooth line through (x, value) points that never overshoots."""
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    n = len(xs); d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [d[0]] + [0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i]) for i in range(1, n - 1)] + [d[-1]]

    def at(x):
        x = min(max(x, xs[0]), xs[-1]); i = min(max(bisect.bisect_right(xs, x) - 1, 0), n - 2); h = xs[i + 1] - xs[i]; t = (x - xs[i]) / h
        return ys[i] * (1 + 2 * t) * (1 - t) ** 2 + h * m[i] * t * (1 - t) ** 2 + ys[i + 1] * t * t * (3 - 2 * t) + h * m[i + 1] * t * t * (t - 1)
    return at


def smooth(t): t = min(max(t, 0), 1); return t * t * (3 - 2 * t)


class Car:
    def __init__(self, name, **o):
        self.name = name; self.__dict__.update(dict(edge=.055, roof_in=.76, bed=None, cut=None, flare=.012, turn_under=.93), **o)
        self.h = self.L / 2; self.half = self.W / 2
        self.H, self.shoulder, self.plan, self.floor = curve(self.top), curve(self.belt_line), curve(self.width), curve(self.under)
        self.high = max(p[1] for p in self.top); self.arch = self.r + self.gap

    def belt(self, x): return min(self.shoulder(x), self.H(x) - .035)

    def low(self, x):
        """Lower edge of the side, cut round the wheels."""
        y = self.floor(x)
        for wx in self.wheels:
            d = abs(x - wx)
            if d < self.arch: y = max(y, self.r + math.sqrt(max(self.arch ** 2 - d * d, 0)))
        return y

    def rail(self, x):
        """Half the width where the side windows meet the roof, or where the bonnet starts to curve."""
        k = smooth((self.H(x) - self.belt(x)) / max(self.high - self.shoulder(0), .1)); w = self.plan(x)
        return w * (.89 * (1 - k) + self.roof_in * k)

    def section(self, x):
        """Outline of half a slice, from the sill up and over to the middle: always as many points."""
        lo, be, H, w = self.low(x), self.belt(x), self.H(x), self.plan(x)
        near = max(0, 1 - min(abs(x - wx) for wx in self.wheels) / (self.arch * 1.5)); swell = self.flare * near ** .5
        side = [(0, self.turn_under), (.12, self.turn_under + .035), (.3, .992), (.48, 1.0), (.62, .998), (.7, .994), (.735, .978), (.86, .966), (.95, .952), (1.0, .925)]
        pts = [(lo + (be - lo) * t, w * k + swell * (1 - t) ** .5 * (1 if t < .9 else 0)) for t, k in side]
        rail = self.rail(x); e = min(self.edge, (H - be) * .6); foot = min(w * .9, rail + (w * .9 - rail)); top = H - .028 - e * .55
        for t in (.12, .3, .5, .7, .88, 1.0): pts.append((be + (top - be) * t, foot + (rail - foot) * t + .018 * math.sin(math.pi * t) * min((H - be) * 2, 1)))
        for a in (.33, .66): pts.append((top + (H - .022 - top) * math.sin(a * math.pi / 2), rail - e * (1 - math.cos(a * math.pi / 2)) * .8))
        for k in (.86, .68, .46, .23, 0): pts.append((H - .022 * (k / .9) ** 2.2, rail * k))
        return pts

    def slices(self):
        """Where to cut: closer together where the roof line bends, and exactly on the wheel arches."""
        xs, x, step = [-self.h], -self.h, .002
        gone = 0.0
        while x < self.h - step:
            a = self.H(x); x += step; gone += math.hypot(step, self.H(x) - a) + abs(self.plan(x) - self.plan(x - step)) * 1.5
            if gone > .085: xs.append(x); gone = 0
        xs = [v for v in xs if all(abs(v - wx) > self.arch + .012 for wx in self.wheels)] + [self.h]
        for wx in self.wheels: xs += [wx + self.arch * math.cos(math.pi * k / 18) for k in range(19)]
        return sorted(set(round(v, 5) for v in xs if abs(v) <= self.h))

    def lean(self, x, y):
        """How far a point near either end is pulled in, so that bumpers stick out below and lamps lean back."""
        line = self.nose if x > 0 else self.tail
        return -math.copysign(curve(line)(y) * smooth((abs(x) - self.h + .55) / .55), x)

    # screen and rear say where the windscreen and the back window start and end.
    # Where a point of the body lies in the picture: the side on top, then half the roof, then front and back
    @property
    def scale(self): return min(SIZE / (self.L + .04), 1240 / (self.tall + self.half))
    @property
    def tall(self): return self.high + .06

    def pixel(self, face, x, y, z):
        s = self.scale; e = s * min(.9, (SIZE - (self.tall + self.half + .1) * s) / (self.tall * s))
        if face == "side": return ((x + self.h + .02) * s, (self.tall - y) * s)
        if face == "top": return ((x + self.h + .02) * s, self.tall * s + 4 + abs(z) * s)
        base = (self.tall + self.half + .06) * s + 8
        return ((.25 if face == "front" else .75) * SIZE + (-z if face == "front" else z) * e, base + (self.tall - y) * e)


SEDAN = dict(L=4.86, W=1.85, r=.335, gap=.05, wheels=(-1.44, 1.44), roof_in=.7,
             top=[(-2.43, .84), (-2.36, .98), (-2.1, 1.07), (-1.72, 1.12), (-1.2, 1.31), (-.62, 1.435), (-.1, 1.46), (.3, 1.43), (.72, 1.28), (1.22, 1.03), (1.75, .95), (2.18, .83), (2.36, .72), (2.43, .62)],
             belt_line=[(-2.43, .8), (-2.2, .93), (-1.4, .99), (0, .945), (1.2, .905), (1.9, .8), (2.43, .58)], width=[(-2.43, .73), (-2.3, .84), (-1.9, .905), (-.8, .925), (.9, .92), (1.8, .885), (2.2, .82), (2.36, .73), (2.43, .64)],
             under=[(-2.43, .3), (-1.9, .22), (0, .19), (1.9, .19), (2.43, .22)], nose=[(.2, .05), (.42, 0), (.6, .02), (.8, .12)], tail=[(.3, .06), (.55, 0), (.75, .015), (1.0, .06), (1.2, .1)])
CARS = {c.name: c for c in (
    Car("sedan", screen=(1.2, 0.3), rear=(-1.72, -0.62), paint=(38, 42, 48), metal=.55, plate="315가 1204", rim="ten", style="sedan", glass=[(-1.62, -.98), (-.92, .02), (.1, .98)], doors=(-1.02, .06, 1.02), **SEDAN),
    Car("taxi", screen=(1.06, 0.34), rear=(-1.48, -0.6), paint=(206, 92, 20), metal=.1, plate="서울 33아 7208", rim="cover", style="old_sedan", glass=[(-1.38, -.98), (-.92, .0), (.08, .9)], doors=(-1.0, .04, 1.0), L=4.74, W=1.8, r=.315, gap=.055, wheels=(-1.36, 1.4), roof_in=.74,
        top=[(-2.37, .86), (-2.32, 1.0), (-2.1, 1.05), (-1.5, 1.09), (-1.02, 1.34), (-.6, 1.44), (0, 1.46), (.34, 1.43), (.7, 1.26), (1.08, 1.03), (1.7, .97), (2.2, .88), (2.33, .78), (2.37, .68)],
        belt_line=[(-2.37, .82), (-2.0, .95), (0, .94), (1.1, .92), (2.0, .84), (2.37, .64)], width=[(-2.37, .78), (-2.25, .85), (-1.8, .89), (0, .9), (1.8, .88), (2.22, .83), (2.37, .74)],
        under=[(-2.37, .3), (-1.8, .22), (0, .2), (1.9, .2), (2.37, .24)], nose=[(.2, .05), (.45, 0), (.62, .02), (.85, .08)], tail=[(.3, .05), (.55, 0), (.8, .02), (1.05, .05)]),
    Car("suv", screen=(1.1, 0.24), rear=(-2.23, -1.88), paint=(92, 14, 16), metal=.4, plate="27러 6613", rim="five", style="suv", glass=[(-1.98, -1.18), (-1.1, -.08), (0, .98)], doors=(-1.1, -.04, 1.06), L=4.58, W=1.89, r=.375, gap=.055, wheels=(-1.36, 1.36), roof_in=.74, flare=.022,
        top=[(-2.29, .96), (-2.24, 1.14), (-2.08, 1.42), (-1.82, 1.6), (-1.2, 1.67), (-.3, 1.69), (.2, 1.66), (.62, 1.5), (1.12, 1.16), (1.6, 1.09), (2.05, .99), (2.22, .87), (2.29, .76)],
        belt_line=[(-2.29, .92), (-2.0, 1.16), (-1.0, 1.1), (0, 1.06), (1.1, 1.02), (1.9, .92), (2.29, .72)], width=[(-2.29, .8), (-2.18, .87), (-1.7, .935), (0, .945), (1.6, .92), (2.05, .86), (2.2, .78), (2.29, .69)],
        under=[(-2.29, .38), (-1.8, .27), (0, .25), (1.8, .25), (2.29, .3)], nose=[(.25, .07), (.5, 0), (.74, .015), (1.0, .1)], tail=[(.35, .07), (.6, 0), (.85, .02), (1.15, .03), (1.6, .0)]),
    Car("minicar", screen=(1.18, 0.54), rear=(-1.775, -1.6), paint=(150, 178, 168), metal=.1, plate="63나 9051", rim="cover", style="box", glass=[(-1.62, -.78), (-.7, .14), (.22, 1.12)], doors=(-.74, .18, 1.12), L=3.6, W=1.6, r=.285, gap=.045, wheels=(-1.2, 1.22), roof_in=.86, edge=.07,
        top=[(-1.8, .86), (-1.78, 1.1), (-1.72, 1.5), (-1.58, 1.65), (-1.2, 1.69), (0, 1.7), (.5, 1.67), (.8, 1.52), (1.2, 1.1), (1.42, 1.0), (1.68, .92), (1.77, .82), (1.8, .7)],
        belt_line=[(-1.8, .82), (-1.5, .97), (0, .95), (1.2, .93), (1.8, .66)], width=[(-1.8, .7), (-1.72, .76), (-1.4, .795), (1.2, .795), (1.6, .75), (1.74, .68), (1.8, .6)],
        under=[(-1.8, .3), (-1.4, .21), (0, .2), (1.4, .2), (1.8, .24)], nose=[(.2, .03), (.45, 0), (.7, .01), (.95, .04)], tail=[(.3, .03), (.5, 0), (1.0, .0), (1.6, .0)]),
    Car("van", screen=(1.64, 0.62), rear=(-2.545, -2.28), paint=(160, 163, 166), metal=.6, plate="71호 2980", rim="ten", style="van", glass=[(-2.3, -1.2), (-1.12, .12), (.2, 1.36)], doors=(-1.16, .16, 1.4), L=5.14, W=1.96, r=.35, gap=.05, wheels=(-1.54, 1.6), roof_in=.84, edge=.09,
        top=[(-2.57, .96), (-2.55, 1.2), (-2.47, 1.6), (-2.3, 1.84), (-1.9, 1.9), (0, 1.92), (.6, 1.88), (1.02, 1.7), (1.66, 1.22), (2.0, 1.1), (2.36, .96), (2.52, .82), (2.57, .7)],
        belt_line=[(-2.57, .92), (-2.2, 1.08), (0, 1.06), (1.5, 1.03), (2.1, .92), (2.57, .66)], width=[(-2.57, .86), (-2.46, .93), (-2.0, .97), (1.4, .97), (2.1, .92), (2.45, .82), (2.57, .7)],
        under=[(-2.57, .32), (-2.0, .22), (0, .2), (2.0, .21), (2.57, .26)], nose=[(.2, .04), (.45, 0), (.7, .02), (1.0, .08)], tail=[(.3, .04), (.55, 0), (1.0, .01), (1.8, .0)]),
    Car("hatch", screen=(0.98, 0.32), rear=(-1.84, -1.46), paint=(196, 194, 182), metal=.0, plate="경기 42마 3317", rim="steel", style="old_hatch", dirt=1.0, glass=[(-1.62, -.96), (-.9, .02), (.1, .86)], doors=(-.96, .06, .98), L=4.0, W=1.66, r=.29, gap=.05, wheels=(-1.24, 1.22), roof_in=.78,
        top=[(-2.0, .84), (-1.96, 1.0), (-1.82, 1.16), (-1.5, 1.36), (-1.2, 1.41), (-.2, 1.43), (.3, 1.4), (.6, 1.27), (1.0, 1.0), (1.4, .93), (1.8, .85), (1.95, .76), (2.0, .66)],
        belt_line=[(-2.0, .8), (-1.6, .93), (0, .91), (1.0, .89), (1.7, .8), (2.0, .62)], width=[(-2.0, .72), (-1.9, .785), (-1.4, .825), (.8, .83), (1.6, .8), (1.9, .74), (2.0, .66)],
        under=[(-2.0, .3), (-1.5, .22), (0, .2), (1.5, .2), (2.0, .25)], nose=[(.2, .05), (.45, 0), (.6, .02), (.82, .07)], tail=[(.3, .05), (.5, 0), (.75, .02), (1.0, .03), (1.3, .0)]),
    Car("pickup", screen=(1.06, 0.34), rear=(-0.55, -0.4), paint=(176, 66, 20), metal=.0, plate="강원 88호 4094", rim="steel", style="old_pickup", dirt=1.0, bed=(-2.58, -.6), glass=[(-.3, .56), (.62, .94)], doors=(-.36, 1.04), L=5.3, W=1.94, r=.41, gap=.075, wheels=(-1.62, 1.62), roof_in=.8, edge=.06, flare=.02,
        top=[(-2.65, 1.12), (-2.62, 1.15), (-1.2, 1.15), (-.6, 1.17), (-.54, 1.44), (-.44, 1.72), (-.1, 1.79), (.26, 1.78), (.56, 1.62), (1.06, 1.22), (1.4, 1.19), (2.2, 1.15), (2.5, 1.11), (2.62, 1.05), (2.65, .98)],
        belt_line=[(-2.65, 1.08), (-2.0, 1.1), (0, 1.1), (1.2, 1.09), (2.3, 1.06), (2.65, .94)], width=[(-2.65, .93), (-2.55, .955), (0, .965), (1.7, .96), (2.4, .945), (2.6, .915), (2.65, .88)],
        under=[(-2.65, .5), (-2.0, .42), (0, .4), (2.0, .42), (2.65, .46)], nose=[(.4, .05), (.6, 0), (.95, 0), (1.1, .02)], tail=[(.4, .03), (.62, 0), (.8, .0), (1.1, .0)]),
    Car("coupe", screen=(0.74, 0.24), rear=(-1.62, -0.66), paint=(12, 50, 46), metal=.35, plate="서울 1가 6402", rim="wire", style="classic", glass=[(-1.12, -.52), (-.46, .6)], doors=(-.5, .74), L=4.52, W=1.7, r=.335, gap=.05, wheels=(-1.2, 1.26), roof_in=.68, edge=.075, flare=.016,
        top=[(-2.26, .7), (-2.2, .8), (-1.95, .9), (-1.6, .98), (-1.1, 1.18), (-.6, 1.3), (-.15, 1.335), (.18, 1.3), (.46, 1.14), (.74, .99), (1.1, .95), (1.6, .885), (2.0, .79), (2.2, .69), (2.26, .6)],
        belt_line=[(-2.26, .67), (-1.9, .83), (-1.2, .9), (-.4, .87), (.8, .88), (1.4, .86), (1.9, .765), (2.26, .57)], width=[(-2.26, .56), (-2.16, .67), (-1.8, .77), (-1.2, .845), (-.5, .825), (.4, .82), (1.26, .85), (1.8, .8), (2.12, .7), (2.26, .56)],
        under=[(-2.26, .32), (-1.8, .22), (0, .19), (1.8, .21), (2.26, .3)], nose=[(.25, .1), (.46, 0), (.6, .03), (.75, .1)], tail=[(.3, .1), (.5, .01), (.66, 0), (.85, .06)]),
    Car("roadster", screen=(0.9, 0.42), rear=(-1.06, -0.72), paint=(94, 120, 136), metal=.5, plate="부산 30나 8817", rim="cover", style="roadster", glass=[(-.62, .74)], doors=(-.62, .84), L=4.42, W=1.78, r=.32, gap=.05, wheels=(-1.2, 1.28), roof_in=.72, edge=.05, flare=.014,
        top=[(-2.21, .78), (-2.18, .91), (-2.0, .94), (-1.1, .97), (-.98, 1.05), (-.74, 1.25), (-.5, 1.295), (.1, 1.3), (.38, 1.265), (.62, 1.12), (.9, .975), (1.3, .945), (1.9, .885), (2.12, .84), (2.19, .77), (2.21, .68)],
        belt_line=[(-2.21, .75), (-2.0, .89), (0, .9), (1.0, .89), (1.9, .845), (2.21, .65)], width=[(-2.21, .79), (-2.12, .85), (-1.7, .88), (0, .89), (1.7, .88), (2.1, .85), (2.21, .78)],
        under=[(-2.21, .32), (-1.8, .23), (0, .2), (1.8, .21), (2.21, .28)], nose=[(.2, .07), (.42, .01), (.55, 0), (.8, .05)], tail=[(.3, .06), (.55, 0), (.75, .01), (1.0, .05)]),
    Car("truck", screen=(0.72, 0.24), rear=(0, 0), paint=(24, 62, 128), metal=.0, plate="경북 81사 5526", rim="steel", style="truck", dirt=.8, glass=[(-.36, .56)], doors=(-.42, .74), L=1.62, W=1.72, r=.33, gap=.06, wheels=(.26, 9), roof_in=.86, edge=.08,
        top=[(-.81, 1.72), (-.8, 1.86), (-.7, 1.95), (0, 1.98), (.2, 1.95), (.4, 1.78), (.7, 1.24), (.77, 1.08), (.8, .9), (.81, .76)], belt_line=[(-.81, 1.14), (.5, 1.13), (.7, 1.08), (.81, .7)], width=[(-.81, .85), (.4, .85), (.66, .82), (.77, .75), (.81, .68)],
        under=[(-.81, .44), (.6, .4), (.81, .36)], nose=[(.3, .03), (.55, 0), (.8, .0), (1.2, .02)], tail=[(.3, 0), (1.9, 0)]),
)}
