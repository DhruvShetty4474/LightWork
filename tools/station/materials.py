"""Writes assets/materials/*.tres, one per material name used in the models. python materials.py <repo>"""
import os
import sys

TEX = "res://assets/textures/"
# name: (albedo r g b, options)
#   tex = tiling surface (colour, relief and roughness), skin = relief and roughness only, file = other picture
#   r = roughness (multiplies the surface's own), m = metallic, s = specular, e = emission strength, a = alpha
#   coat = clear lacquer, n = strength of the relief, ground / plant = drawn by ground.gdshader / foliage.gdshader
M = {
    # Floors, walls and ceilings
    "floor_tile": ((.9, .91, .9), dict(tex="floor_tile", r=.34, s=.5, n=.6)), "bath_floor": ((.5, .54, .55), dict(tex="floor_tile", r=.42, s=.5)), "bath_tile": ((.92, .94, .92), dict(tex="bath_tile", r=.9, s=.55)),
    "ceiling": ((.86, .87, .86), dict(tex="ceiling")), "back_ceiling": ((.55, .56, .55), dict(tex="plaster")), "wall": ((.86, .85, .81), dict(tex="plaster", r=.9)), "back_wall": ((1.25, 1.27, 1.2), dict(tex="plaster_worn", n=.7)), "bath_wall": ((.72, .76, .74), dict(tex="plaster")),
    "cold_wall": ((.78, .82, .85), dict(tex="shutter", r=.6, s=.5, m=.4)), "back_floor": ((.74, .74, .72), dict(tex="concrete", r=.7)), "brick": ((1, .94, .9), dict(tex="brick", r=.92)), "panel": ((.72, .72, .73), dict(tex="panel")),
    "kerb": ((.74, .73, .7), dict(tex="concrete")), "roof": ((.5, .5, .52), dict(tex="asphalt")), "stone": ((.2, .195, .19), dict(tex="concrete", r=.3, s=.55, n=.15)),
    # Ground that stays outdoors, drawn by ground.gdshader
    "asphalt": ((.95, .96, 1), dict(ground="asphalt", metres=3.2, cracks=.9, stains=.5, puddles=.62, relief=1.3)), "forecourt": ((1.02, .99, .94), dict(ground="concrete", metres=3.4, cracks=.35, stains=.8, puddles=.34)),
    "pavement": ((1, .98, .95), dict(ground="pavement", metres=2.4, cracks=.15, stains=.5, puddles=.18)), "grass": ((.62, .74, .5), dict(ground="grass", metres=3.0, relief=1.6)), "field": ((.7, .66, .58), dict(ground="field", metres=4.0, relief=1.6, puddles=.3)), "leaf_ground": ((.66, .66, .6), dict(ground="leaf_ground", metres=3.0, relief=1.4)),
    "paddy": ((.05, .06, .055), dict(r=.03, s=.6)),
    # Wood, board and cloth
    "wood": ((.82, .74, .64), dict(tex="oak", r=.75)), "door_wood": ((.62, .5, .4), dict(tex="oak", r=.7)), "plywood": ((.95, .92, .86), dict(tex="plywood")), "bark": ((.72, .66, .6), dict(tex="bark")), "cardboard": ((.95, .92, .86), dict(tex="cardboard", r=.95)), "bag_paper": ((.95, .84, .68), dict(tex="cardboard")),
    "leather": ((.46, .42, .39), dict(tex="leather", r=1.2)), "book_leather": ((.42, .16, .12), dict(tex="leather", r=1.3)),
    "hill": ((.035, .045, .04), dict(r=1)), "plaster_far": ((.3, .3, .28), {}),
    # Metal
    "steel": ((.56, .57, .58), dict(skin="metal", r=.42, m=.75)), "chrome": ((.8, .81, .82), dict(skin="metal", r=.16, m=.95)), "white_metal": ((.84, .85, .84), dict(skin="metal", r=.42, s=.5)), "plate": ((.66, .67, .69), dict(tex="plate", r=.8, m=.7)), "rust": ((.86, .8, .76), dict(tex="rust", r=1.3)), "green_metal": ((.72, .78, .72), dict(tex="green_metal", r=.9)), "shutter": ((.7, .7, .7), dict(tex="shutter")),
    "alloy": ((.62, .63, .65), dict(skin="metal", r=.3, m=.85, coat=1)), "steel_wheel": ((.5, .51, .52), dict(skin="metal", r=.55, m=.5)),
    "brass": ((.76, .58, .26), dict(skin="metal", r=.26, m=.9)), "coin": ((.66, .56, .36), dict(r=.3, m=.9)), "frame": ((.05, .05, .055), dict(skin="metal", r=.38, m=.5)), "fascia": ((.11, .088, .076), dict(skin="metal", r=.5, m=.35)),
    # Paint and plastic
    "trim": ((.16, .165, .17), dict(skin="metal", r=.5)), "brand": ((.085, .066, .056), dict(skin="metal", r=.5)), "orange": ((.86, .36, .05), dict(skin="metal", r=.45)), "red": ((.6, .05, .04), dict(skin="metal", r=.42)), "blue": ((.06, .16, .42), dict(skin="metal", r=.42)), "teal": ((.05, .3, .3), dict(skin="metal", r=.5)),
    "black": ((.03, .031, .034), dict(skin="metal", r=.45)), "dark_plastic": ((.1, .105, .11), dict(skin="leather", r=.9)), "rubber": ((.035, .035, .037), dict(skin="leather", r=1.6)), "rack_blue": ((.08, .17, .4), dict(skin="metal", r=.5)), "rack_orange": ((.75, .28, .04), dict(skin="metal", r=.5)), "line_paint": ((.78, .56, .06), dict(skin="metal", r=.6)), "paint": ((.7, .7, .67), dict(skin="concrete", r=1.1)), "tape": ((.66, .5, .3), dict(r=.3)),
    "paper": ((.82, .8, .74), {}), "old_paper": ((.72, .62, .42), {}), "bin_bag": ((.03, .03, .034), dict(skin="leather", r=.4)), "wet_sign": ((.85, .62, .03), dict(r=.4)),
    "porcelain": ((.88, .89, .87), dict(r=.12, s=.6)), "mirror": ((.62, .66, .67), dict(r=.03, m=1)), "bottle_green": ((.03, .18, .07), dict(r=.1, s=.6)), "bottle_brown": ((.16, .06, .02), dict(r=.1, s=.6)),
    "sausage": ((.5, .16, .08), dict(r=.3)), "pastry": ((.72, .46, .2), dict(skin="leather", r=1.2)), "bun": ((.9, .87, .8), dict(r=.6)), "dirty_water": ((.1, .09, .06), dict(r=.03, s=.6)),
    # Cars. Their bodies have materials of their own, written by tools/cars/paint.py
    "headlamp": ((.8, .83, .84), dict(r=.05, s=.7)), "tail_lamp": ((.36, .01, .01), dict(r=.08, s=.7)),
    # Money
    "bill": ((.36, .46, .34), {}), "bill_1": ((.45, .52, .42), {}), "bill_5": ((.42, .44, .58), {}), "bill_10": ((.6, .46, .32), {}),
    # Light
    "scan_glass": ((.12, .03, .03), dict(r=.05, s=.7)), "scan_beam": ((1, .1, .06), dict(e=4)), "tube": ((1, .97, .92), dict(e=3.2)), "warm_lit": ((1, .74, .42), dict(e=3.4)), "led_warm": ((1, .66, .3), dict(e=4.5)), "orange_lit": ((1, .42, .08), dict(e=2.0)), "teal_lit": ((.1, .7, .66), dict(e=1.5)), "cooler_glow": ((.82, .93, 1), dict(e=3.0)), "red_lit": ((1, .05, .03), dict(e=3)), "far_light": ((1, .72, .4), dict(e=5)),
    # See-through and pictures
    "glass": ((.7, .8, .8), dict(a=.07, r=.03, s=.6)), "frost": ((.8, .88, .92), dict(a=.3, r=.35)), "strip": ((.7, .8, .8), dict(a=.3, r=.2)),
    "signs": ((.92, .92, .92), dict(file="signs.jpg", r=.5)), "signs_lit": ((.6, .6, .6), dict(file="signs.jpg", r=.3, glow=1.5)), "products": ((1, 1, 1), dict(file="products.png", r=.4, s=.5)), "products_lit": ((1, 1, 1), dict(file="products.png", r=.4, s=.5, glow=.3)),
    "needles": ((.62, .68, .58), dict(plant="needles", sway=.02)), "leaves": ((.7, .72, .62), dict(plant="leaves", sway=.02)), "grass_blades": ((.72, .74, .62), dict(plant="grass_blades", sway=.06)),
}
GROUND = ("metres", "repeat_metres", 3), ("relief", "relief", 1), ("cracks", "cracks", 0), ("stains", "stains", .2), ("puddles", "puddles", 0)


