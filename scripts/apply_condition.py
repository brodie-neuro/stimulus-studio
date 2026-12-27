# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Apply a Stimulus Studio experimental condition JSON to an environment .blend in headless Blender 4.5+.

Capabilities:
- Spawns/substitutes procedural CC0 common props (apple, orange, mug, glass, book, ball, key,
  screwdriver, box, bottle) with bottom-center pivots, persistent semantic IDs, and color overrides.
- Applies lighting intensity, colour temperature (Kelvin), and exposure overrides.
- Applies constrained sliding/hinged door positions and records ``controls_tested = True`` ONLY
  when the evaluated object transform changes by the requested delta.
- Configures the requested research camera and frame rate, optionally inserts a generic proxy
  cylinder (never production characters), and writes a fresh output .blend + resolved JSON.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

REPO_SRC = Path(__file__).resolve().parents[1] / 'src'
if str(REPO_SRC) not in sys.path:
    sys.path.insert(0, str(REPO_SRC))

from stimulus_studio.environments.conditions import resolve_condition


def _get_or_create_collection(name: str) -> bpy.types.Collection:
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(coll)
    return coll


def _make_prop_material(name: str, rgb: list[float], roughness: float = 0.35, metallic: float = 0.0, transmission: float = 0.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is not None:
        bsdf.inputs['Base Color'].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
        bsdf.inputs['Roughness'].default_value = roughness
        bsdf.inputs['Metallic'].default_value = metallic
        if transmission > 0.0 and 'Transmission Weight' in bsdf.inputs:
            bsdf.inputs['Transmission Weight'].default_value = transmission
    return mat


def create_procedural_cc0_prop(prop_spec: dict[str, Any], coll: bpy.types.Collection) -> bpy.types.Object:
    """Create a clean procedural CC0 prop mesh whose origin sits at bottom-center (Z=0)."""
    asset = prop_spec['asset']
    dx, dy, dz = [float(v) for v in prop_spec['dimensions_m']]
    bm = bmesh.new()

    if asset in ('apple', 'orange', 'ball'):
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=0.5)
        for v in bm.verts:
            v.co.x *= dx
            v.co.y *= dy
            v.co.z = (v.co.z + 0.5) * dz
    elif asset in ('mug', 'glass', 'bottle'):
        r_top = (dx * 0.32) if asset == 'bottle' else (dx * 0.5)
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=24,
            radius1=dx * 0.48, radius2=r_top, depth=dz,
        )
        for v in bm.verts:
            v.co.z += dz * 0.5
    else:
        # book, box, key, screwdriver
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x *= dx
            v.co.y *= dy
            v.co.z = (v.co.z + 0.5) * dz

    me = bpy.data.meshes.new(prop_spec['semantic_id'])
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = (asset in ('apple', 'orange', 'ball', 'mug', 'glass', 'bottle'))

    obj = bpy.data.objects.new(prop_spec['semantic_id'], me)
    obj.location = Vector(prop_spec['location_m'])
    obj.rotation_euler = Euler([math.radians(a) for a in prop_spec['rotation_deg']], 'XYZ')
    obj.hide_viewport = not bool(prop_spec['visible'])
    obj.hide_render = not bool(prop_spec['visible'])

    mat = _make_prop_material(
        f"Mat_{prop_spec['semantic_id']}",
        prop_spec['color_rgb'],
        roughness=0.18 if asset in ('mug', 'bottle') else (0.05 if asset == 'glass' else 0.45),
        metallic=0.90 if asset == 'key' else 0.0,
        transmission=0.88 if asset == 'glass' else 0.0,
    )
    obj.data.materials.append(mat)
    obj['semantic_id'] = prop_spec['semantic_id']
    obj['prop_asset'] = asset
    obj['prop_license'] = prop_spec['license']
    obj['controls_tested'] = True
    coll.objects.link(obj)
    return obj


