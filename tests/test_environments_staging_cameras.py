# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Unit tests for v0.3.0 spatial staging, floor contact, and standardized research cameras."""
from __future__ import annotations

import math

import pytest

from stimulus_studio.environments import cameras, placement, registry


def test_all_17_environments_have_complete_standard_markers_and_fixed_spawns() -> None:
    reg = registry.default_registry()
    for env in reg.list_environments():
        eid = env['env_id']
        markers = placement.build_standard_marker_records(eid)
        ids = [m['id'] for m in markers]
        assert len(ids) == len(set(ids))
        for required_id in placement.STANDARD_MARKER_IDS:
            assert required_id in ids

    # Verify documented placement defect fixes for H02 & K01
    h02 = placement.get_staging_spec('H02')
    assert h02['ACTOR_SPAWN_01'] == [0.0, -1.0, 0.0]
    assert h02['INTERACTION_TABLE_01'][2] == pytest.approx(0.76, abs=0.01)

    k01 = placement.get_staging_spec('K01')
    assert k01['ACTOR_SPAWN_01'] == [0.0, -0.45, 0.013]


def test_floor_contact_and_standing_volume_clearance_checks() -> None:
    # Exact floor contact
    c_ok = placement.check_floor_contact(0.013, 0.013)
    assert c_ok['ok'] is True
    assert c_ok['status'] == 'contact'

    # Floating actor
    c_float = placement.check_floor_contact(0.05, 0.0)
    assert c_float['ok'] is False
    assert c_float['status'] == 'floating'

    # Sinking / penetrating actor
    c_sink = placement.check_floor_contact(-0.02, 0.0)
    assert c_sink['ok'] is False
    assert c_sink['status'] == 'penetrating'

    # H02 table at origin blocks (0, 0, 0.012), while (0, -1.0, 0.0) is clear
    table_aabb = {'name': 'H02_Reading_Table', 'min': [-0.9, -0.5, 0.0], 'max': [0.9, 0.5, 0.76]}
    blocked = placement.evaluate_spawn_clearance(
        [0.0, 0.0, 0.012],
        floor_samples_z=[0.012, 0.012, 0.012, 0.012, 0.012],
        obstacle_aabbs=[table_aabb],
    )
    assert blocked['ok'] is False
    assert blocked['collision_count'] == 1

    clear = placement.evaluate_spawn_clearance(
        [0.0, -1.0, 0.0],
        floor_samples_z=[0.0, 0.0, 0.0, 0.0, 0.0],
        obstacle_aabbs=[table_aabb],
    )
    assert clear['ok'] is True
    assert clear['collision_count'] == 0

    # Missing floor support fails explicitly
    no_floor = placement.evaluate_spawn_clearance([0.0, 0.0, 0.0], floor_samples_z=[])
    assert no_floor['ok'] is False
    assert no_floor['floor_supported'] is False


def test_standardized_research_camera_rig_maintains_constant_projected_actor_size() -> None:
    # Across arbitrary environments (different spawns & orientations), CAMERA_STANDARD yields
    # identical projected actor height fraction and 4K production resolution!
    rig_h01 = cameras.build_standard_camera_rig([0.0, 0.0, 0.0], azimuth_deg=0.0)
    rig_h02 = cameras.build_standard_camera_rig([0.0, -1.0, 0.0], azimuth_deg=0.0)
    rig_l01 = cameras.build_standard_camera_rig([0.0, 0.0, 0.0], azimuth_deg=180.0)

    for rig in (rig_h01, rig_h02, rig_l01):
        assert set(rig.keys()) == {'CAMERA_STANDARD', 'CAMERA_WIDE', 'CAMERA_MEDIUM', 'CAMERA_CLOSE'}
        std = rig['CAMERA_STANDARD']
        assert std['resolution'] == [3840, 2160]
        assert std['projected_actor_height_fraction'] == pytest.approx(0.62, abs=0.01)
        assert len(std['camera_to_world_4x4']) == 4
        assert len(std['intrinsics_3x3']) == 3

        close = rig['CAMERA_CLOSE']
        assert close['distance_m'] == pytest.approx(2.0, abs=0.05)

    # Confirm exact consistency across environments (solving the 29.5%..81.3% variance issue)
    assert rig_h01['CAMERA_STANDARD']['projected_actor_height_fraction'] == pytest.approx(
        rig_h02['CAMERA_STANDARD']['projected_actor_height_fraction'], abs=1e-4
    )
    assert rig_h01['CAMERA_STANDARD']['projected_actor_height_fraction'] == pytest.approx(
        rig_l01['CAMERA_STANDARD']['projected_actor_height_fraction'], abs=1e-4
    )


def test_camera_solver_reports_mathematical_constraint_conflicts_explicitly() -> None:
    # Requesting 3.5m distance + 24mm lens + 85% projected actor height is mathematically impossible!
    with pytest.raises(cameras.CameraConstraintConflict) as exc_info:
        cameras.solve_research_camera(
            distance_m=3.5,
            focal_length_mm=24.0,
            target_projected_height_fraction=0.85,
            strict_conflicts=True,
        )
    details = exc_info.value.details
    assert details['conflict'] is True
    assert details['required_distance_m_for_requested_focal'] > 0
    assert details['required_focal_mm_for_requested_distance'] > 24.0

    # Non-strict mode still records the conflict explicitly in returned metadata
    non_strict = cameras.solve_research_camera(
        distance_m=3.5,
        focal_length_mm=24.0,
        target_projected_height_fraction=0.85,
        strict_conflicts=False,
    )
    assert non_strict['conflict_report'] is not None
    assert non_strict['conflict_report']['conflict'] is True


def test_camera_matrix_orthogonality_and_preview_resolution() -> None:
    cam = cameras.solve_research_camera(
        actor_spawn_m=[1.0, -2.0, 0.0],
        distance_m=3.0,
        focal_length_mm=50.0,
        resolution=cameras.PREVIEW_RESOLUTION,
        azimuth_deg=35.0,
    )
    assert cam['resolution'] == [1440, 810]
    M = cam['camera_to_world_4x4']
    # Verify upper-left 3x3 rotation block has unit-length orthogonal columns
    cols = [[M[r][c] for r in range(3)] for c in range(3)]
    for col in cols:
        assert math.sqrt(sum(v * v for v in col)) == pytest.approx(1.0, abs=1e-4)
    assert sum(a * b for a, b in zip(cols[0], cols[1])) == pytest.approx(0.0, abs=1e-4)
    assert sum(a * b for a, b in zip(cols[1], cols[2])) == pytest.approx(0.0, abs=1e-4)
