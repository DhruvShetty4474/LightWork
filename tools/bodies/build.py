"""Builds bodies in a Blender of its own, without touching the one that is open:

    blender -b --factory-startup --python tools/bodies/build.py -- <downloads> <project> <python packages> name ...

"hair" builds the strands picture. A name with _long at the end gets arms with one joint too many.
"""
import os, sys, traceback
args = sys.argv[sys.argv.index("--") + 1:]
data, project, packages, names = args[0], args[1], args[2], args[3:]
sys.path.append(packages)                    # scipy and opencv, which Blender doesn't bring
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
import numpy as np
import body, cast, ghosts, hair
from human import Library
from people import Wardrobe

cache = os.path.join(data, "layouts")
models, textures = os.path.join(project, "assets/models/entities"), os.path.join(project, "assets/textures/entities")
for folder in (models, textures, cache):
    os.makedirs(folder, exist_ok=True)
w, lib = Wardrobe(data), Library(os.path.join(data, "core/makehuman-master/makehuman/data"))
everybody = {**cast.customers(w, lib), **ghosts.ghosts(w, lib)}
for name in names:
    if name == "profile":
        continue
    try:
        if name == "hair":
            hair.picture(os.path.join(textures, "hair_h.webp"), [], w.find("eyelashes", "eyelashes02", "*.png"))
            open(os.path.join(textures, "hair_h.webp.import"), "w", newline="\n").write(body.IMPORT % ("hair_h.webp", "false", 2, "true"))
            print("hair picture")
            continue
        long_arms = name.endswith("_long")
        if "profile" in names:
            import cProfile, pstats
            q = cProfile.Profile()
            q.enable()
        who = everybody[name[:-5] if long_arms else name]
        rig, pieces, _ = who(True) if long_arms else who()
        body.assemble(name, rig, pieces, models, textures, cache, int(os.environ.get("SIZE", 2048)), ("Blink",) if who.colours and name.startswith("customer") else (), colours=who.colours, extra=getattr(who, "extra", {}))
        if "profile" in names:
            pstats.Stats(q).sort_stats("cumulative").print_stats(32)
    except Exception:
        traceback.print_exc()
        print("FAILED", name, flush=True)
