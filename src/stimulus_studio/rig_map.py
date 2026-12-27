"""Name-based skin mapping. Node indices are local to the input GLB."""
import json
import math
import re
from pathlib import Path

from .portable import load_glb

BASE = "hips spine_1 spine_2 spine_3 neck head".split()
LIMB = "shoulder arm elbow hand leg knee foot toe_base eye".split()
DIGITS = "thumb index middle ring pinky".split()
SIDES = ("left", "right")
ALIASES = {
    "hips": "hips",
    "spine": "spine_1",
    "chest": "spine_2",
    "upperchest": "spine_3",
    "neck": "neck",
    "head": "head",
}
for side in SIDES:
    for source, target in zip(
        "shoulder upperarm lowerarm hand upperleg lowerleg foot toes eye".split(), LIMB
    ):
        ALIASES[side + source] = side + "_" + target
    for finger in DIGITS:
        for k, part in enumerate(("proximal", "intermediate", "distal"), 1):
            ALIASES[
                side + finger.replace("pinky", "little") + part
            ] = f"{side}_hand_{finger}_{k}"
CANON = set(BASE)
for side in SIDES:
    CANON.update(side + "_" + item for item in LIMB)
    CANON.update(f"{side}_hand_{digit}_{k}" for digit in DIGITS for k in range(1, 5))
    CANON.update(
        f"{side}_{part}_twist_{k}"
        for part in ("arm", "elbow", "leg", "knee")
        for k in range(1, 4)
    )
REQUIRED = ["hips", "head"] + [
    s + "_" + v for s in SIDES for v in ("arm", "elbow", "hand", "leg", "knee", "foot")
]


def guess(name, mix):
    key = re.sub("[^a-z0-9]", "", name.lower()).removeprefix("mixamorig")
    if mix:
        if key in ("spine", "spine1", "spine2"):
            return "spine_" + str(("spine", "spine1", "spine2").index(key) + 1)
        for s in SIDES:
            if key == s + "leg":
                return s + "_knee"
            if key == s + "upleg":
                return s + "_leg"
            if key == s + "forearm":
                return s + "_elbow"
    if name in CANON:
        return name
    return ALIASES.get(key) or next(
        (c for c in CANON if c.replace("_", "") == key), None
    )


def parents(nodes):
    parent = {}
    for i, node in enumerate(nodes):
        for child in node.get("children", []):
            if type(child) != int or not 0 <= child < len(nodes) or child in parent:
                raise ValueError("Invalid or multiply parented node")
            parent[child] = i
    for i in parent:
        seen = set()
        while i in parent:
            if i in seen:
                raise ValueError("Cyclic node hierarchy")
            seen.add(i)
            i = parent[i]
    return parent


def transform(node):
    if "matrix" in node:
        m = node["matrix"]
        if len(m) != 16 or any(k in node for k in ("translation", "scale", "rotation")):
            raise ValueError("Invalid matrix transform")
        if m[3::4] != [0, 0, 0, 1]:
            raise ValueError("Expected affine transform")
        return m
    x, y, z, w = node.get("rotation", [0, 0, 0, 1])
    if abs(math.hypot(x, y, z, w) - 1) > 0.001:
        raise ValueError("Non-unit rotation")
    a, b, c = node.get("scale", [1] * 3)
    return [
        a * (1 - 2 * (y * y + z * z)),
        2 * a * (x * y + w * z),
        2 * a * (x * z - w * y),
        0,
        2 * b * (x * y - w * z),
        b * (1 - 2 * (x * x + z * z)),
        2 * b * (y * z + w * x),
        0,
        2 * c * (x * z + w * y),
        2 * c * (y * z - w * x),
        c * (1 - 2 * (x * x + y * y)),
        0,
        *node.get("translation", [0] * 3),
        1,
    ]


def mul(a, b):
    return [
        sum(a[r + 4 * k] * b[k + 4 * c] for k in range(4))
        for c in range(4)
        for r in range(4)
    ]


