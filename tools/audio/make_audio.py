"""Builds every voice and entity sound from recordings of real people. Nothing is synthesised speech.

    python make_audio.py <libritts folder> <freesound folder> <libritts index.json> <repo>

speakers.json lists the audiobook readers who play the customers, freesound.json the clips behind
each entity. Recordings are only trimmed, levelled, pitched and given a room.
"""
import json
import os
import re
import sys

import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt

RATE = 32000
rng = np.random.default_rng(4)


def read(path):
    x, r = sf.read(path, dtype="float32", always_2d=True)
    return resample_poly(x.mean(1), RATE, r)


def trim(x, db=-38, pad=.06):
    n = RATE // 100
    level = np.sqrt(np.convolve(x * x, np.ones(n) / n, "same"))
    on = np.nonzero(level > level.max() * 10 ** (db / 20))[0]
    a, b = max(on[0] - int(pad * RATE), 0), on[-1] + int(pad * RATE * 2)
    x = x[a:b].copy()
    f = min(int(.012 * RATE), len(x) // 4)
    x[:f] *= np.linspace(0, 1, f)
    x[-f:] *= np.linspace(1, 0, f)
    return x


def tighten(x, longest=.7):
    """Shortens the long pauses in a performance."""
    n = RATE // 50
    level = np.sqrt(np.convolve(x * x, np.ones(n) / n, "same"))
    quiet, out, start = level < level.max() * .02, [], 0
    edges = np.flatnonzero(np.diff(np.r_[0, quiet.astype(int), 0]))
    for a, b in zip(edges[::2], edges[1::2]):
        if b - a > longest * RATE:
            keep = int(longest * RATE / 2)
            out.append(x[start:a + keep])
            start = b - keep
    return np.concatenate(out + [x[start:]])


def level(x, rms=.11):
    loud = np.abs(x) > np.abs(x).max() * .1
    x = x * rms / np.sqrt((x[loud] ** 2).mean())
    return np.tanh(x * 1.1) / 1.1 * .95


def pitch(x, semitones):
    """Tape-style: lower is also slower."""
    f = 2 ** (semitones / 12)
    return np.interp(np.arange(0, len(x) - 1, f), np.arange(len(x)), x).astype(np.float32)


def band(x, lo, hi):
    return sosfilt(butter(2, [lo, hi], "bandpass", fs=RATE, output="sos"), x)


def room(x, seconds, wet, dark=3500):
    n = int(seconds * RATE)
    tail = band(rng.standard_normal(n), 120, dark) * np.exp(-6 * np.arange(n) / n)
    out = fftconvolve(np.r_[x, np.zeros(n)], tail / np.sqrt((tail ** 2).sum()))[:len(x) + n]
    return np.r_[x, np.zeros(n)] * (1 - wet * .4) + out * wet


def swell(x, seconds=.6):
    """The room arrives before the voice does."""
    return room(x[::-1], seconds, .55)[::-1]


def add(x, y, at=0, gain=1.0):
    out = np.zeros(max(len(x), at + len(y)))
    out[:len(x)] = x
    out[at:at + len(y)] += y * gain
    return out


def loop(x, seconds, fade=.8):
    """Repeats and cross-fades a texture into a seamless loop."""
    f, n = int(min(fade, len(x) / RATE / 3) * RATE), int(seconds * RATE)
    out = x
    ramp = np.sqrt(np.linspace(0, 1, f))
    while len(out) < n + f:
        out = np.r_[out[:-f], out[-f:] * ramp[::-1] + x[:f] * ramp, x[f:]]
    out = out[:n + f]
    head = out[:f] * ramp + out[n:n + f] * ramp[::-1]
    return np.r_[head, out[f:n]]


def scatter(clips, seconds, gaps, gains=(.5, 1)):
    out, t = np.zeros(int(seconds * RATE)), int(.4 * RATE)
    while True:
        c = clips[rng.integers(len(clips))] * rng.uniform(*gains)
        if t + len(c) >= len(out):
            return out
        out[t:t + len(c)] += c
        t += len(c) + int(rng.uniform(*gaps) * RATE)


def voice_pitch(x):
    """Median pitch in Hz, to tell which bodies a reader suits."""
    found = []
    for i in range(0, len(x) - 1600, 800):
        w = x[i:i + 1600] - x[i:i + 1600].mean()
        if np.sqrt((w ** 2).mean()) > .03:
            c = np.correlate(w, w, "full")[1599:]
            lag = np.argmax(c[RATE // 350:RATE // 70]) + RATE // 350
            if c[lag] > .5 * c[0]:
                found.append(RATE / lag)
    return float(np.median(found)) if found else 0


def slug(text):
    return re.sub("[^a-z0-9]+", "_", text.lower().replace("'", "")).strip("_")


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    libri, free, index, repo = sys.argv[1:]
    speakers = json.load(open(os.path.join(here, "speakers.json")))
    texts = json.load(open(index, encoding="utf8"))
    voices, sounds = os.path.join(repo, "assets/audio/voices"), os.path.join(repo, "assets/audio/entities")

    def save(path, x, rms=.11):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        sf.write(path, level(np.asarray(x, float), rms).astype(np.float32), RATE, subtype="PCM_16")

    manifest, spoken = {}, {}
    for who, parts in speakers.items():
        manifest["reader_" + who] = {}
        for kind, ids in parts.items():
            for i in ids:
                key = who + "_" + i
                x = trim(read("%s/%s.wav" % (libri, key)))
                spoken[key] = x
                name = "reader_%s/%s" % (who, slug(texts[key]))
                save("%s/%s.wav" % (voices, name), room(x, .25, .18))
                manifest["reader_" + who].setdefault(kind, []).append(name)
        print(who, "%.0f Hz" % np.median([voice_pitch(spoken[k]) for k in spoken if k.startswith(who + "_")]))

    # The Echo: other customers' sentences, cut up and stuck.
    k = lambda key, a, b: trim(spoken[key][int(a * len(spoken[key])):int(b * len(spoken[key]))], pad=.01)
    gap = np.zeros(int(.13 * RATE))
    stuck = {
        "nearly_nearly_nearly_frozen": [k("118_47824_000036_000002", 0, .38)] * 3 + [k("4441_76263_000039_000001", 0, 1)],
        "bright_red_drinks_dont_you_dont_you": [k("4214_7146_000018_000007", 0, .7), gap] + [k("4214_7146_000018_000007", .66, 1)] * 3,
        "too_tired_too_tired_good_morning": [k("5678_43302_000029_000000", 0, .5), gap] * 2 + [k("118_47824_000036_000000", 0, 1)],
        "ten_minutes_late_ten_minutes_late": [k("4195_186238_000035_000001", .4, 1), gap, k("4195_186238_000035_000001", .4, 1), k("4195_186238_000035_000001", .75, 1)],
    }
    for name, bits in stuck.items():
        save("%s/the_echo/%s.wav" % (voices, name), room(np.concatenate(bits), .3, .25))
    manifest["the_echo"] = {"greet": ["the_echo/" + n for n in stuck]}

    clip = lambda i: trim(read("%s/%s.wav" % (free, i)))
    src = json.load(open(os.path.join(here, "freesound.json")))
    shape = {   # how each entity's own recordings are treated
        "last_clerk": lambda x: room(pitch(x, -2), 1.4, .45, 2200),
        "window_woman": lambda x: swell(tighten(x), .5),
        "wet_child": lambda x: room(tighten(x), 1.6, .5),
        "long_arm": lambda x: add(pitch(x, -5), pitch(x, -8), int(.05 * RATE), .5),
        "stock_thing": lambda x: pitch(x, -4),
        "shelf_crawler": lambda x: pitch(x, 2),
        "dead_channel": lambda x: band(tighten(x), 450, 2600) * (1 - .9 * (np.interp(np.arange(len(x[:len(tighten(x))])), np.arange(0, len(x), RATE // 12), rng.random(len(np.arange(0, len(x), RATE // 12)))) > .8)),
        "the_hum": lambda x: room(pitch(x, -3), 2.0, .7, 1500), "mannequin": lambda x: x,
    }
    names = {"217735": "why_dont_we_begin", "217737": "please_im_trying_to_help_you", "217736": "tell_me_why_you_are_here", "110006": "all_i_can_see_is_the_end",
             "271633": "do_you_want_to_know_a_secret", "332846": "dont_look_behind_you", "264051": "it_always_happens_after_dark_dont_fall_asleep", "339625": "your_life_is_just_a_dream",
             "351111": "there_is_nobody_else_around_how_did_he_die", "168729": "they_dont_love_me", "207860": "where_are_you", "386543": "hopeless_case", "386546": "mystery_follows_the_fool", "386538": "whats_this_guy_up_to"}
    for who, use in src.items():
        fx = shape.get(who, lambda x: x)
        if who == "the_hum":
            count = np.concatenate([np.r_[pitch(clip(i), -3), np.zeros(int(.9 * RATE))] for i in use["lines"]])
            save("%s/the_hum/counting.wav" % voices, room(count, 2.0, .7, 1500))
            manifest[who] = {"greet": ["the_hum/counting"]}
        else:
            for i in use.get("lines", []):
                name = "%s/%s" % (who, names.get(i, "sound_" + i))
                save("%s/%s.wav" % (voices, name), fx(clip(i)))
                manifest.setdefault(who, {}).setdefault("greet", []).append(name)
        for kind in ("alert", "attack"):
            if use.get(kind):
                x = clip(use[kind][0])
                x = {"stock_thing": lambda x: pitch(x, -7), "long_arm": lambda x: pitch(x, -4), "mannequin": lambda x: x[::-1] if kind == "attack" else x}.get(who, lambda x: x)(x)
                x = x[:int((2.6 if kind == "alert" else 2.4) * RATE)]
                x[-RATE // 4:] *= np.linspace(1, 0, RATE // 4)
                if kind == "attack":     # its breath and a blow underneath the scream
                    thud = np.sin(2 * np.pi * np.cumsum(np.linspace(95, 32, RATE // 2)) / RATE) * np.exp(-np.linspace(0, 6, RATE // 2))
                    x = add(level(x, .3), thud, 0, .8)
                save("%s/%s_%s.wav" % (sounds, who, kind), room(x, .9, .3), .24 if kind == "attack" else .13)
        clips = [clip(i) for i in use.get("loop", [])]
        if clips:
            if who == "shelf_crawler":
                x = add(scatter([c[:int(.5 * RATE)] for c in clips], 9, (.02, .5)), scatter([pitch(clip(i), 3) for i in use["lines"]], 9, (.8, 2.2)), 0, .6)
            elif who == "mannequin":
                x = scatter(clips, 14, (1.5, 4))
            elif who == "stock_thing":
                x = loop(np.concatenate([np.r_[pitch(c, -5), np.zeros(RATE // 3)] for c in clips]), 11)
            elif who == "long_arm":
                x = loop(pitch(clips[0], -5), 9)
            else:
                x = loop(fx(tighten(clips[0], .9)), 11)
            save("%s/%s_loop.wav" % (sounds, who), x, .07)
    json.dump(manifest, open(os.path.join(here, "voices.json"), "w"), indent=1)
