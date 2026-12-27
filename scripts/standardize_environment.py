# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Blender 4.5+ environment standardization, optimization, and benchmark helper.

Run headless via:
  blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
      -P scripts/standardize_environment.py -- \
      --env-id H01 --blend path/to/scene.blend --asset-root path/to/pbr_cc0 \
      --out-blend path/to/standardized.blend --out-meta path/to/meta.json

Preserves all existing artistic geometry, materials, and hero cameras. Never loads or
modifies any character/robot assets; uses generic geometric cylinder proxies only.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Any

import bpy
from mathutils import Matrix, Vector

REPO_SRC = Path(__file__).resolve().parents[1] / 'src'
if str(REPO_SRC) not in sys.path:
    sys.path.insert(0, str(REPO_SRC))

from stimulus_studio.environments.cameras import (
    PREVIEW_RESOLUTION,
    PRODUCTION_RESOLUTION,
    build_standard_camera_rig,
)
from stimulus_studio.environments.placement import (
    build_standard_marker_records,
    evaluate_spawn_clearance,
    get_proxy_spec,
    get_staging_spec,
)


def _get_or_create_collection(name: str) -> bpy.types.Collection:
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(coll)
    return coll


def _clear_collection_objects(coll: bpy.types.Collection) -> None:
    for obj in list(coll.objects):
        bpy.data.objects.remove(obj, do_unlink=True)


def _collect_mesh_aabbs() -> list[tuple[bpy.types.Object, list[float], list[float]]]:
    out = []
    for obj in bpy.data.objects:
        if obj.type != 'MESH' or obj.hide_viewport or obj.hide_render:
            continue
        if not obj.data or len(obj.data.vertices) == 0:
            continue
        mw = obj.matrix_world
        corners = [mw @ Vector(c) for c in obj.bound_box]
        bmin = [min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)]
        bmax = [max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)]
        out.append((obj, bmin, bmax))
    return out


def _probe_floor_and_obstacles(
    mesh_aabbs: list[tuple[bpy.types.Object, list[float], list[float]]],
    spawn_xyz: list[float],
    proxy: dict[str, Any],
) -> tuple[list[float], list[dict[str, Any]]]:
    sx, sy, sz = float(spawn_xyz[0]), float(spawn_xyz[1]), float(spawn_xyz[2])
    fr = float(proxy['foot_radius_m'])
    r_check = float(proxy['radius_m']) + 0.05
    offsets = [(0.0, 0.0), (fr, 0.0), (-fr, 0.0), (0.0, fr), (0.0, -fr)]

    floor_zs: list[float] = []
    for dx, dy in offsets:
        px, py = sx + dx, sy + dy
        origin = Vector((px, py, sz + 0.35))
        direction = Vector((0.0, 0.0, -1.0))
        hits = []
        for obj, bmin, bmax in mesh_aabbs:
            if px < bmin[0] - 0.002 or px > bmax[0] + 0.002 or py < bmin[1] - 0.002 or py > bmax[1] + 0.002:
                continue
            if bmax[2] < sz - 0.20 or bmin[2] > sz + 0.35:
                continue
            inv = obj.matrix_world.inverted()
            lo = inv @ origin
            ld = (inv.to_3x3() @ direction).normalized()
            ok, loc, _n, _f = obj.ray_cast(lo, ld)
            if ok:
                wp = obj.matrix_world @ loc
                if sz - 0.15 <= wp.z <= sz + 0.25:
                    hits.append(float(wp.z))
        if hits:
            floor_zs.append(max(hits))

    # Candidate obstacle AABBs near standing volume (exclude architectural enclosures/floors/ceilings spanning entire room)
    obstacles: list[dict[str, Any]] = []
    cyl_z0 = sz + 0.04
    cyl_z1 = sz + float(proxy['height_m']) + float(proxy.get('head_margin_m', 0.10))
    for obj, bmin, bmax in mesh_aabbs:
        if bmax[2] <= cyl_z0 or bmin[2] >= cyl_z1:
            continue
        if bmax[0] < sx - r_check or bmin[0] > sx + r_check:
            continue
        if bmax[1] < sy - r_check or bmin[1] > sy + r_check:
            continue
        # Confirm actual ray intersection inside standing volume so hollow shell AABBs (e.g. room walls) don't false-positive
        inv = obj.matrix_world.inverted()
        hit_any = False
        for hz in (sz + 0.20, sz + 0.65, sz + 1.15, sz + 1.65):
            if hz > cyl_z1:
                continue
            for ang_deg in (0, 60, 120, 180, 240, 300):
                rad = math.radians(ang_deg)
                ro = Vector((sx, sy, hz))
                rd = Vector((math.cos(rad), math.sin(rad), 0.0))
                ok, loc, _n, _f = obj.ray_cast(inv @ ro, (inv.to_3x3() @ rd).normalized(), distance=float(proxy['radius_m']))
                if ok:
                    wp = obj.matrix_world @ loc
                    if (wp - ro).length <= float(proxy['radius_m']):
                        hit_any = True
                        break
            if hit_any:
                break
        if hit_any:
            obstacles.append({'name': obj.name, 'min': bmin, 'max': bmax})

    return floor_zs, obstacles


