"""Paints every sign, screen, poster and panel in the station into one atlas.

    python tools/station/signs.py <repo>

Writes assets/textures/signs.jpg and tools/station/signs.json (where each one is).
"""
import json
import math
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

F = "C:/Windows/Fonts/"
HANGUL = "malgunbd.ttf"
BRAND, ORANGE, CREAM, INK, RED = (46, 38, 34), (244, 134, 30), (250, 244, 230), (24, 22, 22), (186, 30, 24)
WIDTH, HEIGHT = 4096, 4096
SCALE = 2
signs = {}


class Pen:
    """Draws in design units on a picture that is SCALE times as fine."""

    def __init__(self, im): self.d = ImageDraw.Draw(im)

    def __getattr__(self, name):
        real = getattr(self.d, name)
        grow = lambda v: tuple(grow(k) for k in v) if isinstance(v, (tuple, list)) else v * SCALE
        def call(at, *args, **kw):
            if name in ("arc", "chord", "pieslice"): return real(grow(at), *args, **{k: v * SCALE if k == "width" else v for k, v in kw.items()})
            if name == "rounded_rectangle": args = (args[0] * SCALE,) + args[1:]
            return real(grow(at), *args, **{k: v * SCALE if k == "width" else v for k, v in kw.items()})
        return call


def sign(name, w, h, bg):
    im = Image.new("RGB", (w * SCALE, h * SCALE), bg)
    signs[name] = im
    return im, Pen(im)


def text(pen, s, box, font="malgunbd.ttf", fill=CREAM, align="c"):
    d = pen.d
    if any(ord(c) > 0x1100 for c in s): font = HANGUL
    x, y, w, h = (v * SCALE for v in box)
    low, high = 6, 700
    while low <= high:
        size = (low + high) // 2
        f = ImageFont.truetype(F + font, size)
        a = d.multiline_textbbox((0, 0), s or " ", font=f, spacing=size * .15)
        if a[2] - a[0] <= w and a[3] - a[1] <= h:
            low = size + 1
        else:
            high = size - 1
    size = max(high, 6)
    f = ImageFont.truetype(F + font, size)
    a = d.multiline_textbbox((0, 0), s or " ", font=f, spacing=size * .15)
    ox = {"c": (w - a[2] + a[0]) / 2, "l": 0, "r": w - a[2] + a[0]}[align]
    d.multiline_text((x + ox - a[0], y + (h - a[3] + a[1]) / 2 - a[1]), s, font=f, fill=fill, spacing=size * .15, align="center" if align == "c" else "left")


def sun(d, x, y, s, col=ORANGE, ground=CREAM):
    """The mark: a sun coming up behind two hills."""
    d.pieslice([x - s * .34, y - s * .3, x + s * .34, y + s * .38], 180, 360, fill=col)
    for k in range(5):
        a = math.pi * (1.1 + k * .2); c, q = math.cos(a), math.sin(a)
        d.line([x + c * s * .39, y + s * .04 + q * s * .39, x + c * s * .5, y + s * .04 + q * s * .5], fill=col, width=max(1, int(s * .05)))
    d.polygon([(x - s * .5, y + s * .3), (x - s * .5, y + s * .1), (x - s * .2, y - s * .02), (x + s * .1, y + s * .12), (x + s * .5, y + s * .02), (x + s * .5, y + s * .3)], fill=ground)


def banner(name, s, w, h, bg=BRAND, fg=CREAM, stripe=ORANGE, logo=False):
    im, d = sign(name, w, h, bg)
    d.rectangle([0, h * .88, w, h], fill=stripe)
    if logo:
        sun(d, h * .6, h * .46, h * .8)
        text(d, s, (h, h * .1, w - h * 1.2, h * .68), "ariblk.ttf", fg)
    else:
        text(d, s, (w * .04, h * .12, w * .92, h * .64), "ariblk.ttf", fg)


def poster(name, bg, title, sub, art, fg=CREAM):
    im, d = sign(name, 180, 252, bg)
    text(d, title, (12, 10, 156, 58), "impact.ttf", fg)
    art(d)
    text(d, sub, (12, 208, 156, 34), "arialbd.ttf", fg)
    d.rectangle([0, 0, 179, 251], outline=(230, 226, 214), width=4)


