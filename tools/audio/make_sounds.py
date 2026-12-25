"""Cuts Freesound recordings into the game's sound effects, and writes data/sounds, the credits
file and the credits shown in the menu.

    python tools/audio/make_sounds.py <folder with recordings> [<FSD50K clip info json>...]

The folder holds <freesound id>.wav for every id below, from the FSD50K dataset. Without the clip
info the sounds are rebuilt but the credits are left alone.
Needs numpy, scipy and soundfile. Nothing here is synthesised: only cut, filtered, pitched and levelled.
"""
import json, os, re, sys
from datetime import date
from math import gcd
import numpy as np
import soundfile as sf
from scipy.signal import butter, resample_poly, sosfilt

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))
RATE = 32000
# Every sound: recordings, then how to cut them, then how to play them.
#   n        separate hits to cut out of each recording, loudest first. 0 keeps it whole
#   len      longest it may last, in seconds
#   low/high filter limits in Hz; tune = playback speed; loop = seconds of crossfaded loop
STEP = dict(n=5, len=.34, max_instances=6, priority=3, max_distance=16.0, unit_size=2.0, pitch_variation=.07)
DROP = dict(n=1, len=.7, max_distance=15.0, priority=4)
PICK = dict(n=1, len=.45, volume=-9.0, max_distance=8.0, priority=3)
LOOP = dict(loop=9, bus="Environment")
SOUNDS = {
    "step_tile": dict(STEP, src=[371015, 118985], volume=-3.0), "step_concrete": dict(STEP, src=[272380, 219673], volume=-3.0),
    "step_metal": dict(STEP, src=[422687, 50724], volume=-3.0), "step_gravel": dict(STEP, src=[422758, 422747], volume=-2.0),
    "step_wet": dict(STEP, src=[48248, 173596], volume=-2.0), "step_carpet": dict(STEP, src=[371017, 234855], volume=-3.0),
    "step_wood": dict(STEP, src=[388504, 388509], volume=-3.0),
    "drop_bag": dict(DROP, src=[13850, 199931, 13842], volume=-5.0), "pick_bag": dict(PICK, src=[218836, 13846]), "place_bag": dict(PICK, src=[13842, 199931]),
    "drop_box": dict(DROP, src=[396428, 398894, 164585]), "pick_box": dict(PICK, src=[398894, 13848]), "place_box": dict(PICK, src=[164585, 396428]),
    "drop_can": dict(DROP, src=[250194, 119460, 322430]), "pick_can": dict(PICK, src=[119462]), "place_can": dict(PICK, src=[322429, 13854]),
    "drop_bottle": dict(DROP, src=[401620, 346696, 346699]), "pick_bottle": dict(PICK, src=[346697, 346701]), "place_bottle": dict(PICK, src=[346698, 341068]),
    "drop_jug": dict(DROP, src=[91040, 13856, 109398]), "pick_jug": dict(PICK, src=[13856]), "place_jug": dict(PICK, src=[91040]),
    "drop_small": dict(DROP, src=[398515, 323725, 398509]), "pick_small": dict(PICK, src=[398507, 398513]), "place_small": dict(PICK, src=[323725]),
    "drop_carton": dict(DROP, src=[149899, 345440, 412191], len=1.0, volume=1.0, max_distance=22.0), "pick_carton": dict(PICK, src=[412191, 13848], len=.6, volume=-5.0),
    "place_carton": dict(PICK, src=[164585, 412191], len=.6, volume=-3.0),
    "box_open": dict(src=[234222, 367079], len=1.1, volume=-6.0, max_distance=12.0), "box_close": dict(src=[13848, 13844], len=.8, volume=-8.0, max_distance=12.0),
    "drink": dict(src=[271456], len=1.6, volume=-6.0, max_distance=9.0), "eat": dict(src=[275015, 169188, 428938], len=1.5, volume=-7.0, max_distance=9.0),
    "battery": dict(src=[94131], len=.8, volume=-8.0), "pour": dict(src=[413280, 238418], len=1.8, volume=-5.0),
    "glass_break": dict(src=[379015, 401619, 406112], len=1.8, volume=2.0, max_distance=26.0, priority=7),
    "mop": dict(src=[13849, 14186], len=.7, volume=-8.0, max_instances=2), "bin": dict(src=[91041, 141133], len=1.2, volume=-3.0),
    "throw": dict(src=[393943, 398608], n=1, len=.5, volume=-8.0), "flashlight": dict(src=[366897], n=3, len=.16, volume=-8.0, bus="UI"),
    "beep": dict(src=[266753], n=1, len=.16, tune=1.12, volume=-13.0, pitch_variation=0.0, volume_variation=0.0), "beep_ok": dict(src=[258193], len=.6, volume=-15.0, pitch_variation=0.0),
    "beep_error": dict(src=[22410], len=.45, tune=.8, volume=-17.0, pitch_variation=0.0), "bag_rustle": dict(src=[13843, 13845, 211246], len=.7, volume=-8.0),
    "bill": dict(src=[187273, 13848], n=1, len=.4, volume=-9.0), "coin": dict(src=[417430, 174629, 97373], n=2, len=.6, volume=-9.0),
    "key_press": dict(src=[202909], n=4, len=.14, volume=-8.0), "receipt": dict(src=[166246, 166240], len=1.0, volume=-13.0),
    "till_open": dict(src=[245782, 218847], n=1, len=.7, volume=-4.0), "till_close": dict(src=[237936], n=1, len=.6, volume=-3.0),
    "door_open": dict(src=[232763, 263076], len=1.0, volume=-3.0, max_distance=24.0, priority=6), "door_close": dict(src=[413272, 416883, 394909], n=1, len=1.0, volume=0.0, max_distance=26.0, priority=6),
    "door_metal_open": dict(src=[339184, 322859], len=1.2, volume=-6.0, max_distance=26.0, priority=6), "door_metal_close": dict(src=[322862, 322859], n=1, len=1.2, volume=1.0, max_distance=30.0, priority=6),
    "fridge_open": dict(src=[427089, 209533], len=.8, volume=-5.0), "fridge_close": dict(src=[426363, 11582], n=1, len=.8, volume=-3.0),
    "door_slide": dict(src=[369500, 368084], len=1.5, volume=-7.0, max_distance=22.0), "chime": dict(src=[399092, 361564], len=2.4, volume=-10.0, max_distance=28.0, pitch_variation=0.0, priority=7, max_instances=1),
    "drawer_open": dict(src=[245782, 218847], len=.7, volume=-5.0), "drawer_close": dict(src=[237936, 426371], n=1, len=.7, volume=-4.0),
    "bell": dict(src=[149270, 149268], n=1, len=2.2, volume=0.0, max_distance=40.0, pitch_variation=.01, priority=8), "breaker": dict(src=[171252, 117556], n=1, len=.7, volume=1.0, max_distance=26.0, priority=8),
    "monitor": dict(src=[202909, 414763], n=2, len=.12, volume=-9.0), "page": dict(src=[211246, 13848], len=.6, volume=-9.0, bus="UI"), "book_open": dict(src=[13844, 211246], len=.8, volume=-8.0, bus="UI"),
    "menu_open": dict(src=[414763], len=.12, volume=-12.0, bus="UI"), "menu_close": dict(src=[414763], len=.12, tune=.85, volume=-12.0, bus="UI"),
    "light_buzz": dict(src=[341609, 341612], len=2.0, volume=-14.0, max_distance=22.0), "power_down": dict(src=[320474], len=2.6, volume=-6.0, bus="Horror", priority=9),
    "power_up": dict(src=[433998, 352805], len=2.0, volume=-8.0, bus="Environment"), "knock": dict(src=[413270, 180147, 426372, 394162], len=2.2, volume=3.0, max_distance=36.0, bus="Horror", priority=8, is_occluded=False),
    "distant_cry": dict(src=[398734, 399184, 398430, 369589], len=5.0, high=2200, volume=2.0, max_distance=90.0, unit_size=14.0, bus="Horror", is_occluded=False),
    "violation": dict(src=[324410, 186555], len=2.6, tune=.6, volume=-8.0, bus="Horror", priority=9, max_instances=1), "thunder": dict(src=[127862, 319122, 193170, 253953], len=9.0, volume=-1.0, bus="Environment", priority=7),
    "car_pass": dict(src=[429176, 209767, 223476], len=9.0, volume=4.0, max_distance=60.0, unit_size=9.0, bus="Environment"), "squeak": dict(src=[323559, 323564, 323558], len=1.6, volume=-4.0, max_distance=22.0, bus="Entities"),
    "rattle": dict(src=[94987, 341068, 396428], len=1.6, volume=-2.0, max_distance=24.0, bus="Entities"), "squelch": dict(src=[178021, 360942, 361030, 371564], len=1.0, volume=-3.0, max_distance=18.0, bus="Entities"),
    "crickets": dict(LOOP, src=[129678], volume=-20.0), "wind": dict(LOOP, src=[208849], volume=-19.0, loop=14), "rain": dict(LOOP, src=[323427], volume=-15.0, loop=12),
    "rain_roof": dict(LOOP, src=[420469], volume=-17.0, high=3500, loop=12), "store_hum": dict(LOOP, src=[352807], volume=-31.0, high=1800),
    "dread": dict(LOOP, src=[272165, 398820], tune=.5, high=500, volume=-15.0, bus="Horror", loop=16, fade_in_seconds=6.0, fade_out_seconds=8.0),
    "heartbeat": dict(LOOP, src=[238929], high=400, volume=-9.0, bus="Horror", loop=6, fade_in_seconds=2.5, fade_out_seconds=4.0),
}
# Loops the scene places by hand: assets/audio/loops
PLACED = {"fridge_hum": dict(src=[413566]), "cooler": dict(src=[219489]), "coffee": dict(src=[200979]), "lamp_buzz": dict(src=[434344])}
PLAY_KEYS = ("max_instances", "priority", "max_distance", "unit_size", "pitch_variation", "volume_variation", "is_occluded", "fade_in_seconds", "fade_out_seconds", "cooldown")