def ground(name, color, o):
    pictures = [f'[ext_resource type="Texture2D" path="{TEX}surfaces/{o["ground"]}{k}.jpg" id="{i + 1}"]' for i, k in enumerate(("", "_n", "_r"))]
    return ['[gd_resource type="ShaderMaterial" format=3]', "", '[ext_resource type="Shader" path="res://assets/shaders/ground.gdshader" id="0"]', *pictures, "", "[resource]", f'resource_name = "{name}"', 'shader = ExtResource("0")',
            'shader_parameter/albedo_tex = ExtResource("1")', 'shader_parameter/normal_tex = ExtResource("2")', 'shader_parameter/rough_tex = ExtResource("3")', "shader_parameter/tint = Color(%s, %s, %s, 1)" % color,
            *(f"shader_parameter/{p} = {float(o.get(k, d))}" for k, p, d in GROUND), "shader_parameter/wetness = 0.0"]


def plant(name, color, o):
    return ['[gd_resource type="ShaderMaterial" format=3]', "", '[ext_resource type="Shader" path="res://assets/shaders/foliage.gdshader" id="0"]', f'[ext_resource type="Texture2D" path="{TEX}surfaces/{o["plant"]}.png" id="1"]', "", "[resource]", f'resource_name = "{name}"',
            'shader = ExtResource("0")', 'shader_parameter/albedo_tex = ExtResource("1")', "shader_parameter/tint = Color(%s, %s, %s, 1)" % color, f"shader_parameter/sway = {o['sway']}"]


