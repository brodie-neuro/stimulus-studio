"""Optional Blender 4.5 placement helper.

Run via:
    blender --background --factory-startup --disable-autoexec -t 2 \\
      --python-exit-code 1 --python scripts/place_in_blender.py -- \\
      actor.glb output.blend Walk_Cycle [x y z yaw]
"""
import json
import math
from pathlib import Path
import sys

import bpy


def _parse_args(argv):
    if '--' not in argv:
        raise ValueError('Usage: blender ... --python place_in_blender.py -- actor.glb output.blend [clip] [x y z yaw]')
    args = argv[argv.index('--') + 1 :]
    if len(args) < 2:
        raise ValueError('Expected at least actor.glb and output.blend paths')
    actor = Path(args[0]).resolve()
    output = Path(args[1]).resolve()
    clip = args[2] if len(args) > 2 else 'Idle_Stance'
    pose_args = args[3:]
    if pose_args and len(pose_args) != 4:
        raise ValueError('Expected exactly four placement numbers: x y z yaw')
    x, y, z, yaw = map(float, pose_args or [0.0, 0.0, 0.0, 0.0])
    if not all(math.isfinite(v) for v in (x, y, z, yaw)):
        raise ValueError('Placement coordinates must be finite numbers')
    if not actor.is_file():
        raise ValueError(f'Actor GLB not found: {actor}')
    if output.exists() or output.suffix.lower() != '.blend':
        raise ValueError('Choose a fresh .blend path')
    return actor, output, clip, x, y, z, yaw


def main():
    actor, output, clip, x, y, z, yaw = _parse_args(sys.argv)
    if not bpy.data.filepath:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    old = set(bpy.data.objects)
    if 'FINISHED' not in bpy.ops.import_scene.gltf(filepath=str(actor), import_pack_images=True):
        raise RuntimeError('GLB import failed')
    new = set(bpy.data.objects) - old
    rigs = [o for o in new if o.type == 'ARMATURE']
    if len(rigs) != 1:
        raise ValueError(f'Expected exactly one armature, found {len(rigs)}')
    rig = rigs[0]
    anim = rig.animation_data
    tracks = [t for t in (anim.nla_tracks if anim else []) if t.strips]
    print('TRACKS', len(tracks), [t.name for t in tracks][:4], flush=True)

    def matches(track):
        action = track.strips[0].action if track.strips else None
        action_head = action.name.split('|')[0] if action else ''
        return track.name == clip or track.name.startswith(clip + '.') or action_head == clip

    chosen = next((t for t in tracks if matches(t)), None)
    if not chosen:
        raise ValueError(f'{clip} absent. Found {[t.name for t in tracks]}')

    for obj in new:
        for target in (obj, getattr(obj.data, 'shape_keys', None)):
            data = getattr(target, 'animation_data', None)
            if not data or not data.nla_tracks:
                continue
            data.action = None
            for t in data.nla_tracks:
                t.is_solo = False
                t.mute = not (t.strips and matches(t))

    anchor = bpy.data.objects.new(actor.stem + '_placement', None)
    scene.collection.objects.link(anchor)
    for ob in new:
        if ob.parent is None:
            ob.parent = anchor
    anchor.location = (x, y, z)
    anchor.rotation_euler.z = math.radians(yaw)

    strip = chosen.strips[0]
    scene.frame_start = int(strip.frame_start)
    scene.frame_end = max(scene.frame_start, math.ceil(strip.frame_end) - 1)
    scene.frame_set(scene.frame_start)

    if 'head' in rig.pose.bones:
        def head_pos():
            bpy.context.view_layer.update()
            return [round(v, 6) for v in (rig.matrix_world @ rig.pose.bones['head'].head)]

        poses = []
        for f in (scene.frame_start, (scene.frame_start + scene.frame_end) // 2, scene.frame_end):
            scene.frame_set(f)
            poses.append(head_pos())
        print('SAMPLED', poses, flush=True)
        if clip == 'Walk_Cycle' and poses[0] == poses[-1] == poses[1]:
            raise RuntimeError('No motion')

    scene.frame_set(scene.frame_start)
    scene.render.filepath = '//renders/'
    scene['stimulus_studio_condition'] = json.dumps(
        dict(
            actor=actor.name,
            environment=Path(bpy.data.filepath).name,
            clip=clip,
            position=[x, y, z],
            yaw=yaw,
            fps=scene.render.fps / scene.render.fps_base,
        ),
        allow_nan=False,
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)


if __name__ == '__main__':
    main()
