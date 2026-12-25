# Asset tools

Nothing here ships with the game (`.gdignore`). Credits the game must show are in `CREDITS.md`.

## Entity models
`blender/entities.py` describes every body, `sculpt.py` turns the descriptions into low-poly meshes and `rig.py`
joins each one into a single skinned mesh with a skeleton and exports it. `entities.blend` holds the unrigged bodies.
In Blender's Python console:

    ns = {}
    for f in ("sculpt.py", "entities.py", "rig.py"): exec(open("<repo>/tools/blender/" + f).read(), ns)
    for name, make in ns["CAST"].items():
        ns["build"](name, make()); ns["rig"](name, "<repo>/assets/models/entities")
    ns["clean_up"]()

## Movement
Real motion capture from the CMU database, as BVH files. Needs numpy.

    python tools/motion/make_motion.py <folder of .bvh files> motion.json
    godot --headless --path . --script tools/motion/import_motion.gd -- motion.json

`make_motion.py` lists the recording and time range behind every clip. An entity picks its clips in its
`EntityAppearance` (`idle_clips`, `walk_clips`).

## Sounds and voices
All recordings of real people and things; there is no speech synthesis. Needs numpy, scipy and soundfile.

    python tools/audio/make_audio.py <libritts folder> <freesound folder> <libritts index.json> .

`speakers.json` lists the audiobook readers, `voices.json` their lines, `freesound.json` the clips behind each entity.
Customers can only say what a reader really said, so a new line means finding a recording of it.
