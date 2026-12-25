# Interactive store overhaul

Working branch: `feature/randomized-entity-sessions`. Assets come from Blender (`tools/`), logic is GDScript,
tuning lives in Resources under `data/`.

## Audit: what was wrong
| # | Problem | Fix |
|---|---|---|
| 1 | Shelf, fridge and storage stock is painted-on `MultiMesh` decoration nobody can touch | Real stock per shelf slot, real bodies once picked up |
| 2 | "Serve" is one key press; customers carry nothing | Real baskets, scanning, cash and change |
| 3 | Only one customer can exist at a time | Queue |
| 4 | 600 nodes of untextured boxes and CSG; about 3,500 draw calls | Modelled, textured, merged meshes with baked shading |
| 5 | No pause, no volume or key settings; Esc leaves the night running | Pause and settings menu |
| 6 | Navigation is baked once, so a box on the floor would be walked through | Boxes block cells while they stand there |
| 7 | One footstep sound for tile, concrete and grass, and several synthesised effects | Surface footsteps and recordings |
| 8 | Any key-E press after losing restarts at once | Short delay before a restart is accepted |

## Phases and acceptance criteria
Every criterion is a check in `tests/`, run with `tests/run.sh`.

1. **Products.** 50+ products in `data/products`. Every one can be picked up, dropped, thrown, placed and used;
   each comes to rest within 4 s, above the floor, with no leftover motion.
2. **Shelves and boxes.** Taking lowers stock by one; a box refills in slot order; wrong products are refused;
   units are neither lost nor invented.
3. **Checkout.** Total equals the sum of prices, wrong change is noticed, refusing leaves the goods on the counter.
4. **Customers.** Three can queue without overlapping; nobody is stuck longer than 20 s; carts come off real shelves.
5. **Entities.** Each product power changes real stock and is written into the diary.
6. **Environment.** No visible primitive boxes for fixtures; no missing resources; every body stays reachable.
7. **Audio.** Recordings only, every one credited, one manager, separate volume for every group.
8. **Release checks.** Three full random nights without a script error, and an average frame under 8 ms at 1080p
   on the development machine (RX 6650 XT).

## Status, 26 December 2026
All eight phases are built.

### Entity models after the supplied references
Own models, made to resemble the pictures. No reference mesh or texture is used.

| Reference | Entity |
|---|---|
| Wendigo | The Reacher |
| PS1/PS2 horror creature | The Shelf Crawler |
| Monster | The Last Clerk |
| Monster eels | The Stockman |

### Found by the tests and fixed
- Taking a fresh product off a shelf, putting one down and picking up a new carton could each crash.
- The till locked up when a sale ended while goods were still sliding.
- Timed weather and power events crashed the night.
- Held products stayed solid and pushed the player.
- A freezer could start the night with no product at all.
- Thin products sank into the floor.
- Two or more shadow-casting lamps were redrawn every frame. Now only the nearest one casts shadows.

### Second pass: realism, layout, people (26 December 2026)
- New station after the supplied layout: 4 pumps, canopy, parking, 20 x 12 m building with ramyeon bar, cold store, staff
  room, office and toilets. Fictional name: Saebyeok Oil.
- Moonlight, rain and dawn, ten different cars, graphics settings with four presets and an OpenGL renderer for old PCs.
- Eleven realistic customers, a cheonyeo gwishin (`window_woman`) and a mul gwishin (`wet_child`).
- Tests: all suites and full nights on easy, normal and hard pass. 1080p on a Radeon RX 6650 XT: Low 1-3 ms, Medium
  2-7, High 4-8, Ultra 9-11 a frame. About 1 GB of video memory.

### Next
- Rebuild the four monsters, The Display Model and Dead Channel with the realistic pipeline (`tools/bodies/flesh.py`).
- Give the clerk on the cameras a store uniform.
- Some product labels still say Pineline.

### Left over
- `scenes/interactables/Fridge.gd` and `scenes/main/ShelfStock.gd` are no longer used.
- So are the first sounds in `assets/audio` (crickets, door, door_chime, door_slide, fluorescent_hum, footstep, night_wind).
