# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Interactive environmental prop specifications and reusable CC0 procedural prop library.

Never represents an object as physically interactive unless its controls have been
programmatically tested (``controls_tested == True``).
"""
from __future__ import annotations

import copy
import math
from typing import Any

# Priority reusable CC0 1.0 procedural common props (bottom-center resting pivots, metres).
COMMON_PROP_LIBRARY: dict[str, dict[str, Any]] = {
    'apple': {
        'asset': 'apple',
        'title': 'Red Apple',
        'license': 'CC0-1.0',
        'origin': 'procedural_cc0_library',
        'dimensions_m': [0.078, 0.078, 0.076],
        'pivot': 'bottom_center',
        'grasp_anchor_offset_m': [0.0, 0.0, 0.040],
        'collision_shape': 'sphere',
        'default_color_rgb': [0.68, 0.08, 0.07],
        'roughness': 0.28,
        'metallic': 0.0,
    },
    'orange': {
        'asset': 'orange',
        'title': 'Navel Orange',
        'license': 'CC0-1.0',
        'origin': 'procedural_cc0_library',
        'dimensions_m': [0.082, 0.082, 0.080],
        'pivot': 'bottom_center',
        'grasp_anchor_offset_m': [0.0, 0.0, 0.041],
        'collision_shape': 'sphere',
        'default_color_rgb': [0.88, 0.36, 0.03],
        'roughness': 0.48,
        'metallic': 0.0,
    },
    'mug': {
        'asset': 'mug',
        'title': 'Ceramic Coffee Mug',
        'license': 'CC0-1.0',
        'origin': 'procedural_cc0_library',
        'dimensions_m': [0.115, 0.084, 0.096],
        'pivot': 'bottom_center',
        'grasp_anchor_offset_m': [0.048, 0.0, 0.052],
        'collision_shape': 'cylinder',
        'default_color_rgb': [0.86, 0.84, 0.80],
        'roughness': 0.18,
        'metallic': 0.0,
    },
    'glass': {
        'asset': 'glass',
        'title': 'Drinking Glass Tumbler',
        'license': 'CC0-1.0',
        'origin': 'procedural_cc0_library',
        'dimensions_m': [0.074, 0.074, 0.118],
        'pivot': 'bottom_center',
        'grasp_anchor_offset_m': [0.0, 0.0, 0.062],
        'collision_shape': 'cylinder',
        'default_color_rgb': [0.90, 0.96, 0.98],
        'roughness': 0.05,
        'metallic': 0.0,
        'transmission': 0.88,
    },
    'book': {
        'asset': 'book',
        'title': 'Hardcover Book',
        'license': 'CC0-1.0',
        'origin': 'procedural_cc0_library',
        'dimensions_m': [0.160, 0.235, 0.032],
        'pivot': 'bottom_center',
        'grasp_anchor_offset_m': [0.0, 0.0, 0.016],
        'collision_shape': 'box',
        'default_color_rgb': [0.14, 0.22, 0.36],
        'roughness': 0.62,
        'metallic': 0.0,
    },
    'ball': {
        'asset': 'ball',
        'title': 'Play Ball',
        'license': 'CC0-1.0',
        'origin': 'procedural_cc0_library',
        'dimensions_m': [0.180, 0.180, 0.180],
        'pivot': 'bottom_center',
        'grasp_anchor_offset_m': [0.0, 0.0, 0.090],
        'collision_shape': 'sphere',
        'default_color_rgb': [0.18, 0.48, 0.78],
        'roughness': 0.42,
        'metallic': 0.0,
    },
    'key': {
        'asset': 'key',
        'title': 'Brass Door Key',
        'license': 'CC0-1.0',
        'origin': 'procedural_cc0_library',
        'dimensions_m': [0.064, 0.024, 0.005],
        'pivot': 'bottom_center',
        'grasp_anchor_offset_m': [-0.018, 0.0, 0.003],
        'collision_shape': 'box',
        'default_color_rgb': [0.76, 0.58, 0.22],
        'roughness': 0.26,
        'metallic': 0.92,
    },
    'screwdriver': {
        'asset': 'screwdriver',
        'title': 'Insulated Workshop Screwdriver',
        'license': 'CC0-1.0',
        'origin': 'procedural_cc0_library',
        'dimensions_m': [0.215, 0.028, 0.028],
        'pivot': 'bottom_center',
        'grasp_anchor_offset_m': [-0.055, 0.0, 0.014],
        'collision_shape': 'box',
        'default_color_rgb': [0.78, 0.16, 0.12],
        'roughness': 0.38,
        'metallic': 0.15,
    },
    'box': {
        'asset': 'box',
        'title': 'Cardboard Experiment Box',
        'license': 'CC0-1.0',
        'origin': 'procedural_cc0_library',
        'dimensions_m': [0.240, 0.180, 0.140],
        'pivot': 'bottom_center',
        'grasp_anchor_offset_m': [0.0, 0.0, 0.070],
        'collision_shape': 'box',
        'default_color_rgb': [0.58, 0.44, 0.28],
        'roughness': 0.82,
        'metallic': 0.0,
    },
    'bottle': {
        'asset': 'bottle',
        'title': 'Water Bottle',
        'license': 'CC0-1.0',
        'origin': 'procedural_cc0_library',
        'dimensions_m': [0.072, 0.072, 0.225],
        'pivot': 'bottom_center',
        'grasp_anchor_offset_m': [0.0, 0.0, 0.115],
        'collision_shape': 'cylinder',
        'default_color_rgb': [0.22, 0.52, 0.64],
        'roughness': 0.16,
        'metallic': 0.0,
    },
}

# Environment-native manipulable prop descriptors grounded in audited mesh names.
# Note: ``controls_tested`` defaults to False in static registry specs and is only flipped to True
# inside packaged metadata AFTER automated Blender control testing verifies each transform/constraint.
ENVIRONMENT_PROP_SPECS: dict[str, list[dict[str, Any]]] = {
    'R01': [
        {
            'semantic_id': 'PROP_R01_CALIBRATION_CASE',
            'mesh_pattern': 'R01 | Calibration Case',
            'category': 'calibration_equipment',
            'interaction': {'type': 'free_rigid'},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_R01_AIRLOCK_DOOR_L',
            'mesh_pattern': 'R01 | DoorBot L',
            'category': 'sliding_door',
            'interaction': {'type': 'slide_x', 'min_m': -0.85, 'max_m': 0.0},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_R01_AIRLOCK_DOOR_R',
            'mesh_pattern': 'R01 | DoorBot R',
            'category': 'sliding_door',
            'interaction': {'type': 'slide_x', 'min_m': 0.0, 'max_m': 0.85},
            'controls_tested': False,
        },
    ],
    'R02': [
        {
            'semantic_id': 'PROP_R02_CONVEYOR_PARCEL_01',
            'mesh_pattern': 'R02 | FlapSeam conv_parcel_1',
            'category': 'box',
            'interaction': {'type': 'slide_y', 'min_m': 0.0, 'max_m': 1.2},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_R02_UTILITY_BOX',
            'mesh_pattern': 'CC0 | utility_box_01_0',
            'category': 'control_panel',
            'interaction': {'type': 'visibility_and_transform'},
            'controls_tested': False,
        },
    ],
    'R03': [
        {
            'semantic_id': 'PROP_R03_SPECIMEN_TABLET',
            'mesh_pattern': 'R03 | Flat Tablet Body',
            'category': 'instrument',
            'interaction': {'type': 'free_rigid'},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_R03_SPECIMEN_PLANT',
            'mesh_pattern': 'CC0 | table_specimen_plant_0',
            'category': 'plant_specimen',
            'interaction': {'type': 'free_rigid'},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_R03_HATCH_CONTROL',
            'mesh_pattern': 'R03 | Left Manifold Box',
            'category': 'hatch_control',
            'interaction': {'type': 'visibility_and_transform'},
            'controls_tested': False,
        },
    ],
    'H01': [
        {
            'semantic_id': 'PROP_H01_BACK_DOOR',
            'mesh_pattern': 'H01 | BackDoor_-0.50',
            'category': 'door',
            'interaction': {'type': 'hinge_z', 'min_deg': 0.0, 'max_deg': 85.0},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_H01_CHAIR_1A',
            'mesh_pattern': 'H01 | Chair_1A | back_hoop',
            'category': 'chair',
            'interaction': {'type': 'free_rigid'},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_H01_PLANT_01',
            'mesh_pattern': 'CC0 | potted_plant_02_0',
            'category': 'decor_clutter',
            'interaction': {'type': 'free_rigid'},
            'controls_tested': False,
        },
    ],
    'H02': [
        {
            'semantic_id': 'PROP_H02_BANKERS_LAMP',
            'mesh_pattern': 'H02 | BankersLamp_L | base',
            'category': 'lamp',
            'interaction': {'type': 'free_rigid'},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_H02_SHELF_BOOKS',
            'mesh_pattern': 'H02 | BookGilt_E_NE_0_s0',
            'category': 'book',
            'interaction': {'type': 'free_rigid'},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_H02_PLANT_01',
            'mesh_pattern': 'CC0 | potted_plant_02_0',
            'category': 'decor_clutter',
            'interaction': {'type': 'free_rigid'},
            'controls_tested': False,
        },
    ],
    'K01': [
        {
            'semantic_id': 'PROP_K01_WOOD_BALL_01',
            'mesh_pattern': 'BasketC | wood_ball_0',
            'category': 'ball',
            'interaction': {'type': 'free_rigid'},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_K01_SORTER_BOX',
            'mesh_pattern': 'Montessori | sorter_box',
            'category': 'toy',
            'interaction': {'type': 'free_rigid'},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_K01_PLAYKITCHEN_DOOR',
            'mesh_pattern': 'PlayKitchen | door_cupboard',
            'category': 'hinged_door',
            'interaction': {'type': 'hinge_z', 'min_deg': 0.0, 'max_deg': 95.0},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_K01_BLOCK_BRIDGE',
            'mesh_pattern': 'BlockTower | bridge1',
            'category': 'building_block',
            'interaction': {'type': 'free_rigid'},
            'controls_tested': False,
        },
    ],
    'K02': [
        {
            'semantic_id': 'PROP_K02_SANDBUCKET',
            'mesh_pattern': 'Sandpit | bucket_wire_bail',
            'category': 'toy',
            'interaction': {'type': 'free_rigid'},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_K02_PARK_BENCH',
            'mesh_pattern': 'CC0 | painted_wooden_bench_0',
            'category': 'seating',
            'interaction': {'type': 'free_rigid'},
            'controls_tested': False,
        },
    ],
    'K03': [
        {
            'semantic_id': 'PROP_K03_PENCIL_CUP',
            'mesh_pattern': 'Art | pencil_cup',
            'category': 'art_supply',
            'interaction': {'type': 'free_rigid'},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_K03_STORY_BOOK',
            'mesh_pattern': 'Den | book_0',
            'category': 'book',
            'interaction': {'type': 'free_rigid'},
            'controls_tested': False,
        },
    ],
    'S01': [
        {
            'semantic_id': 'PROP_S01_TRASH_CAN',
            'mesh_pattern': 'CC0 | trash_can_clean_0',
            'category': 'street_furniture',
            'interaction': {'type': 'free_rigid'},
            'controls_tested': False,
        },
    ],
    'S02': [
        {
            'semantic_id': 'PROP_S02_BALL_BUCKET',
            'mesh_pattern': 'Practice Prop | bucket balls',
            'category': 'sports_equipment',
            'interaction': {'type': 'free_rigid'},
            'controls_tested': False,
        },
    ],
    'S03': [
        {
            'semantic_id': 'PROP_S03_PARCEL_BOX',
            'mesh_pattern': 'Parcel Box | body',
            'category': 'parcel',
            'interaction': {'type': 'free_rigid'},
            'controls_tested': False,
        },
    ],
    'S04': [
        {
            'semantic_id': 'PROP_S04_STAR_ATLAS',
            'mesh_pattern': 'Obs | Atlas Paper Block',
            'category': 'book',
            'interaction': {'type': 'free_rigid'},
            'controls_tested': False,
        },
    ],
    'S05': [
        {
            'semantic_id': 'PROP_S05_GALLERY_PLANT',
            'mesh_pattern': 'CC0 | potted_plant_02_0',
            'category': 'decor_clutter',
            'interaction': {'type': 'free_rigid'},
            'controls_tested': False,
        },
    ],
    'L01': [
        {
            'semantic_id': 'PROP_L01_LIFT_DOOR_L',
            'mesh_pattern': 'Elevator | door L',
            'category': 'sliding_door',
            'interaction': {'type': 'slide_x', 'min_m': -0.80, 'max_m': 0.0},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_L01_LIFT_DOOR_R',
            'mesh_pattern': 'Elevator | door R',
            'category': 'sliding_door',
            'interaction': {'type': 'slide_x', 'min_m': 0.0, 'max_m': 0.80},
            'controls_tested': False,
        },
    ],
    'L02': [
        {
            'semantic_id': 'PROP_L02_LIFT_DOOR_L',
            'mesh_pattern': 'Elevator | door L',
            'category': 'sliding_door',
            'interaction': {'type': 'slide_x', 'min_m': -0.80, 'max_m': 0.0},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_L02_LIFT_DOOR_R',
            'mesh_pattern': 'Elevator | door R',
            'category': 'sliding_door',
            'interaction': {'type': 'slide_x', 'min_m': 0.0, 'max_m': 0.80},
            'controls_tested': False,
        },
    ],
    'L03': [
        {
            'semantic_id': 'PROP_L03_LIFT_DOOR_L',
            'mesh_pattern': 'Elevator | door L',
            'category': 'sliding_door',
            'interaction': {'type': 'slide_x', 'min_m': -0.80, 'max_m': 0.0},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_L03_LIFT_DOOR_R',
            'mesh_pattern': 'Elevator | door R',
            'category': 'sliding_door',
            'interaction': {'type': 'slide_x', 'min_m': 0.0, 'max_m': 0.80},
            'controls_tested': False,
        },
    ],
    'L04': [
        {
            'semantic_id': 'PROP_L04_LIFT_DOOR_L',
            'mesh_pattern': 'Elevator | door L',
            'category': 'sliding_door',
            'interaction': {'type': 'slide_x', 'min_m': -0.80, 'max_m': 0.0},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_L04_LIFT_DOOR_R',
            'mesh_pattern': 'Elevator | door R',
            'category': 'sliding_door',
            'interaction': {'type': 'slide_x', 'min_m': 0.0, 'max_m': 0.80},
            'controls_tested': False,
        },
    ],
    'H03': [
        {
            'semantic_id': 'PROP_H03_FRONT_DOOR',
            'mesh_pattern': 'H03_Front_Door',
            'category': 'hinged_door',
            'interaction': {'type': 'hinge_z', 'min_deg': 0.0, 'max_deg': 85.0},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_H03_CAR_DOOR_DRIVER',
            'mesh_pattern': 'H03_Car_Door_Driver',
            'category': 'vehicle_door',
            'interaction': {'type': 'hinge_z', 'min_deg': 0.0, 'max_deg': 62.0},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_H03_CAR_BOOT_HATCH',
            'mesh_pattern': 'H03_Car_Boot_Hatch',
            'category': 'vehicle_boot',
            'interaction': {'type': 'hinge_x', 'min_deg': 0.0, 'max_deg': 75.0},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_H03_CAR_BONNET_HOOD',
            'mesh_pattern': 'H03_Car_Bonnet_Hood',
            'category': 'vehicle_bonnet',
            'interaction': {'type': 'hinge_x', 'min_deg': 0.0, 'max_deg': 48.0},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_H03_CAR_REVERSE_TRACK',
            'mesh_pattern': 'H03_Car_Root',
            'category': 'vehicle_root',
            'interaction': {'type': 'slide_y', 'min_m': -5.5, 'max_m': 0.0},
            'controls_tested': False,
        },
    ],
    'H04': [
        {
            'semantic_id': 'PROP_H04_CAR_DOOR_DRIVER',
            'mesh_pattern': 'H04_Car_Door_Driver',
            'category': 'vehicle_door',
            'interaction': {'type': 'hinge_z', 'min_deg': 0.0, 'max_deg': 62.0},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_H04_CAR_BOOT_HATCH',
            'mesh_pattern': 'H04_Car_Boot_Hatch',
            'category': 'vehicle_boot',
            'interaction': {'type': 'hinge_x', 'min_deg': 0.0, 'max_deg': 75.0},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_H04_CAR_BONNET_HOOD',
            'mesh_pattern': 'H04_Car_Bonnet_Hood',
            'category': 'vehicle_bonnet',
            'interaction': {'type': 'hinge_x', 'min_deg': 0.0, 'max_deg': 48.0},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_H04_CAR_REVERSE_TRACK',
            'mesh_pattern': 'H04_Car_Root',
            'category': 'vehicle_root',
            'interaction': {'type': 'slide_y', 'min_m': -4.5, 'max_m': 0.0},
            'controls_tested': False,
        },
        {
            'semantic_id': 'PROP_H04_SHOPPING_TROLLEY',
            'mesh_pattern': 'H04_Trolley_Root',
            'category': 'trolley',
            'interaction': {'type': 'slide_y', 'min_m': -2.0, 'max_m': 0.0},
            'controls_tested': False,
        },
    ],
}


def list_common_props() -> list[dict[str, Any]]:
    """Return all reusable CC0 common prop specifications."""
    return [copy.deepcopy(COMMON_PROP_LIBRARY[k]) for k in sorted(COMMON_PROP_LIBRARY)]


def get_common_prop(asset_name: str) -> dict[str, Any]:
    """Look up a reusable CC0 common prop by identifier."""
    if not isinstance(asset_name, str) or asset_name not in COMMON_PROP_LIBRARY:
        known = ', '.join(sorted(COMMON_PROP_LIBRARY))
        raise KeyError(f'Unknown common prop {asset_name!r}. Available common props: {known}')
    return copy.deepcopy(COMMON_PROP_LIBRARY[asset_name])


def get_environment_props(env_id: str) -> list[dict[str, Any]]:
    """Return environment-native manipulable prop descriptors (accepts E01-E17 or R01-L04)."""
    from .registry import resolve_env_alias
    key = resolve_env_alias(env_id)
    return copy.deepcopy(ENVIRONMENT_PROP_SPECS.get(key, []))


def compute_constraint_offset(
    interaction: dict[str, Any],
    normalized_open: float,
) -> dict[str, Any]:
    """Map a normalized control value ``[0.0, 1.0]`` onto a constrained hinge or slide delta.

    Clamps out-of-range values and explicitly flags ``clamped = True`` so departures are recorded.
    """
    if not isinstance(normalized_open, (int, float)) or isinstance(normalized_open, bool) or not math.isfinite(float(normalized_open)):
        raise ValueError(f'Control value must be a finite number: {normalized_open!r}')
    raw = float(normalized_open)
    clamped_val = max(0.0, min(1.0, raw))
    was_clamped = abs(clamped_val - raw) > 1e-9

    itype = interaction.get('type', 'free_rigid')
    if itype == 'hinge_x':
        lo = float(interaction.get('min_deg', 0.0))
        hi = float(interaction.get('max_deg', 75.0))
        deg = lo + (hi - lo) * clamped_val
        return {
            'type': itype,
            'normalized_value': round(clamped_val, 4),
            'clamped': was_clamped,
            'rotation_x_deg': round(deg, 3),
            'rotation_z_deg': 0.0,
            'translation_delta_m': [0.0, 0.0, 0.0],
        }
    if itype == 'hinge_z':
        lo = float(interaction.get('min_deg', 0.0))
        hi = float(interaction.get('max_deg', 90.0))
        deg = lo + (hi - lo) * clamped_val
        return {
            'type': itype,
            'normalized_value': round(clamped_val, 4),
            'clamped': was_clamped,
            'rotation_x_deg': 0.0,
            'rotation_z_deg': round(deg, 3),
            'translation_delta_m': [0.0, 0.0, 0.0],
        }
    if itype in ('slide_x', 'slide_y', 'slide_z'):
        lo = float(interaction.get('min_m', 0.0))
        hi = float(interaction.get('max_m', 0.8))
        # When min_m < 0 and max_m == 0 (left door), open=1 slides to min_m; otherwise slides to max_m
        dist = (lo * clamped_val) if (lo < 0.0 and abs(hi) < 1e-9) else (lo + (hi - lo) * clamped_val)
        delta = [0.0, 0.0, 0.0]
        axis_idx = {'slide_x': 0, 'slide_y': 1, 'slide_z': 2}[itype]
        delta[axis_idx] = round(dist, 4)
        return {
            'type': itype,
            'normalized_value': round(clamped_val, 4),
            'clamped': was_clamped,
            'rotation_z_deg': 0.0,
            'translation_delta_m': delta,
        }
    return {
        'type': itype,
        'normalized_value': round(clamped_val, 4),
        'clamped': was_clamped,
        'rotation_z_deg': 0.0,
        'translation_delta_m': [0.0, 0.0, 0.0],
    }


def validate_rgb_color(color: Any) -> list[float]:
    """Validate a finite linear/sRGB 3-element colour vector in ``[0.0, 1.0]``."""
    if not isinstance(color, (list, tuple)) or len(color) != 3:
        raise ValueError(f'Prop/material colour must be a 3-element RGB list: {color!r}')
    out: list[float] = []
    for c in color:
        if not isinstance(c, (int, float)) or isinstance(c, bool) or not math.isfinite(float(c)):
            raise ValueError(f'Invalid RGB channel value: {c!r}')
        fc = float(c)
        if not (0.0 <= fc <= 1.0):
            raise ValueError(f'RGB channel out of [0.0, 1.0]: {fc!r}')
        out.append(round(fc, 4))
    return out
