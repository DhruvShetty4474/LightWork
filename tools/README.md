# Asset tools

Nothing here ships with the game (`.gdignore`). Credits the game must show are in `CREDITS.md`.

## People and ghosts
`bodies/` builds the eleven customers (`cast.py`) and the two Korean ghosts (`ghosts.py`) from MakeHuman's free (CC0)
data, in a Blender of its own. Download MakeHuman and the packs listed in `CREDITS.md`, unpack them side by side as
`core`, `system`, `skins01` and so on, then:

    blender -b --factory-startup --python tools/bodies/build.py -- <downloads> <repo> <python packages> hair customer_man

Python packages is a folder with numpy, scipy and opencv for Blender's Python version. A name ending in `_long` gets
arms with a joint too many; build the plain one first. `SIZE=1024` in the environment makes quick drafts.
`field.py` and `flesh.py` are the start of the same treatment for the monsters. They have not been used yet.

## The clerk (the player)
`blender/clerk.py` dresses the hooded customer's body in the uniform and gives it the clerk's face (`bodies/portrait.py`).
In Blender, with its console or Blender MCP; `"MASKED": True` adds the white mask:

    ns = {"REPO": "<repo>"}
    exec(open("<repo>/tools/blender/clerk.py", encoding="utf8").read(), ns); ns["make"]()

then `python tools/bodies/uniform.py <repo>` paints it. `clerk.glb` is what cameras see, `clerk_eyes.glb` the same without a head for first person.

## Monsters and other entities
`blender/entities.py` describes every body, `sculpt.py` turns the descriptions into low-poly meshes and `rig.py`
joins each one into a single skinned mesh with a skeleton and exports it. `entities.blend` holds the unrigged bodies.
In Blender's Python console:

    ns = {}
    for f in ("sculpt.py", "entities.py", "rig.py"): exec(open("<repo>/tools/blender/" + f).read(), ns)
    for name, make in ns["CAST"].items():
        ns["build"](name, make()); ns["rig"](name, "<repo>/assets/models/entities")
    ns["clean_up"]()

## Station
`station/scene.py` writes `StoreMain.tscn` from the layout (`python tools/station/scene.py .`), `cars/` paints and builds the cars.

`blender/kit.py` is the modelling kit and `blender/station.py` every wall, fixture and prop. In Blender:

    ns = {}
    for f in ("kit.py", "station.py"): exec(open("<repo>/tools/blender/" + f).read(), ns)
    ns["load_signs"]("<repo>/tools/station/signs.json")
    ns["build_station"]("<repo>/assets/models/station", {"counter"})      # leave the names out for all of it

Or without opening a window, everything or only the pieces named:

    blender -b --factory-startup --python tools/blender/build.py -- <repo> counter noodle_bar

`blender/shop.py` is the inside, `blender/yard.py` the outside and the land, `blender/woods.py` what stands in the woods
and the mess the chores are about. Trails, glades and chore spots are in `station/scene.py`; the chores themselves are in
`data/chores`, one file each, and a new one with `kind` SPOTS only needs its spots.

Textures and materials need Pillow: `station/surfaces.py` (photographs to tiling textures), `station/signs.py`
(signs, screens and posters) and `station/materials.py` (`assets/materials`). Each file starts with how to call it.

## Products
`products/products.py` is the list: one line per product. After changing it:

    python tools/products/labels.py .          # packaging, needs Pillow
    python tools/products/make_data.py .       # data/products/*.tres

then run `kit.py`, `products.py` and `models.py` in Blender, call `build_all("<repo>/assets/models/products/products.glb")`, import the project, and run
`extract_meshes.gd`. Prices, weights and the rest can also be edited straight in `data/products`.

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

Everything that isn't a voice is cut by `make_sounds.py`, which also writes `data/sounds/*.tres` (volume, pitch,
distance, cooldown...) and the credits:

    python tools/audio/make_sounds.py <folder of recordings> <FSD50K clip info json>...
    python tools/audio/make_credits.py

## Tests

    GODOT=<path to godot> tests/run.sh                       # everything, without a window
    GODOT=<path to godot> tests/run.sh shelves "night hard 7"   # one suite, and one whole night with seed 7
