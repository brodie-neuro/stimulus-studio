# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Standardised metre-scale spatial staging, markers, and standing-volume clearance checks.

Uses generic geometric proxies only (never loads or modifies production characters).
All coordinates follow right-handed metres (+X right, +Y forward, +Z up, floor Z = 0.000 m).
"""
from __future__ import annotations

import copy
import math
from typing import Any

STANDARD_MARKER_IDS: tuple[str, ...] = (
    'ACTOR_SPAWN_01',
    'ACTOR_SPAWN_02',
    'ACTOR_SPAWN_03',
    'ACTOR_EXIT_01',
    'PROP_ANCHOR_01',
    'PROP_ANCHOR_02',
    'PROP_ANCHOR_03',
    'INTERACTION_TABLE_01',
    'INTERACTION_DOOR_01',
    'WALKABLE_AREA',
    'COLLISION_VOLUME',
)

DEFAULT_ADULT_PROXY = {
    'label': 'generic_adult_cylinder_proxy',
    'height_m': 1.78,
    'radius_m': 0.28,
    'foot_radius_m': 0.22,
    'eye_height_m': 1.62,
    'head_margin_m': 0.10,
    'max_floor_spread_m': 0.03,
}

DEFAULT_CHILD_PROXY = {
    'label': 'generic_child_cylinder_proxy',
    'height_m': 1.22,
    'radius_m': 0.22,
    'foot_radius_m': 0.17,
    'eye_height_m': 1.10,
    'head_margin_m': 0.08,
    'max_floor_spread_m': 0.03,
}

# Empirically validated staging defaults across all 17 canonical environments (metres).
# Furniture is never moved unnecessarily; spawn positions are verified around established geometry.
ENVIRONMENT_STAGING_SPECS: dict[str, dict[str, Any]] = {
    'R01': {
        'proxy': 'adult',
        'floor_z_m': 0.002,
        'camera_azimuth_deg': 0.0,
        'ACTOR_SPAWN_01': [0.0, 0.0, 0.002],
        'ACTOR_SPAWN_02': [-1.0, -0.5, 0.001],
        'ACTOR_SPAWN_03': [1.0, -0.5, 0.001],
        'ACTOR_EXIT_01': [-2.8, 3.8, 0.001],
        'PROP_ANCHOR_01': [2.6, 1.5, 0.86],
        'PROP_ANCHOR_02': [-1.2, 0.6, 0.001],
        'PROP_ANCHOR_03': [1.2, 0.6, 0.001],
        'INTERACTION_TABLE_01': [3.07, 3.45, 0.86],
        'INTERACTION_DOOR_01': [-2.99, 4.35, 0.0],
        'WALKABLE_AREA': {'center': [0.0, 0.0, 0.002], 'size': [4.8, 6.0, 0.02]},
        'COLLISION_VOLUME': {'center': [0.0, 0.0, 1.4], 'size': [6.4, 8.0, 2.8]},
    },
    'R02': {
        'proxy': 'adult',
        'floor_z_m': 0.001,
        'camera_azimuth_deg': 0.0,
        'ACTOR_SPAWN_01': [0.0, 0.0, 0.001],
        'ACTOR_SPAWN_02': [-1.2, -1.0, 0.001],
        'ACTOR_SPAWN_03': [1.2, -1.0, 0.001],
        'ACTOR_EXIT_01': [0.0, 7.6, 0.001],
        'PROP_ANCHOR_01': [2.8, -0.58, 0.88],
        'PROP_ANCHOR_02': [-1.5, 0.8, 0.001],
        'PROP_ANCHOR_03': [1.5, 0.8, 0.001],
        'INTERACTION_TABLE_01': [2.8, -0.58, 0.88],
        'INTERACTION_DOOR_01': [0.0, 8.6, 0.0],
        'WALKABLE_AREA': {'center': [0.0, 0.5, 0.001], 'size': [4.6, 10.0, 0.02]},
        'COLLISION_VOLUME': {'center': [0.0, 1.0, 2.2], 'size': [9.0, 14.0, 4.4]},
    },
    'R03': {
        'proxy': 'adult',
        'floor_z_m': 0.001,
        'camera_azimuth_deg': 0.0,
        'ACTOR_SPAWN_01': [0.0, 0.0, 0.001],
        'ACTOR_SPAWN_02': [-0.8, -1.0, 0.001],
        'ACTOR_SPAWN_03': [0.8, -1.0, 0.001],
        'ACTOR_EXIT_01': [0.0, 3.2, 0.001],
        'PROP_ANCHOR_01': [1.95, 0.35, 0.90],
        'PROP_ANCHOR_02': [1.95, -0.35, 0.90],
        'PROP_ANCHOR_03': [-1.0, 0.5, 0.001],
        'INTERACTION_TABLE_01': [2.05, 0.0, 0.90],
        'INTERACTION_DOOR_01': [0.0, 3.92, 0.0],
        'WALKABLE_AREA': {'center': [0.0, 0.0, 0.001], 'size': [2.8, 5.8, 0.02]},
        'COLLISION_VOLUME': {'center': [0.0, 0.0, 1.5], 'size': [4.8, 7.6, 3.0]},
    },
    'H01': {
        'proxy': 'adult',
        'floor_z_m': 0.0,
        'camera_azimuth_deg': 0.0,
        'ACTOR_SPAWN_01': [0.0, 0.0, 0.0],
        'ACTOR_SPAWN_02': [0.8, -1.0, 0.0],
        'ACTOR_SPAWN_03': [-0.8, -1.0, 0.0],
        'ACTOR_EXIT_01': [0.0, -3.2, 0.0],
        'PROP_ANCHOR_01': [-2.42, -0.25, 0.743],
        'PROP_ANCHOR_02': [0.2, 1.55, 0.92],
        'PROP_ANCHOR_03': [1.1, 1.55, 0.92],
        'INTERACTION_TABLE_01': [-2.42, -0.25, 0.743],
        'INTERACTION_DOOR_01': [-0.5, 2.92, 0.0],
        'WALKABLE_AREA': {'center': [0.2, -0.6, 0.0], 'size': [3.4, 4.4, 0.02]},
        'COLLISION_VOLUME': {'center': [0.0, 0.0, 1.6], 'size': [6.6, 7.0, 3.2]},
    },
    'H02': {
        'proxy': 'adult',
        'floor_z_m': 0.0,
        'camera_azimuth_deg': 0.0,
        # Validated clear of central reading table (0.76m @ origin) and 12mm rug
        'ACTOR_SPAWN_01': [0.0, -1.0, 0.0],
        'ACTOR_SPAWN_02': [-0.8, -1.0, 0.0],
        'ACTOR_SPAWN_03': [0.0, -1.5, 0.0],
        'ACTOR_EXIT_01': [0.0, -3.2, 0.0],
        'PROP_ANCHOR_01': [0.0, 0.0, 0.76],
        'PROP_ANCHOR_02': [-0.65, 0.15, 0.76],
        'PROP_ANCHOR_03': [0.65, 0.15, 0.76],
        'INTERACTION_TABLE_01': [0.0, 0.0, 0.76],
        'INTERACTION_DOOR_01': [0.0, -3.8, 0.0],
        'WALKABLE_AREA': {'center': [0.0, -1.6, 0.0], 'size': [3.2, 2.4, 0.02]},
        'COLLISION_VOLUME': {'center': [0.0, 0.0, 1.8], 'size': [7.4, 8.0, 3.6]},
        'surface_notes': 'Reading table top sits at Z~0.76 m over a 12 mm woven rug at (0,0); ACTOR_SPAWN_01 is placed at clear floor (0.0, -1.0, 0.0).',
    },
    'K01': {
        'proxy': 'child',
        'floor_z_m': 0.013,
        'camera_azimuth_deg': 0.0,
        # Validated clear of play stool (0.292m @ origin) and south rug-edge seam; 0.000m floor spread on 13mm rug
        'ACTOR_SPAWN_01': [0.0, -0.45, 0.013],
        'ACTOR_SPAWN_02': [0.0, 1.0, 0.013],
        'ACTOR_SPAWN_03': [-0.3, 0.8, 0.013],
        'ACTOR_EXIT_01': [0.0, -2.5, 0.0],
        'PROP_ANCHOR_01': [2.87, 0.65, 0.54],
        'PROP_ANCHOR_02': [0.62, 0.56, 0.013],
        'PROP_ANCHOR_03': [-0.93, 2.4, 0.013],
        'INTERACTION_TABLE_01': [2.87, 0.65, 0.54],
        'INTERACTION_DOOR_01': [2.68, 0.92, 0.24],
        'WALKABLE_AREA': {'center': [0.0, 0.2, 0.013], 'size': [3.0, 3.2, 0.02]},
        'COLLISION_VOLUME': {'center': [0.0, 0.0, 1.4], 'size': [6.2, 6.4, 2.8]},
        'surface_notes': 'Play stool sits at Z~0.292 m at (0,0); independent foot-area testing refined candidate (0,-0.5) (rug edge seam) to flat 13 mm woven rug point (0.0, -0.45, 0.013) with 0.000 m height spread.',
    },
    'K02': {
        'proxy': 'child',
        'floor_z_m': 0.0,
        'camera_azimuth_deg': 0.0,
        'ACTOR_SPAWN_01': [0.0, 0.0, 0.0],
        'ACTOR_SPAWN_02': [-1.0, -1.0, 0.0],
        'ACTOR_SPAWN_03': [1.0, -1.0, 0.0],
        'ACTOR_EXIT_01': [0.0, -5.0, 0.0],
        'PROP_ANCHOR_01': [3.0, -1.22, 0.0],
        'PROP_ANCHOR_02': [-1.2, -0.5, 0.0],
        'PROP_ANCHOR_03': [1.2, -0.5, 0.0],
        'INTERACTION_TABLE_01': [6.0, 2.1, 0.656],
        'INTERACTION_DOOR_01': [0.0, -6.0, 0.0],
        'WALKABLE_AREA': {'center': [0.0, -1.2, 0.0], 'size': [6.0, 6.0, 0.02]},
        'COLLISION_VOLUME': {'center': [0.0, 0.0, 2.5], 'size': [14.0, 14.0, 5.0]},
    },
    'K03': {
        'proxy': 'child',
        'floor_z_m': 0.0,
        'camera_azimuth_deg': 0.0,
        'ACTOR_SPAWN_01': [0.0, 0.0, 0.0],
        'ACTOR_SPAWN_02': [-0.6, -0.5, 0.0],
        'ACTOR_SPAWN_03': [0.6, -0.5, 0.0],
        'ACTOR_EXIT_01': [0.0, -1.8, 0.0],
        'PROP_ANCHOR_01': [1.74, -0.04, 0.54],
        'PROP_ANCHOR_02': [0.94, 0.1, 0.29],
        'PROP_ANCHOR_03': [-1.1, 0.4, 0.0],
        'INTERACTION_TABLE_01': [1.74, 0.15, 0.54],
        'INTERACTION_DOOR_01': [0.0, -2.0, 0.0],
        'WALKABLE_AREA': {'center': [0.0, -0.2, 0.0], 'size': [2.6, 2.6, 0.02]},
        'COLLISION_VOLUME': {'center': [0.0, 0.0, 1.3], 'size': [4.6, 4.4, 2.6]},
    },
    'S01': {
        'proxy': 'adult',
        'floor_z_m': 0.009,
        'camera_azimuth_deg': 0.0,
        # Origin (0,0) is occupied by parked vehicle; pedestrian crossing at Y=-4.95 is clear
        'ACTOR_SPAWN_01': [0.0, -4.95, 0.009],
        'ACTOR_SPAWN_02': [-1.2, -4.95, 0.0],
        'ACTOR_SPAWN_03': [1.2, -4.95, 0.0],
        'ACTOR_EXIT_01': [-3.8, -4.95, 0.12],
        'PROP_ANCHOR_01': [4.70, -7.57, 0.0],
        'PROP_ANCHOR_02': [-1.0, -3.5, 0.0],
        'PROP_ANCHOR_03': [1.0, -3.5, 0.0],
        'INTERACTION_TABLE_01': [-5.55, -8.8, 0.48],
        'INTERACTION_DOOR_01': [-5.5, -4.95, 0.12],
        'WALKABLE_AREA': {'center': [0.0, -4.95, 0.009], 'size': [6.0, 2.6, 0.02]},
        'COLLISION_VOLUME': {'center': [0.0, -5.0, 2.5], 'size': [16.0, 16.0, 5.0]},
    },
    'S02': {
        'proxy': 'adult',
        'floor_z_m': 0.014,
        'camera_azimuth_deg': 0.0,
        'ACTOR_SPAWN_01': [0.0, 0.0, 0.014],
        'ACTOR_SPAWN_02': [-1.0, -1.0, 0.0],
        'ACTOR_SPAWN_03': [1.0, -1.0, 0.0],
        'ACTOR_EXIT_01': [4.0, -3.0, 0.0],
        'PROP_ANCHOR_01': [1.4, 0.5, 0.0],
        'PROP_ANCHOR_02': [-1.4, 0.5, 0.0],
        'PROP_ANCHOR_03': [0.0, 1.5, 0.0],
        'INTERACTION_TABLE_01': [7.4, 3.81, 0.40],
        'INTERACTION_DOOR_01': [0.0, -6.0, 0.0],
        'WALKABLE_AREA': {'center': [0.0, 0.0, 0.0], 'size': [12.0, 12.0, 0.02]},
        'COLLISION_VOLUME': {'center': [0.0, 0.0, 3.0], 'size': [24.0, 24.0, 6.0]},
    },
    'S03': {
        'proxy': 'adult',
        'floor_z_m': 0.0,
        'camera_azimuth_deg': 180.0,  # Porch faces +Y towards garden path
        'ACTOR_SPAWN_01': [0.0, 1.5, 0.0],
        'ACTOR_SPAWN_02': [0.0, 0.5, 0.18],
        'ACTOR_SPAWN_03': [-0.8, 1.5, 0.0],
        'ACTOR_EXIT_01': [0.0, 4.2, 0.0],
        'PROP_ANCHOR_01': [1.1, 0.38, 0.60],
        'PROP_ANCHOR_02': [0.45, 0.50, 0.18],
        'PROP_ANCHOR_03': [-0.45, 0.50, 0.18],
        'INTERACTION_TABLE_01': [1.1, 0.38, 0.60],
        'INTERACTION_DOOR_01': [0.0, 0.0, 0.18],
        'WALKABLE_AREA': {'center': [0.0, 2.0, 0.0], 'size': [2.4, 3.2, 0.02]},
        'COLLISION_VOLUME': {'center': [0.0, 1.5, 1.8], 'size': [6.0, 6.0, 3.6]},
    },
    'S04': {
        'proxy': 'adult',
        'floor_z_m': 0.003,
        'camera_azimuth_deg': 0.0,
        'ACTOR_SPAWN_01': [0.0, -1.5, 0.003],
        'ACTOR_SPAWN_02': [-0.8, -1.5, 0.003],
        'ACTOR_SPAWN_03': [0.8, -1.5, 0.003],
        'ACTOR_EXIT_01': [0.0, -3.2, 0.003],
        'PROP_ANCHOR_01': [1.58, -0.13, 1.09],
        'PROP_ANCHOR_02': [-1.0, -0.5, 0.003],
        'PROP_ANCHOR_03': [1.0, -0.5, 0.003],
        'INTERACTION_TABLE_01': [1.48, -0.02, 1.09],
        'INTERACTION_DOOR_01': [0.0, -3.8, 0.003],
        'WALKABLE_AREA': {'center': [0.0, -1.6, 0.003], 'size': [3.6, 2.4, 0.02]},
        'COLLISION_VOLUME': {'center': [0.0, 0.0, 2.2], 'size': [8.0, 8.0, 4.4]},
    },
    'S05': {
        'proxy': 'adult',
        'floor_z_m': 0.0,
        'camera_azimuth_deg': 0.0,
        'ACTOR_SPAWN_01': [0.0, 0.0, 0.0],
        'ACTOR_SPAWN_02': [-0.8, -1.0, 0.0],
        'ACTOR_SPAWN_03': [0.8, -1.0, 0.0],
        'ACTOR_EXIT_01': [0.0, -3.2, 0.0],
        'PROP_ANCHOR_01': [-1.36, -1.13, 0.46],
        'PROP_ANCHOR_02': [0.9, 0.8, 0.0],
        'PROP_ANCHOR_03': [-0.9, 0.8, 0.0],
        'INTERACTION_TABLE_01': [-1.36, -1.13, 0.46],
        'INTERACTION_DOOR_01': [0.0, -3.8, 0.0],
        'WALKABLE_AREA': {'center': [0.0, -0.5, 0.0], 'size': [3.6, 4.4, 0.02]},
        'COLLISION_VOLUME': {'center': [0.0, 0.0, 2.0], 'size': [7.0, 8.0, 4.0]},
    },
    'L01': {
        'proxy': 'adult',
        'floor_z_m': 0.0,
        'camera_azimuth_deg': 180.0,  # Lift lobby camera sits at +Y looking toward lift doors at Y=-2.45
        'ACTOR_SPAWN_01': [0.0, 0.0, 0.0],
        'ACTOR_SPAWN_02': [0.0, -1.2, 0.0],
        'ACTOR_SPAWN_03': [0.0, -3.5, 0.0],
        'ACTOR_EXIT_01': [0.0, -3.8, 0.0],
        'PROP_ANCHOR_01': [2.28, -1.74, 0.45],
        'PROP_ANCHOR_02': [-0.9, -0.5, 0.0],
        'PROP_ANCHOR_03': [0.9, -0.5, 0.0],
        'INTERACTION_TABLE_01': [2.28, -1.74, 0.45],
        'INTERACTION_DOOR_01': [0.0, -2.45, 0.0],
        'WALKABLE_AREA': {'center': [0.0, -0.8, 0.0], 'size': [3.4, 3.6, 0.02]},
        'COLLISION_VOLUME': {'center': [0.0, -1.2, 1.5], 'size': [6.4, 7.6, 3.0]},
    },
    'L02': {
        'proxy': 'adult',
        'floor_z_m': 0.0,
        'camera_azimuth_deg': 180.0,
        'ACTOR_SPAWN_01': [0.0, 0.0, 0.0],
        'ACTOR_SPAWN_02': [0.0, -1.2, 0.0],
        'ACTOR_SPAWN_03': [0.0, -3.5, 0.0],
        'ACTOR_EXIT_01': [0.0, -3.8, 0.0],
        'PROP_ANCHOR_01': [2.4, -1.72, 0.44],
        'PROP_ANCHOR_02': [-0.9, -0.5, 0.0],
        'PROP_ANCHOR_03': [0.9, -0.5, 0.0],
        'INTERACTION_TABLE_01': [2.4, -1.72, 0.44],
        'INTERACTION_DOOR_01': [0.0, -2.45, 0.0],
        'WALKABLE_AREA': {'center': [0.0, -0.8, 0.0], 'size': [3.4, 3.6, 0.02]},
        'COLLISION_VOLUME': {'center': [0.0, -1.2, 1.5], 'size': [6.4, 7.6, 3.0]},
    },
    'L03': {
        'proxy': 'adult',
        'floor_z_m': 0.0,
        'camera_azimuth_deg': 180.0,
        'ACTOR_SPAWN_01': [0.0, 0.0, 0.0],
        'ACTOR_SPAWN_02': [0.0, -1.2, 0.0],
        'ACTOR_SPAWN_03': [0.0, -3.5, 0.0],
        'ACTOR_EXIT_01': [0.0, -3.8, 0.0],
        'PROP_ANCHOR_01': [2.35, -1.55, 0.46],
        'PROP_ANCHOR_02': [-0.9, -0.5, 0.0],
        'PROP_ANCHOR_03': [0.9, -0.5, 0.0],
        'INTERACTION_TABLE_01': [2.35, -1.55, 0.46],
        'INTERACTION_DOOR_01': [0.0, -2.45, 0.0],
        'WALKABLE_AREA': {'center': [0.0, -0.8, 0.0], 'size': [3.4, 3.6, 0.02]},
        'COLLISION_VOLUME': {'center': [0.0, -1.2, 1.5], 'size': [6.4, 7.6, 3.0]},
    },
    'L04': {
        'proxy': 'adult',
        'floor_z_m': 0.0,
        'camera_azimuth_deg': 180.0,
        'ACTOR_SPAWN_01': [0.0, 0.0, 0.0],
        'ACTOR_SPAWN_02': [0.0, -1.2, 0.0],
        'ACTOR_SPAWN_03': [0.0, -3.5, 0.0],
        'ACTOR_EXIT_01': [0.0, -3.8, 0.0],
        'PROP_ANCHOR_01': [2.38, -1.72, 0.483],
        'PROP_ANCHOR_02': [-0.9, -0.5, 0.0],
        'PROP_ANCHOR_03': [0.9, -0.5, 0.0],
        'INTERACTION_TABLE_01': [2.38, -1.72, 0.483],
        'INTERACTION_DOOR_01': [0.0, -2.45, 0.0],
        'WALKABLE_AREA': {'center': [0.0, -0.8, 0.0], 'size': [3.4, 3.6, 0.02]},
        'COLLISION_VOLUME': {'center': [0.0, -1.2, 1.5], 'size': [6.4, 7.6, 3.0]},
    },
    'H03': {
        'proxy': 'adult',
        'floor_z_m': 0.0,
        'camera_azimuth_deg': 0.0,
        'ACTOR_SPAWN_01': [0.0, 0.0, 0.0],
        'ACTOR_SPAWN_02': [-0.35, 3.42, 0.0],
        'ACTOR_SPAWN_03': [0.10, 0.75, 0.0],
        'ACTOR_EXIT_01': [0.0, -4.8, 0.0],
        'PROP_ANCHOR_01': [0.10, 0.75, 0.0],
        'PROP_ANCHOR_02': [1.55, -2.10, 0.0],
        'PROP_ANCHOR_03': [-0.35, 3.42, 0.0],
        'INTERACTION_TABLE_01': [1.55, -2.10, 0.68],
        'INTERACTION_DOOR_01': [-0.79, 4.598, 0.124],
        'WALKABLE_AREA': {'center': [-0.5, 0.2, 0.0], 'size': [2.2, 7.6, 0.02]},
        'COLLISION_VOLUME': {'center': [0.0, 0.0, 2.4], 'size': [14.0, 18.0, 4.8]},
    },
    'H04': {
        'proxy': 'adult',
        'floor_z_m': 0.0,
        'camera_azimuth_deg': 0.0,
        'ACTOR_SPAWN_01': [0.0, 0.0, 0.0],
        'ACTOR_SPAWN_02': [0.35, 3.10, 0.0],
        'ACTOR_SPAWN_03': [1.65, 0.45, 0.0],
        'ACTOR_EXIT_01': [9.45, 7.60, 0.12],
        'PROP_ANCHOR_01': [1.65, 0.45, 0.0],
        'PROP_ANCHOR_02': [-1.15, 1.85, 0.85],
        'PROP_ANCHOR_03': [0.35, 3.10, 0.0],
        'INTERACTION_TABLE_01': [1.65, 0.45, 0.68],
        'INTERACTION_DOOR_01': [0.7648, 3.721, 0.56],
        'WALKABLE_AREA': {'center': [0.0, -1.5, 0.0], 'size': [10.0, 8.0, 0.02]},
        'COLLISION_VOLUME': {'center': [0.0, 0.0, 2.8], 'size': [24.0, 24.0, 5.6]},
    },
}


def get_staging_spec(env_id: str) -> dict[str, Any]:
    """Return the validated staging marker specification for a canonical environment (accepts E01-E17 or R01-L04)."""
    from .registry import resolve_env_alias
    key = resolve_env_alias(env_id)
    if key not in ENVIRONMENT_STAGING_SPECS:
        raise KeyError(f'No built-in staging spec for environment {env_id!r}')
    return copy.deepcopy(ENVIRONMENT_STAGING_SPECS[key])


def get_proxy_spec(kind: str = 'adult') -> dict[str, Any]:
    """Return a generic geometric actor proxy specification (never a production character)."""
    if kind == 'adult':
        return dict(DEFAULT_ADULT_PROXY)
    if kind == 'child':
        return dict(DEFAULT_CHILD_PROXY)
    raise ValueError(f'Unknown proxy kind {kind!r}; expected "adult" or "child"')


def check_floor_contact(
    object_z_min_m: float,
    floor_z_m: float,
    *,
    tolerance_m: float = 0.005,
) -> dict[str, Any]:
    """Verify whether a placed actor or prop rests on the support surface without floating or sinking."""
    gap = float(object_z_min_m) - float(floor_z_m)
    if abs(gap) <= tolerance_m:
        status = 'contact'
    elif gap > tolerance_m:
        status = 'floating'
    else:
        status = 'penetrating'
    return {
        'ok': status == 'contact',
        'status': status,
        'object_z_min_m': round(float(object_z_min_m), 5),
        'floor_z_m': round(float(floor_z_m), 5),
        'signed_gap_m': round(gap, 5),
        'tolerance_m': tolerance_m,
    }


def _cylinder_aabb_intersects(
    cx: float,
    cy: float,
    z_min: float,
    z_max: float,
    radius: float,
    box_min: tuple[float, float, float],
    box_max: tuple[float, float, float],
) -> bool:
    """Exact vertical-cylinder vs axis-aligned bounding-box intersection test."""
    if box_max[2] <= z_min or box_min[2] >= z_max:
        return False
    nearest_x = max(box_min[0], min(cx, box_max[0]))
    nearest_y = max(box_min[1], min(cy, box_max[1]))
    dx = cx - nearest_x
    dy = cy - nearest_y
    return (dx * dx + dy * dy) < (radius * radius)


def evaluate_spawn_clearance(
    spawn_xyz: list[float] | tuple[float, float, float],
    *,
    floor_samples_z: list[float] | tuple[float, ...],
    obstacle_aabbs: list[dict[str, Any]] | tuple[dict[str, Any], ...] = (),
    proxy: dict[str, Any] | None = None,
    foot_contact_tolerance_m: float = 0.008,
) -> dict[str, Any]:
    """Evaluate standing volume clearance, overhead margin, and foot support at a spawn location.

    Each item in ``obstacle_aabbs`` has ``name``, ``min`` ``[x0,y0,z0]``, and ``max`` ``[x1,y1,z1]``.
    """
    p = DEFAULT_ADULT_PROXY if proxy is None else proxy
    sx, sy, sz = (float(spawn_xyz[0]), float(spawn_xyz[1]), float(spawn_xyz[2]))
    radius = float(p['radius_m'])
    total_h = float(p['height_m']) + float(p.get('head_margin_m', 0.10))
    max_spread = float(p.get('max_floor_spread_m', 0.03))

    if not floor_samples_z:
        return {
            'ok': False,
            'spawn_xyz': [round(sx, 4), round(sy, 4), round(sz, 4)],
            'floor_supported': False,
            'floor_spread_m': None,
            'floor_contact': None,
            'collisions': [],
            'errors': ['No floor support surface detected beneath spawn foot area'],
        }

    f_min = min(float(z) for z in floor_samples_z)
    f_max = max(float(z) for z in floor_samples_z)
    f_mean = sum(float(z) for z in floor_samples_z) / len(floor_samples_z)
    spread = f_max - f_min
    contact = check_floor_contact(sz, f_mean, tolerance_m=foot_contact_tolerance_m)

    # Clearance cylinder starts slightly above floor/rug (0.04 m) up to height + head margin
    cyl_z0 = sz + 0.04
    cyl_z1 = sz + total_h
    collisions: list[dict[str, Any]] = []
    for obs in obstacle_aabbs:
        bmin = tuple(float(v) for v in obs['min'])
        bmax = tuple(float(v) for v in obs['max'])
        if _cylinder_aabb_intersects(sx, sy, cyl_z0, cyl_z1, radius, bmin, bmax):
            collisions.append(
                {
                    'name': str(obs.get('name', 'unnamed_obstacle')),
                    'z_range_m': [round(bmin[2], 4), round(bmax[2], 4)],
                }
            )

    errors: list[str] = []
    if spread > max_spread:
        errors.append(f'Uneven floor support beneath spawn (spread={spread:.4f} m > {max_spread:.4f} m)')
    if not contact['ok']:
        errors.append(
            f'Spawn Z ({sz:.4f} m) does not match floor surface ({f_mean:.4f} m): {contact["status"]}'
        )
    if collisions:
        names = [c['name'] for c in collisions[:5]]
        errors.append(f'Standing volume obstructed by {len(collisions)} object(s): {names}')

    return {
        'ok': len(errors) == 0,
        'spawn_xyz': [round(sx, 4), round(sy, 4), round(sz, 4)],
        'proxy': p['label'],
        'standing_cylinder': {
            'radius_m': radius,
            'z_min_m': round(cyl_z0, 4),
            'z_max_m': round(cyl_z1, 4),
        },
        'floor_supported': True,
        'floor_mean_z_m': round(f_mean, 4),
        'floor_spread_m': round(spread, 4),
        'floor_contact': contact,
        'collision_count': len(collisions),
        'collisions': collisions,
        'errors': errors,
    }


def build_standard_marker_records(env_id: str) -> list[dict[str, Any]]:
    """Expand an environment staging spec into named non-rendering marker records."""
    spec = get_staging_spec(env_id)
    records: list[dict[str, Any]] = []
    for mid in STANDARD_MARKER_IDS:
        val = spec[mid]
        if isinstance(val, dict):
            records.append(
                {
                    'id': mid,
                    'kind': 'volume',
                    'non_rendering': True,
                    'center_m': [round(float(v), 4) for v in val['center']],
                    'size_m': [round(float(v), 4) for v in val['size']],
                }
            )
        else:
            records.append(
                {
                    'id': mid,
                    'kind': 'point',
                    'non_rendering': True,
                    'location_m': [round(float(v), 4) for v in val],
                    'rotation_deg': [0.0, 0.0, float(spec.get('camera_azimuth_deg', 0.0))],
                }
            )
    return records
