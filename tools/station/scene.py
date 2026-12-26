"""Writes scenes/main/StoreMain.tscn: where everything in the station stands.

    python tools/station/scene.py <repo>

What things bump into comes from solids.json, which tools/blender/yard.py writes along with the models, so
the two always agree. Edit positions here, not in the scene.
"""
import json
import math
import sys

sys.path.insert(0, sys.argv[1] + "/tools/cars")
from shapes import CARS as CARS_BY_NAME  # noqa: E402

ROOT = sys.argv[1]
LOW = -.12  # the forecourt, a kerb below the shop
I, Y90, YM90, Y180 = [1, 0, 0, 0, 1, 0, 0, 0, 1], [0, 0, 1, 0, 1, 0, -1, 0, 0], [0, 0, -1, 0, 1, 0, 1, 0, 0], [-1, 0, 0, 0, 1, 0, 0, 0, -1]
UP_IS_FRONT = [1, 0, 0, 0, 0, 1, 0, -1, 0]  # lying on the floor, or shining straight down

f = lambda x: ("%.5f" % x).rstrip("0").rstrip(".") if abs(x) > 1e-6 else "0"
T = lambda m: "Transform3D(" + ", ".join(map(f, m)) + ")"
ext, subs, shapes, out = {}, [], {}, []


def yaw(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [c, 0, s, 0, 1, 0, -s, 0, c]


def aim(a, b):
    """Basis whose -Z points from a to b."""
    z = [p - q for p, q in zip(a, b)]; l = math.sqrt(sum(v * v for v in z)); z = [v / l for v in z]
    x = [z[2], 0, -z[0]]; l = math.hypot(x[0], x[2]); x = [v / l for v in x]
    y = [z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0]]
    return [x[0], y[0], z[0], x[1], y[1], z[1], x[2], y[2], z[2]]


def mul(a, b):
    return [sum(a[i * 3 + k] * b[k * 3 + j] for k in range(3)) for i in range(3) for j in range(3)]


def at_counter(basis, x, y, z):
    """Places something given in the counter's own space, where the clerk stands on the -x side."""
    return "transform = " + T(mul(YM90, basis) + [-z - 7.45, y, x - 5.35])


def place(basis, *pos): return "transform = " + T(list(basis) + list(pos))


def E(kind, path):
    if path not in ext: ext[path] = (kind, "e%d" % (len(ext) + 1))
    return f'ExtResource("{ext[path][1]}")'


S = lambda p: E("Script", "res://" + p)
P = lambda p: E("PackedScene", "res://" + p)
MAT = lambda n: E("Material", f"res://assets/materials/{n}.tres")
MODEL = lambda n: P(f"assets/models/station/{n}.glb")


def box(size):
    k = tuple(round(v, 4) for v in size)
    if k not in shapes:
        shapes[k] = "box%d" % (len(shapes) + 1); subs.append(f'[sub_resource type="BoxShape3D" id="{shapes[k]}"]\nsize = Vector3({", ".join(map(f, k))})\n')
    return f'SubResource("{shapes[k]}")'


def ramp(size):
    k = ("ramp", *(round(v, 4) for v in size))
    if k not in shapes:
        shapes[k] = "ramp%d" % (len(shapes) + 1); x, y, z = (v / 2 for v in size); o = size[1] * 2
        pts = [c for s in (-1, 1) for t in (-1, 1) for c in (s * x, y, t * z, s * (x + o), -y, t * (z + o))]
        subs.append(f'[sub_resource type="ConvexPolygonShape3D" id="{shapes[k]}"]\npoints = PackedVector3Array({", ".join(map(f, pts))})\n')
    return f'SubResource("{shapes[k]}")'


def node(name, kind, parent, *props, inst=None, groups=(), paths=()):
    h = f'[node name="{name}"' + (f' type="{kind}"' if kind and not inst else "") + (f' parent="{parent}"' if parent else "")
    if paths: h += " node_paths=PackedStringArray(" + ", ".join(f'"{p}"' for p in paths) + ")"
    if groups: h += " groups=[" + ", ".join(f'"{g}"' for g in groups) + "]"
    if inst: h += f" instance={inst}"
    out.append(h + "]\n" + "".join(p + "\n" for p in props if p))


def car_scene(name):
    """Writes the scene for one car: its model, and two or three boxes to bump into."""
    c = CARS_BY_NAME[name.lower()]; low = .22; belt = c.shoulder(0)
    boxes = [((0, (low + belt) / 2, 0), (c.L, belt - low, c.W))] if name != "Truck" else [((-.92, .65, 0), (3.1, .9, 1.78)), ((1.52, .8, 0), (1.62, 1.1, 1.7))]
    cab = [x / 50 - c.h for x in range(int(c.L * 50)) if c.H(x / 50 - c.h) > c.high * .9]; mid, long = (cab[0] + cab[-1]) / 2 + (1.52 if name == "Truck" else 0), cab[-1] - cab[0]
    boxes.append(((mid, (belt + c.high) / 2, 0), (long, c.high - belt, c.W * .8)))
    v = lambda t: "Vector3(%s)" % ", ".join(map(f, t)); n = "Car" + name
    text = ["[gd_scene format=3]", "", f'[ext_resource type="PackedScene" path="res://assets/models/station/car_{name.lower()}.glb" id="1"]', ""]
    for i, (_, size) in enumerate(boxes): text += [f'[sub_resource type="BoxShape3D" id="s{i}"]', f"size = {v(size)}", ""]
    text += [f'[node name="{n}" type="Node3D"]', "", '[node name="Model" parent="." instance=ExtResource("1")]', "", '[node name="Body" type="StaticBody3D" parent="."]', 'metadata/surface = &"metal"', ""]
    for i, (at, _) in enumerate(boxes): text += [f'[node name="Shape{i + 1}" type="CollisionShape3D" parent="Body"]', "transform = " + T(I + list(at)), f'shape = SubResource("s{i}")', ""]
    open(f"{ROOT}/scenes/props/{n}.tscn", "w", newline="\n").write("\n".join(text)); return n


