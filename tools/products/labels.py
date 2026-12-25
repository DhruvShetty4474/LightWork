"""Draws the packaging of every product into one shared atlas.

    python tools/products/labels.py <repo>

Each 256 px cell: 0-191 is the front of the pack, the strip on the right holds the back text and
four plain colours (accent, colour, dark, white) for caps, sides and lids.
"""
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from products import load

CELL, FRONT, GRID = 256, 192, 8
F = "C:/Windows/Fonts/"
HEAVY = [F + n for n in ("impact.ttf", "ariblk.ttf", "georgiab.ttf", "trebucbd.ttf", "BAUHS93.TTF", "COOPBL.TTF")]


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def lum(c):
    return .3 * c[0] + .59 * c[1] + .11 * c[2]


def fit(d, text, font, w, h):
    for size in range(200, 8, -2):
        try:
            f = ImageFont.truetype(font, size)
        except OSError:
            f = ImageFont.truetype(F + "arialbd.ttf", size)
        x0, y0, x1, y1 = d.textbbox((0, 0), text, font=f)
        if x1 - x0 <= w and y1 - y0 <= h:
            return f, x0, y0, x1 - x0, y1 - y0
    return f, x0, y0, x1 - x0, y1 - y0


def write(d, text, box, font, fill, outline=None):
    x, y, w, h = box
    f, ox, oy, tw, th = fit(d, text, font, w, h)
    d.text((x + (w - tw) / 2 - ox, y + (h - th) / 2 - oy), text, font=f, fill=fill,
           stroke_width=0 if outline is None else max(2, int(th * .07)), stroke_fill=outline)