def _sanitize_and_relink_images(
    asset_root: Path | None,
    *,
    unpack_cc0: bool = False,
    replace_lift_artwork: Path | None = None,
) -> dict[str, Any]:
    """Sanitize temp-path metadata on packed procedural graphics and optionally relink packed CC0 maps."""
    sanitized_packed = 0
    unpacked_cc0 = 0
    replaced_art = 0
    external_deps: set[str] = set()
    missing_deps: list[str] = []

    for im in list(bpy.data.images):
        if im.source == 'GENERATED':
            continue
        fp_norm = (im.filepath or '').replace('\\', '/')
        low = fp_norm.lower()

        # Replace uncleared L03 landscape artwork if requested
        if replace_lift_artwork is not None and im.name == 'art_kensington_landscape.png' and replace_lift_artwork.is_file():
            try:
                if im.packed_file is not None:
                    im.unpack(method='REMOVE')
            except Exception:
                pass
            im.filepath = str(replace_lift_artwork.resolve())
            im.reload()
            im.pack()
            im.filepath = '//packed/art_kensington_landscape.png'
            replaced_art += 1
            continue

        # Relink CC0 textures/HDRIs/models that were accidentally packed (e.g. L01-L04 ~250MB -> ~2MB!)
        if unpack_cc0 and im.packed_file is not None and 'pbr_cc0/' in low and asset_root is not None:
            rel_cc0 = fp_norm[low.index('pbr_cc0/') + len('pbr_cc0/'):]
            disk_file = asset_root / Path(*rel_cc0.split('/'))
            if disk_file.is_file():
                try:
                    im.unpack(method='REMOVE')
                except Exception:
                    pass
                im.filepath = str(disk_file.resolve())
                unpacked_cc0 += 1
                external_deps.add(rel_cc0)
                continue

        # Sanitize stale machine-specific / AppData Temp metadata on packed procedural images
        if im.packed_file is not None:
            if 'appdata' in low or 'temp' in low or 'users' in low or ':' in fp_norm:
                safe_nm = ''.join(c if c.isalnum() or c in '._-' else '_' for c in im.name)
                if not safe_nm.lower().endswith('.png'):
                    safe_nm += '.png'
                im.filepath = f'//packed/{safe_nm}'
                sanitized_packed += 1
            continue

        # External image file verification
        if 'pbr_cc0/' in low:
            rel_cc0 = fp_norm[low.index('pbr_cc0/') + len('pbr_cc0/'):]
            external_deps.add(rel_cc0)
            if asset_root is not None:
                disk_file = asset_root / Path(*rel_cc0.split('/'))
                if not disk_file.is_file():
                    missing_deps.append(rel_cc0)
        elif im.filepath:
            abs_p = Path(bpy.path.abspath(im.filepath))
            if not abs_p.is_file():
                missing_deps.append(im.filepath)

    return {
        'sanitized_packed_paths': sanitized_packed,
        'unpacked_cc0_images': unpacked_cc0,
        'replaced_artwork_count': replaced_art,
        'external_cc0_dependencies': sorted(external_deps),
        'missing_dependencies': sorted(set(missing_deps)),
    }


