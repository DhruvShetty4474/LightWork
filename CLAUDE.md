# CLAUDE.md — Night-Shift Convenience Store Horror (Godot 4.x)

## 1. Project Overview & Concept
- **Genre:** First-person psychological & rules-horror simulator inspired by the *Dead-End Job* K-drama (debt-driven late-night gig economy, claustrophobic dread, contradictory survival rules).
- **Art Style:** Retro PS1/PSX low-poly 3D aesthetic (harsh flashlight/fluorescent lighting, dark fog, vertex jitter/dithering shaders, low-res textures).
- **Target Platform:** PC (Windows/Linux via itch.io demo first, then Steam).
- **Core Loop (12:00 AM – 6:00 AM Shift):**
  1. **Customer Service:** Rare: none to two real customers a night. Scan items at the register, bag goods, and check for forbidden/anomalous items.
  0. **Tone:** Nothing shows itself. Dread is environmental: voices from the forest, somebody busy in the next room, things slightly out of place (`ScenarioDirector`). One unseen `Pursuer` comes for the clerk a few times a night. No visible monsters walking in: `data/entity_roster.tres` keeps the old ones switched off.
  2. **To-Do List:** The heart of the night. `SessionGenerator` picks jobs from `data/chores` (dishes, cleaning, restocking, the forecourt, the woods). Each is done at a `ChoreSpot` or counted by `ChoreList`, and takes the player away from the counter, the one safe place.
  3. **CCTV & Anomalies:** Monitor multiple `SubViewport` security cameras for environmental shifts, blind-spot figures, and outside threats, then log/report them.
  4. **Contradictory Rule Notes:** Cross-reference the session's **Rule Book** (in the counter drawer) and the player's **Diary** (`Tab`) against handwritten notes left by previous clerks, some of them out of date.
  5. **Randomized Sessions:** Every night `SessionGenerator` picks a new lineup of abnormalities, ghosts, monsters and aliens, plus the rules, schedule and notes to match.

---

## 2. Tech Stack & Coding Standards
- **Engine:** Godot 4.x (Latest stable).
- **Language:** Strict **GDScript** with static typing (`var speed: float = 4.0`, `func interact(player: Node3D) -> void:`).
- **3D Assets:** Blender `.glb` / `.blend` imports with clean collision shapes (`StaticBody3D` / `CollisionShape3D`).
- **No External Addon Bloat:** Prefer native Godot 4 nodes, signals, and shaders over third-party plugins unless explicitly requested.

---

## 3. Folder & Scene Architecture
Enforce this directory layout when creating files or scaffolding the project:
```text
res://
├── assets/
│   ├── models/          # .glb low-poly props, shelves, characters
│   ├── textures/        # Low-res pixel/gritty textures & rule note images
│   ├── audio/           # SFX (door chime, scanner beep, hum) & ambience
│   └── shaders/         # PS1 vertex jitter, CRT/VHS, dithering shaders
├── scenes/
│   ├── main/            # Main shift world, graybox store layout
│   ├── player/          # First-person CharacterBody3D + RayCast3D + Flashlight
│   ├── interactables/   # Register, scanner, mop, stock boxes, rule notes
│   ├── cctv/            # SubViewport cameras & security monitor mesh
│   ├── npcs/            # Late-night customers & anomaly entities
│   └── ui/              # Rule Book & Diary (BookUI), HUD prompt, CCTV switcher, Pause/Endings
├── scripts/
│   ├── autoload/        # ShiftManager.gd, EventBus.gd, AudioManager.gd
│   ├── components/      # Reusable Interactable.gd, AnomalyTrigger.gd
│   └── states/          # Customer AI & shift timeline state machines
└── data/                # JSON or Resource (.tres) files for Rules, Notes & Shift Events
```

---

## 4. Core Architectural Rules for Claude
1. **Decouple via `EventBus` & `ShiftManager` Autoloads:**
   - Never hardcode deep node paths (`get_node("../../../../Register")`). Use `EventBus` signals (e.g., `chore_completed`, `rule_violated`, `anomaly_reported`, `hour_changed`, `note_discovered`).
   - `ShiftManager` owns the shift clock (`00:00` to `06:00`), debt/paycheck counter, rule strike counter, and active anomaly states.
2. **Unified Interaction Component:**
   - Every interactive object (mop, stock box, barcode scanner, CCTV terminal, Rule Book, rule note) must inherit from or attach a standardized `Interactable` component (`can_interact`, `prompt_text`, `interact(player)`).
3. **Data-Driven Rules & Anomalies:**
   - Store official rules, contradictory hidden notes, and timed shift events in clean Godot `Resource` (`.tres`) scripts or structured dictionaries so new shifts and endings can be added without rewriting core logic.
4. **Graybox-First Prototyping:**
   - When setting up new rooms or mechanics, use `CSGBox3D` / primitive meshes and placeholder UI labels first so mechanics are playable immediately before Blender art is imported.
5. **Godot 4 Syntax Accuracy:**
   - Always use Godot 4 syntax (`@export`, `@onready`, `CharacterBody3D`, `move_and_slide()` with no arguments, `Tween` via `create_tween()`, `SubViewport`). Never use Godot 3 syntax.

---

## 5. Immediate Setup Task
When I ask you to begin:
1. Create the folder structure above inside the project directory.
2. Generate the core autoload scripts (`EventBus.gd` and `ShiftManager.gd`) and register them in `project.godot`.
3. Create the base `Interactable.gd` component and a working `Player.tscn` + `Player.gd` (WASD movement, mouse look, headbob, flashlight toggle `F`, `RayCast3D` interaction `E`, and Diary toggle `Tab`).
4. Build a graybox `StoreMain.tscn` with a counter, 3 aisles, backroom, interactive rule note, and a working `SubViewport` CCTV monitor setup.
5. Keep explanations concise and provide exact step-by-step instructions for wiring any nodes in the Godot editor.