def picture(d, p, x, y, s, rng, ink):
    """A flat drawing of what is inside."""
    c, shape = rgb(p["accent"]), p["id"]
    def blob(cx, cy, r, col): d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col, outline=mix(col, (0, 0, 0), .45), width=max(2, int(s * .015)))
    if "chips" in shape or shape in ("crackers", "biscuits", "cookies"):
        base = {"chips_chili": (222, 120, 40), "cookies": (150, 96, 48), "biscuits": (222, 180, 110)}.get(shape, (240, 200, 96))
        for i in range(6):
            cx, cy = x + s * rng.uniform(.2, .8), y + s * rng.uniform(.25, .8)
            blob(cx, cy, s * .17, base)
            for _ in range(5):
                blob(cx + s * rng.uniform(-.1, .1), cy + s * rng.uniform(-.1, .1), s * .015, mix(base, (60, 20, 0), .7))
    elif shape == "pretzels":
        for cx, cy in ((.3, .4), (.65, .55), (.4, .78)):
            for dx in (-.09, .09, 0):
                r = s * .11
                d.ellipse([x + s * (cx + dx) - r, y + s * cy - r, x + s * (cx + dx) + r, y + s * cy + r], outline=(196, 122, 50), width=int(s * .05))
    elif shape in ("popcorn", "nuts", "cereal", "candy"):
        cols = {"popcorn": [(255, 246, 210), (250, 226, 140)], "nuts": [(214, 160, 90), (180, 116, 60)],
                "cereal": [(244, 190, 60), (230, 150, 30)], "candy": [(240, 60, 60), (70, 190, 80), (250, 210, 50), (250, 140, 30)]}[shape]
        for _ in range(26):
            blob(x + s * rng.uniform(.15, .85), y + s * rng.uniform(.25, .85), s * rng.uniform(.05, .09), rng.choice(cols))
    elif shape in ("orange_juice", "lemon_soda", "tea", "yogurt", "ice_pop"):
        fruit = {"orange_juice": (250, 150, 30), "lemon_soda": (250, 226, 50), "tea": (246, 170, 100), "yogurt": (226, 50, 80), "ice_pop": (240, 80, 100)}[shape]
        blob(x + s * .5, y + s * .55, s * .33, fruit)
        blob(x + s * .5, y + s * .55, s * .27, mix(fruit, (255, 255, 255), .55))
        import math
        for k in range(8):
            a = k * math.pi / 4
            d.line([x + s * .5, y + s * .55, x + s * (.5 + .27 * math.cos(a)), y + s * (.55 + .27 * math.sin(a))], fill=fruit, width=int(s * .025))
    elif shape in ("water", "washer_fluid", "sanitizer", "cleaner", "car_shampoo", "engine_oil", "coolant"):
        d.polygon([(x + s * .5, y + s * .12), (x + s * .24, y + s * .6), (x + s * .76, y + s * .6)], fill=c)
        d.ellipse([x + s * .23, y + s * .4, x + s * .77, y + s * .92], fill=c)
        d.ellipse([x + s * .33, y + s * .58, x + s * .46, y + s * .76], fill=mix(c, (255, 255, 255), .7))
    elif shape in ("energy_drink", "batteries", "flashlight", "energy_bar", "charger", "sports_drink"):
        d.polygon([(x + s * .58, y + s * .08), (x + s * .24, y + s * .56), (x + s * .47, y + s * .56), (x + s * .38, y + s * .94), (x + s * .76, y + s * .42), (x + s * .52, y + s * .42)], fill=c, outline=ink)
    elif shape == "air_freshener":
        for k in range(3):
            d.polygon([(x + s * .5, y + s * (.05 + .2 * k)), (x + s * (.3 - .07 * k), y + s * (.42 + .2 * k)), (x + s * (.7 + .07 * k), y + s * (.42 + .2 * k))], fill=c)
    elif shape in ("coffee_can", "noodles", "ice_cream", "cups"):
        d.rounded_rectangle([x + s * .22, y + s * .45, x + s * .78, y + s * .9], int(s * .1), fill=mix(c, (255, 255, 255), .2), outline=ink, width=3)
        for k in range(3):
            d.arc([x + s * (.27 + .16 * k), y + s * .1, x + s * (.41 + .16 * k), y + s * .42], 90, 270, fill=ink, width=int(s * .035))
    elif shape in ("choc_bar",):
        for i in range(3):
            for j in range(4):
                d.rounded_rectangle([x + s * (.2 + i * .2), y + s * (.1 + j * .2), x + s * (.38 + i * .2), y + s * (.28 + j * .2)], 5, fill=(96, 50, 28), outline=(50, 22, 12), width=3)
    elif shape in ("sandwich", "bread"):
        d.polygon([(x + s * .1, y + s * .8), (x + s * .9, y + s * .8), (x + s * .5, y + s * .2)], fill=(236, 206, 146), outline=(140, 86, 40))
        d.line([x + s * .2, y + s * .68, x + s * .8, y + s * .68], fill=(90, 160, 60), width=int(s * .06))
        d.line([x + s * .24, y + s * .6, x + s * .76, y + s * .6], fill=(230, 130, 130), width=int(s * .05))
    else:
        d.ellipse([x + s * .15, y + s * .2, x + s * .85, y + s * .9], fill=mix(c, (255, 255, 255), .15))
        d.ellipse([x + s * .3, y + s * .35, x + s * .7, y + s * .75], fill=mix(c, (0, 0, 0), .25))