def _add_staging_markers(env_id: str) -> list[dict[str, Any]]:
    coll = _get_or_create_collection('STAGING_MARKERS')
    _clear_collection_objects(coll)
    records = build_standard_marker_records(env_id)
    for rec in records:
        empty = bpy.data.objects.new(rec['id'], None)
        empty.hide_render = True
        if rec['kind'] == 'volume':
            empty.empty_display_type = 'CUBE'
            empty.empty_display_size = 0.5
            empty.location = Vector(rec['center_m'])
            empty.scale = Vector(rec['size_m'])
        else:
            empty.empty_display_type = 'PLAIN_AXES'
            empty.empty_display_size = 0.25
            empty.location = Vector(rec['location_m'])
            rot_deg = rec.get('rotation_deg', [0.0, 0.0, 0.0])
            empty.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        empty['stimulus_studio_marker'] = True
        empty['semantic_id'] = rec['id']
        coll.objects.link(empty)
    return records


def _add_research_cameras(env_id: str, staging_spec: dict[str, Any]) -> list[dict[str, Any]]:
    coll = _get_or_create_collection('RESEARCH_CAMERAS')
    _clear_collection_objects(coll)
    proxy = get_proxy_spec(staging_spec.get('proxy', 'adult'))
    sc = bpy.context.scene
    exposure_ev = float(sc.view_settings.exposure) if hasattr(sc, 'view_settings') else 0.0
    rig = build_standard_camera_rig(
        staging_spec['ACTOR_SPAWN_01'],
        actor_height_m=float(proxy['height_m']),
        azimuth_deg=float(staging_spec.get('camera_azimuth_deg', 0.0)),
        resolution=PRODUCTION_RESOLUTION,
        exposure_ev=exposure_ev,
    )
    cam_records: list[dict[str, Any]] = []
    for cam_id, spec in rig.items():
        cdata = bpy.data.cameras.new(cam_id)
        cdata.lens = float(spec['lens_mm'])
        cdata.sensor_width = float(spec['sensor_width_mm'])
        cdata.sensor_fit = 'HORIZONTAL'
        cdata.clip_start = float(spec['clip_start_m'])
        cdata.clip_end = float(spec['clip_end_m'])
        cobj = bpy.data.objects.new(cam_id, cdata)
        cobj.matrix_world = Matrix(spec['camera_to_world_4x4'])
        cobj['stimulus_studio_research_camera'] = True
        cobj['semantic_id'] = cam_id
        coll.objects.link(cobj)
        cam_records.append(spec)
    return cam_records


def _collect_benchmarks(load_time_s: float, out_blend: Path, dep_count: int) -> dict[str, Any]:
    unique_meshes = set()
    total_verts = 0
    total_tris = 0
    for obj in bpy.data.objects:
        if obj.type == 'MESH' and obj.data:
            unique_meshes.add(obj.data.name)
            total_verts += len(obj.data.vertices)
            total_tris += sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)

    tex_bytes = 0
    for im in bpy.data.images:
        if im.packed_file is not None:
            tex_bytes += len(im.packed_file.data)
        elif im.filepath:
            p = Path(bpy.path.abspath(im.filepath))
            if p.is_file():
                tex_bytes += p.stat().st_size

    return {
        'blend_size_bytes': out_blend.stat().st_size if out_blend.is_file() else 0,
        'blend_size_mb': round((out_blend.stat().st_size if out_blend.is_file() else 0) / 1e6, 2),
        'object_count': len(bpy.data.objects),
        'unique_mesh_count': len(unique_meshes),
        'vertex_count': total_verts,
        'triangle_count': total_tris,
        'image_count': len(bpy.data.images),
        'external_dependency_count': dep_count,
        'texture_disk_mb': round(tex_bytes / 1e6, 2),
        'load_time_s': round(load_time_s, 3),
        'armature_count': sum(1 for o in bpy.data.objects if o.type == 'ARMATURE'),
        'native_fps': int(bpy.context.scene.render.fps),
        'production_resolution': list(PRODUCTION_RESOLUTION),
        'preview_resolution': list(PREVIEW_RESOLUTION),
    }