# --- The night itself
subs.append(f'''[sub_resource type="ShaderMaterial" id="sky_mat"]
shader = {E("Shader", "res://assets/shaders/night_sky.gdshader")}
shader_parameter/clouds = {E("Texture2D", "res://assets/textures/surfaces/clouds.png")}
shader_parameter/zenith = Color(0.022, 0.03, 0.06, 1)
shader_parameter/middle = Color(0.05, 0.062, 0.09, 1)
shader_parameter/town_glow = Color(0.16, 0.15, 0.15, 1)

[sub_resource type="Sky" id="sky"]
sky_material = SubResource("sky_mat")
radiance_size = 2
process_mode = 2

[sub_resource type="Environment" id="env"]
background_mode = 2
sky = SubResource("sky")
ambient_light_source = 2
ambient_light_color = Color(0.24, 0.3, 0.38, 1)
ambient_light_energy = 0.45
reflected_light_source = 2
tonemap_mode = 4
tonemap_exposure = 1.05
ssao_radius = 0.7
ssao_intensity = 2.2
ssao_power = 1.4
glow_enabled = true
glow_intensity = 0.34
glow_strength = 0.95
glow_bloom = 0.015
glow_hdr_threshold = 1.05
fog_enabled = true
fog_light_color = Color(0.045, 0.058, 0.07, 1)
fog_light_energy = 0.8
fog_density = 0.012
fog_sky_affect = 0.15
volumetric_fog_density = 0.012
volumetric_fog_albedo = Color(0.75, 0.8, 0.9, 1)
volumetric_fog_length = 48.0
volumetric_fog_ambient_inject = 0.15
volumetric_fog_sky_affect = 0.0
''')
node("StoreMain", "Node3D", "", "script = " + S("scenes/main/StoreMain.gd"), "shifts = Array[" + S("data/schema/ShiftData.gd") + "]([" + ", ".join(E("Resource", f"res://data/shifts/{n}.tres") for n in ("easy", "normal", "hard")) + "])")
node("WorldEnvironment", "WorldEnvironment", ".", 'environment = SubResource("env")')

# --- Models, and which of them are indoors
INSIDE, OUTSIDE = ("shop_shell", "shop_furniture", "noodle_bar", "counter", "back_rooms"), ("exterior", "walkway", "forecourt", "roadside", "terrain")
title = lambda m: "".join(w.capitalize() for w in m.split("_"))
node("Models", "Node3D", ".", "script = " + S("scripts/store/RoomLayers.gd"), "shop_models = [" + ", ".join(f'NodePath("{title(m)}")' for m in INSIDE) + "]", paths=("shop_models",))
for m in INSIDE + OUTSIDE: node(title(m), None, "Models", inst=MODEL(m))