def screen(name, w, h, lines, bg=(8, 24, 30), fg=(120, 230, 210)):
    im, d = sign(name, w, h, bg)
    step = h / (len(lines) + .4)
    for i, s in enumerate(lines):
        text(d, s, (w * .06, step * (i + .2), w * .88, step * .72), "consolab.ttf", fg)
    for y in range(0, h, 3):
        d.line([0, y, w, y], fill=(6, 16, 20))


BLUE, GREEN, WHITE, YELLOW = (28, 62, 122), (30, 120, 66), (250, 250, 248), (250, 204, 40)


def two(name, w, h, bg, korean, english, fg=CREAM, stripe=None):
    """Korean above, English below."""
    im, d = sign(name, w, h, bg)
    if stripe: d.rectangle([0, h * .92, w, h], fill=stripe)
    text(d, korean, (w * .05, h * .08, w * .9, h * .48), fill=fg)
    text(d, english, (w * .05, h * .62, w * .9, h * .26), "arialbd.ttf", fg)
    return im, d


def neon(name, w, h, lines, frame):
    im, d = sign(name, w, h, (10, 8, 12))
    d.rounded_rectangle([5, 5, w - 6, h - 6], 18, outline=frame, width=5)
    for s, box, col in lines: text(d, s, box, "arialbd.ttf", col)
    glow = im.filter(ImageFilter.GaussianBlur(9))
    signs[name] = ImageChops.screen(im, ImageChops.multiply(glow, Image.new("RGB", im.size, (190, 190, 190))))