def main() -> int:
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    parser = argparse.ArgumentParser(description='Standardize a Stimulus Studio environment .blend file.')
    parser.add_argument('--env-id', required=True)
    parser.add_argument('--blend', type=Path, required=True)
    parser.add_argument('--out-blend', type=Path, required=True)
    parser.add_argument('--out-meta', type=Path, required=True)
    parser.add_argument('--asset-root', type=Path, default=None)
    parser.add_argument('--unpack-cc0', action='store_true')
    parser.add_argument('--replace-kensington-art', type=Path, default=None)
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()))
    load_s = time.perf_counter() - t0

    # Strict zero-character verification
    armatures = [o.name for o in bpy.data.objects if o.type == 'ARMATURE']
    if armatures:
        raise RuntimeError(f'Environment {args.env_id} contains unexpected armatures: {armatures}')

    staging_spec = get_staging_spec(args.env_id)
    proxy = get_proxy_spec(staging_spec.get('proxy', 'adult'))
    mesh_aabbs = _collect_mesh_aabbs()

    # Validate ACTOR_SPAWN_01 clearance with generic cylinder proxy
    floor_zs, obstacles = _probe_floor_and_obstacles(mesh_aabbs, staging_spec['ACTOR_SPAWN_01'], proxy)
    clearance = evaluate_spawn_clearance(
        staging_spec['ACTOR_SPAWN_01'],
        floor_samples_z=floor_zs,
        obstacle_aabbs=obstacles,
        proxy=proxy,
        foot_contact_tolerance_m=0.015,
    )

    markers = _add_staging_markers(args.env_id)
    cameras = _add_research_cameras(args.env_id, staging_spec)
    img_report = _sanitize_and_relink_images(
        args.asset_root.resolve() if args.asset_root else None,
        unpack_cc0=args.unpack_cc0,
        replace_lift_artwork=args.replace_kensington_art,
    )

    # Record existing artistic cameras alongside standardized research cameras
    artistic_cameras = [
        {
            'id': o.name,
            'kind': 'artistic_preserved',
            'lens_mm': round(float(o.data.lens), 2),
            'location_m': [round(float(v), 4) for v in o.matrix_world.translation],
        }
        for o in bpy.data.objects
        if o.type == 'CAMERA' and not o.get('stimulus_studio_research_camera', False)
    ]

    # Purge unused orphan datablocks cleanly
    try:
        bpy.data.orphans_purge(do_recursive=True)
    except Exception:
        pass

    args.out_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out_blend.resolve()), compress=True)
    try:
        bpy.ops.file.make_paths_relative()
        bpy.ops.wm.save_as_mainfile(filepath=str(args.out_blend.resolve()), compress=True)
    except Exception as exc:
        print(f'[WARN] make_paths_relative: {exc}', flush=True)

    benchmarks = _collect_benchmarks(load_s, args.out_blend.resolve(), len(img_report['external_cc0_dependencies']))

    meta = {
        'env_id': args.env_id,
        'native_fps': benchmarks['native_fps'],
        'armature_count': benchmarks['armature_count'],
        'contains_characters': False,
        'staging_clearance': clearance,
        'markers': markers,
        'cameras': cameras,
        'artistic_cameras': artistic_cameras,
        'image_audit': img_report,
        'benchmarks': benchmarks,
    }
    args.out_meta.parent.mkdir(parents=True, exist_ok=True)
    args.out_meta.write_text(json.dumps(meta, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(
        f"[STANDARDIZED {args.env_id}] blend={benchmarks['blend_size_mb']}MB "
        f"clear={clearance['ok']} deps={benchmarks['external_dependency_count']} "
        f"missing={len(img_report['missing_dependencies'])}",
        flush=True,
    )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