def read(folder, clip, spec):
    x, rate = sf.read(os.path.join(folder, f"{clip}.wav"), always_2d=True)
    x = x.mean(1); tune = spec.get("tune", 1)
    a, b = int(RATE), int(rate * tune); g = gcd(a, b)
    x = resample_poly(x, a // g, b // g) if a != b else x
    x = sosfilt(butter(2, spec.get("low", 35), "high", fs=RATE, output="sos"), x)
    if "high" in spec: x = sosfilt(butter(3, spec["high"], "low", fs=RATE, output="sos"), x)
    return x


def envelope(x, ms=8):
    k = max(int(RATE * ms / 1000), 1)
    return np.sqrt(np.convolve(x * x, np.ones(k) / k, "same") + 1e-12)


def level(x, target=-19, peak=.89):
    """Same loudness over the loud part, without clipping."""
    e = envelope(x, 30); loud = np.sqrt(np.mean(np.sort(e)[-max(len(e) // 4, 1):] ** 2))
    return x * min(10 ** (target / 20) / max(loud, 1e-6), peak / max(np.abs(x).max(), 1e-6))


def edges(x, start=.003, end=.05):
    a, b = int(RATE * start), min(int(RATE * end), len(x) // 2); x = x.copy()
    x[:a] *= np.linspace(0, 1, a); x[-b:] *= np.linspace(1, 0, b) ** 1.5
    return x


def hits(x, count, longest):
    """The clearest separate sounds in a recording."""
    e = envelope(x); floor = np.percentile(e, 20); out = []; used = np.zeros(len(x), bool); order = e.copy()
    span = int(longest * RATE); lead = int(.012 * RATE)
    while len(out) < count:
        peak = int(np.argmax(order))
        if order[peak] <= max(floor * 2, e.max() * .12): break
        begin = peak
        while begin > 0 and peak - begin < int(.09 * RATE) and e[begin] > max(e[peak] * .06, floor * 1.3): begin -= 1
        begin = max(begin - lead, 0); piece = x[begin:begin + span]
        order[max(begin - int(.12 * RATE), 0):begin + span] = 0
        if len(piece) < span * .4 or used[begin:begin + span].mean() > .25: continue
        used[begin:begin + span] = True; out.append(tail(piece))
    return out or [whole(x, longest)]


def tail(x):
    e = envelope(x, 20); keep = np.nonzero(e > e.max() * .02)[0]
    return x[:min(keep[-1] + int(.04 * RATE), len(x))]


def whole(x, longest):
    e = envelope(x, 15); keep = np.nonzero(e > e.max() * .06)[0]
    start = max(keep[0] - int(.015 * RATE), 0)
    return tail(x[start:start + int(longest * RATE)])


def seamless(x, seconds, fade=1.5):
    """The steadiest stretch, with its end faded into its beginning."""
    n, f = int(seconds * RATE), int(fade * RATE)
    if len(x) < n + f: n = max(int((len(x) - 200) / 1.25), RATE); f = min(int(n * .25), len(x) - n)
    e = envelope(x, 100); steps = range(0, max(len(x) - n - f, 1), RATE // 4)
    at = min(steps, key=lambda s: np.std(np.log(e[s:s + n + f:400] + 1e-6)))
    y = x[at:at + n + f].copy(); ramp = np.linspace(0, 1, f)
    y[:f] = y[:f] * np.sqrt(ramp) + y[n:n + f] * np.sqrt(1 - ramp)
    return y[:n]


def write(path, x):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if path.endswith(".ogg"):
        with sf.SoundFile(path, "w", RATE, 1, format="OGG", subtype="VORBIS") as f:
            for i in range(0, len(x), 8192): f.write(x[i:i + 8192])
    else: sf.write(path, x, RATE, subtype="PCM_16")


def number(v): return ("true" if v else "false") if isinstance(v, bool) else str(v)


def resource(name, spec, files):
    ext = "".join(f'[ext_resource type="AudioStream" path="{p}" id="s{i}"]\n' for i, p in enumerate(files))
    body = [f'id = &"{name}"', "streams = Array[AudioStream]([%s])" % ", ".join(f'ExtResource("s{i}")' for i in range(len(files))),
            f'bus = &"{spec.get("bus", "SFX")}"', f'volume_db = {float(spec.get("volume", 0))}']
    body += [f"{k} = {number(spec[k])}" for k in PLAY_KEYS if k in spec] + (["is_loop = true"] if "loop" in spec else [])
    return ('[gd_resource type="Resource" script_class="SoundData" format=3]\n\n[ext_resource type="Script" path="res://data/schema/SoundData.gd" id="data"]\n'
            + ext + '\n[resource]\nscript = ExtResource("data")\n' + "\n".join(body) + "\n")


def credits(infos, used):
    clips = {}
    for path in infos: clips.update(json.load(open(path, encoding="utf8")))
    rows = []
    for clip in sorted(used):
        c = clips[str(clip)]; by = "by/" in c["license"]
        title = c["title"].replace("|", "/")
        rows.append((title, c["uploader"], f"https://freesound.org/s/{clip}/", ("CC BY " + (re.search(r"by/([\d.]+)", c["license"]) or [0, "3.0"])[1]) if by else "CC0 1.0", "Yes", "Yes: name the creator" if by else "None", ", ".join(sorted(used[clip]))))
    return rows


def main():
    folder, infos = sys.argv[1], sys.argv[2:]; used = {}
    for name, spec in SOUNDS.items():
        files = []; loop = "loop" in spec
        if loop:
            parts = [read(folder, c, spec) for c in spec["src"]]; made = [seamless(p, spec["loop"]) for p in parts]
            n = min(map(len, made)); made = [level(sum(level(m[:n]) for m in made), -21)]
        else:
            made = []
            for c in spec["src"]:
                x = read(folder, c, spec)
                made += [level(edges(p)) for p in (hits(x, spec["n"], spec["len"]) if spec.get("n") else [whole(x, spec["len"])])]
        for i, x in enumerate(made):
            local = f"assets/audio/loops/{name}.ogg" if loop else f"assets/audio/sfx/{name}_{i + 1}.wav"
            write(os.path.join(ROOT, local), x); files.append("res://" + local)
        for c in spec["src"]: used.setdefault(c, set()).add(f"assets/audio/{'loops' if loop else 'sfx'}/{name}*")
        with open(os.path.join(ROOT, f"data/sounds/{name}.tres"), "w", encoding="utf8", newline="\n") as f: f.write(resource(name, spec, files))
        print(f"{name:18}", len(made), [round(len(x) / RATE, 2) for x in made])
    for name, spec in PLACED.items():
        write(os.path.join(ROOT, f"assets/audio/loops/{name}.ogg"), level(seamless(read(folder, spec["src"][0], spec), 8), -21))
        used.setdefault(spec["src"][0], set()).add(f"assets/audio/loops/{name}*")
    if infos:
        with open(os.path.join(ROOT, "tools/audio/sound_credits.json"), "w", encoding="utf8") as f: json.dump({"date": str(date.today()), "rows": credits(infos, used)}, f, indent=1, ensure_ascii=False)


if __name__ == "__main__": main()