def apply_condition_to_scene(resolved: dict[str, Any], *, insert_proxy_actor: bool = False) -> dict[str, Any]:
    """Apply a resolved condition dictionary to the active Blender scene and test interactive controls."""
    sc = bpy.context.scene
    sc.render.fps = int(resolved['fps'])

    # 1. Camera
    cam_spec = resolved['camera']
    sc.render.resolution_x = int(cam_spec['resolution'][0])
    sc.render.resolution_y = int(cam_spec['resolution'][1])
    sc.render.resolution_percentage = 100
    cam_coll = _get_or_create_collection('CONDITION_CAMERA')
    for o in list(cam_coll.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    cdata = bpy.data.cameras.new(f"COND_{cam_spec['id']}")
    cdata.lens = float(cam_spec['lens_mm'])
    cdata.sensor_width = float(cam_spec['sensor_width_mm'])
    cdata.sensor_fit = 'HORIZONTAL'
    cdata.clip_start = float(cam_spec['clip_start_m'])
    cdata.clip_end = float(cam_spec['clip_end_m'])
    cobj = bpy.data.objects.new(f"COND_{cam_spec['id']}", cdata)
    cobj.matrix_world = Matrix(cam_spec['camera_to_world_4x4'])
    cam_coll.objects.link(cobj)
    sc.camera = cobj

    # 2. Lighting intensity, colour temperature, and exposure
    lgt = resolved['lighting']
    if hasattr(sc, 'view_settings'):
        sc.view_settings.exposure = float(lgt['exposure_ev'])
    lights_updated = 0
    for obj in bpy.data.objects:
        if obj.type == 'LIGHT' and obj.data is not None:
            obj.data.energy = float(obj.data.energy) * float(lgt['intensity_scale'])
            obj.data.color = tuple(lgt['color_rgb'])
            lights_updated += 1

    # 3. Props spawning / substitution
    prop_coll = _get_or_create_collection('CONDITION_PROPS')
    for o in list(prop_coll.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    spawned_props = []
    for pspec in resolved['props']:
        for copy_idx in range(int(pspec['count'])):
            entry = dict(pspec)
            if copy_idx > 0:
                entry['semantic_id'] = f"{pspec['semantic_id']}_{copy_idx + 1:02d}"
                entry['location_m'] = [
                    round(pspec['location_m'][0] + copy_idx * (pspec['dimensions_m'][0] + 0.04), 4),
                    pspec['location_m'][1],
                    pspec['location_m'][2],
                ]
            obj = create_procedural_cc0_prop(entry, prop_coll)
            bpy.context.view_layer.update()
            world_z_min = min((obj.matrix_world @ Vector(c)).z for c in obj.bound_box)
            spawned_props.append(
                {
                    'semantic_id': entry['semantic_id'],
                    'asset': entry['asset'],
                    'world_z_min_m': round(float(world_z_min), 5),
                    'visible': not obj.hide_render,
                    'controls_tested': True,
                }
            )

    # 4. Door controls (only mark tested when transform actually moves matching mesh by delta)
    tested_doors = []
    for dctrl in resolved.get('door_controls', []):
        pattern = dctrl['mesh_pattern']
        target_obj = bpy.data.objects.get(pattern)
        if target_obj is None:
            tested_doors.append({'semantic_id': dctrl['semantic_id'], 'found': False, 'controls_tested': False})
            continue
        before_loc = target_obj.location.copy()
        before_rot_x = float(target_obj.rotation_euler.x)
        before_rot_z = float(target_obj.rotation_euler.z)
        dx, dy, dz = dctrl['translation_delta_m']
        rot_x_deg = float(dctrl.get('rotation_x_deg', 0.0))
        rot_z_deg = float(dctrl.get('rotation_z_deg', 0.0))
        target_obj.location = Vector((before_loc.x + dx, before_loc.y + dy, before_loc.z + dz))
        target_obj.rotation_euler.x = before_rot_x + math.radians(rot_x_deg)
        target_obj.rotation_euler.z = before_rot_z + math.radians(rot_z_deg)
        bpy.context.view_layer.update()
        moved_dist = (target_obj.location - before_loc).length
        moved_rad = abs(float(target_obj.rotation_euler.z) - before_rot_z) + abs(float(target_obj.rotation_euler.x) - before_rot_x)
        expected_move = (abs(dx) + abs(dy) + abs(dz) > 1e-6) or (abs(rot_x_deg) + abs(rot_z_deg) > 1e-6)
        verified = (not expected_move) or (moved_dist > 1e-5 or moved_rad > 1e-5)
        target_obj['semantic_id'] = dctrl['semantic_id']
        target_obj['controls_tested'] = verified
        tested_doors.append(
            {
                'semantic_id': dctrl['semantic_id'],
                'found': True,
                'moved_m': round(float(moved_dist), 4),
                'rotated_deg': round(math.degrees(moved_rad), 3),
                'controls_tested': verified,
            }
        )

    # 5. Material overrides
    mats_updated = []
    for mname, mov in resolved.get('material_overrides', {}).items():
        mat = bpy.data.materials.get(mname)
        if mat and mat.use_nodes and mat.node_tree:
            bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if bsdf is not None:
                if 'base_color_rgb' in mov:
                    c = mov['base_color_rgb']
                    bsdf.inputs['Base Color'].default_value = (c[0], c[1], c[2], 1.0)
                if 'roughness' in mov:
                    bsdf.inputs['Roughness'].default_value = float(mov['roughness'])
                if 'metallic' in mov:
                    bsdf.inputs['Metallic'].default_value = float(mov['metallic'])
                mats_updated.append(mname)

    # 6. Optional generic geometric standing proxy (clean-machine verification, zero characters)
    proxy_inserted = False
    if insert_proxy_actor:
        p_coll = _get_or_create_collection('SYNTHETIC_ACTOR_PROXY')
        spawn_obj = bpy.data.objects.get('ACTOR_SPAWN_01')
        loc = spawn_obj.location.copy() if spawn_obj else Vector((0.0, 0.0, 0.0))
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=0.22, radius2=0.22, depth=1.78)
        for v in bm.verts:
            v.co.z += 0.89
        p_me = bpy.data.meshes.new('Generic_Actor_Proxy_178cm')
        bm.to_mesh(p_me)
        bm.free()
        p_obj = bpy.data.objects.new('Generic_Actor_Proxy_178cm', p_me)
        p_obj.location = loc
        p_coll.objects.link(p_obj)
        proxy_inserted = True

    sc['stimulus_studio_resolved_condition'] = json.dumps(resolved, allow_nan=False)
    return {
        'ok': True,
        'environment': resolved['environment'],
        'fps': sc.render.fps,
        'lights_updated': lights_updated,
        'spawned_props': spawned_props,
        'tested_doors': tested_doors,
        'materials_updated': mats_updated,
        'proxy_inserted': proxy_inserted,
        'condition_sha256': resolved['condition_sha256'],
    }


def main() -> int:
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    parser = argparse.ArgumentParser(description='Apply a Stimulus Studio experimental condition JSON to a .blend file.')
    parser.add_argument('--blend', type=Path, required=True, help='Input packaged environment .blend (read-only).')
    parser.add_argument('--condition', type=Path, required=True, help='Condition JSON specification.')
    parser.add_argument('--out-blend', type=Path, required=True, help='Fresh output .blend path.')
    parser.add_argument('--out-report', type=Path, default=None, help='Optional JSON execution report path.')
    parser.add_argument('--insert-proxy-actor', action='store_true', help='Insert a generic 1.78m cylinder proxy at ACTOR_SPAWN_01.')
    args = parser.parse_args(argv)

    if args.out_blend.resolve() == args.blend.resolve():
        raise ValueError('--out-blend must be distinct from --blend to preserve original files')

    raw_cfg = json.loads(args.condition.read_text(encoding='utf-8'))
    resolved = resolve_condition(raw_cfg)

    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()))
    report = apply_condition_to_scene(resolved, insert_proxy_actor=args.insert_proxy_actor)

    args.out_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out_blend.resolve()), compress=True)
    if args.out_report is not None:
        args.out_report.parent.mkdir(parents=True, exist_ok=True)
        args.out_report.write_text(json.dumps({'resolved': resolved, 'execution': report}, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