def front(p, rng):
    """Drawn at the pack's own proportions, then squeezed into the cell."""
    w, h = p["size"][0], p["size"][1]
    if p["shape"] in ("bottle", "widebottle", "can", "slimcan", "carton", "cup", "tub", "roll", "cupstack"):
        w *= 1.35
    if p["shape"] == "loaf":
        w, h = p["size"][2], p["size"][1]
    if p["shape"] in ("tin", "book") or p["id"] == "cloths":
        h = p["size"][2] if p["shape"] != "book" else h
    k = 512 / max(w, h)
    W, H = max(int(w * k), 90), max(int(h * k), 90)
    col, acc = rgb(p["color"]), rgb(p["accent"])
    im = Image.new("RGB", (W, H), col)
    d = ImageDraw.Draw(im)
    for y in range(H):
        d.line([0, y, W, y], fill=mix(mix(col, (255, 255, 255), .1), mix(col, (0, 0, 0), .22), y / H))
    ink = (24, 20, 18) if lum(col) > 120 else (248, 244, 232)
    style = rng.randrange(4)
    if style == 0:
        d.polygon([(0, H * .52), (W, H * .36), (W, H * .46), (0, H * .62)], fill=acc)
    elif style == 1:
        d.ellipse([-W * .35, H * .62, W * 1.35, H * 1.6], fill=acc)
    elif style == 2:
        d.rectangle([0, 0, W, H * .1], fill=acc); d.rectangle([0, H * .9, W, H], fill=acc)
    else:
        for i in range(-2, 12):
            d.line([i * W * .16, 0, i * W * .16 - H * .3, H], fill=mix(col, acc, .28), width=max(3, int(W * .035)))
    font = HEAVY[sum(map(ord, p["brand"])) % len(HEAVY)]
    wide = W > H * 1.25
    name = p["name"].upper()
    plate = (250, 247, 238) if lum(acc) > 120 or lum(col) > 170 else acc
    if wide:
        write(d, p["brand"], (W * .05, H * .1, W * .56, H * .42), font, ink, acc if abs(lum(acc) - lum(ink)) > 60 else None)
        d.rectangle([W * .05, H * .6, W * .6, H * .86], fill=plate)
        write(d, name, (W * .07, H * .63, W * .51, H * .2), F + "arialbd.ttf", (24, 20, 18) if lum(plate) > 120 else (250, 247, 238))
        s = min(H * .86, W * .36)
        picture(d, p, W * .63, H * .07, s, rng, ink)
    else:
        write(d, p["brand"], (W * .07, H * .07, W * .86, H * .19), font, ink, acc if abs(lum(acc) - lum(ink)) > 60 else None)
        s = min(W * .8, H * .44)
        picture(d, p, (W - s) / 2, H * .27, s, rng, ink)
        d.rectangle([W * .06, H * .75, W * .94, H * .88], fill=plate)
        write(d, name, (W * .1, H * .765, W * .8, H * .1), F + "arialbd.ttf", (24, 20, 18) if lum(plate) > 120 else (250, 247, 238))
    # Scuffs, so nothing looks printed yesterday.
    noise = Image.effect_noise((W, H), 34).convert("RGB")
    im = Image.blend(im, ImageChops.overlay(im, noise), .35)
    return im


def main(repo):
    atlas = Image.new("RGB", (CELL * GRID, CELL * GRID), (128, 128, 128))
    for p in load():
        rng = random.Random(p["id"])
        x, y = p["cell"] % GRID * CELL, p["cell"] // GRID * CELL
        atlas.paste(front(p, rng).resize((FRONT, CELL), Image.LANCZOS), (x, y))
        side = Image.new("RGB", (64, 128), mix(rgb(p["color"]), (255, 255, 255), .12))
        d = ImageDraw.Draw(side)
        ink = (30, 26, 22) if lum(rgb(p["color"])) > 110 else (235, 232, 222)
        d.rectangle([6, 6, 57, 66], outline=ink)
        for i in range(8):
            d.line([10, 13 + i * 6, rng.randint(26, 52), 13 + i * 6], fill=ink)
        d.rectangle([8, 78, 56, 118], fill=(250, 250, 248))
        bx = 11
        while bx < 52:
            bw = rng.choice((1, 1, 2, 3)); d.rectangle([bx, 82, bx + bw - 1, 114], fill=(10, 10, 10)); bx += bw + rng.choice((1, 2))
        atlas.paste(side, (x + FRONT, y))
        cols = [rgb(p["accent"]), rgb(p["color"]), mix(rgb(p["color"]), (0, 0, 0), .72), (238, 238, 234)]
        for i, c in enumerate(cols):
            atlas.paste(c, (x + FRONT + i % 2 * 32, y + 128 + i // 2 * 64, x + FRONT + i % 2 * 32 + 32, y + 192 + i // 2 * 64))
    atlas.save(repo + "/assets/textures/products.png", optimize=True)


main(sys.argv[1])
