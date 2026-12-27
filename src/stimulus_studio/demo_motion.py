"""Synthetic skeleton-only GLB for repeatable CLI tests. No human measurements."""
import math
import struct
from pathlib import Path
from .portable import _encode_glb_bytes
from .rig_map import SIDES


def fixture():
    nodes = []

    def joint(name, xyz, parent=None):
        if parent is not None:
            nodes[parent].setdefault("children", []).append(len(nodes))
        nodes.append(dict(name=name, translation=xyz))
        return len(nodes) - 1

    root = joint("hips", [0, 1, 0])
    joint("head", [0, 0.65, 0], root)
    for s, x in zip(SIDES, (1, -1)):
        arm = joint(s + "_arm", [x * 0.18, 0.46, 0], root)
        elbow = joint(s + "_elbow", [0, -0.31, 0], arm)
        joint(s + "_hand", [0, -0.27, 0], elbow)
        leg = joint(s + "_leg", [x * 0.1, 0, 0], root)
        knee = joint(s + "_knee", [0, -0.46, 0], leg)
        foot = joint(s + "_foot", [0, -0.45, 0], knee)
        joint(s + "_toe_base", [0, -0.06, 0.16], foot)
    times = [i / 30 for i in range(61)]
    coords = [v for t in times for v in (0, 1 + 0.01 * math.sin(2 * math.pi * t), 0)]
    blob = struct.pack("<244f", *times, *coords)
    doc = dict(
        asset={"version": "2.0"},
        scene=0,
        scenes=[dict(nodes=[0])],
        nodes=nodes,
        skins=[dict(joints=list(range(len(nodes))))],
        buffers=[dict(byteLength=len(blob))],
        bufferViews=[
            dict(buffer=0, byteLength=244),
            dict(buffer=0, byteOffset=244, byteLength=732),
        ],
        accessors=[
            dict(
                bufferView=0,
                componentType=5126,
                type="SCALAR",
                count=61,
                min=[0],
                max=[2],
            ),
            dict(bufferView=1, componentType=5126, type="VEC3", count=61),
        ],
        animations=[
            dict(
                name="Walk_Cycle",
                samplers=[dict(input=0, output=1)],
                channels=[dict(sampler=0, target=dict(node=0, path="translation"))],
            )
        ],
    )
    return _encode_glb_bytes(doc, bytearray(blob))


if __name__ == "__main__":
    with Path("synthetic.glb").open("xb") as stream:
        stream.write(fixture())
