"""Turns a sculpted model (see sculpt.py) into one skinned mesh on a skeleton and exports it.

Every bone is a stub pointing along +Y, so its rest rotation is zero in Godot. That is what lets
one motion library (tools/motion) drive bodies of any proportions.
"""
import bpy, logging, os
import numpy as np


def smooth(t, half):
    t = np.clip(t / (2 * half) + .5, 0, 1)
    return t * t * (3 - 2 * t)


def world_verts(ob):
    co = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", co)
    m = np.array(ob.matrix_world)
    return co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]


def rig(model, folder):
    obs = {o["part"]: o for o in bpy.data.objects if o.get("model") == model and "part" in o}
    root = next(o for o in bpy.data.objects if o.get("model") == model and o.parent is None)
    old, root.location = root.location.copy(), (0, 0, 0)
    bpy.context.view_layer.update()
    verts = {p: world_verts(o) for p, o in obs.items()}
    pivot = {p: np.array(o.matrix_world.translation) for p, o in obs.items()}
    up = {p: (o.parent.get("part") if o.parent else None) for p, o in obs.items()}
    biped = "LegL" in obs
    height = max(v[:, 2].max() for v in verts.values())
    unit = height / 1.75

    bones = {"Hips": (pivot["Torso"], None)}
    chest = pivot["Torso"] + .38 * (pivot["Head"] - pivot["Torso"])
    standing = biped or "ArmL" in obs
    if standing:
        bones["Chest"] = (chest, "Hips")
    for p in obs:
        if p in ("Torso", "Eyes"):
            continue
        parent = up[p]
        if parent == "Torso":
            parent = "Chest" if standing and not p.startswith("Leg") else "Hips"
        bones[p] = (pivot[p], parent)
    feet = {}
    for n in "LR":
        shin = "Shin" + n
        if shin in obs and model != "stock_thing":
            v = verts[shin]
            low = v[v[:, 2] < v[:, 2].min() + .1 * unit]
            feet[n] = np.array([pivot[shin][0], low[:, 1].min() + .035 * unit, v[:, 2].min() + .085 * unit])
            bones["Foot" + n] = (feet[n], shin)

    # Weighs nothing: marks where the face is.
    bones["Eyes"] = (verts["Eyes"].mean(axis=0), "Head")

    # Weights: at each joint the bend is shared between both bones over a short distance.
    kids = {p: [c for c in obs if up[c] == p and c != "Eyes"] for p in obs}
    weights = {}
    for p, v in verts.items():
        bone = {"Torso": "Hips", "Eyes": "Head"}.get(p, p)
        w = {bone: np.ones(len(v))}
        if p == "Torso" and standing:
            t = smooth((v - chest)[:, 2], .1 * unit)
            w = {"Hips": 1 - t, "Chest": t}
        elif p not in ("Eyes", "Jaw", "Torso"):
            limb = p.rstrip("0123456789LR")
            end = pivot[kids[p][0]] if kids[p] and p != "Head" else v.mean(axis=0)
            along = (end - pivot[p]) / np.linalg.norm(end - pivot[p])
            half = {"Arm": .05, "Leg": .07, "Head": .035}.get(limb, .04) * unit
            t = smooth((v - pivot[p]) @ along + (half * .4 if limb in ("Arm", "Leg") else 0), half)
            w = {bone: t, bones[bone][1]: 1 - t}
            for c in kids[p]:
                if c == "Jaw" or p == "Head":
                    continue
                far = verts[c].mean(axis=0) - pivot[c]
                s = smooth((v - pivot[c]) @ (far / np.linalg.norm(far)), .04 * unit)
                w = {b: x * (1 - s) for b, x in w.items()}
                w[c] = w.get(c, 0) + s
            if limb == "Shin" and p[-1] in feet:
                s = smooth(feet[p[-1]][2] + .02 * unit - v[:, 2], .035 * unit)
                w = {b: x * (1 - s) for b, x in w.items()}
                w["Foot" + p[-1]] = s
        weights[p] = w

    for name in ("Rig", "Body"):       # leftovers of the previous model
        for o in [o for o in bpy.data.objects if o.get("rigged") == name]:
            bpy.data.objects.remove(o, do_unlink=True)
    scene = bpy.context.scene.collection.objects
    copies = []
    for p, o in obs.items():
        c = bpy.data.objects.new("copy", o.data.copy())
        c.data.transform(o.matrix_world)
        c.matrix_world.identity()
        scene.link(c)
        for b, x in weights[p].items():
            g = c.vertex_groups.new(name=b)
            for i in np.nonzero(np.broadcast_to(x, len(verts[p])) > .004)[0]:
                g.add([int(i)], float(np.broadcast_to(x, len(verts[p]))[i]), "REPLACE")
        # The resting place of each vertex, so shader grain sticks to the skin.
        uv = c.data.uv_layers.new(name="Rest")
        for loop in c.data.loops:
            q = verts[p][loop.vertex_index]
            uv.data[loop.index].uv = (q[0] + q[1] * 1.7, q[2])
        copies.append(c)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for c in copies:
        c.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]
    bpy.ops.object.join()
    body = bpy.context.view_layer.objects.active
    body.name = "Body"
    body["rigged"] = "Body"
    arm = bpy.data.objects.new("Rig", bpy.data.armatures.new("Rig"))
    arm["rigged"] = "Rig"
    scene.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    depth = lambda b: 0 if bones[b][1] is None else 1 + depth(bones[b][1])
    for b in sorted(bones, key=depth):       # parents have to exist first
        head, parent = bones[b]
        e = arm.data.edit_bones.new(b)
        e.head, e.tail, e.roll = head, head + np.array([0, .05, 0]), 0
        if parent:
            e.parent = arm.data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    body.parent = arm
    body.modifiers.new("Armature", "ARMATURE").object = arm
    root.location = old
    for o in bpy.context.selected_objects:
        o.select_set(False)
    body.select_set(True)
    arm.select_set(True)
    if not folder:
        return arm, body
    path = os.path.join(folder, model + ".glb")
    logging.getLogger("io_scene_gltf2").setLevel(logging.ERROR)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, use_active_scene=True, export_animations=False,
                              export_vertex_color="ACTIVE", export_texcoords=True, export_yup=True, export_skins=True)
    return "%s: %d bones, %d surfaces, %d verts, %d KB" % (model, len(bones), len(body.data.materials), len(body.data.vertices), os.path.getsize(path) // 1024)


def clean_up():
    for o in [o for o in bpy.data.objects if "rigged" in o]:
        bpy.data.objects.remove(o, do_unlink=True)
