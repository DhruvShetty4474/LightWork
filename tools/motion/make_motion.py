"""Cuts loops out of CMU motion capture and retargets them to the entity skeleton.

    python make_motion.py <folder of .bvh files> motion.json

Then tools/motion/import_motion.gd turns motion.json into assets/models/entities/motion.res.
"""
import json
import sys

import numpy as np

from bvh import load

FPS = 30
# name: file, start, end, loop length range in seconds (None keeps the whole cut and does not loop)
CLIPS = {
    "walk": ("07_01", .1, 2.6, (.9, 1.4)), "walk_b": ("08_01", .1, 2.3, (.9, 1.4)),
    "walk_sad": ("105_13", 5, 11, (1.2, 3)), "walk_old": ("137_33", 1.5, 7.5, (1, 3)),
    "zombie": ("104_41", 3.5, 10.5, (1.5, 4.5)), "limp": ("105_16", 2.8, 6.8, (1, 2.6)),
    "mummy": ("91_05", 4.5, 10, (1.2, 4)), "creep": ("77_34", .8, 3.2, (.8, 2)),
    "scared": ("105_32", 5, 13, (1, 4)),
    "idle": ("137_28", 0, 31, (9, 16)), "idle_bus": ("40_10", 0, 5, (3, 4.6)),
    "idle_lady": ("137_23", 14, 38, (7, 14)), "idle_strong": ("137_41", 0, 43, (9, 16)),
    "idle_old": ("137_32", 0, 41, (9, 16)), "idle_drunk": ("137_15", 0, 40, (8, 16)),
    "idle_ghost": ("54_10", 12.5, 21, (4, 8)), "take": ("137_27", 5, 9.4, None),
}
# Bone: capture joint, parent, resting direction in the capture's T pose or None for as-is.
BONES = {
    "Hips": ("Hips", None), "Chest": ("Spine1", "Hips"), "Head": ("Head", "Chest"),
    "ArmL": ("LeftArm", "Chest"), "ForeL": ("LeftForeArm", "ArmL"),
    "ArmR": ("RightArm", "Chest"), "ForeR": ("RightForeArm", "ArmR"),
    "LegL": ("LeftUpLeg", "Hips"), "ShinL": ("LeftLeg", "LegL"), "FootL": ("LeftFoot", "ShinL"),
    "LegR": ("RightUpLeg", "Hips"), "ShinR": ("RightLeg", "LegR"), "FootR": ("RightFoot", "ShinR"),
}
CHILD = {"LeftArm": "LeftForeArm", "LeftForeArm": "LeftHand", "RightArm": "RightForeArm", "RightForeArm": "RightHand",
         "LeftUpLeg": "LeftLeg", "LeftLeg": "LeftFoot", "RightUpLeg": "RightLeg", "RightLeg": "RightFoot"}
# A body one hip-height tall, for finding the floor.
THIGH, SHIN, ANKLE, TOE, SPREAD = .455, .43, .1, .14, .09
TURN = np.diag([-1., 1, -1])      # captured facing +Z, Godot faces -Z


