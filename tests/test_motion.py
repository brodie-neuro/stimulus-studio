import math
import pytest
from stimulus_studio import rig_map as rig, motion, contact


def skeleton():
    keys = ["hips", "head"]
    parents = [None, 0]
    for side in rig.SIDES:
        for parts in (["arm", "elbow", "hand"], ["leg", "knee", "foot", "toe_base"]):
            prev = 0
            for part in parts:
                keys.append(side + "_" + part)
                parents.append(prev)
                prev = len(keys) - 1
    nodes = [
        {"name": k, "children": [i for i, p in enumerate(parents) if p == j]}
        for j, k in enumerate(keys)
    ]
    return dict(nodes=nodes, skins=[dict(joints=list(reversed(range(len(keys)))))])


def test_mixamo_and_matrix():
    d = skeleton()
    for n in d["nodes"]:
        n["name"] = "mixamorig:" + n["name"].title().replace("_", "").replace(
            "Leg", "UpLeg"
        ).replace("Knee", "Leg").replace("Elbow", "ForeArm")
    d["nodes"][1]["matrix"] = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 1.6, 0, 1]
    assert rig.report(d, strict=True)["head_to_ankle_y_m"] == 1.6


def test_vrm_and_manual():
    d = skeleton()
    d["nodes"][1]["name"] = "skull"
    assert rig.report(d)["missing"] == ["head"]
    with pytest.raises(ValueError):
        rig.report(d, strict=True)
    assert rig.report(d, {"head": "skull"}, strict=True)["mapping"]["head"] == 1
    d["extensions"] = {"VRMC_vrm": {"humanoid": {"humanBones": {"head": {"node": 1}}}}}
    assert rig.report(d, strict=True)["mapping"]["head"] == 1


def test_duplicate_and_bad_chain():
    d = skeleton()
    d["nodes"].append({"name": "head"})
    d["skins"][0]["joints"].append(len(d["nodes"]) - 1)
    with pytest.raises(ValueError):
        rig.report(d)
    rig.report(d, {"head": 1}, strict=True)
    d["nodes"][2]["children"] = []
    with pytest.raises(ValueError):
        rig.report(d, {"head": 1}, strict=True)


def test_step_slerp():
    assert motion.sample(([0, 1], [[1], [2]], False, True), 0.9) == [1]
    assert motion.sample(([0, 1], [[0, 0, 0, 1], [0, 0, 0, -1]], True, False), 0.5) == (
        0,
        0,
        0,
        1,
    )


@pytest.mark.parametrize("radius", [0.034, 0.045])
@pytest.mark.parametrize("fps", [30, 60])
def test_transfer(radius, fps):
    frames = contact.transfer(
        (0.15, 0.8, 0.25), (0.37, 0.8, 0.26), (0.2, 1, 0.1), radius, fps
    )
    assert len(frames) == 7 * fps + 1
    shoulder = (0.2, 1.34, 0)
    for f in frames:
        hand = f["palm"]
        elbow = contact.solve_arm(shoulder, hand, (0.7, 1, 0), 0.32, 0.32)
        assert math.dist(shoulder, elbow) == pytest.approx(0.32)
        assert math.dist(hand, elbow) == pytest.approx(0.32)
        if f["held"]:
            assert math.dist(hand, f["prop"]) == pytest.approx(radius)
        assert f["prop"][1] >= 0.8 + radius - 1e-8
    assert frames[5 * fps]["prop"] == frames[-1]["prop"]


def test_reject_out_of_reach():
    with pytest.raises(ValueError):
        contact.solve_arm((0, 0, 0), (2, 0, 0), (0, 1, 0), 0.3, 0.3)


def test_cli_benchmark(tmp_path, capsys):
    import json
    from stimulus_studio import cli, demo_motion

    asset = tmp_path / "demo.glb"
    asset.write_bytes(demo_motion.fixture())
    assert cli.main(["map-rig", str(asset), "--strict"]) == 0
    assert json.loads(capsys.readouterr().out)["joints"] == 16
    assert cli.main(["motion-qc", str(asset), "--speed", "0"]) == 0
    slow, fast = json.loads(capsys.readouterr().out)["samples"]
    assert slow["frames"] == 180 and fast["frames"] == 360
    assert 19.8 < slow["pelvis_range_mm"] < 20.1
    assert fast["seam_mm"]["hips"] < 0.001
    assert fast["left"]["mean_residual_m_s"] == 0