def report(doc, overrides=None, skin=0, strict=False):
    nodes = doc["nodes"]
    parent = parents(nodes)
    if not 0 <= skin < len(doc.get("skins", [])):
        raise ValueError("Missing skin")
    joints = doc["skins"][skin]["joints"]
    if (
        not joints
        or len(set(joints)) != len(joints)
        or any(type(i) != int or not 0 <= i < len(nodes) for i in joints)
    ):
        raise ValueError("Invalid joints")
    names = {i: nodes[i].get("name", "") for i in joints}
    mix = any(
        "mixamorig" in n.lower() or n.lower().endswith("upleg") for n in names.values()
    )
    result = {}
    for k, v in (overrides or {}).items():
        matches = [
            i
            for i, n in names.items()
            if (type(v) == int and i == v) or (isinstance(v, str) and n == v)
        ]
        if k not in CANON or len(matches) != 1 or matches[0] in result.values():
            raise ValueError(f"Invalid or ambiguous override {k}")
        result[k] = matches[0]
    ext = doc.get("extensions", {})
    vrm = ext.get("VRMC_vrm", {}).get("humanoid", {}).get("humanBones", {})
    legacy = ext.get("VRM", {}).get("humanoid", {}).get("humanBones", [])
    for key, obj in list(vrm.items()) + [(v["bone"], v) for v in legacy]:
        label = key.lower()
        if vrm and "thumb" in label:
            label = label.replace("proximal", "intermediate").replace(
                "metacarpal", "proximal"
            )
        k = ALIASES.get(label)
        if k and k not in result:
            if obj["node"] not in names or obj["node"] in result.values():
                raise ValueError("VRM joint conflict")
            result[k] = obj["node"]
    fixed = set(result)
    for i, n in names.items():
        k = guess(n, mix)
        if not k or k in fixed or i in result.values():
            continue
        if k in result:
            raise ValueError(f"Ambiguous {k}, specify a node index")
        result[k] = i
    reverse = {i: k for k, i in result.items()}
    tree, rest = {}, {}
    for k, i in result.items():
        m = transform(nodes[i])
        p = parent.get(i)
        while p is not None and p not in reverse:
            m = mul(transform(nodes[p]), m)
            p = parent.get(p)
        if len(m) != 16 or not all(map(math.isfinite, m)):
            raise ValueError("Invalid rest transform")
        tree[k], rest[k] = reverse.get(p), m
    missing = sorted(set(REQUIRED) - result.keys())
    errors = []
    for chain in [BASE] + [
        ["hips"] + [s + "_" + part for part in parts]
        for s in SIDES
        for parts in (LIMB[:4], LIMB[4:8])
    ]:
        present = [v for v in chain if v in result]
        for start, end in zip(present, present[1:]):
            p = tree[end]
            while p and p != start:
                p = tree[p]
            if not p:
                errors.append([start, end])
    if strict and (missing or errors):
        raise ValueError(f"Missing {missing}, broken chains {errors}")
    clips = []
    for a in doc.get("animations", []):
        ids = {ch["target"].get("node") for ch in a["channels"]}
        timelines = [doc["accessors"][s["input"]] for s in a["samplers"]]
        end = max((t["max"][0] for t in timelines if t.get("max")), default=None)
        clips.append(
            dict(
                end_s=end,
                max_keys=max((t["count"] for t in timelines), default=0),
                name=a.get("name", ""),
                mapped=len(ids & reverse.keys()),
                untargeted=sorted(reverse[i] for i in reverse.keys() - ids),
                extra_joints=len((ids & names.keys()) - reverse.keys()),
            )
        )
    world = {}
    for k, m in rest.items():
        p = tree[k]
        while p:
            m = mul(rest[p], m)
            p = tree[p]
        world[k] = m[12:15]
    span = None
    if not missing:
        span = world["head"][1] - min(world[s + "_foot"][1] for s in SIDES)
    return dict(
        joints=len(joints),
        mapping=result,
        parents=tree,
        rest_local=rest,
        extras=[names[i] for i in joints if i not in reverse],
        missing=missing,
        broken_chains=errors,
        clips=clips,
        head_to_ankle_y_m=span,
        plausible_adult_y_up=None if span is None else 0.9 < span < 2.3,
        facing="unverified",
        independent_controls="unverified",
        morph_names=sorted(
            {
                n
                for m in doc.get("meshes", [])
                for n in m.get("extras", {}).get("targetNames", [])
            }
        ),
    )


def command(args):
    doc, _ = load_glb(args.asset)
    overrides = (
        json.loads(Path(args.mapping).read_text(encoding="utf-8-sig"))
        if args.mapping
        else {}
    )
    if not isinstance(overrides, dict):
        raise ValueError("Expected mapping object")
    print(json.dumps(report(doc, overrides, args.skin, args.strict), indent=2))
    return 0
