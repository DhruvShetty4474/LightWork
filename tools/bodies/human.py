"""Real human anatomy to build on: MakeHuman's public domain (CC0) body, its shape targets and its clothes.

Metres, x right, y forward, z up. The figure stands on the floor facing +y, like everything in tools/blender.
See tools/README.md for where the data comes from; it is too big to keep here.
"""
import itertools, json, math, os, re
import numpy as np

AXES = np.array([[-1., 0, 0], [0, 0, 1], [0, 1, 0]])      # MakeHuman's x, y, z in ours, times ten
FACE = r"(\d+)/(\d+)?"


def turn(x=0, y=0, z=0):
    """Degrees about our own axes, x first."""
    a, b, c = (math.radians(v) for v in (x, y, z))
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Z @ Y @ X


def about(axis, degrees):
    a = np.array(axis, float)
    a /= np.linalg.norm(a)
    t = math.radians(degrees)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * k + (1 - math.cos(t)) * k @ k


def read_obj(path):
    v, vt, f, ft, group, now = [], [], [], [], [], ""
    for line in open(path, encoding="utf8", errors="ignore"):
        if line.startswith("v "):
            v.append([float(a) for a in line.split()[1:4]])
        elif line.startswith("vt "):
            vt.append([float(a) for a in line.split()[1:3]])
        elif line.startswith("g "):
            now = line[2:].strip()
        elif line.startswith("f "):
            c = [p.split("/") for p in line.split()[1:]]
            c = c + c[-1:] if len(c) == 3 else c[:4]
            f.append([int(p[0]) - 1 for p in c])
            ft.append([int(p[1]) - 1 if len(p) > 1 and p[1] else 0 for p in c])
            group.append(now)
    return np.array(v), np.array(vt) if vt else np.zeros((1, 2)), np.array(f), np.array(ft), np.array(group)


class Library:
    """The data on disk, read once."""

    def __init__(self, data):
        self.data = data
        cache = os.path.join(data, "base_cache.npz")
        if not os.path.exists(cache):
            v, vt, f, ft, g = read_obj(os.path.join(data, "3dobjs/base.obj"))
            np.savez(cache, v=v, vt=vt, f=f, ft=ft, g=g)
        z = np.load(cache)
        self.v, self.vt, self.f, self.ft, self.g = (z[k] for k in ("v", "vt", "f", "ft", "g"))
        skeleton = json.load(open(os.path.join(data, "rigs/default.mhskel")))
        self.joints, self.bones = skeleton["joints"], skeleton["bones"]
        self.order = []
        while len(self.order) < len(self.bones):
            self.order += [b for b, d in self.bones.items() if b not in self.order and (d["parent"] is None or d["parent"] in self.order)]
        table = json.load(open(os.path.join(data, "rigs/default_weights.mhw")))["weights"]
        self.w = np.zeros((len(self.v), len(self.order)))
        for b, pairs in table.items():
            for i, x in pairs:
                self.w[int(i), self.order.index(b)] = x
        # Helper geometry has no weights of its own; the body next to it does.
        bare = self.w.sum(1) < 1e-4
        if bare.any():
            from scipy.spatial import cKDTree
            near = cKDTree(self.v[~bare]).query(self.v[bare])[1]
            self.w[bare] = self.w[~bare][near]
        self.w /= self.w.sum(1, keepdims=True)
        self._targets = {}

    def target(self, name):
        if name not in self._targets:
            rows = [line.split() for line in open(os.path.join(self.data, "targets", name + ".target"), encoding="utf8", errors="ignore") if line[:1].isdigit()]
            self._targets[name] = (np.array([int(r[0]) for r in rows], int), np.array([[float(a) for a in r[1:4]] for r in rows]).reshape(-1, 3))
        return self._targets[name]


def split(x, names=("min", "average", "max")):
    """0 to 1 as shares of three shapes."""
    x = min(max(x, 0), 1) * 2
    return {names[0]: max(1 - x, 0), names[1]: 1 - abs(x - 1), names[2]: max(x - 1, 0)}


