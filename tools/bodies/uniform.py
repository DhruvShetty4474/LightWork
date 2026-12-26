"""Paints the clerk's uniform and the clerk's own colours: python tools/bodies/uniform.py <repo>. Needs Pillow and numpy.
Run it after tools/blender/clerk.py, which makes the model the sweater's layout is read from.

The layout is the one in tools/blender/clerk.py: front and back of the vest above, the mask below.
"""
import json, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

repo = sys.argv[1]
S, H = 2048, 1024
PATCH, FLOOR = .75, .80
BLUE, NAVY, BROWN, INK, WHITE = (26, 128, 226), (16, 84, 168), (62, 50, 45), (22, 20, 20), (240, 241, 240)
rng = np.random.default_rng(4)
px = lambda metres: metres / PATCH * H
at = lambda x, z: (H / 2 + px(x), H - px(z - FLOOR))              # x to the right as seen from outside
FONTS = "C:/Windows/Fonts/"


def noise(w, h, size):
    small = Image.fromarray((rng.random((max(h // size, 2), max(w // size, 2))) * 255).astype(np.uint8))
    return np.asarray(small.resize((w, h), Image.BICUBIC), float) / 255 - .5


def vest(is_front):
    col, high = Image.new("RGB", (H, H), BLUE), Image.new("L", (H, H), 128)
    d, e = ImageDraw.Draw(col), ImageDraw.Draw(high)
    # Blue comes down in a point to the middle.
    side, tip = 1.215, 1.120 if is_front else 1.215
    split = [at(-.375, side), at(-.20, side), at(0, tip), at(.20, side), at(.375, side)]
    d.polygon(split + [(H, H), (0, H)], fill=BROWN)
    e.line(split, fill=84, width=5)
    stitch = lambda points: (d.line(points, fill=tuple(int(c * .72) for c in col.getpixel(tuple(int(v) for v in points[0]))), width=2), e.line(points, fill=100, width=4))
    # Binding round the neck
    deep = .150 if is_front else .055
    a, b = at(-.111, 1.535 + deep + .014), at(.111, 1.535 - deep - .014)
    d.ellipse([a, b], outline=NAVY, width=int(px(.011)))
    e.ellipse([a, b], outline=160, width=int(px(.011)))
    stitch([at(-.37, .842), at(.37, .842)])
    if is_front:
        x = px(.0075)
        d.rectangle([H / 2 - x * 1.7, 0, H / 2 + x * 1.7, H], fill=INK)
        e.rectangle([H / 2 - x * 1.7, 0, H / 2 + x * 1.7, H], fill=150)
        for y in range(0, H, 7):
            d.rectangle([H / 2 - x * .5, y, H / 2 + x * .5, y + 3], fill=(120, 120, 124))
            e.rectangle([H / 2 - x * .5, y, H / 2 + x * .5, y + 3], fill=215)
        for way in (-1, 1):
            stitch([at(way * .055, 1.035), at(way * .155, .985)])
            stitch([at(way * .055, 1.024), at(way * .155, .974)])
            stitch([at(way * .055, 1.035), at(way * .055, .85)])
        # The chain's name, and a name tag under it
        cx, cy = at(.092, 1.290)
        big = ImageFont.truetype(FONTS + "ariblk.ttf", 44)
        d.text((cx, cy), "GS", font=big, fill=WHITE, anchor="rm")
        d.text((cx + 1, cy), "25", font=big, fill=(120, 226, 226), anchor="lm")
        tag = [cx - 50, cy + 27, cx + 44, cy + 57]
        d.rounded_rectangle(tag, 3, fill=(206, 214, 222), outline=(150, 158, 168), width=2)
        e.rounded_rectangle(tag, 3, fill=190)
        d.text((cx - 3, cy + 42), "야간 직원", font=ImageFont.truetype(FONTS + "malgunbd.ttf", 18), fill=(50, 52, 56), anchor="mm")
        cx, cy = at(-.115, .895)
        d.ellipse([cx - 28, cy - 28, cx + 28, cy + 28], fill=WHITE, outline=INK, width=3)
        e.ellipse([cx - 28, cy - 28, cx + 28, cy + 28], fill=175)
        d.ellipse([cx - 21, cy - 21, cx + 21, cy + 21], outline=INK, width=2)
        d.text((cx, cy), "GS25", font=ImageFont.truetype(FONTS + "arialbd.ttf", 14), fill=INK, anchor="mm")
    else:
        cx, cy = at(0, 1.345)
        big = ImageFont.truetype(FONTS + "ariblk.ttf", 96)
        d.text((cx + 6, cy), "GS", font=big, fill=WHITE, anchor="rm")
        d.text((cx + 8, cy), "25", font=big, fill=(120, 226, 226), anchor="lm")
    y, x = np.mgrid[0:H, 0:H]
    weave = np.sin(x * np.pi / 2) * np.sin(y * np.pi / 2) * .5
    folds = noise(H, H, 150) * 1.1 + noise(H, H, 60) * .35
    c = np.asarray(col, float) * (1 + .05 * weave + .10 * noise(H, H, 90) + .05 * noise(H, H, 8))[..., None]
    return c, (np.asarray(high.filter(ImageFilter.GaussianBlur(1.2)), float) - 128) / 40 + weave * .10 + folds * 5


def mask():
    w, h = S // 2, H
    y, x = np.mgrid[0:h, 0:w]
    r = (y / h - .04) / .92                                       # 0 at the nose, 1 under the chin
    c = np.tile(np.array([236, 238, 240.]), (h, w, 1))
    high = noise(w, h, 5) * .25
    for k in (.36, .70):                                           # where it was folded flat
        c *= (1 - .07 * np.exp(-((r - k) / .006) ** 2))[..., None]
        high += 1.2 * np.exp(-((r - k) / .010) ** 2)
    u = (x / w - .04) / .92
    for edge in (np.abs(r - .055), np.abs(r - .945), np.abs(u - .06), np.abs(u - .94)):       # welded edges
        c *= (1 - .10 * (edge < .006) * (np.sin((x + y) * .5) > -.2))[..., None]
    return c * (1 + .03 * noise(w, h, 40))[..., None], high


col, high = np.zeros((S, S, 3)), np.zeros((S, S))
for i in range(2):
    col[:H, i * H:(i + 1) * H], high[:H, i * H:(i + 1) * H] = vest(i == 0)
col[H:, :H], high[H:, :H] = mask()
col[H:, H:] = 228
dy, dx = np.gradient(high)
n = np.stack([-dx * .55, dy * .55, np.ones_like(dx)], -1)
n /= np.linalg.norm(n, axis=-1, keepdims=True)
rough = np.dstack([np.full((S, S), 255), np.full((S, S), 205), np.zeros((S, S))])
out = os.path.join(repo, "assets/textures/entities/clerk_uniform_")
for k, a in (("c", col), ("n", n * 127.5 + 127.5), ("r", rough)):
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    im.save(out + k + ".webp", quality=92, method=4)


SKIN, NECK, HAND = (178, 122, 88), (160, 106, 76), (158, 106, 78)
HAIR = np.array([24, 19, 17.])


def value_noise(p, seed):
    """Smooth noise at any points, between -.5 and .5."""
    r = np.random.default_rng(seed).random(4096)
    i = np.floor(p).astype(np.int64)
    t = p - i
    t = t * t * (3 - 2 * t)
    out = 0.0
    for k in range(2 ** p.shape[1]):
        bit = np.array([(k >> d) & 1 for d in range(p.shape[1])])
        h = ((i + bit) * [73856093, 19349663, 83492791][:p.shape[1]]).sum(1) & 4095
        out = out + r[h] * np.prod(np.where(bit, t, 1 - t), 1)
    return out - .5


def body():
    """The borrowed body in the clerk's colours: his skin, beard and brows, cream knit and black jeans."""
    import portrait
    raw = open(os.path.join(repo, "assets/models/entities/clerk.glb"), "rb").read()
    size = struct.unpack("<I", raw[12:16])[0]
    doc, blob = json.loads(raw[20:20 + size]), raw[28 + size:]
    part = doc["meshes"][0]["primitives"][0]

    def get(i, kind, wide):
        a = doc["accessors"][i]
        many = a["count"] * (1 if a["type"] == "SCALAR" else wide)
        return np.frombuffer(blob, kind, many, doc["bufferViews"][a["bufferView"]]["byteOffset"]).reshape(-1, wide)

    att = part["attributes"]
    uv, slot = get(att["TEXCOORD_0"], np.float32, 2), get(att["COLOR_0"], np.uint8, 4)
    v = get(att["POSITION"], np.float32, 3)
    v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
    faces = get(part["indices"], np.uint32, 3).astype(int)
    joints, share = get(att["JOINTS_0"], np.uint8, 4), get(att["WEIGHTS_0"], np.float32, 4)
    bones = [doc["nodes"][j]["name"] for j in doc["skins"][0]["joints"]]
    inverse = get(doc["skins"][0]["inverseBindMatrices"], np.float32, 16)
    eye = -inverse[bones.index("Eyes")].reshape(4, 4).T[:3, 3]
    owner = np.array(bones)[joints[np.arange(len(v)), share.argmax(1)]][faces[:, 0]]

    N = 4096
    im = Image.open(os.path.join(repo, "assets/textures/entities/customer_hood_c.webp")).convert("RGB").resize((N, N), Image.LANCZOS)
    base = np.asarray(im, np.float32)
    img = base.copy()
    grey = np.asarray(im.convert("L"), np.float32)
    blur = lambda s: np.asarray(im.convert("L").filter(ImageFilter.GaussianBlur(s)), np.float32)

    def cover(on, grow=9):
        c = Image.new("L", (N, N), 0)
        d = ImageDraw.Draw(c)
        for f in faces[on]:
            d.polygon([(float(a) * N, float(b) * N) for a, b in uv[f]], fill=255)
        return np.asarray(c.filter(ImageFilter.MaxFilter(grow)), np.float32) / 255

    # Sweater: one even cream knit, without the faded seams and grey cuffs
    k = cover(slot[faces, 0].min(1) > 127)[..., None]
    fine = np.clip(grey - blur(10), -16, 10)
    img = img * (1 - k) + np.clip(150 + fine * 1.1, 110, 160)[..., None] * k
    # Black jeans, a little worn
    legs = np.isin(owner, ["Hips", "LegL", "LegR", "ShinL", "ShinR", "FootL", "FootR"]) & (slot[faces, 0].max(1) < 127)
    k = (cover(legs) * np.clip((base[..., 2] - base[..., 0] - 2) / 8, 0, 1))[..., None]
    img = img * (1 - k) + ((grey * .16 + 20 + (grey - blur(6)) * .25)[..., None] * np.array([.98, .99, 1.06], np.float32)) * k

    # Where on the body every texel lies
    head = np.isin(owner, ["Head", "Jaw"]) | ((owner == "Chest") & (slot[faces, 0].max(1) < 127) & (v[faces, 2].min(1) > 1.40))
    hand = np.isin(owner, ["ForeL", "ForeR"]) & (slot[faces, 0].max(1) < 127)
    place = np.full((N, N, 3), np.nan, np.float32)
    pixels = uv * N - .5
    for f in faces[(head | hand) & (slot[faces, 3].max(1) < 127)]:
        q = pixels[f]
        lo, hi = np.floor(q.min(0)).astype(int) - 2, np.ceil(q.max(0)).astype(int) + 3
        lo, hi = lo.clip(0, N), hi.clip(0, N)
        if (hi - lo).min() <= 0:
            continue
        x, y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1]))
        (ax, ay), (bx, by), (cx, cy) = q
        area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(area) < 1e-9:
            continue
        b = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / area
        c = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / area
        gap = 1.5 / max(np.sqrt(abs(area)), 1)
        on = (b >= -gap) & (c >= -gap) & (b + c <= 1 + gap)
        place[y[on], x[on]] = v[f[0]] + b[on, None] * (v[f[1]] - v[f[0]]) + c[on, None] * (v[f[2]] - v[f[0]])

    around = blur(14)
    every = np.stack(np.nonzero(~np.isnan(place[..., 0])))
    # A piece at a time, or it takes gigabytes
    for iy, ix in np.array_split(every, every.shape[1] // 300000 + 1, axis=1):
        p = place[iy, ix].astype(float) - eye
        old = base[iy, ix]
        warm = old[:, 0] - old[:, 2]
        is_skin = np.clip((warm - 22) / 16, 0, 1)
        inside = (old[:, 0] > old[:, 1] * 1.62) & (old[:, 1] < 118)       # gums and sockets
        # The big shapes in new colours, the pores from the photograph
        detail = np.clip(((old @ [.3, .59, .11]) / np.maximum(around[iy, ix], 1)), .86, 1.10)[:, None]
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        tone = np.where((z < -.40)[:, None], HAND, np.array(SKIN) + (np.array(NECK) - SKIN) * portrait.smooth(-.10, -.15, z)[:, None])
        front = portrait.smooth(-.05, .0, y)
        face = z > -.2
        mottle = value_noise(p * 90, 1) * .07 + value_noise(p * 260, 2) * .05 + value_noise(p * 900, 3) * .04
        light = 1 + mottle + face * front * (.07 * portrait.bump(np.hypot(p[:, 0] / 1.5, z - .052), .026) + .05 * portrait.bump(np.hypot(x - .043, z + .034), .014) + .07 * portrait.bump(np.hypot(p[:, 0], (z + .032) / 2), .006))
        socket = face * front * np.maximum(portrait.bump(np.hypot((x - portrait.EYE) / 1.35, (z + .001) / .85), .0135), .7 * portrait.bump(np.hypot((x - .025) / 1.2, z + .013), .010))
        light = light - .20 * socket
        col = tone * light[:, None] * detail
        flush = face * front * (portrait.bump(np.hypot(x - .046, z + .040), .018) * .5 + portrait.bump(np.hypot(p[:, 0], z + .044), .014) * .6) + (face & (x > .078)) * .5
        col = col * (1 + flush[:, None] * [.03, -.05, -.06])
        # Lips
        lip = face * front * portrait.smooth(1.08, .86, np.hypot(x / .0240, (z + .0790) / .0100))
        seam = np.clip((old @ [.3, .59, .11]) / 118, .45, 1.12)[:, None]
        col = col * (1 - lip[:, None]) + np.array([138, 84, 72.]) * seam * (1 + mottle[:, None]) * lip[:, None]
        # Hair, one strand at a time, over skin darkened by its roots
        across = np.where(z > -.068, z + .45 * x, p[:, 0] + .8 * y)
        along = np.where(z > -.068, x, z)
        wander = value_noise(p * 160, 5) * .0022
        strand = value_noise(np.stack([(across + wander) * 3600, along * 210], 1), 6) + .6 * value_noise(np.stack([(across - wander) * 6200, along * 330], 1), 7)
        grown = portrait.beard(p) * face
        dark = np.clip(grown * 1.25 - .30 + strand * .75, 0, 1) * (grown > .02)
        col = col * (1 - .50 * grown ** .8)[:, None]
        col = col * (1 - .88 * dark)[:, None] + HAIR * (.88 * dark)[:, None]
        brow = portrait.brow(p) * face
        slope = np.interp(x, [.010, .022, .038, .055], [.0150, .0180, .0210, .0150])
        strand = value_noise(np.stack([(z - slope) * 3000 - x * 500, x * 260], 1), 8)
        dark = np.clip(brow * 1.3 - .25 + strand * .7, 0, 1) * (brow > .02)
        col = col * (1 - .35 * brow)[:, None]
        col = col * (1 - .9 * dark)[:, None] + HAIR * (.9 * dark)[:, None]
        k = (np.where(z < -.40, 1, np.maximum(is_skin, front * (z < .045))) * ~inside)[:, None]
        # Scalp stays the colour of its stubble, only blacker
        rest = np.where((face & ~inside & (warm < 22))[:, None], old * .55, old)
        img[iy, ix] = rest * (1 - k) + col * k
    Image.fromarray(img.clip(0, 255).astype(np.uint8)).save(os.path.join(repo, "assets/textures/entities/clerk_c.webp"), quality=93, method=4)


body()