def standard(name, color, o):
    r, g, b = color
    surface = o.get("tex") or o.get("skin")
    textures = ([("albedo", f"surfaces/{o['tex']}.jpg")] if "tex" in o else [("albedo", o["file"])] if "file" in o else []) + ([("normal", f"surfaces/{surface}_n.jpg"), ("roughness", f"surfaces/{surface}_r.jpg")] if surface else [])
    L = ['[gd_resource type="StandardMaterial3D" format=3]', ""]
    L += [f'[ext_resource type="Texture2D" path="{TEX}{p}" id="{k}"]' for k, p in textures] + ([""] if textures else [])
    L += ["[resource]", f'resource_name = "{name}"']
    if "a" in o: L += ["transparency = 1", "cull_mode = 2"]
    L += ["vertex_color_use_as_albedo = true", f"albedo_color = Color({r}, {g}, {b}, {o.get('a', 1)})"]
    L += [f'{k}_texture = ExtResource("{k}")' for k, _ in textures if k != "normal"]
    if surface: L += ["normal_enabled = true", 'normal_texture = ExtResource("normal")', f"normal_scale = {o.get('n', 1.0 if 'tex' in o else .35)}", "roughness_texture_channel = 0"]
    if textures: L += ["texture_filter = 5"]
    L += [f"metallic = {o.get('m', 0.0)}", f"metallic_specular = {o.get('s', .5 if o.get('m') else .35)}", f"roughness = {o.get('r', .9)}"]
    if "coat" in o: L += ["clearcoat_enabled = true", "clearcoat = 1.0", "clearcoat_roughness = 0.06"]
    if "e" in o: L += ["emission_enabled = true", f"emission = Color({r}, {g}, {b}, 1)", f"emission_energy_multiplier = {float(o['e'])}"]
    if "glow" in o: L += ["emission_enabled = true", "emission = Color(0, 0, 0, 1)", f"emission_energy_multiplier = {o['glow']}", "emission_operator = 0", 'emission_texture = ExtResource("albedo")']
    return L


def write(repo):
    out = os.path.join(repo, "assets/materials")
    os.makedirs(out, exist_ok=True)
    for name, (color, o) in M.items():
        L = (ground if "ground" in o else plant if "plant" in o else standard)(name, color, o)
        open(os.path.join(out, name + ".tres"), "w", newline="\n").write("\n".join(L) + "\n")
    print(len(M), "materials")


write(sys.argv[1])