def between(a, b):
    """Shortest rotation taking direction a to direction b."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), a @ b
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


def quat(m):
    q = np.empty(m.shape[:-2] + (4,))
    for i in np.ndindex(m.shape[:-2]):
        r = m[i]
        k = np.array([[r[0, 0] - r[1, 1] - r[2, 2], 0, 0, 0], [r[0, 1] + r[1, 0], r[1, 1] - r[0, 0] - r[2, 2], 0, 0],
                      [r[0, 2] + r[2, 0], r[1, 2] + r[2, 1], r[2, 2] - r[0, 0] - r[1, 1], 0],
                      [r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1], r.trace()]]) / 3
        q[i] = np.linalg.eigh(k)[1][:, 3]
    return q


def yaw_matrix(a):
    c, s, o, z = np.cos(a), np.sin(a), np.ones_like(a), np.zeros_like(a)
    return np.stack([c, z, s, z, o, z, -s, z, c], -1).reshape(-1, 3, 3)


def ease(n):
    t = np.linspace(0, 1, n)
    return t * t * (3 - 2 * t)


def blend(a, b, w):
    b = np.where((a * b).sum(-1, keepdims=True) < 0, -b, b)
    q = a * (1 - w) + b * w
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


def make(folder, name, file, start, end, loop):
    joints, rot, pos, dt = load("%s/%s.bvh" % (folder, file))
    at = {n: i for i, n in enumerate(joints)}
    step = max(int(round(1 / FPS / dt)), 1)
    pick = np.arange(1 + int(start / dt), min(1 + int(end / dt), len(rot)), step)
    world = {}
    for bone, (joint, _) in BONES.items():
        j = at[joint]
        delta = TURN @ rot[pick, j] @ rot[0, j].T @ TURN
        if joint in CHILD:
            t_pose = TURN @ (pos[0, at[CHILD[joint]]] - pos[0, j])
            delta = delta @ between(np.array([0, -1., 0]), t_pose)
        world[bone] = delta
    forward = world["Hips"] @ np.array([0, 0, -1.])
    yaw = np.unwrap(np.arctan2(-forward[:, 0], -forward[:, 2]))
    # Entity.gd does the travelling and most of the turning; keep only the sway around it.
    width = int((1.2 if loop and loop[1] < 6 else 2.5) * FPS) | 1
    pad = np.pad(yaw, width // 2, mode="edge")
    heading = np.convolve(pad, np.ones(width) / width, "valid")
    back = yaw_matrix(-heading)
    world = {b: back @ m for b, m in world.items()}
    hips = pos[pick, 0] @ TURN
    scale = pos[0, 0, 1]
    speed = np.linalg.norm(np.diff(hips[:, [0, 2]], axis=0), axis=1).mean() * FPS / scale
    drift = np.stack([np.convolve(np.pad(hips[:, i], width // 2, mode="edge"), np.ones(width) / width, "valid") for i in (0, 2)], 1)
    off = np.stack([hips[:, 0] - drift[:, 0], np.zeros(len(hips)), hips[:, 2] - drift[:, 1]], 1)
    sway = np.einsum("nij,nj->ni", back, off) / scale
    # Whichever foot is lowest is the one standing on the floor.
    down, lows = np.array([0, -1., 0]), []
    for s, side in ((-1, "L"), (1, "R")):
        ankle = world["Hips"] @ np.array([s * SPREAD, 0, 0]) + world["Leg" + side] @ (down * THIGH) + world["Shin" + side] @ (down * SHIN)
        for sole in ([0, -ANKLE, .04], [0, -ANKLE, -TOE]):
            lows.append((ankle + world["Foot" + side] @ np.array(sole))[:, 1])
    sway[:, 1] = -np.min(lows, axis=0) - (THIGH + SHIN + ANKLE)
    local = {b: quat(m if BONES[b][1] is None else np.swapaxes(world[BONES[b][1]], 1, 2) @ m) for b, m in world.items()}
    q = np.stack([local[b] for b in BONES], 1)
    if name in ("walk", "walk_b"):       # these two march; most people swing their arms less
        for i, b in enumerate(BONES):
            if b[:3] in ("Arm", "For"):
                q[:, i] = blend(np.broadcast_to([0., 0, 0, 1], q[:, i].shape), q[:, i], .6)
    for i in range(1, len(q)):
        q[i] = np.where((q[i] * q[i - 1]).sum(-1, keepdims=True) < 0, -q[i], q[i])
    if loop:
        mix = 6 if loop[1] < 6 else 18
        best = (9e9, 0, 0)
        for a in range(0, len(q) - int(loop[0] * FPS) - mix, 1 if loop[1] < 6 else 5):
            for n in range(int(loop[0] * FPS), min(int(loop[1] * FPS), len(q) - a - mix), 1 if loop[1] < 6 else 5):
                x, y = q[a:a + mix:2], q[a + n:a + n + mix:2]
                gap = (1 - np.abs((x * y).sum(-1))).sum() + 6 * np.abs(sway[a:a + mix:2] - sway[a + n:a + n + mix:2]).sum()
                if gap < best[0]:
                    best = (gap, a, n)
        gap, a, n = best
        w = ease(mix)[:, None]
        out, move = q[a:a + n].copy(), sway[a:a + n].copy()
        # The run-up to the end of the loop dissolves into the frames that led up to its start.
        out[:mix] = blend(q[a + n:a + n + mix], out[:mix], w[:, None])
        move[:mix] = sway[a + n:a + n + mix] * (1 - w) + move[:mix] * w
        q, sway = np.concatenate([out, out[:1]]), np.concatenate([move, move[:1]])
        hop = np.linalg.norm(np.diff(hips[a:a + n, [0, 2]], axis=0), axis=1).sum() * FPS / n / scale
        travel = np.linalg.norm(hips[a + n, [0, 2]] - hips[a, [0, 2]]) * FPS / n / scale
        speed = travel if loop[1] < 6 else hop
    print("%-12s %4.1f s  speed %.2f hip heights/s  loop gap %s  hips %.2f..%.2f" % (
        name, len(q) / FPS, speed, "%.2f" % best[0] if loop else "-", sway[:, 1].min(), sway[:, 1].max()))
    return dict(loop=bool(loop), fps=FPS, speed=round(float(speed), 3), hips=np.round(sway, 4).tolist(),
                bones={b: np.round(q[:, i], 4).tolist() for i, b in enumerate(BONES)})


if __name__ == "__main__":
    json.dump({n: make(sys.argv[1], n, *c) for n, c in CLIPS.items()}, open(sys.argv[2], "w"))