class Human:
    """A shape, then a pose. `verts` is every vertex of the base mesh, helpers included."""

    def __init__(self, lib, gender="male", age={"young": 1}, race={"asian": 1}, muscle=.5, weight=.5, height=.5, proportions=.7, targets={}, tall=None):
        self.lib = lib
        v = lib.v.copy()

        def add(name, amount):
            if amount > 1e-3 or amount < -1e-3:
                i, d = lib.target(name)
                v[i] += d * amount
        for (a, x), (r, y) in itertools.product(age.items(), race.items()):
            add("macrodetails/%s-%s-%s" % (r, gender, a), x * y)
        for (a, x), (m, y), (w, z) in itertools.product(age.items(), split(muscle).items(), split(weight).items()):
            if x * y * z < 1e-3:
                continue
            key = "%s-%s-%smuscle-%sweight" % (gender, a, m, w)
            add("macrodetails/universal-" + key, x * y * z)
            add("macrodetails/height/%s-%sheight" % (key, "max" if height > .5 else "min"), x * y * z * abs(height - .5) * 2)
            add("macrodetails/proportions/%s-%sproportions" % (key, "ideal" if proportions > .5 else "uncommon"), x * y * z * abs(proportions - .5) * 2)
        for name, amount in targets.items():
            both = [name.replace("*", s) for s in "lr"] if "*" in name else [name.replace("#", s) for s in ("left", "right")] if "#" in name else [name]
            for n in both:
                add(n, amount)
        v = v @ AXES.T / 10
        floor = v[lib.f[lib.g == "body"]].reshape(-1, 3)[:, 2].min()
        v[:, 2] -= floor
        v0 = v[lib.f[lib.g == "body"]].reshape(-1, 3)[:, 2].max()
        if tall:
            v *= tall / v0
        self.scale = (tall / v0 if tall else 1.0)
        self.shapes = {}
        self.rest = v
        self.verts = v.copy()
        self.moves = np.tile(np.eye(4), (len(lib.order), 1, 1))

    def shape(self, name, parts):
        """A change of face the game can blend in, such as closed eyes. parts: target name to amount."""
        d = np.zeros_like(self.rest)
        for n, amount in parts.items():
            for m in [n.replace("#", s) for s in ("left", "right")] if "#" in n else [n]:
                i, move = self.lib.target(m)
                d[i] += move * amount @ AXES.T / 10 * self.scale
        self.shapes[name] = np.einsum("nij,nj->ni", np.einsum("nb,bij->nij", self.lib.w, self.moves[:, :3, :3]), d)
        return self

    # -------------------------------------------------------------- skeleton
    def joint(self, name, posed=False):
        """Where a bone starts ("upperarm01.L") or ends ("upperarm01.L:tail")."""
        bone, _, end = name.partition(":")
        at = self.rest[self.lib.joints[self.lib.bones[bone][end or "head"]]].mean(0)
        if not posed:
            return at
        m = self.moves[self.lib.order.index(bone)]
        return m[:3, :3] @ at + m[:3, 3]

    def pose(self, turns={}, scales={}):
        """turns: bone to 3x3 rotation about our axes, as seen in the resting pose. scales: bone to a stretch along
        itself, which moves everything after it and leaves the thickness alone."""
        lib = self.lib
        at = {b: self.joint(b) for b in lib.order}
        for i, b in enumerate(lib.order):
            parent = lib.bones[b]["parent"]
            m = np.eye(4)
            r = turns.get(b, np.eye(3))
            m[:3, :3] = r
            m[:3, 3] = at[b] - r @ at[b]
            if b in scales:
                d = self.joint(b + ":tail") - at[b]
                d /= max(np.linalg.norm(d), 1e-9)
                s = np.eye(4)
                s[:3, :3] = np.eye(3) + (scales[b] - 1) * np.outer(d, d)
                s[:3, 3] = at[b] - s[:3, :3] @ at[b]
                m = m @ s
            if parent is not None:
                j = lib.order.index(parent)
                up = self.moves[j].copy()
                if parent in scales:        # ride on the stretched end, but don't be stretched
                    d = self.joint(parent + ":tail") - at[parent]
                    k = np.linalg.norm(d)
                    along = ((at[b] - at[parent]) @ d) / k
                    lift = np.eye(4)
                    lift[:3, 3] = d / k * along * (scales[parent] - 1)
                    up = self._plain[parent] @ lift
                m = up @ m
            self.moves[i] = m
            if b in scales:
                if not hasattr(self, "_plain"):
                    self._plain = {}
                q = np.eye(4)
                q[:3, :3] = r
                q[:3, 3] = at[b] - r @ at[b]
                self._plain[b] = (up if parent is not None else np.eye(4)) @ q
        self.verts = self.skin(self.rest, lib.w)
        return self

    def skin(self, points, weights):
        m = np.einsum("nb,bij->nij", weights, self.moves[:, :3])
        return np.einsum("nij,nj->ni", m[:, :, :3], points) + m[:, :, 3]

    def stand(self, out=7, curl=18, stance=1.0, more={}, scales={}):
        """From MakeHuman's A pose to arms hanging, the way the motion library wants a body to rest."""
        turns = {}
        for s, n in ((-1, "L"), (1, "R")):
            a, e, w = (self.joint(b + "." + n) for b in ("upperarm01", "lowerarm01", "wrist"))
            down = turn(0, -s * out, 0) @ np.array([0, 0, -1.])
            turns["upperarm01." + n] = between(e - a, down)
            fore = turns["upperarm01." + n] @ (w - e)
            turns["lowerarm01." + n] = turns["upperarm01." + n].T @ between(fore, turn(12, -s * out * .3, 0) @ np.array([0, 0, -1.])) @ turns["upperarm01." + n]
            # Fingers never hang straight.
            for f in range(1, 6):
                for j in range(1, 4):
                    b = "finger%d-%d.%s" % (f, j, n)
                    d = self.joint(b + ":tail") - self.joint(b)
                    palm = self.palm(n)
                    axis = np.cross(d, palm)
                    turns[b] = about(axis, curl * (.55 if f == 1 else .8 + .1 * f) * (.8 if j == 1 else 1))
            # Legs together, straight down.
            hip, knee, foot = (self.joint(b + "." + n) for b in ("upperleg01", "lowerleg01", "foot"))
            turns["upperleg01." + n] = between(knee - hip, turn(0, -s * stance, 0) @ np.array([0, .035, -1.]))
            shin = turns["upperleg01." + n] @ (foot - knee)
            turns["lowerleg01." + n] = turns["upperleg01." + n].T @ between(shin, np.array([0, -.05, -1.])) @ turns["upperleg01." + n]
            whole = turns["upperleg01." + n] @ turns["lowerleg01." + n]
            turns["foot." + n] = whole.T
        turns.update(more)
        self.pose(turns, scales)
        body = self.verts[self.lib.f[self.lib.g == "body"]].reshape(-1, 3)[:, 2].min()
        self.moves[:, 2, 3] -= body
        self.verts[:, 2] -= body
        return self

    def arm(self, n, upper, fore, hand=None, palm=None, curl=8, spread=0, scales={}):
        """Turns that point one arm where it should go: the ways its two halves run, and for the hand the way the fingers
        point and the palm faces. Hand the result to `stand`."""
        a, e, w = (self.joint(b + "." + n) for b in ("upperarm01", "lowerarm01", "wrist"))
        up = between(e - a, np.array(upper, float))
        down = between(up @ (w - e), np.array(fore, float)) @ up
        out = {"upperarm01." + n: up, "lowerarm01." + n: up.T @ down}
        if hand is not None:
            def frame(d, p):
                d = np.array(d, float) / np.linalg.norm(d)
                p = p - d * (p @ d)
                p /= np.linalg.norm(p)
                return np.stack([d, p, np.cross(d, p)], 1)
            have = frame(self.joint("finger3-1." + n) - w, self.palm(n))
            left = down.T @ frame(hand, np.array(palm, float)) @ have.T
            # Most of the twist happens along the forearm, the rest at the wrist.
            axis = (w - e) / np.linalg.norm(w - e)
            k = np.array([left[2, 1] - left[1, 2], left[0, 2] - left[2, 0], left[1, 0] - left[0, 1]])
            angle = 2 * math.degrees(math.atan2(k @ axis / 2 / math.sqrt(max(1 + np.trace(left), 1e-6)), math.sqrt(max(1 + np.trace(left), 0)) / 2))
            half = about(axis, angle * .7)
            out["lowerarm02." + n] = half
            out["wrist." + n] = half.T @ left
        palm_way = self.palm(n)
        for f in range(1, 6):
            for j in range(1, 4):
                b = "finger%d-%d.%s" % (f, j, n)
                d = self.joint(b + ":tail") - self.joint(b)
                bend = curl[f - 1] if hasattr(curl, "__len__") else curl * (.5 if f == 1 else 1)
                out[b] = about(np.cross(d, palm_way), bend * (.7 if j == 1 else 1))
                if j == 1 and spread and f > 1:
                    side = -1 if n == "L" else 1
                    out[b] = about(palm_way, side * spread * (f - 3.2)) @ out[b]
        return out

    def lift(self, up):
        """Raises the whole figure off the floor."""
        self.moves[:, 2, 3] += up
        self.verts[:, 2] += up
        return self

    def palm(self, n):
        """The way a palm faces in the resting pose."""
        w, i, l = (self.joint(b + "." + n) for b in ("wrist", "finger2-1", "finger5-1"))
        p = np.cross(i - w, l - w)
        p /= np.linalg.norm(p)
        return p if p[2] < 0 else -p

    # -------------------------------------------------------------- surfaces
    def faces(self, group="body"):
        pick = self.lib.g == group
        return self.lib.f[pick], self.lib.ft[pick]

    def wear(self, path):
        """Fits a .mhclo to this shape. Returns a dict with posed verts, uvs, faces and the skin it covers."""
        folder = os.path.dirname(path)
        name, rows, scale, hidden, mode, obj, mat = "", [], {}, [], "", None, None
        for line in open(path, encoding="utf8", errors="ignore"):
            p = line.split()
            if not p or line[0] == "#":
                continue
            if p[0] == "obj_file":
                obj = " ".join(p[1:])
            elif p[0] == "material":
                mat = " ".join(p[1:])
            elif p[0][1:] == "_scale":
                scale[p[0][0]] = (int(p[1]), int(p[2]), float(p[3]))
            elif p[0] == "verts":
                mode = "verts"
            elif p[0] == "delete_verts":
                mode = "hide"
            elif p[0] in ("weights", "faces", "vertex_groups", "name", "tag", "uuid"):
                mode = "" if p[0] in ("weights", "faces", "vertex_groups") else mode
            elif not re.match(r"-?\d", p[0]):
                continue
            elif mode == "verts":
                rows.append([float(x) for x in p] if len(p) >= 9 else [int(p[0])] * 3 + [1, 0, 0, 0, 0, 0])
            elif mode == "hide":
                q = line.replace("-", " - ").split()
                i = 0
                while i < len(q):
                    if i + 2 < len(q) and q[i + 1] == "-":
                        hidden += range(int(q[i]), int(q[i + 2]) + 1)
                        i += 3
                    else:
                        hidden.append(int(q[i]))
                        i += 1
        r = np.array(rows)
        idx, bary, off = r[:, :3].astype(int), r[:, 3:6], r[:, 6:9]
        # Offsets are in MakeHuman's axes and grow with the figure.
        size = np.ones(3)
        for k, a in enumerate("xyz"):
            if a in scale:
                i, j, d = scale[a]
                mine = "xzy".index(a)
                size[k] = abs(self.rest[i][mine] - self.rest[j][mine]) * 10 / d
        rest = np.einsum("nk,nkj->nj", bary, self.rest[idx]) + (off * size) @ AXES.T / 10
        w = np.einsum("nk,nkb->nb", bary, self.lib.w[idx])
        w = np.maximum(w, 0)
        w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
        v, vt, f, ft, _ = read_obj(os.path.join(folder, obj))
        assert len(v) == len(rest), (path, len(v), len(rest))
        carry = lambda d: np.einsum("nk,nkj->nj", bary, d[idx])
        return dict(rest=rest, verts=self.skin(rest, w), w=w, carry=carry, vt=vt, f=f, ft=ft, hidden=np.array(hidden, int), folder=folder,
                    material=material(os.path.join(folder, mat)) if mat and os.path.exists(os.path.join(folder, mat)) else {})


def between(a, b):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), a @ b
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


def material(path):
    out = {}
    for line in open(path, encoding="utf8", errors="ignore"):
        m = re.match(r"\s*(\w+Texture)\s+(.+?)\s*$", line)
        if m:
            p = os.path.join(os.path.dirname(path), m.group(2))
            if os.path.exists(p):
                out[m.group(1)] = p
        m = re.match(r"\s*diffuseColor\s+([\d. ]+)", line)
        if m:
            out["colour"] = [float(x) for x in m.group(1).split()]
    return out


def island_ids(f, ft):
    """Which connected patch of the UV map each face belongs to."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = ft.max() + 1
    a = np.concatenate([ft[:, i] for i in range(4)])
    b = np.concatenate([ft[:, (i + 1) % 4] for i in range(4)])
    _, label = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n)), directed=False)
    return label[ft[:, 0]]