def make():
    rng = random.Random(11)
    # The name of the place, for the canopy, the shop and everything small
    im, d = sign("brand", 900, 119, BRAND); sun(d, 74, 56, 96); text(d, "새벽주유소", (140, 14, 470, 86)); text(d, "SAEBYEOK OIL", (630, 40, 250, 40), "arialbd.ttf", ORANGE)
    im, d = sign("canopy", 1100, 130, BRAND); sun(d, 92, 60, 120); text(d, "새벽주유소", (170, 12, 560, 100)); d.line([760, 22, 760, 108], fill=(120, 108, 100), width=3); text(d, "24시간", (782, 20, 290, 56), fill=ORANGE); text(d, "OPEN ALL NIGHT", (782, 84, 290, 26), "arialbd.ttf")
    im, d = sign("market", 620, 260, BRAND); text(d, "새벽마트", (40, 26, 540, 128)); text(d, "24시 편의점  ·  CAFE", (60, 178, 500, 46), fill=ORANGE)
    im, d = sign("price", 300, 760, WHITE); sun(d, 150, 78, 130, ORANGE, BRAND); text(d, "새벽주유소", (24, 138, 252, 48), fill=BRAND); d.rectangle([0, 200, 300, 212], fill=ORANGE)
    for i, (g, e, p, c, lit) in enumerate((("휘발유", "GASOLINE", "1,659", (84, 10, 8), (255, 92, 70)), ("경유", "DIESEL", "1,529", (6, 60, 24), (110, 255, 130)), ("고급", "PREMIUM", "1,939", (70, 50, 6), (255, 206, 70)))):
        y = 226 + i * 128; d.rectangle([14, y, 286, y + 116], fill=c); text(d, g, (24, y + 6, 110, 28)); text(d, e, (166, y + 12, 108, 18), "arialbd.ttf"); text(d, p, (30, y + 42, 240, 66), "consolab.ttf", lit)
    d.rectangle([14, 614, 286, 686], fill=(12, 12, 14)); text(d, "편의점 · 세차 · 24시간", (20, 702, 260, 36), fill=BRAND)
    banner("cold", "시원한 음료   COLD DRINKS", 1000, 77, stripe=(120, 200, 240))
    two("hot", 420, 90, (150, 46, 30), "찐빵 · 핫바 · 치킨", "STEAMED BUNS  ·  FRIED FOOD"); two("ramyeon", 420, 90, (176, 40, 28), "즉석 라면", "RAMYEON BAR", YELLOW); two("cafe", 420, 90, (60, 42, 32), "새벽 커피", "COFFEE & HOT WATER")
    banner("auto", "자동차용품  AUTO CARE", 480, 81, ORANGE, INK, BRAND)
    banner("tobacco", "담배  TOBACCO   ·   19세 미만 판매 금지", 900, 62)
    for n, k, e in (("aisle1", "1  라면 · 즉석식품", "RAMYEON & NOODLES"), ("aisle2", "2  과자 · 스낵", "SNACKS & SWEETS"), ("aisle3", "3  생활용품", "HOUSEHOLD")): two(n, 360, 96, BRAND, k, e, stripe=ORANGE)
    banner("ice", "각얼음  ICE", 420, 74, (40, 110, 170), CREAM, (200, 230, 245)); banner("atm", "현금인출기 ATM", 300, 70, BLUE, CREAM, YELLOW)
    for n, k, e, c in (("restroom", "화장실", "RESTROOM", (30, 34, 40)), ("staff", "직원 외 출입금지", "STAFF ONLY", RED), ("coldroom", "냉장창고", "COLD STORE", (40, 96, 130)), ("storage", "창고", "STORAGE ROOM", (60, 62, 66)), ("office", "사무실", "OFFICE", (60, 62, 66)), ("lounge", "직원 휴게실", "STAFF ROOM", (60, 62, 66)), ("service", "하역장", "LOADING", (60, 62, 66)), ("panel", "분전반", "BREAKER", (200, 160, 20))): two(n, 200, 84, c, k, e)
    im, d = sign("exit", 240, 80, (16, 104, 48)); text(d, "비상구", (12, 10, 130, 60), fill=(220, 255, 225)); text(d, "EXIT", (150, 22, 80, 38), "arialbd.ttf", (220, 255, 225))
    for n, k in (("stall1", "1"), ("stall2", "2")): im, d = sign(n, 60, 60, (40, 44, 50)); text(d, k, (12, 10, 36, 40), "arialbd.ttf")
    im, d = sign("disabled", 120, 120, (30, 84, 170)); d.ellipse([46, 12, 64, 30], fill=WHITE); d.line([54, 32, 58, 62, 82, 62, 94, 92], fill=WHITE, width=9); d.arc([26, 44, 82, 104], 40, 280, fill=WHITE, width=8); d.line([56, 46, 78, 46], fill=WHITE, width=7)
    neon("open24", 260, 130, [("OPEN", (30, 14, 200, 62), (255, 86, 70)), ("24시간 영업", (40, 84, 180, 30), (110, 200, 255))], (70, 160, 240))
    neon("n_ramen", 200, 130, [("라면", (24, 14, 152, 66), (255, 190, 70)), ("RAMYEON", (30, 88, 140, 24), (255, 110, 150))], (255, 90, 120))
    neon("n_coffee", 200, 130, [("커피", (24, 14, 152, 66), (120, 255, 190)), ("COFFEE", (40, 88, 120, 24), (250, 240, 220))], (90, 220, 170))
    im, d = sign("pump", 300, 420, (28, 29, 32)); d.rectangle([0, 0, 300, 52], fill=ORANGE); text(d, "셀프 주유   SELF", (20, 8, 260, 36), fill=INK)
    d.rounded_rectangle([22, 66, 278, 216], 8, fill=(10, 26, 40)); text(d, "주유금액", (34, 74, 90, 20), fill=(150, 190, 220)); text(d, "0", (150, 72, 116, 44), "consolab.ttf", (190, 230, 255)); text(d, "주유량 L", (34, 122, 90, 20), fill=(150, 190, 220)); text(d, "0.000", (150, 118, 116, 38), "consolab.ttf", (190, 230, 255)); text(d, "유종을 선택하세요\nSELECT FUEL", (34, 168, 232, 42), fill=(255, 190, 90))
    for i, (g, c) in enumerate((("휘발유", YELLOW), ("고급", WHITE), ("경유", (70, 170, 90)))): d.rounded_rectangle([22 + i * 88, 230, 102 + i * 88, 278], 8, fill=c); text(d, g, (30 + i * 88, 238, 64, 32), fill=INK)
    d.rectangle([22, 294, 132, 404], fill=(46, 48, 52))
    for i in range(12): d.rounded_rectangle([30 + i % 3 * 33, 301 + i // 3 * 26, 56 + i % 3 * 33, 320 + i // 3 * 26], 3, fill=(214, 214, 208)); text(d, "123456789*0#"[i], (36 + i % 3 * 33, 303 + i // 3 * 26, 14, 14), "arialbd.ttf", INK)
    d.rectangle([148, 294, 278, 344], fill=(60, 62, 66)); d.rectangle([160, 322, 266, 329], fill=(4, 4, 4)); text(d, "카드  CARD", (156, 298, 114, 18)); text(d, "화기엄금\nNO FIRE", (150, 352, 128, 52), fill=(255, 90, 70))
    for i in range(4): im, d = sign(f"no{i + 1}", 70, 90, ORANGE); text(d, str(i + 1), (12, 8, 46, 74), "ariblk.ttf", INK)
    # Posters
    def cup(d): d.polygon([(55, 90), (125, 90), (114, 190), (66, 190)], fill=CREAM); d.rectangle([60, 120, 120, 150], fill=BRAND); [d.arc([66 + i * 18, 64, 80 + i * 18, 90], 90, 270, fill=CREAM, width=4) for i in range(3)]
    def rice(d):
        for x, y, c in ((62, 104, RED), (112, 138, GREEN)): d.polygon([(x, y - 36), (x + 42, y + 34), (x - 42, y + 34)], fill=WHITE); d.rectangle([x - 17, y + 2, x + 17, y + 34], fill=(24, 40, 30)); d.ellipse([x - 7, y - 16, x + 7, y - 4], fill=c)
    def eye(d): d.ellipse([20, 90, 160, 180], fill=CREAM); d.ellipse([62, 102, 118, 166], fill=(40, 80, 110)); d.ellipse([78, 120, 102, 148], fill=INK)
    def lotto(d): [d.ellipse([18 + i % 3 * 50, 80 + i // 3 * 60, 62 + i % 3 * 50, 124 + i // 3 * 60], fill=c) or text(d, n, (28 + i % 3 * 50, 92 + i // 3 * 60, 24, 20), "ariblk.ttf", INK) for i, (n, c) in enumerate((("6", YELLOW), ("12", CREAM), ("3", (250, 150, 60)), ("33", CREAM), ("7", YELLOW), ("1", CREAM)))]
    def wash(d): d.rounded_rectangle([70, 90, 110, 120], 8, fill=CREAM); d.line([90, 120, 90, 150], fill=(130, 200, 240), width=10); d.rounded_rectangle([40, 150, 140, 190], 18, fill=CREAM)
    def noodles(d):
        d.chord([22, 70, 158, 206], 0, 180, fill=(30, 30, 34)); d.ellipse([22, 116, 158, 160], fill=(210, 90, 30))
        for i in range(7): d.arc([34 + i * 14, 122, 58 + i * 14, 152], 180, 360, fill=(250, 214, 110), width=4)
        d.ellipse([92, 122, 128, 148], fill=WHITE); d.ellipse([102, 128, 118, 142], fill=(250, 170, 40)); d.line([120, 70, 86, 140], fill=(180, 130, 80), width=5); d.line([132, 74, 96, 142], fill=(180, 130, 80), width=5)
    poster("p_coffee", (92, 48, 28), "새벽\n커피", "FRESH COFFEE $1", cup); poster("p_hotdog", (204, 60, 30), "삼각김밥", "2+1  RICE TRIANGLES", rice); poster("p_camera", (30, 34, 40), "CCTV\n녹화중", "YOU ARE ON CAMERA", eye)
    poster("p_lotto", (24, 84, 60), "복권", "LOTTO  tonight", lotto); poster("p_wash", (36, 96, 140), "손을\n씻으세요", "WASH YOUR HANDS", wash); poster("p_slush", (190, 34, 24), "매운라면", "SO HOT IT HURTS", noodles)
    im, d = sign("p_missing", 180, 252, (226, 218, 196)); text(d, "사람을 찾습니다", (14, 8, 152, 24), fill=RED); text(d, "MISSING", (30, 32, 120, 18), "impact.ttf", RED); d.rectangle([34, 54, 146, 166], fill=(120, 116, 108))
    d.ellipse([66, 70, 114, 128], fill=(178, 170, 158)); d.rectangle([52, 128, 128, 166], fill=(70, 70, 72)); d.ellipse([76, 92, 82, 98], fill=INK); d.ellipse([98, 92, 104, 98], fill=INK); d.chord([62, 60, 118, 104], 180, 360, fill=(50, 44, 40))
    text(d, "NIGHT CLERK\nLAST SEEN 3:15 AM\nIN THIS STORE", (16, 174, 148, 62), "courbd.ttf", INK)
    im, d = sign("calendar", 180, 252, CREAM); d.rectangle([0, 0, 180, 60], fill=RED); text(d, "11월", (12, 8, 156, 42))
    for i in range(30):
        x, y = 12 + i % 7 * 23, 72 + i // 7 * 34; d.rectangle([x, y, x + 21, y + 30], outline=(150, 144, 130)); text(d, str(i + 1), (x + 2, y + 2, 11, 9), "arial.ttf", INK)
        if i < 17: d.line([x + 3, y + 5, x + 18, y + 27], fill=RED, width=2)
    im, d = sign("rota", 180, 140, CREAM); text(d, "야간 근무표  NIGHT ROTA", (10, 8, 160, 20), fill=INK)
    for i, s in enumerate(("MON  ------", "TUE  ------", "WED  ------", "THU  YOU", "FRI  YOU", "SAT  YOU")): text(d, s, (14, 34 + i * 17, 150, 11), "consolab.ttf", RED if "YOU" in s else INK, "l")
    im, d = sign("wet", 120, 200, YELLOW); text(d, "미끄럼 주의", (8, 10, 104, 24), fill=INK); d.polygon([(60, 50), (14, 130), (106, 130)], fill=INK); text(d, "!", (46, 70, 28, 52), "ariblk.ttf", YELLOW); text(d, "WET\nFLOOR", (14, 144, 92, 44), "arialbd.ttf", INK)
    im, d = sign("danger", 120, 90, YELLOW); d.polygon([(66, 8), (40, 48), (58, 48), (50, 80), (84, 38), (64, 38)], fill=INK)
    im, d = sign("fire", 90, 120, RED); text(d, "소화기", (10, 8, 70, 26)); d.rounded_rectangle([34, 52, 58, 108], 6, fill=CREAM); d.rectangle([42, 40, 50, 52], fill=CREAM); d.line([50, 44, 72, 60], fill=CREAM, width=4)
    im, d = sign("nofire", 200, 130, WHITE); d.ellipse([12, 20, 102, 110], outline=RED, width=10); d.rectangle([32, 60, 82, 70], fill=INK); d.line([28, 36, 88, 96], fill=RED, width=9); text(d, "화기엄금", (110, 24, 80, 34), fill=RED); text(d, "NO SMOKING\nENGINE OFF", (110, 68, 80, 36), "arialbd.ttf", INK)
    im, d = sign("hours", 130, 160, BRAND); text(d, "새벽마트", (10, 10, 110, 28)); text(d, "자동문\nAUTOMATIC\n\n연중무휴\n24 HOURS", (12, 48, 106, 100))
    im, d = sign("menu", 260, 150, (34, 30, 28))
    for i, (s, p) in enumerate((("찐빵 STEAMED BUN", "$2"), ("핫바 HOT BAR", "$3"), ("치킨 CHICKEN", "$4"), ("고구마 SWEET POTATO", "$2"))): text(d, s, (12, 12 + i * 33, 186, 22), align="l"); text(d, p, (208, 12 + i * 33, 40, 22), "arialbd.ttf", ORANGE)
    # Machines
    screen("atm_screen", 160, 120, ["환영합니다", "WELCOME", "INSERT CARD", "FEE $1.30"], (14, 30, 90), (210, 220, 255)); screen("pc", 220, 130, ["SAEBYEOK OS", "INVENTORY  OK", "CLERKS ON DUTY: 2", "_"], (6, 14, 10), (90, 220, 110))
    screen("ev", 120, 170, ["전기차 충전", "EV CHARGER", "", "READY", "50 kW"], (8, 40, 34), (130, 255, 200)); screen("cooker", 120, 70, ["라면 3:30", "START"], (30, 10, 8), (255, 150, 90)); screen("hotwater", 90, 60, ["온수 98°", "HOT"], (30, 10, 8), (255, 120, 90))
    im, d = sign("keypad", 100, 120, (54, 56, 60))
    for i in range(12): d.rounded_rectangle([10 + i % 3 * 28, 8 + i // 3 * 27, 32 + i % 3 * 28, 30 + i // 3 * 27], 4, fill=(216, 214, 206)); text(d, "123456789*0#"[i], (15 + i % 3 * 28, 11 + i // 3 * 27, 12, 15), "arialbd.ttf", INK)
    im, d = sign("keys", 220, 140, (44, 46, 50))
    for i in range(40):
        c = (206, 204, 196) if i % 10 < 7 else ((190, 60, 50) if i < 20 else (70, 140, 90)); d.rectangle([6 + i % 10 * 21, 8 + i // 10 * 33, 23 + i % 10 * 21, 35 + i // 10 * 33], fill=c)
    im, d = sign("coffee", 160, 220, (28, 28, 32)); text(d, "커피 COFFEE", (14, 10, 132, 24))
    for i, s in enumerate(("아메리카노", "카페라떼", "디카페인")): d.rounded_rectangle([18, 48 + i * 32, 142, 72 + i * 32], 6, fill=(150, 70, 30)); text(d, s, (30, 52 + i * 32, 100, 16))
    d.rectangle([18, 150, 142, 206], fill=(60, 62, 66))
    im, d = sign("microwave", 220, 120, (36, 38, 42)); d.rectangle([8, 10, 158, 110], fill=(10, 12, 14)); [d.point((x, y), fill=(60, 64, 66)) for x in range(10, 158, 2) for y in range(12, 110, 2)]; text(d, "3:15", (166, 12, 46, 18), "consolab.ttf", (90, 240, 140)); [d.rectangle([168 + i % 3 * 15, 40 + i // 3 * 16, 179 + i % 3 * 15, 51 + i // 3 * 16], fill=(200, 198, 190)) for i in range(12)]
    im, d = sign("breaker", 160, 240, (90, 94, 96)); d.rectangle([14, 14, 146, 40], fill=YELLOW); text(d, "분전반 MAIN", (22, 18, 116, 18), fill=INK)
    for i in range(14): x, y = 24 + i % 2 * 62, 54 + i // 2 * 25; d.rectangle([x, y, x + 50, y + 19], fill=(24, 24, 26)); d.rectangle([x + (28 if i != 5 else 4), y + 4, x + (46 if i != 5 else 22), y + 15], fill=(200, 60, 40) if i == 5 else (190, 190, 184))
    for n, c, k in (("vend_red", (190, 24, 26), "콜라"), ("vend_blue", (22, 74, 170), "음료")):
        im, d = sign(n, 200, 360, c); text(d, k + " DRINKS", (14, 8, 172, 32)); d.rectangle([12, 48, 150, 268], fill=(236, 246, 250))
        for r in range(5):
            for q in range(6):
                x, y = 17 + q * 22, 54 + r * 43; b = rng.choice([(200, 30, 30), (30, 90, 190), (40, 140, 70), (240, 180, 40), (230, 230, 230), (120, 60, 30)]); d.rounded_rectangle([x, y + 4, x + 15, y + 31], 3, fill=b); d.rectangle([x, y + 13, x + 15, y + 20], fill=WHITE); d.rectangle([x + 2, y + 35, x + 13, y + 39], fill=(60, 200, 120))
        d.rectangle([158, 60, 192, 110], fill=(20, 22, 26)); text(d, "$2", (162, 66, 26, 16), "consolab.ttf", (90, 255, 150)); d.rectangle([160, 130, 190, 170], fill=(60, 62, 66)); d.rectangle([16, 286, 184, 340], fill=(24, 24, 28)); text(d, "PUSH", (70, 300, 60, 20), "arialbd.ttf", (130, 130, 134))
    im, d = sign("packs", 480, 200, (30, 26, 24))
    for r in range(4):
        x = 4
        while x <= 462:
            c = rng.choice([(190, 40, 34), (232, 226, 210), (30, 70, 130), (210, 170, 60), (40, 110, 70), (90, 90, 96), (20, 20, 24)])
            for _ in range(3):
                if x > 462: break
                d.rectangle([x, 6 + r * 49, x + 13, 42 + r * 49], fill=c); d.rectangle([x, 14 + r * 49, x + 13, 22 + r * 49], fill=CREAM if sum(c) < 500 else INK); x += 15
        d.rectangle([0, 44 + r * 49, 480, 49 + r * 49], fill=(120, 116, 108))
    im, d = sign("lottery", 160, 160, (230, 180, 30))
    for i in range(12):
        x, y = 6 + i % 4 * 38, 6 + i // 4 * 51; d.rectangle([x, y, x + 34, y + 47], fill=rng.choice([RED, BRAND, (90, 40, 130), (30, 90, 170)])); text(d, rng.choice(["$1", "$2", "$5", "당첨", "777"]), (x + 4, y + 8, 26, 16), "impact.ttf", (250, 230, 80)); d.rectangle([x + 5, y + 30, x + 29, y + 42], fill=(180, 180, 176))
    titles = ["야간\n도로", "이상한\n숲", "트럭\n위클리", "퍼즐\n책", "가십!", "낚시\n생활", "우리집", "UFO\n리포트"]
    im, d = sign("mags", 720, 130, INK)
    for i, t in enumerate(titles):
        x = i * 90; c = rng.choice([(170, 40, 60), (30, 80, 130), (40, 110, 70), (200, 130, 30), (90, 50, 120)]); d.rectangle([x + 1, 0, x + 88, 129], fill=c); text(d, t, (x + 6, 5, 78, 34), fill=(250, 240, 120)); d.ellipse([x + 26, 46, x + 64, 90], fill=(222, 180, 150)); d.rectangle([x + 16, 92, x + 74, 129], fill=(240, 236, 226)); d.chord([x + 24, 42, x + 66, 76], 180, 360, fill=INK)
    im, d = sign("news", 160, 110, (206, 200, 184)); text(d, "새벽일보", (8, 4, 144, 18), fill=INK); text(d, "CLERK STILL MISSING", (8, 26, 144, 18), "impact.ttf", INK); d.rectangle([8, 50, 66, 100], fill=(120, 118, 112)); [d.line([74, 52 + i * 5, 150, 52 + i * 5], fill=(110, 106, 98)) for i in range(10)]
    for n, s in (("plate", "315가 1204"), ("plate2", "27러 6613"), ("plate3", "88호 4094")): im, d = sign(n, 150, 34, WHITE); text(d, s, (8, 5, 134, 24), fill=INK)
    im, d = sign("receipt", 70, 160, (238, 236, 228)); text(d, "새벽마트", (8, 6, 54, 12), fill=INK); [d.line([8, 26 + i * 9, rng.randint(36, 60), 26 + i * 9], fill=(90, 90, 90)) for i in range(13)]
    im, d = sign("sku", 160, 110, (232, 226, 208)); text(d, "취급주의", (10, 8, 140, 26), fill=RED); d.polygon([(40, 48), (24, 72), (56, 72)], fill=INK); d.rectangle([34, 72, 46, 98], fill=INK); d.polygon([(114, 48), (98, 72), (130, 72)], fill=INK); d.rectangle([108, 72, 120, 98], fill=INK)
    im, d = sign("air", 160, 120, (200, 50, 36)); text(d, "공기 · 물\nAIR / WATER", (12, 14, 136, 92)); im, d = sign("phone", 200, 50, BLUE); text(d, "공중전화 PHONE", (10, 6, 180, 38))
    for n, k, c in (("r_general", "일반쓰레기", (90, 94, 98)), ("r_plastic", "플라스틱", (40, 110, 180)), ("r_cans", "캔 · 병", (200, 140, 30)), ("r_paper", "종이", (60, 130, 70))): im, d = sign(n, 120, 60, c); text(d, k, (8, 12, 104, 36))
    im, d = sign("route", 220, 150, (18, 92, 56)); text(d, "국도 7호선", (14, 12, 192, 40)); text(d, "새벽리  2km\nSaebyeok-ri", (14, 64, 192, 72))
    im, d = sign("umbrella", 160, 70, BLUE); text(d, "우산  UMBRELLAS", (8, 10, 144, 48))


def pack():
    atlas = Image.new("RGB", (WIDTH, HEIGHT), (40, 40, 40))
    x = y = row = 0
    where = {}
    for name, im in sorted(signs.items(), key=lambda s: -s[1].height):
        noise = Image.effect_noise(im.size, 18).convert("RGB")
        im = Image.blend(im, ImageChops.overlay(im, noise), .4)
        if x + im.width + 8 > WIDTH:
            x, y, row = 0, y + row + 8, 0
        assert y + im.height <= HEIGHT, name
        atlas.paste(im, (x, y))
        where[name] = [(x + 1) / WIDTH, (y + 1) / HEIGHT, (x + im.width - 1) / WIDTH, (y + im.height - 1) / HEIGHT, im.width / im.height]
        x += im.width + 8
        row = max(row, im.height)
    return atlas, where


make()
atlas, where = pack()
print("used", max((v[3] for v in where.values())))
atlas.save(sys.argv[1] + "/assets/textures/signs.jpg", quality=92)
json.dump(where, open(sys.argv[1] + "/tools/station/signs.json", "w"), indent=1)
