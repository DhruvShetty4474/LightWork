"""Cuts the downloaded CC0 material sets down to the game's tiling textures.

    python tools/station/surfaces.py <folder of 1k jpgs> <repo>

The folder holds <source>_diff.jpg, <source>_nor_gl.jpg and <source>_rough.jpg for every source below.
Writes <name>.jpg (colour), <name>_n.jpg (relief) and <name>_r.jpg (how dull it is).
"""
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

# name: source, pixels, saturation, brightness, contrast
SURFACES = {
    "asphalt": ("asphalt_02", 1024, .25, .62, 1.15), "concrete": ("garage_floor", 1024, .3, .95, 1.1), "pavement": ("concrete_pavement", 1024, .3, 1.0, 1.05),
    "panel": ("concrete_slab_wall", 1024, .25, .95, 1.0), "brick": ("brick_wall_10", 1024, .8, 1.35, 1.0), "floor_tile": ("granite_tile_04", 1024, .15, 1.55, .85),
    "bath_tile": ("long_white_tiles", 512, .3, 1.0, 1.0), "plaster": ("white_plaster_02", 512, .15, 1.3, .8), "plaster_worn": ("grey_plaster_02", 512, .35, .95, 1.1),
    "ceiling": ("OfficeCeiling001", 512, .1, 1.0, 1.2), "oak": ("white_oak_veneer", 1024, .8, 1.05, 1.1), "plywood": ("plywood", 512, .8, 1.0, 1.0),
    "grass": ("sparse_grass", 1024, .6, .8, 1.0), "field": ("dry_mud_field_001", 512, .5, .7, 1.0), "leaf_ground": ("leaves_forest_ground", 1024, .4, .6, 1.0),
    "plate": ("metal_plate", 512, .15, 1.6, .9), "rust": ("rusty_metal_02", 512, .7, .8, .95), "green_metal": ("green_metal_rust", 512, .8, 1.1, 1.0), "bark": ("pine_bark", 512, .7, .9, 1.0),
    "leather": ("leather_white", 512, .0, 1.2, 1.3), "shutter": ("painted_metal_shutter", 512, .2, 1.05, 1.0), "cardboard": ("Cardboard004", 512, .6, .85, 1.05),
    "metal": ("painted_plaster_wall", 512, .0, 1.4, 1.2),
}


def leaves(path, seed, stem, pairs, size, palette):
    """One spray of foliage on transparent, seen from its flat side."""
    rng = random.Random(seed)
    im = Image.new("RGBA", (512, 512), palette[0] + (0,))
    d = ImageDraw.Draw(im)

    def leaf(x, y, a, l, w):
        import math
        c, s = math.cos(a), math.sin(a)
        put = lambda u, v: (x + c * u - s * v, y + s * u + c * v)
        col = rng.choice(palette)
        shade = rng.uniform(.75, 1.2)
        d.polygon([put(0, 0), put(l * .35, w), put(l * .75, w * .7), put(l, 0), put(l * .75, -w * .7), put(l * .35, -w)], fill=tuple(int(min(k * shade, 255)) for k in col) + (255,))
        d.line([put(0, 0), put(l * .9, 0)], fill=tuple(int(k * shade * .7) for k in col) + (255,), width=2)

    def branch(x, y, a, l, depth):
        import math
        ex, ey = x + math.cos(a) * l, y + math.sin(a) * l
        d.line([x, y, ex, ey], fill=stem + (255,), width=2 + depth * 2)
        n = int(l / size * pairs)
        for i in range(1, n + 1):
            t = i / n
            for s in (-1, 1):
                leaf(x + (ex - x) * t, y + (ey - y) * t, a + s * rng.uniform(.5, 1.2), size * rng.uniform(.8, 1.3), size * .28)
        if depth:
            for t in (.25, .45, .65, .85):
                for s in (-1, 1): branch(x + (ex - x) * t, y + (ey - y) * t, a + s * rng.uniform(.6, .95), l * (.62 - t * .3), depth - 1)
    import math
    branch(256, 508, -math.pi / 2, 400, 2)
    im.save(path)


