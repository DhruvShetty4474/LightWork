"""Writes one skinned mesh as a .glb. Authoring space (x right, y forward, z up) becomes glTF's."""
import json, struct
import numpy as np

swing = lambda v: np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1)


def write(path, bones, surfaces, shapes=()):
    """bones: [(name, parent name or None, position)]. surfaces: dicts with name, v, n, t, uv, c, w, f and shapes."""
    blob, views, accessors = bytearray(), [], []

    def put(a, kind, target=None, normalized=False, bounds=False):
        a = np.ascontiguousarray(a)
        while len(blob) % 4:
            blob.append(0)
        view = dict(buffer=0, byteOffset=len(blob), byteLength=a.nbytes)
        if target:
            view["target"] = target
        blob.extend(a.tobytes())
        views.append(view)
        code = {"float32": 5126, "uint32": 5125, "uint16": 5123, "uint8": 5121}[str(a.dtype)]
        acc = dict(bufferView=len(views) - 1, componentType=code, count=len(a), type=kind)
        if normalized:
            acc["normalized"] = True
        if bounds:
            acc["min"], acc["max"] = a.min(0).tolist(), a.max(0).tolist()
        accessors.append(acc)
        return len(accessors) - 1

    prims, mats = [], []
    for s in surfaces:
        top = np.argsort(-s["w"], 1)[:, :4]
        share = np.take_along_axis(s["w"], top, 1)
        share /= np.maximum(share.sum(1, keepdims=True), 1e-9)
        top = np.where(share > 0, top, 0)
        t = np.concatenate([swing(s["t"][:, :3]), s["t"][:, 3:]], 1)
        att = dict(POSITION=put(swing(s["v"]).astype(np.float32), "VEC3", 34962, bounds=True), NORMAL=put(swing(s["n"]).astype(np.float32), "VEC3", 34962),
                   TANGENT=put(t.astype(np.float32), "VEC4", 34962), TEXCOORD_0=put(np.stack([s["uv"][:, 0], 1 - s["uv"][:, 1]], 1).astype(np.float32), "VEC2", 34962),
                   COLOR_0=put((np.clip(s["c"], 0, 1) * 255 + .5).astype(np.uint8), "VEC4", 34962, True),
                   JOINTS_0=put(top.astype(np.uint8), "VEC4", 34962), WEIGHTS_0=put(share.astype(np.float32), "VEC4", 34962))
        p = dict(attributes=att, indices=put(s["f"].reshape(-1).astype(np.uint32), "SCALAR", 34963), material=len(mats))
        if shapes:
            p["targets"] = [dict(POSITION=put(swing(s["shapes"][k]).astype(np.float32), "VEC3", 34962, bounds=True)) for k in shapes]
        prims.append(p)
        mats.append(dict(name=s["name"], doubleSided=s["name"] != "body", pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.7)))
    names = [b[0] for b in bones]
    at = {b[0]: np.array(b[2], float) for b in bones}
    nodes = [dict(name="Rig", children=[1 + names.index(b[0]) for b in bones if b[1] is None] + [1 + len(bones)])]
    # As Blender exports them: the first bone turns from our axes to glTF's, and the others live in ours.
    inverse = np.tile(np.eye(4, dtype=np.float32), (len(bones), 1, 1))
    inverse[:, :3, :3] = [[1, 0, 0], [0, 0, -1], [0, 1, 0]]
    for i, (name, parent, pos) in enumerate(bones):
        here = np.array(pos, float)
        node = dict(name=name, translation=(here - at[parent]).tolist() if parent else swing(here).tolist())
        if not parent:
            node["rotation"] = [-.70710678, 0, 0, .70710678]
        kids = [1 + names.index(b[0]) for b in bones if b[1] == name]
        if kids:
            node["children"] = kids
        nodes.append(node)
        inverse[i, :3, 3] = -here
    mesh = dict(name="Body", primitives=prims)
    if shapes:
        mesh["weights"] = [0.0] * len(shapes)
        mesh["extras"] = dict(targetNames=list(shapes))
    nodes.append(dict(name="Body", mesh=0, skin=0))
    skin = dict(name="Rig", joints=[1 + i for i in range(len(bones))], inverseBindMatrices=put(np.swapaxes(inverse, 1, 2), "MAT4"), skeleton=1 + [b[1] for b in bones].index(None))
    while len(blob) % 4:
        blob.append(0)
    doc = dict(asset=dict(version="2.0", generator="LightWork bodies"), scene=0, scenes=[dict(nodes=[0])], nodes=nodes, meshes=[mesh], skins=[skin], materials=mats,
               accessors=accessors, bufferViews=views, buffers=[dict(byteLength=len(blob))])
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(text) + 8 + len(blob)))
        f.write(struct.pack("<II", len(text), 0x4E4F534A) + text)
        f.write(struct.pack("<II", len(blob), 0x004E4942) + blob)
