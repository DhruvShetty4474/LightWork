"""Rebuilds the station without opening Blender's window.

    blender -b --factory-startup --python tools/blender/build.py -- <repo> [piece ...]
"""
import sys
args = sys.argv[sys.argv.index("--") + 1:]
repo, only = args[0], set(args[1:]) or None
ns = {}
for name in ("kit", "station", "woods", "shop", "yard"): exec(compile(open(f"{repo}/tools/blender/{name}.py", encoding="utf8").read(), name + ".py", "exec"), ns)
ns["load_signs"](repo + "/tools/station/signs.json")
print(ns["build_station"](repo + "/assets/models/station", only, repo + "/tools/station/solids.json"))
