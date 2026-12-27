# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Neutral character and motion inventory registry for Stimulus Studio.

Strictly uses anonymised public identifiers (C1..Cn for human characters, ML1/ML2 for
robotic characters). Documents the 88 mapped skeletal joints (plus 4 scarf accessory
articulation controls on C1) and the 22 embedded motion clips honestly as the current
animation inventory rather than a complete biomechanical movement system.
"""
from __future__ import annotations

import copy
from typing import Any

# Current embedded animation inventory (22 named clips).
# Explicitly NOT claimed as 22 independently validated behaviours or a complete biomechanical system.
CURRENT_EMBEDDED_CLIP_INVENTORY: tuple[str, ...] = (
    'Idle_Stance',
    'Walk_Cycle',
    'Jog_Cycle',
    'Sprint_Dash',
    'Forward_Lunge',
    'Side_Walk',
    'Turn_90_Walk',
    'Pivot_Turn_360',
    'Backpedal_Walk',
    'Crouch_Walk',
    'Crouch_Jump',
    'Everyday_Action_Flow',
    'Narrative_Sequence_Chain',
    'Biomechanical_Master_DOF',
    'Cinema_Human_Presence',
    'Full_DOF_ROM',
    'Hand_Wrist_DOF',
    'Object_Manipulation',
    'Arms_Up',
    'Arms_Out',
    'Dance_Groove',
    'Dance_Move_Around',
)

# Publicly documented neutral character roster (zero personal names).
CHARACTER_CATALOG: tuple[dict[str, Any], ...] = (
    {
        'character_id': 'C1',
        'kind': 'human',
        'status': 'public_release_eligible',
        'public_release_asset': 'stimulus-studio-char-C1-v0.5.0.zip',
        'mapped_skeletal_joints': 88,
        'accessory_controls': 4,
        'accessory_notes': 'Four additional scarf articulation controls classified as accessory structures; always resolve skeletal joints by role via stimulus_studio.rig_map rather than array index.',
        'total_skin_joints': 92,
        'embedded_clip_count': 22,
        'morph_targets_supported': True,
        'upstream_licenses': ['Apache-2.0 (Google GNM v4 code & weights; Meta MHR; original procedural shaders)', 'MIT (Salvador Medina tongue meshes; Microsoft Rocketbox/MoveBox notices)', 'CMU Mocap permissive notice (NSF EIA-0196217)'],
        'likeness_clearance': 'Project owner explicitly authorised public distribution of their own reconstructed 3D likeness under anonymised identifier C1; original source photographs remain strictly private.',
    },
    {
        'character_id': 'ML1',
        'kind': 'robot',
        'status': 'public_release_eligible',
        'public_release_asset': 'stimulus-studio-char-ML1-v0.5.0.zip',
        'mapped_skeletal_joints': 88,
        'accessory_controls': 0,
        'accessory_notes': 'None; procedural ceramic-white articulated humanoid shell with zero external image textures.',
        'total_skin_joints': 88,
        'embedded_clip_count': 22,
        'morph_targets_supported': False,
        'upstream_licenses': ['Apache-2.0 (original procedural robot shell & materials)', 'MIT (Microsoft Rocketbox/MoveBox notices)', 'CMU Mocap permissive notice (NSF EIA-0196217)'],
        'likeness_clearance': 'Non-human procedural robotic character.',
    },
    {
        'character_id': 'ML2',
        'kind': 'robot',
        'status': 'public_release_eligible',
        'public_release_asset': 'stimulus-studio-char-ML2-v0.5.0.zip',
        'mapped_skeletal_joints': 88,
        'accessory_controls': 0,
        'accessory_notes': 'None; procedural dark-matte articulated humanoid shell with zero external image textures.',
        'total_skin_joints': 88,
        'embedded_clip_count': 22,
        'morph_targets_supported': False,
        'upstream_licenses': ['Apache-2.0 (original procedural robot shell & materials)', 'MIT (Microsoft Rocketbox/MoveBox notices)', 'CMU Mocap permissive notice (NSF EIA-0196217)'],
        'likeness_clearance': 'Non-human procedural robotic character.',
    },
    {
        'character_id': 'C2',
        'kind': 'human',
        'status': 'local_restricted_not_distributed',
        'public_release_asset': None,
        'mapped_skeletal_joints': 88,
        'accessory_controls': 0,
        'total_skin_joints': 88,
        'embedded_clip_count': 22,
        'morph_targets_supported': True,
        'likeness_clearance': 'Excluded from public distribution pending separate third-party portrait/texture clearance; supply your own character via BYOC.',
    },
    {
        'character_id': 'C3',
        'kind': 'human',
        'status': 'local_restricted_not_distributed',
        'public_release_asset': None,
        'mapped_skeletal_joints': 88,
        'accessory_controls': 0,
        'total_skin_joints': 88,
        'embedded_clip_count': 22,
        'morph_targets_supported': True,
        'likeness_clearance': 'Excluded from public distribution pending separate third-party portrait/texture clearance; supply your own character via BYOC.',
    },
    {
        'character_id': 'C4',
        'kind': 'human',
        'status': 'local_restricted_not_distributed',
        'public_release_asset': None,
        'mapped_skeletal_joints': 88,
        'accessory_controls': 0,
        'total_skin_joints': 88,
        'embedded_clip_count': 22,
        'morph_targets_supported': True,
        'likeness_clearance': 'Excluded from public distribution pending separate third-party portrait/texture clearance; supply your own character via BYOC.',
    },
    {
        'character_id': 'C5',
        'kind': 'human',
        'status': 'local_restricted_not_distributed',
        'public_release_asset': None,
        'mapped_skeletal_joints': 88,
        'accessory_controls': 0,
        'total_skin_joints': 88,
        'embedded_clip_count': 22,
        'morph_targets_supported': True,
        'likeness_clearance': 'Excluded from public distribution pending separate third-party portrait/texture clearance; supply your own character via BYOC.',
    },
    {
        'character_id': 'C6',
        'kind': 'human',
        'status': 'local_restricted_not_distributed',
        'public_release_asset': None,
        'mapped_skeletal_joints': 88,
        'accessory_controls': 0,
        'total_skin_joints': 88,
        'embedded_clip_count': 22,
        'morph_targets_supported': True,
        'likeness_clearance': 'Excluded from public distribution pending separate third-party portrait/texture clearance; supply your own character via BYOC.',
    },
)


def list_characters(*, public_only: bool = False, kind: str | None = None) -> list[dict[str, Any]]:
    """Return neutral character catalog records."""
    out: list[dict[str, Any]] = []
    for entry in CHARACTER_CATALOG:
        if public_only and entry['status'] != 'public_release_eligible':
            continue
        if kind is not None and entry['kind'] != kind:
            continue
        out.append(copy.deepcopy(entry))
    return out


def get_character(character_id: str) -> dict[str, Any]:
    """Look up a neutral character catalog entry by ID (C1..C6, ML1, ML2)."""
    for entry in CHARACTER_CATALOG:
        if entry['character_id'] == character_id:
            return copy.deepcopy(entry)
    known = ', '.join(e['character_id'] for e in CHARACTER_CATALOG)
    raise KeyError(f'Unknown character identifier {character_id!r}. Known: {known}')


def clip_inventory() -> dict[str, Any]:
    """Return the current 22-clip embedded animation inventory with scope disclosure."""
    return {
        'count': len(CURRENT_EMBEDDED_CLIP_INVENTORY),
        'clips': list(CURRENT_EMBEDDED_CLIP_INVENTORY),
        'scope_note': (
            'Current embedded animation inventory only. These 22 clips are NOT claimed to be a '
            'complete biomechanical movement system or 22 independently validated behaviours.'
        ),
    }