def needles(path):
    """A tuft of long pine needles, the way a Korean red pine carries them."""
    import math
    rng = random.Random(4)
    im = Image.new("RGBA", (512, 512), (30, 46, 32, 0))
    d = ImageDraw.Draw(im)
    def tuft(x, y, a, n, l):
        for _ in range(n):
            b = a + rng.gauss(0, .55)
            k = l * rng.uniform(.6, 1.1)
            c = rng.choice([(44, 68, 42), (34, 54, 36), (60, 84, 50), (26, 42, 30)])
            d.line([x, y, x + math.cos(b) * k, y + math.sin(b) * k], fill=c + (255,), width=3)
    d.line([256, 510, 256, 90], fill=(74, 52, 38, 255), width=9)
    for i in range(9):
        y = 450 - i * 44
        for s in (-1, 1):
            l = 210 * (1 - i / 13)
            ex, ey = 256 + s * l, y - l * .4
            d.line([256, y, ex, ey], fill=(74, 52, 38, 255), width=5)
            for t in (.35, .6, .82, 1): tuft(256 + (ex - 256) * t, y + (ey - y) * t, math.atan2(ey - y, ex - 256), 34, 62)
    tuft(256, 90, -math.pi / 2, 70, 84)
    im.save(path)


def blades(path):
    """A handful of grass."""
    import math
    rng = random.Random(9)
    im = Image.new("RGBA", (256, 256), (52, 60, 34, 0))
    d = ImageDraw.Draw(im)
    for _ in range(90):
        x, lean, h = rng.uniform(20, 236), rng.gauss(0, 38), rng.uniform(80, 240)
        c = rng.choice([(66, 80, 40), (84, 90, 50), (52, 66, 36), (112, 104, 64)])
        pts = [(x + lean * (t / 6) ** 2, 256 - h * t / 6) for t in range(7)]
        for i in range(6): d.line([pts[i], pts[i + 1]], fill=c + (255,), width=max(1, 5 - i))
    im.save(path)


IMPORT = """[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://assets/textures/surfaces/%s"

[params]

compress/mode=2
compress/normal_map=%d
mipmaps/generate=true
mipmaps/preserve_alpha_test_coverage=%s
detect_3d/compress_to=0
"""


def clouds(path, n=1024):
    """Two layers of tileable cloud, in red and green."""
    k = np.hypot(*np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n)); k[0, 0] = 1
    layers = []
    for steep, seed, low in ((1.75, 3, 2), (1.55, 8, 4)):
        s = np.fft.ifft2(np.fft.fft2(np.random.default_rng(seed).normal(size=(n, n))) * np.where(k < low, 0, k ** -steep)).real
        s = (s - s.min()) / (s.max() - s.min())
        layers.append(s.ravel().argsort().argsort().reshape(s.shape) / (n * n) * .6 + s * .4)
    Image.fromarray((np.stack([*layers, layers[0] * 0], -1) * 255).astype("uint8")).save(path)


def describe(folder):
    """Tells Godot which pictures are relief and which are cut out."""
    for file in os.listdir(folder):
        if file.endswith((".jpg", ".png")) and not os.path.exists(folder + file + ".import"):
            open(folder + file + ".import", "w", newline="\n").write(IMPORT % (file, 1 if file.endswith("_n.jpg") else 2, "true" if file.endswith(".png") else "false"))


def main(source, repo):
    out = f"{repo}/assets/textures/surfaces/"
    for name, (file, size, sat, bright, contrast) in SURFACES.items():
        read = lambda k: Image.open(f"{source}/{file}_{k}.jpg").convert("RGB").resize((size, size), Image.LANCZOS)
        im = ImageEnhance.Contrast(ImageEnhance.Brightness(ImageEnhance.Color(read("diff")).enhance(sat)).enhance(bright)).enhance(contrast)
        im.save(f"{out}{name}.jpg", quality=90)
        read("nor_gl").save(f"{out}{name}_n.jpg", quality=93)
        read("rough").convert("L").save(f"{out}{name}_r.jpg", quality=88)
    needles(out + "needles.png")
    leaves(out + "leaves.png", 6, (70, 54, 40), 1.1, 34, [(70, 84, 40), (92, 92, 42), (120, 84, 36), (58, 72, 38), (138, 70, 32)])
    blades(out + "grass_blades.png")
    clouds(out + "clouds.png")
    describe(out)


main(*sys.argv[1:])
