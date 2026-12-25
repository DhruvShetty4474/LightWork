"""Writes data/products/*.tres from products.py. python make_data.py <repo>"""
import os
import sys

from products import load

USE = {"none": 0, "eat": 1, "energy": 2, "calm": 3, "battery": 4, "clean": 5, "spill": 6}
HANDLING = {"bag": "bag", "loaf": "bag", "can": "can", "slimcan": "can", "tin": "can", "bottle": "bottle", "widebottle": "bottle", "pump": "bottle", "spray": "bottle",
            "jug": "jug", "bigjug": "jug", "carton": "jug", "lighter": "small", "bar": "small", "card": "small", "tree": "small", "torch": "small"}
ROUND = {"can", "slimcan", "bottle", "widebottle", "cup", "tub", "roll", "torch", "cupstack", "umbrella"}
STACK = {"can", "box", "tub", "tin", "cup"}

out = os.path.join(sys.argv[1], "data/products"); os.makedirs(out, exist_ok=True)
for p in load():
    w, h, d = p["size"]
    many = {"clean": 4, "eat": 1, "calm": 4 if p["shelf"] == "auto" else 1}.get(p["use"], 1)
    lines = ['[gd_resource type="Resource" script_class="ProductData" format=3]', "",
             '[ext_resource type="Script" path="res://data/schema/ProductData.gd" id="1"]',
             f'[ext_resource type="ArrayMesh" path="res://assets/models/products/{p["id"]}.res" id="2"]', "", "[resource]", 'script = ExtResource("1")',
             f'id = &"{p["id"]}"', f'display_name = "{p["name"]}"', f'brand = "{p["brand"]}"', f'category = &"{p["category"]}"', f'description = "{p["blurb"]}"', f'price = {p["price"]}',
             'mesh = ExtResource("2")', f"size = Vector3({w}, {h}, {d})", f'label_cell = {p["cell"]}', f'is_round = {"true" if p["shape"] in ROUND else "false"}', f'weight = {p["weight"]}', f'handling = &"{HANDLING.get(p["shape"], "box")}"',
             f'is_fragile = {"true" if p["fragile"] else "false"}', f'shelf_type = &"{p["shelf"]}"', f'is_stackable = {"true" if p["shape"] in STACK and h < .15 else "false"}', f'box_quantity = {p["box"]}',
             f'use = {USE[p["use"]]}', f"uses = {many}", f'buy_weight = {p["weight_buy"]}']
    open(os.path.join(out, p["id"] + ".tres"), "w", newline="\n").write("\n".join(lines) + "\n")
print(len(load()), "products")