# --- Floors. The surface decides what footsteps sound like
node("Floors", "Node3D", ".")
for n, surface, x0, x1, z0, z1, top in (
    ("Shop", "tile", -10, 4.15, -8.9, 0, 0), ("ShopEast", "tile", 4.15, 5.5, -7.7, 0, 0), ("Service", "tile", -10, -3.85, -12, -8.9, 0), ("ColdStore", "metal", -3.85, .8, -12, -8.9, 0), ("Storage", "concrete", .8, 4.15, -12, -8.9, 0), ("Offices", "wood", 4.15, 10, -12, -7.7, 0),
    ("Corridor", "concrete", 5.5, 10, -7.7, -5.85, 0), ("Restroom", "tile", 5.5, 10, -5.85, 0, 0), ("DoorMat", "carpet", -7.3, -4.7, -2.65, -.1, .003), ("Forecourt", "concrete", -17.6, 17.6, 1.7, 19.4, LOW), ("Yard", "concrete", 11.3, 17.6, -14.8, 1.7, LOW),
    ("Verge", "gravel", -17.6, 11.3, -14.8, 1.7, LOW - .01), ("Land", "gravel", -90, 90, -90, 90, LOW - .035), ("Road", "concrete", -90, 90, 19.4, 26.6, LOW - .03)):
    node(n, "StaticBody3D", "Floors", place(I, (x0 + x1) / 2, top - .1, (z0 + z1) / 2), "collision_mask = 0", f'metadata/surface = &"{surface}"')
    if n == "Land": node("CollisionShape3D", "CollisionShape3D", f"Floors/{n}", place(I, 0, .1, 0), 'shape = SubResource("ground_plane")'); subs.append('[sub_resource type="WorldBoundaryShape3D" id="ground_plane"]\n'); continue
    # Small slabs: thin things sink into and shiver on very large boxes
    across, along = max(1, round((x1 - x0) / 6)), max(1, round((z1 - z0) / 6)); w, d = (x1 - x0) / across, (z1 - z0) / along
    for k in range(across * along): node(f"Slab{k + 1}", "CollisionShape3D", f"Floors/{n}", place(I, (k % across + .5) * w - (x1 - x0) / 2, 0, (k // across + .5) * d - (z1 - z0) / 2), "shape = " + box((w, .2, d)))
node("Collision", "Node3D", ".")
GROUPS = {"Building": ("", "tile"), "Fittings": ("", "wood"), "Glass": ("collision_layer = 8", "tile"), "Outside": ("", "metal"), "Paved": ("", "concrete"), "Grass": ("", "gravel")}
for g, (layer, surface) in GROUPS.items(): node(g, "StaticBody3D", "Collision", layer, "collision_mask = 0", f'metadata/surface = &"{surface}"')
for i, (g, kind, x, y, z, turn, size) in enumerate(json.load(open(ROOT + "/tools/station/solids.json"))):
    if g in GROUPS: node(f"{g}{i}", "CollisionShape3D", "Collision/" + g, place(yaw(turn), x, y, z), "shape = " + (box if kind == "box" else ramp)(size))

# --- Doors. Origin is the hinge, the panel runs along +x
node("Doors", "Node3D", ".")
wood, steel = P("scenes/interactables/Door.tscn"), P("scenes/interactables/DoorSteel.tscn")
node("FrontDoors", None, "Doors", place(I, -6, 0, -1.35), inst=P("scenes/interactables/SlidingDoors.tscn"))
for n, s, b, x, z in (("StaffDoor", wood, I, 4.25, -7.7), ("LoungeDoor", wood, I, 5.75, -7.7), ("OfficeDoor", wood, I, 7.45, -7.7), ("HallDoor", steel, YM90, 5.5, -7.3), ("RearExit", steel, YM90, 9.95, -7.3), ("ColdDoor", steel, YM90, -3.85, -10.9), ("StorageDoor", steel, YM90, 4.15, -10.9),
                      ("ToiletDoor", wood, I, 6.2, -5.85), ("Stall1", wood, YM90, 8.05, -5.65), ("Stall2", wood, YM90, 8.05, -4.15), ("AccessibleStall", wood, YM90, 7.55, -2.45)): node(n, None, "Doors", place(b, x, 0, z), inst=s, groups=("stall_doors",) if "Stall" in n else ())

# --- Shelves
node("Shelves", "Node3D", ".")
unit = S("scenes/interactables/ShelfUnit.gd")
def shelf(n, where, kind, length, depth, bays, tiers, clear, *more): node(n, "Node3D", "Shelves", where, "script = " + unit, f'shelf_type = &"{kind}"', f"length = {length}", f"depth = {depth}", f"bays = {bays}", f'tiers = PackedFloat32Array({", ".join(map(str, tiers))})', f"top_clearance = {clear}", *more)
for i, z in enumerate((-6.5, -4.4, -2.3)):
    for half, x in (("West", -1.12), ("East", 2.12)):
        for side, b, d in (("Front", I, .035), ("Back", Y180, -.035)): shelf(f"Aisle{i + 1}{half}{side}", place(b, x, 0, z + d), "dry", 3.1, .36, 2, (.237, .687, 1.137), .55)
shelf("Crisps", place(YM90, 5.385, 0, -4.4), "dry", 2.2, .3, 2, (.151, .601, 1.051, 1.501), .5, 'only_handling = &"bag"')
shelf("Sweets", at_counter(Y90, -2.83, 0, -2.15), "candy", 2.28, .21, 3, (.137, .397, .657), .22)
shelf("AutoCare", place(YM90, 5.385, 0, -2.05), "auto", 1.56, .32, 2, (.122, .622, 1.122, 1.602), .45)
shelf("IceCream", place(Y180, 2.3, 0, -.28), "frozen", 1.4, .5, 2, (.503,), .26)
for i in range(8): node(f"Fridge{i + 1}", None, "Shelves", place(I, -2.1 + i * .8, 0, -8.2), inst=P(f'scenes/interactables/{"FridgeOpenBack" if i < 4 else "Fridge"}.tscn'))

# --- Storage
node("Storage", "Node3D", ".")
racks = S("scripts/store/BoxRack.gd")
node("RackNorth", "Node3D", "Storage", place(I, 2.48, 0, -11.42), "script = " + racks, "columns = 6"); node("RackSouth", "Node3D", "Storage", place(Y180, 2.35, 0, -9.42), "script = " + racks, "columns = 5")
node("RackCold", "Node3D", "Storage", place(I, -1.3, 0, -11.42), "script = " + racks, "columns = 8", "tiers = PackedFloat32Array(0.158, 0.708, 1.258)", 'spot_group = &"cold_box_spots"')
node("Stock", "Node3D", "Storage", "script = " + S("scripts/store/StoreStock.gd"))
node("MopBucket", None, "Storage", place(I, -4.3, 0, -9.35), inst=MODEL("mop_bucket")); node("Mop", None, "Storage", place(I, -4.02, .01, -9.12), inst=P("scenes/items/Mop.tscn"))
node("BasketStack", None, "Storage", place(I, -3.5, .01, -.4), inst=P("scenes/interactables/BasketStack.tscn"))
node("Bins", "Node3D", ".")
bins = [("ShopBin", (-2.65, .39, -.35), (.38, .78, .38)), ("Skip", (15.9, .51, -8.6), (1.46, 1.26, 2.24)), ("Recycling", (-16.4, .5, 4.3), (.7, 1.2, 3.5))] + [(f"PumpBin{i + 1}", (x + 1.0, LOW + .6, z), (.46, .92, .46)) for i, (x, z) in enumerate(((-7.5, 8.2), (-7.5, 12.8), (-.5, 8.2), (-.5, 12.8)))]
for n, c, s in bins: node(n, "StaticBody3D", "Bins", place(I, *c), "collision_layer = 5", "collision_mask = 0", "script = " + S("scenes/interactables/Bin.gd")); node("CollisionShape3D", "CollisionShape3D", "Bins/" + n, "shape = " + box(s)); node("Interactable", "Node", "Bins/" + n, "script = " + S("scripts/components/Interactable.gd"), 'prompt_text = ""')

# --- Outdoors
node("Outdoors", "Node3D", ".")
for i, (x, z) in enumerate(((-7.5, 8.2), (-7.5, 12.8), (-.5, 8.2), (-.5, 12.8))): node(f"Pump{i + 1}", None, "Outdoors", place(I, x, LOW + .15, z), inst=P("scenes/props/FuelPump.tscn"))
CARS = (("Sedan", yaw(-89), 9.05, 4.75), ("Truck", yaw(93), 14.3, -3.6))  # the clerk's own, and one that nobody has come back for
for n, b, x, z in CARS: node(n, None, "Outdoors", place(b, x, LOW, z), inst=P(f"scenes/props/{car_scene(n)}.tscn"))
for n, s, b, x, z in (("PhoneBooth", "PhoneBooth", Y90, -16.2, 9.4), ("AirPump", "AirPump", YM90, 17.2, 9.4)): node(n, None, "Outdoors", place(b, x, LOW, z), inst=P(f"scenes/props/{s}.tscn"))
node("Phone", "StaticBody3D", "Outdoors", place(Y90, -16.2, LOW + 1.3, 9.4), "collision_layer = 4", "collision_mask = 0", "script = " + S("scripts/chores/Phone.gd")); node("CollisionShape3D", "CollisionShape3D", "Outdoors/Phone", "shape = " + box((.9, 1.4, .9))); node("Interactable", "Node", "Outdoors/Phone", "script = " + S("scripts/components/Interactable.gd"))
# The woods. Trails are x, z on the ground; the glades at their ends are x, z and radius
TRAILS = (((-13.5, -14), (-22, -24), (-30, -30), (-34, -34)), ((14, -14.8), (20, -26), (16, -38), (4, -46), (-12, -44), (-24, -38), (-34, -34)), ((-16.5, -.5), (-22, -1), (-30, 2), (-42, -8), (-40, -22), (-34, -34)), ((18, -1), (32, -2), (42, -12), (34, -26), (20, -26)))
GLADES = ((-34, -34, 6), (4, -46, 7), (-42, -8, 5), (42, -12, 5))
node("Forest", "Node3D", "Outdoors", "script = " + S("scenes/main/Forest.gd"), "area = Rect2(-72, -76, 144, 136)", "reachable = Rect2(-58, -62, 116, 82)", "tree_count = 1150", "min_spacing = 3.0", "visible_range = 72.0", "clearings = Array[Rect2]([Rect2(-19, -16, 38, 38), Rect2(-80, 17, 160, 12)])", "trees = Array[PackedScene]([" + ", ".join(MODEL(n) for n in ("pine_a", "pine_b", "tree_a")) + "])",
     "trails = Array[PackedVector2Array]([" + ", ".join("PackedVector2Array(" + ", ".join(f(v) for p in t for v in p) + ")" for t in TRAILS) + "])", "glades = Array[Vector3]([" + ", ".join("Vector3(%s, %s, %s)" % g for g in GLADES) + "])", "trail_material = " + MAT("field"), "trail_height = -0.115")
for n, m, x, z, turn, hits in (("Generator", "generator", -34, -35.4, 0, (((0, .62, 0), (1.6, 1.1, .8)), ((0, 1, -.62), (2.2, 2, .1)))), ("WaterPump", "water_pump", 43.2, -12, -90, (((0, .55, 0), (1.4, 1.1, .7)),)), ("TrailCam", "trail_cam", -43.4, -10.6, 25, (((0, 1.5, 0), (.36, 3, .36)),)), ("Hide", "hide", -44, -5.6, 140, (((0, 1.35, 0), (1.5, 2.7, 1.5)),)), ("FirePit", "fire_pit", 4, -46, 0, (((0, .08, 0), (1.2, .2, 1.2)),)), ("LogSeat1", "log_seat", 4, -44.2, 4, (((0, .2, 0), (1.6, .4, .4)),)), ("LogSeat2", "log_seat", 2.1, -46.6, 78, (((0, .2, 0), (1.6, .4, .4)),))):
    node(n, "StaticBody3D", "Outdoors", place(yaw(turn), x, LOW, z), "collision_mask = 0", 'metadata/surface = &"wood"'); node("Model", None, "Outdoors/" + n, inst=MODEL(m))
    for i, (at, size) in enumerate(hits): node(f"Shape{i + 1}", "CollisionShape3D", "Outdoors/" + n, place(I, *at), "shape = " + box(size))
cover = S("scripts/store/GroundCover.gd")
for n, m, count, size, regions in (("Grass", "grass_tuft", 5200, (.8, 1.5), ((-60, 27.8, 120, 3.4, LOW), (-17.5, 7, .7, 11, .03), (-11, 17, 13.8, 1.2, .03), (8.6, 17.1, 8.7, 1.1, .03), (1.4, 2.4, 1.7, 1.6, .03), (-17.4, -14.6, 7, 16, LOW), (-10, -14.6, 20, 2, LOW), (-58, -62, 116, 46, LOW), (-58, -16, 39, 34, LOW), (19, -16, 39, 34, LOW))), ("Bushes", "bush", 420, (.7, 1.3), ((-10.6, 17.2, 13, .8, .03), (8.8, 17.3, 8, .7, .03), (1.6, 2.6, 1.3, 1.2, .03), (-58, -62, 116, 45, LOW), (-58, -17, 38, 34, LOW), (20, -17, 38, 34, LOW), (-60, 28.4, 120, 2, LOW)))):
    node(n, "Node3D", "Outdoors", "script = " + cover, "model = " + MODEL(m), f"count = {count}", f"sizes = Vector2{size}", "regions = Array[AABB]([" + ", ".join(f"AABB({x}, {y}, {z}, {w}, 0, {d})" for x, z, w, d, y in regions) + "])")
node("PlayerBounds", "StaticBody3D", "Outdoors", "collision_mask = 0")
for n, x, z, s in (("West", -56, -20.5, (.4, 8, 80)), ("East", 56, -20.5, (.4, 8, 80)), ("North", 0, -60, (112, 8, .4)), ("South", 0, 18.9, (112, 8, .4))): node(n, "CollisionShape3D", "Outdoors/PlayerBounds", place(I, x, 4, z), "shape = " + box(s))
node("TurnBack", "Area3D", "Outdoors", place(I, 0, 2, -17), "collision_layer = 0", "collision_mask = 2", "script = " + S("scripts/store/PlayerBounds.gd")); node("CollisionShape3D", "CollisionShape3D", "Outdoors/TurnBack", "shape = " + box((106, 12, 80)))
node("Moon", "DirectionalLight3D", "Outdoors", place(aim((12, 17, 26), (0, 0, 0)), 0, 10, 0), "light_color = Color(0.5, 0.64, 0.86, 1)", "light_energy = 0.85", "light_angular_distance = 0.6", "shadow_enabled = true", "shadow_blur = 1.4", "directional_shadow_mode = 1", "directional_shadow_max_distance = 55.0", "directional_shadow_fade_start = 0.7")
for i, x in enumerate((9.6,)): node(f"StreetLamp{i + 1}", "SpotLight3D", "Outdoors", place(UP_IS_FRONT, x, 7.05, 20.4), "light_color = Color(1, 0.68, 0.36, 1)", "light_energy = 17.0", "light_volumetric_fog_energy = 2.5", "shadow_enabled = " + ("true" if x == 9.6 else "false"), "spot_range = 13.0", "spot_attenuation = 1.4", "spot_angle = 62.0")
node("PriceClock", "Node3D", "Outdoors", place(yaw(12), -9.4, LOW, 17.55), "script = " + S("scripts/store/StationClock.gd"))
for n, z, b in (("Front", .13, I), ("Back", -.13, Y180)): node(n, "Label3D", "Outdoors/PriceClock", place(b, 0, 2.33, z), "pixel_size = 0.0055", "double_sided = false", "modulate = Color(1.6, 0.75, 0.25, 1)", 'text = "00:00"', "font_size = 72", "outline_size = 0")

# --- Lamps. RoomLayers says which pieces each one may light
SHOP, HALL, TOILET, OFFICE, STORAGE, COLD, YARD, STAFF = 16, 32, 64, 128, 256, 512, 1024, 2048
DAY, TUBE, WARM, COOL, SOFT = (1, .96, .9), (.86, 1, .88), (1, .72, .42), (.7, .86, 1), (1, .85, .68)
LIT = ("tube", "teal_lit", "orange_lit", "signs_lit", "products_lit", "cooler_glow", "warm_lit", "led_warm")
node("Lights", "Node3D", ".", "script = " + S("scenes/main/StoreLights.gd"), "lit_materials = Array[StandardMaterial3D]([" + ", ".join(MAT(n) for n in LIT) + "])")
def omni(n, x, y, z, color, energy, reach, rooms, shadow=False, fog=0): node(n, "OmniLight3D", "Lights", place(I, x, y, z), "light_color = Color(%s, %s, %s, 1)" % color, f"light_energy = {float(energy)}", f"light_volumetric_fog_energy = {float(fog)}", "light_specular = 0.35", "shadow_enabled = true" if shadow else "", "shadow_blur = 1.6" if shadow else "", f"omni_range = {float(reach)}", "omni_attenuation = 1.2", f"light_cull_mask = {rooms + 7}")
def spot(n, x, y, z, to, color, energy, reach, angle, rooms, shadow=False, fog=1): node(n, "SpotLight3D", "Lights", place(aim((x, y, z), to) if to else UP_IS_FRONT, x, y, z), "light_color = Color(%s, %s, %s, 1)" % color, f"light_energy = {float(energy)}", f"light_volumetric_fog_energy = {float(fog)}", "light_specular = 0.6", "shadow_enabled = true" if shadow else "", "shadow_blur = 1.5" if shadow else "", f"spot_range = {float(reach)}", f"spot_angle = {float(angle)}", f"light_cull_mask = {rooms + 7}")
# Tired tubes over the aisles. The warmest light in the building is the one behind the counter
omni("ShopDoor", -5.7, 2.6, -3.2, TUBE, 1.7, 8, SHOP, True); omni("ShopCounter", -6.2, 2.4, -9.9, (1, .8, .56), 3.0, 6.5, SHOP, True); omni("AisleWest", -1.1, 2.65, -4.4, TUBE, 1.7, 7.5, SHOP, True); omni("AisleEast", 2.9, 2.65, -4.4, TUBE, .8, 7, SHOP, True); omni("Coolers", .7, 1.9, -7.4, COOL, 1.2, 5, SHOP); omni("NoodleBar", -9.0, 1.75, -3.4, WARM, .7, 4, SHOP)
omni("Cold", -1.5, 2.5, -10.3, COOL, 1.4, 6, COLD, True); omni("Storage", 2.45, 2.6, -10.4, SOFT, 1.2, 5.5, STORAGE, True); omni("Staff", 5.6, 2.6, -9.8, SOFT, 1.3, 5.5, STAFF, True); omni("Office", 8.5, 2.6, -9.8, SOFT, 1.1, 5.5, OFFICE, True); omni("Hall", 7.7, 2.55, -6.75, TUBE, .9, 5.5, HALL, True); omni("Toilet", 6.8, 2.55, -3.4, TUBE, 1.0, 5.5, TOILET, True); omni("Accessible", 8.8, 2.5, -1.5, COOL, .8, 3, TOILET); omni("Stalls", 9.0, 2.5, -4.3, COOL, .6, 3, TOILET)
for i, (x, z) in enumerate(((-3.9, 10.5), (-8.6, 8), (.8, 13))): spot(f"Canopy{i + 1}", x, 4.72, z, None, (.94, 1, .84), 8 if i == 0 else 5, 10, 62, YARD, i == 0, .9)
for i, x in enumerate((-8.6, -2.2, 2.6)): spot(f"WindowSpill{i + 1}", x, 2.5, -.2, (x, -.2, 3.4), TUBE, 2.6, 7, 58, YARD, False, .4)
spot("Entrance", -6, 2.55, .5, None, WARM, 5, 5, 60, YARD, False, 1); spot("Vending", 7.0, 2.2, .6, (7.0, 0, 3.2), COOL, 1.4, 5, 60, YARD, False, .5); omni("WallEast", 11.0, 2.35, -6.7, WARM, 2.6, 9, YARD, True, 1); omni("WallRear", -.8, 2.5, -13.0, WARM, .9, 7, YARD, False, 1); omni("WallWest", -10.8, 2.2, -8.2, WARM, 1.4, 6, YARD, False, 1); omni("PriceSign", -9.4, 3.6, 19.4, SOFT, 1.0, 7, YARD, False, 1); omni("Band", 0, 2.6, 1.9, WARM, .4, 6, YARD)
for n, c, o, s, inside in (("Shop", (-2.2, 1.5, -5), (0, .4, 0), (15.6, 3.1, 10), "true"), ("Forecourt", (0, 4, 9.6), (0, -1.8, 0), (40, 12, 22), "false")): node(f"{n}Reflections", "ReflectionProbe", ".", place(I, *c), "intensity = " + ("0.55" if inside == "true" else "0.9"), "max_distance = 40.0", f"size = Vector3{s}", f"origin_offset = Vector3{o}", "box_projection = " + inside, f"interior = {inside}", "enable_shadows = false", "cull_mask = 1048569", groups=("reflections",))
spot("CarPark", 15.9, 5.65, 2.8, (11.5, 0, 5.2), COOL, 8, 13, 58, YARD, True, .25)
for n, c in (("SteamerSteam", (-8.2, 1.62, -11.5)), ("NoodleSteam", (-9.5, 1.1, -4.2)), ("CookerSteam", (-9.55, 1.15, -6.7))): node(n, None, "Lights", place(I, *c), inst=P("scenes/props/Steam.tscn"))

subs.append('''[sub_resource type="FogMaterial" id="no_fog"]
density = -0.2

[sub_resource type="FogMaterial" id="ground_mist"]
density = 0.05
height_falloff = 1.6
edge_fade = 0.4
''')
for n, m, c, s in (("ClearAir", "no_fog", (0, 1.45, -6), (20, 3.1, 12)), ("FieldMist", "ground_mist", (0, .5, 36), (90, 3, 18)), ("YardMist", "ground_mist", (24, .5, 0), (12, 3, 34)), ("WoodsMist", "ground_mist", (0, .5, -40), (116, 3, 46)), ("WestMist", "ground_mist", (-38, .5, 0), (38, 3, 34))): node(n, "FogVolume", "Outdoors", place(I, *c), "size = Vector3" + str(s), f'material = SubResource("{m}")')

# --- Sound
node("Sound", "Node3D", ".")
for n, x0, x1, z0, z1, bus, amount in (("ShopRoom", -10, 5.5, -8.9, 0, "RoomShop", .25), ("ServiceRoom", -10, -3.85, -12, -8.9, "RoomShop", .25), ("BackRooms", -3.85, 5.5, -12, -8.9, "RoomBack", .4), ("Offices", 5.5, 10, -12, 0, "RoomBack", .4), ("StaffRoom", 4.15, 5.5, -8.9, -7.7, "RoomBack", .4)):
    node(n, "Area3D", "Sound", place(I, (x0 + x1) / 2, 1.5, (z0 + z1) / 2), "collision_mask = 0", "monitoring = false", "reverb_bus_enabled = true", f'reverb_bus_name = &"{bus}"', f"reverb_bus_amount = {amount}", groups=("indoors",)); node("CollisionShape3D", "CollisionShape3D", "Sound/" + n, "shape = " + box((x1 - x0, 3.1, z1 - z0)))
loop = S("scripts/audio/LoopSource.gd")
for n, sound, c, volume, reach, power in (("Fridges", "fridge_hum", (.7, 1.4, -8.4), -10, 9, 1), ("ColdStore", "cooler", (-1.9, 2.5, -11.3), -8, 9, 1), ("IceFreezer", "fridge_hum", (8.95, 1, .7), -14, 7, 1), ("Vending", "fridge_hum", (7, 1, .7), -15, 6, 1), ("CoffeeMachine", "coffee", (-9.6, 1.2, -9.7), -22, 4, 1), ("StreetLamp", "lamp_buzz", (9.6, 6.8, 20.3), -12, 12, 0)):
    node(n, "AudioStreamPlayer3D", "Sound", place(I, *c), f'stream = {E("AudioStream", f"res://assets/audio/loops/{sound}.ogg")}', f"volume_db = {float(volume)}", "unit_size = 2.5", f"max_distance = {float(reach)}", 'bus = &"Environment"', "script = " + loop, "needs_power = true" if power else "")

# --- Security cameras: from, looking at
node("CCTV", "Node3D", ".")
for i, (label, a, b) in enumerate((("SHOP", (-9.55, 2.72, -.4), (-4.6, .7, -5.6)), ("STORAGE", (1.0, 2.75, -9.15), (3.0, .9, -10.9)), ("PUMPS", (1.6, 2.6, .95), (-4.6, .4, 9.5)), ("BEHIND STORE", (10.4, 2.65, -12.3), (12.6, .2, -6.5)), ("AISLES", (5.2, 2.75, -6.5), (1.2, .3, -4.85)), ("HALL", (9.7, 2.75, -7.45), (6.6, .7, -6.55)), ("COLD STORE", (-3.6, 2.7, -9.2), (-1.2, .8, -10.9)), ("TRAIL", (-43.27, 1.3, -10.33), (-41.6, .7, -6)))):
    node(f"Cam{i + 1}", None, "CCTV", place(aim(a, b), *a), f"camera_index = {i + 1}", f'camera_label = "{label}"', inst=P("scenes/cctv/CCTVCamera.tscn"))
node("Monitor", None, "CCTV", at_counter(YM90, -3.18, 1, -3.05), inst=P("scenes/cctv/CCTVMonitor.tscn"))

# --- Things to read and use
node("Notes", "Node3D", ".")
note = P("scenes/interactables/RuleNote.tscn")
node("BackroomNote", None, "Notes", place(YM90, 4.085, 1.35, -9.45), inst=note); node("DoorNote", None, "Notes", place(UP_IS_FRONT, -6.3, .02, -2.95), inst=note)
node("Player", None, ".", place(yaw(168), -5.75, .05, -9.45), inst=P("scenes/player/Player.tscn"))
node("Fixtures", "Node3D", ".")
node("Drawer", None, "Fixtures", at_counter(YM90, -3.55, .78, -1.1), inst=P("scenes/interactables/CounterDrawer.tscn")); node("Bell", None, "Fixtures", at_counter(I, -3.62, 1, -.6), inst=P("scenes/interactables/CounterBell.tscn")); node("Breaker", None, "Fixtures", place(YM90, 5.44, 1.45, -5.9), inst=P("scenes/interactables/Breaker.tscn"))
node("Checkout", None, ".", at_counter(I, 0, 0, 0), inst=P("scenes/interactables/Checkout.tscn"))
node("Zones", "Node3D", ".")
for n, g, c, s, more in (("CounterZone", "counter_zone", (-6.55, 1, -10.1), (5.4, 2, 2.3), ()), ("StorageZone", "storage_zone", (2.475, 1, -10.4), (3.2, 2, 2.9), ("script = " + S("scripts/components/OccupiedZone.gd"),))):
    node(n, "Area3D", "Zones", place(I, *c), "collision_layer = 0", "collision_mask = 2", *more, groups=(g,)); node("CollisionShape3D", "CollisionShape3D", "Zones/" + n, "shape = " + box(s))

# --- Tonight's jobs. Each spot shows what needs doing while it needs doing. See scripts/chores
node("Chores", "Node3D", "."); node("ChoreList", "Node", "Chores", "script = " + S("scripts/chores/ChoreList.gd")); node("ScenarioDirector", "Node", "Chores", "script = " + S("scripts/chores/ScenarioDirector.gd"))
subs.append('''[sub_resource type="Gradient" id="smear_gradient"]
colors = PackedColorArray(0.62, 0.6, 0.5, 0.5, 0.62, 0.6, 0.5, 0)

[sub_resource type="GradientTexture2D" id="smear_texture"]
gradient = SubResource("smear_gradient")
width = 32
height = 32
fill = 1
fill_from = Vector2(0.5, 0.5)
fill_to = Vector2(0.95, 0.5)

[sub_resource type="StandardMaterial3D" id="smear_material"]
transparency = 1
cull_mode = 2
albedo_texture = SubResource("smear_texture")
roughness = 0.35

[sub_resource type="QuadMesh" id="smear"]
material = SubResource("smear_material")
size = Vector2(1, 1)
''')
chore_counts = {}
def chore(id, verb, x, y, z, size, before=(), after=(), turn=0, sound="mop", seconds=2.0, steps=1):
    """What is shown before and after is (model or "smear", dx, dy, dz, basis), or ("glow", dx, dy, dz, energy) for a small fire."""
    chore_counts[id] = chore_counts.get(id, 0) + 1; n = title(id) + str(chore_counts[id]); at = "Chores/" + n
    node(n, "StaticBody3D", "Chores", place(yaw(turn), x, y, z), "collision_layer = 0", "collision_mask = 0", "script = " + S("scripts/chores/ChoreSpot.gd"), f'chore_id = &"{id}"', f'verb = "{verb}"', f"seconds = {float(seconds)}", f"steps = {steps}", f'sound = &"{sound}"')
    node("CollisionShape3D", "CollisionShape3D", at, "shape = " + box(size)); node("Interactable", "Node", at, "script = " + S("scripts/components/Interactable.gd"), f'prompt_text = "{verb}"')
    for state, things in (("Before", before), ("After", after)):
        if things: node(state, "Node3D", at)
        for i, (m, dx, dy, dz, b) in enumerate(things):
            if m == "smear": node(f"Smear{i}", "MeshInstance3D", f"{at}/{state}", place(b, dx, dy, dz), 'mesh = SubResource("smear")', "cast_shadow = 0")
            elif m == "glow": node(f"Glow{i}", "OmniLight3D", f"{at}/{state}", place(I, dx, dy, dz), "light_color = Color(1, 0.6, 0.28, 1)", f"light_energy = {float(b)}", "light_volumetric_fog_energy = 1.5", "omni_range = 7.0", "omni_attenuation = 1.3", "distance_fade_enabled = true", "distance_fade_begin = 45.0")
            else: node(title(m) + str(i), None, f"{at}/{state}", place(b, dx, dy, dz), inst=MODEL(m))
scaled = lambda b, w, h: [b[0] * w, b[1] * h, b[2], b[3] * w, b[4] * h, b[5], b[6] * w, b[7] * h, b[8]]
FLAT = [1, 0, 0, 0, 0, 1, 0, -1, 0]
chore("dishes", "Wash up", -4.6, 1.12, -11.5, (.9, .4, .62), before=(("dirty_dishes", .05, -.17, .02, I),), after=(("clean_dishes", .05, -.17, .02, I),), sound="pour", seconds=1.6, steps=5)
for z in (-1.9, -3.6, -5.6): chore("tables", "Wipe the table", -9.48, 1.08, z, (.7, .2, .8), before=(("grime", 0, -.066, 0, Y90),), sound="squeak")
for x, y in ((-8.6, 1.45), (-1.2, 1.7), (3.6, 1.7)): chore("windows", "Clean the glass", x, y, -.1, (1.5, .9, .14), before=(("smear", 0, 0, -.02, scaled(Y180, .9, .7)),), sound="squeak", seconds=3)
for z in (-5.05, -3.55, -.95): chore("toilets", "Scrub the toilet", 9.45, .5, z, (.8, 1.0, .5), before=(("smear", -.42, -.488, .06, scaled(FLAT, .6, .5)),), sound="mop", seconds=3)
chore("mirrors", "Wipe the mirror", 5.85, 1.45, -4.2, (.4, .9, 1.9), before=(("smear", -.16, .1, -.45, scaled(Y90, .8, .6)), ("smear", -.16, .2, .4, scaled(Y90, .5, .7))), sound="squeak", steps=2)
chore("coffee", "Clean the coffee machine", -9.5, 1.2, -9.4, (.5, .56, 1.0), before=(("grime", .1, -.255, .1, Y90),), sound="pour", seconds=4)
chore("hot_food", "Top up the steamer", -8.2, 1.3, -11.55, (.68, .72, .56), sound="pour", seconds=3); chore("hot_food", "Fill the warming case", -6.0, 1.28, -11.55, (.92, .68, .56), sound="bag_rustle", seconds=3)
chore("cold_log", "Write down the temperature", -3.72, 1.45, -9.4, (.16, .36, .3), sound="key_press", seconds=2.5)
chore("magazines", "Straighten the magazines", -1.0, .55, -.42, (2.5, .75, .5), sound="page", steps=3, seconds=1.4)
chore("staff_table", "Clear the table", 6.2, .88, -9.35, (.9, .3, .62), before=(("dirty_dishes", .05, -.128, 0, yaw(35)),), sound="bag_rustle")
chore("paperwork", "Fill in the delivery sheet", 8.4, .9, -11.35, (1.1, .3, .5), sound="page", seconds=4)
for x, z in ((-7.5, 8.2), (-7.5, 12.8), (-.5, 8.2), (-.5, 12.8)): chore("pumps", "Wipe the pump down", x, 1.2, z, (1.0, 1.5, .66), before=(("smear", 0, -.35, .31, scaled(I, .7, .5)), ("smear", .1, -.3, -.31, scaled(Y180, .6, .6))), sound="squeak", seconds=2.5)
for x, z in ((-7.5, 8.2), (-7.5, 12.8), (-.5, 8.2), (-.5, 12.8)): chore("pump_bins", "Change the bag", x + 1, 1.16, z, (.5, .44, .5), before=(("rubbish_bag", 0, -.23, 0, I),), sound="bag_rustle")
for x, z in ((4.4, 9.6), (-11.4, 9.2), (6.2, 14.6), (-12.4, 14.2), (-4, 5.4)): chore("leaves", "Sweep up the leaves", x, LOW + .15, z, (1.2, .34, 1.2), before=(("leaf_pile", 0, -.145, 0, yaw(x * 40)),), sound="step_gravel")
chore("skip_run", "Throw the bags in the skip", 14.75, LOW + .3, -8.3, (.7, .6, 1.1), before=(("rubbish_bag", 0, -.3, -.28, I), ("rubbish_bag", .05, -.3, .26, yaw(70))), sound="bin", steps=2, seconds=1.2)
chore("meter", "Read the meter", 10.24, 1.3, -10.2, (.18, .76, .56), sound="key_press", seconds=2.5)
chore("generator", "Refuel the generator", -34, .62, -35.05, (1.4, 1.0, .3), sound="pour", seconds=6)
for x, z, turn in ((-15.4, -18.2, 40), (-28.2, -26.9, 220), (15.6, -21.2, 10), (15.2, -40.6, 100), (-23.4, 1.3, 90), (-42.6, -16, 0), (24.6, -3.2, 270), (39.4, -20.8, 180)): chore("lanterns", "Light the lantern", x, LOW + 1.42, z, (.7, .6, .7), before=(), after=(("lantern_flame", .34, -.05, 0, I), ("glow", .34, .1, 0, 1.6)), turn=turn, sound="flashlight", seconds=1.5); node(f"LanternPost{chore_counts['lanterns']}", None, "Outdoors", place(yaw(turn), x, LOW, z), inst=MODEL("lantern_post"))
chore("trail_cam", "Swap the memory card", -43.4, LOW + 1.4, -10.6, (.44, .4, .5), turn=25, sound="key_press", seconds=3)
chore("water_pump", "Open the valve", 43.2, LOW + 1.0, -12, (1.4, .5, .8), turn=-90, sound="squeak", seconds=5)
chore("fire_pit", "Put out the fire", 4, LOW + .3, -46, (1.2, .6, 1.2), before=(("lantern_flame", 0, -.2, 0, [3, 0, 0, 0, 4, 0, 0, 0, 3]), ("lantern_flame", .14, -.22, .08, [2, 0, 0, 0, 3, 0, 0, 0, 2]), ("glow", 0, .4, 0, 3)), sound="step_gravel", seconds=3)
for x, z in ((-25.6, -27.7), (17.4, -31), (-31.5, 2.6)): chore("litter", "Pick up the rubbish", x, LOW + .24, z, (.6, .5, .6), before=(("rubbish_bag", 0, -.24, 0, I),), sound="bag_rustle", seconds=1)

# --- Where people and other things appear, wait and wander
node("SpawnPoints", "Node3D", ".")
MARKERS = {
    "spawn_customer": ((-14.4, LOW, 15.4), (6.0, LOW, 15.4), (9.5, LOW, 9.6)), "customer_spot": ((-6.15, 0, -7.4), (-5.05, 0, -6.9), (-4.05, 0, -6.7), (-3.4, 0, -5.7)),
    "spawn_aisle": ((.5, 0, -3.35), (-1.2, 0, -5.45), (3.0, 0, -5.45), (.5, 0, -7.5), (3.9, 0, -6.6), (1.5, 0, -1.3)), "spawn_storage": ((1.9, 0, -10.4), (3.4, 0, -10.5)), "spawn_tenant": ((2.4, 0, -10.4),),
    "spawn_window": ((-2.0, 0, .75), (2.6, 0, .75)), "spawn_haunt": ((-8.3, 0, -6.9), (.5, 0, -3.35), (3.7, 0, -1.6), (-3.4, 0, -2.6), (7.9, 0, -6.7)),
    "wake_spot": ((-5.75, .05, -9.9),), "mess_spot": ((-6.6, .05, -5.2), (-3.5, .05, -4.6), (.5, .05, -5.45), (.5, .05, -3.35), (4.5, .05, -5.2), (.5, .05, -7.6), (7.6, .05, -6.7), (6.9, .05, -4.6), (-7.6, .05, -3.6)),
    "haunt_route": ((-3.4, 0, -3.0), (-6.0, 0, -4.4), (.5, 0, -3.35), (4.55, 0, -5.3), (.5, 0, -7.5), (-3.4, 0, -7.4))}
for g, spots in MARKERS.items():
    for i, c in enumerate(spots): node(f"{g}_{i + 1}", "Marker3D", "SpawnPoints", place(I, *c), groups=(g,))
for i, (b, x, z) in enumerate(((Y180, -1.0, -1.2), (YM90, 4.6, -4.4), (I, -.5, -5.5), (I, 2.0, -3.4))): node(f"browse_{i + 1}", "Marker3D", "SpawnPoints", place(b, x, 0, z), groups=("browse_spot",))
node("NavGrid", "Node3D", ".", "script = " + S("scenes/npcs/NavGrid.gd"), "area = Rect2(-17.2, -14.4, 34.6, 33)", "staff_only = Rect2(-9.3, -12, 5.5, 3.9)"); node("EncounterDirector", "Node3D", ".", "script = " + S("scripts/states/EncounterDirector.gd"))
node("Atmosphere", "Node3D", ".", "script = " + S("scripts/store/Atmosphere.gd"), 'environment = NodePath("../WorldEnvironment")', 'moon = NodePath("../Outdoors/Moon")', f'wet_materials = Array[ShaderMaterial]([{MAT("asphalt")}, {MAT("forecourt")}, {MAT("pavement")}, {MAT("grass")}])', "traffic = Array[PackedScene]([" + ", ".join(MODEL(n) for n in ("car_sedan", "car_suv", "car_van", "car_taxi", "car_truck", "car_hatch", "car_roadster")) + "])", "rain_shader = " + E("Shader", "res://assets/shaders/rain.gdshader"), paths=("environment", "moon"))
subs.append(f'[sub_resource type="ShaderMaterial" id="post_mat"]\nshader = {E("Shader", "res://assets/shaders/film.gdshader")}\n')
node("PostProcess", "CanvasLayer", "."); node("Film", "ColorRect", "PostProcess", 'material = SubResource("post_mat")', "anchor_right = 1.0", "anchor_bottom = 1.0", "mouse_filter = 2", groups=("film",))
for n in ("HUD", "BookUI", "PauseMenu"): node(n, None, ".", inst=P(f"scenes/ui/{n}.tscn"))
node("RuleConsequences", "AudioStreamPlayer", ".", "script = " + S("scripts/components/RuleConsequences.gd"), "volume_db = -4.0")
node("GraphicsQuality", "Node", ".", "script = " + S("scripts/store/GraphicsQuality.gd"), 'environment = NodePath("../WorldEnvironment")', 'moon = NodePath("../Outdoors/Moon")', paths=("environment", "moon"))
node("ShaderWarmup", "Node3D", ".", "script = " + S("scripts/store/ShaderWarmup.gd"), "shaders = Array[Shader]([" + ", ".join(E("Shader", f"res://assets/shaders/{n}.gdshader") for n in ("entity_solid", "entity_ghost", "puddle")) + "])", "skinned = " + P("assets/models/entities/customer_man.glb"))

text = "\n".join(['[gd_scene format=3 uid="uid://kkqo1bpfgof7"]\n', *(f'[ext_resource type="{t}" path="{p}" id="{i}"]' for p, (t, i) in ext.items()), "", *subs, *out])
open(ROOT + "/scenes/main/StoreMain.tscn", "w", newline="\n", encoding="utf8").write(text)
print(len(out), "nodes,", len(shapes), "shapes")
