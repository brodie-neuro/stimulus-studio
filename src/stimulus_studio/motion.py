"""Sample a LINEAR or STEP glTF in-place gait. Joint proxies only, never mesh contacts."""
from bisect import bisect_right
import json
import math
import struct
from statistics import mean

from .portable import load_glb
from .rig_map import report, parents, transform, mul


def floats(doc, blob, idx, kind):
    a = doc["accessors"][idx]
    if a["type"] != kind or a["componentType"] != 5126 or "sparse" in a:
        raise ValueError("Expected dense float " + kind)
    v = doc["bufferViews"][a["bufferView"]]
    fmt = struct.Struct("<" + {"SCALAR": "f", "VEC3": "3f", "VEC4": "4f"}[kind])
    stride = v.get("byteStride", fmt.size)
    off = a.get("byteOffset", 0)
    base = v.get("byteOffset", 0)
    n = a["count"]
    if (
        v["buffer"] != 0
        or min(base, off) < 0
        or n < 1
        or stride < fmt.size
        or off + (n - 1) * stride + fmt.size > v["byteLength"]
        or base + v["byteLength"] > len(blob)
    ):
        raise ValueError("Invalid accessor bounds")
    values = [fmt.unpack_from(blob, base + off + i * stride) for i in range(n)]
    if not all(math.isfinite(x) for row in values for x in row):
        raise ValueError("Nonfinite key")
    return values


def sample(track, t):
    times, values, rot, step = track
    j = bisect_right(times, t)
    if step or j == 0 or j == len(times):
        return values[max(0, j - 1)]
    a, b = values[j - 1 : j + 1]
    f = (t - times[j - 1]) / (times[j] - times[j - 1])
    u, v = 1 - f, f
    if rot:
        dot = sum(x * y for x, y in zip(a, b))
        if dot < 0:
            b = tuple(-x for x in b)
        if abs(dot) < 0.99999:
            angle = math.acos(abs(dot))
            u, v = (math.sin(k * angle) / math.sin(angle) for k in (u, v))
    return tuple(u * x + v * y for x, y in zip(a, b))


def sampler(doc, blob, clip):
    ids = report(doc, strict=True)["mapping"]
    nodes = doc["nodes"]
    up = parents(nodes)
    watched = ["hips", "left_foot", "right_foot", "left_toe_base", "right_toe_base"]
    needed = []
    for key in watched:
        if key not in ids:
            raise ValueError("Missing " + key)
        i = ids[key]
        while i is not None:
            if i not in needed:
                needed.append(i)
            i = up.get(i)
    matches = [a for a in doc["animations"] if a.get("name") == clip]
    if len(matches) != 1:
        raise ValueError("Expected exactly one clip " + clip)
    anim = matches[0]
    channels = {i: {} for i in needed}
    duration = 0
    for ch in anim["channels"]:
        target = ch["target"]
        i, path = target.get("node"), target["path"]
        s = anim["samplers"][ch["sampler"]]
        ts = [v[0] for v in floats(doc, blob, s["input"], "SCALAR")]
        duration = max(duration, ts[-1])
        if i not in channels or path == "weights":
            continue
        if (
            s.get("interpolation", "LINEAR") not in ("LINEAR", "STEP")
            or "matrix" in nodes[i]
        ):
            raise ValueError("Need LINEAR or STEP animation on TRS nodes")
        rot = path == "rotation"
        vs = floats(doc, blob, s["output"], "VEC4" if rot else "VEC3")
        if (
            len(ts) != len(vs)
            or ts[0] < 0
            or any(a >= b for a, b in zip(ts, ts[1:]))
            or path in channels[i]
        ):
            raise ValueError("Invalid keys")
        channels[i][path] = ts, vs, rot, s.get("interpolation") == "STEP"
    if not 0 < duration <= 120 or not any(channels.values()):
        raise ValueError("Expected an animated gait of up to 120 seconds")

    def pose(t):
        cache = {}

        def world(i):
            if i not in cache:
                state = dict(nodes[i])
                state.update({k: sample(v, t) for k, v in channels[i].items()})
                m = transform(state)
                cache[i] = mul(world(up[i]), m) if i in up else m
            return cache[i]

        return {k: world(ids[k])[12:15] for k in watched}

    return duration, pose


def measure(duration, pose, fps, speed):
    if not math.isfinite(speed):
        raise ValueError("Invalid speed")
    frames = [pose((i / fps) % duration) for i in range(math.ceil(3 * duration * fps))]
    y = [p["hips"][1] for p in frames]
    acc = [(c - 2 * b + a) * fps**2 for a, b, c in zip(y, y[1:], y[2:])]
    if not acc:
        raise ValueError("Clip too short")
    first, last = pose(0), pose(duration)
    result = dict(
        fps=fps,
        frames=len(y),
        peak_vertical_acceleration_m_s2=max(map(abs, acc)),
        rms_vertical_acceleration_m_s2=math.sqrt(mean(a * a for a in acc)),
        pelvis_range_mm=1000 * (max(y) - min(y)),
        seam_mm={k: 1000 * math.dist(first[k], last[k]) for k in first},
    )
    for side in ("left", "right"):
        toe = [p[side + "_toe_base"] for p in frames]
        low = min(v[1] for v in toe)
        slip = [
            math.hypot((b[0] - a[0]) * fps, (b[2] - a[2]) * fps + speed)
            for a, b in zip(toe, toe[1:])
            if max(a[1], b[1]) <= low + 0.015
        ]
        result[side] = dict(
            min_toe_y_m=low,
            near_low_intervals=len(slip),
            mean_residual_m_s=mean(slip) if slip else None,
        )
    return result


def command(args):
    duration, pose = sampler(*load_glb(args.asset), args.clip)
    print(
        json.dumps(
            dict(
                clip=args.clip,
                duration_s=duration,
                speed_m_s=args.speed,
                basis="Three simulated cycles, +Z, toe within 15 mm of its minimum. Not sole contact or measured display FPS.",
                samples=[measure(duration, pose, f, args.speed) for f in (30, 60)],
            ),
            indent=2,
        )
    )
    return 0
