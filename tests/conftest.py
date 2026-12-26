"""Synthetic in-memory glTF 2.0 (.glb) and PNG fixture factories for Stimulus Studio tests."""
from __future__ import annotations

from pathlib import Path
import struct
import zlib

from stimulus_studio import portable


def make_png_bytes(width: int = 4, height: int = 4, rgba: tuple[int, int, int, int] = (200, 60, 40, 255)) -> bytes:
    """Create a minimal valid RGBA PNG byte stream using stdlib zlib only."""
    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', crc)

    raw_rows = b''.join(b'\x00' + bytes(rgba) * width for _ in range(height))
    ihdr = struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0)
    return (
        b'\x89PNG\r\n\x1a\n'
        + chunk(b'IHDR', ihdr)
        + chunk(b'IDAT', zlib.compress(raw_rows))
        + chunk(b'IEND', b'')
    )


def build_synthetic_glb(
    path: Path,
    *,
    landmarks: tuple[str, ...] = ('hips', 'head', 'left_hand', 'right_hand', 'left_foot', 'right_foot'),
    include_second_mesh: bool = True,
    shared_sampler: bool = False,
    include_existing_image: bool = False,
    external_buffer_uri: str | None = None,
    external_image_uri: str | None = None,
    use_matrix_on_head: bool = False,
    clips: tuple[str, ...] = ('Idle_Stance', 'Walk_Cycle'),
) -> Path:
    """Build a minimal spec-valid rigged GLB 2.0 file in a temporary directory."""
    blob = bytearray()
    buffer_views: list[dict] = []
    accessors: list[dict] = []

    def add_view(raw: bytes, target: int | None = None) -> int:
        blob.extend(bytes(-len(blob) % 4))
        view: dict = {'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(raw)}
        if target is not None:
            view['target'] = target
        blob.extend(raw)
        buffer_views.append(view)
        return len(buffer_views) - 1

    def add_accessor(raw: bytes, comp_type: int, acc_type: str, count: int, mn=None, mx=None, target=None) -> int:
        bv = add_view(raw, target=target)
        acc: dict = {'bufferView': bv, 'componentType': comp_type, 'count': count, 'type': acc_type}
        if mn is not None:
            acc['min'] = mn
        if mx is not None:
            acc['max'] = mx
        accessors.append(acc)
        return len(accessors) - 1

    verts = [(0.0, 0.0, 0.0), (0.2, 0.0, 0.0), (0.0, 1.6, 0.0)]
    pos_acc = add_accessor(
        b''.join(struct.pack('<3f', *v) for v in verts),
        5126, 'VEC3', 3, [0.0, 0.0, 0.0], [0.2, 1.6, 0.0], target=34962,
    )
    morph_acc = add_accessor(
        b''.join(struct.pack('<3f', 0.0, 0.01, 0.0) for _ in range(3)),
        5126, 'VEC3', 3, [0.0, 0.01, 0.0], [0.0, 0.01, 0.0], target=34962,
    )
    joints_acc = add_accessor(
        b''.join(struct.pack('<4H', 0, 0, 0, 0) for _ in range(3)),
        5123, 'VEC4', 3, target=34962,
    )
    weights_acc = add_accessor(
        b''.join(struct.pack('<4f', 1.0, 0.0, 0.0, 0.0) for _ in range(3)),
        5126, 'VEC4', 3, target=34962,
    )
    idx_acc = add_accessor(struct.pack('<3H', 0, 1, 2), 5123, 'SCALAR', 3, [0], [2], target=34963)

    n_joints = max(1, len(landmarks))
    ident = (1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0)
    ibm_acc = add_accessor(b''.join(struct.pack('<16f', *ident) for _ in range(n_joints)), 5126, 'MAT4', n_joints)

    nodes: list[dict] = []
    joint_indices = list(range(n_joints))
    for i, name in enumerate(landmarks):
        node: dict = {'name': name}
        if use_matrix_on_head and name == 'head':
            node['matrix'] = list(ident)
        else:
            node['translation'] = [0.0, 0.25 * (i + 1), 0.0]
            node['scale'] = [1.0, 1.0, 1.0]
        if i == 0 and n_joints > 1:
            node['children'] = list(range(1, n_joints))
        nodes.append(node)

    primary_mesh_node_idx = len(nodes)
    nodes.append({'name': 'Body_Mesh', 'mesh': 0, 'skin': 0})
    scene_root_nodes = [0, primary_mesh_node_idx]

    meshes = [
        {
            'name': 'Body',
            'primitives': [
                {
                    'attributes': {'POSITION': pos_acc, 'JOINTS_0': joints_acc, 'WEIGHTS_0': weights_acc},
                    'indices': idx_acc,
                    'material': 0,
                    'targets': [{'POSITION': morph_acc}],
                }
            ],
            'weights': [0.0],
            'extras': {'targetNames': ['Blink_L']},
        }
    ]
    materials: list[dict] = [
        {'name': 'Body_Mat', 'pbrMetallicRoughness': {'baseColorFactor': [0.8, 0.8, 0.8, 1.0], 'metallicFactor': 0.0, 'roughnessFactor': 0.5}},
        {'name': 'Trim_Mat', 'pbrMetallicRoughness': {'baseColorFactor': [0.2, 0.3, 0.5, 1.0], 'metallicFactor': 0.1, 'roughnessFactor': 0.6}},
    ]

    if include_second_mesh:
        sec_node_idx = len(nodes)
        nodes.append({'name': 'Accessory_Mesh', 'mesh': 1, 'skin': 0})
        scene_root_nodes.append(sec_node_idx)
        meshes.append(
            {
                'name': 'Accessory',
                'primitives': [
                    {
                        'attributes': {'POSITION': pos_acc, 'JOINTS_0': joints_acc, 'WEIGHTS_0': weights_acc},
                        'indices': idx_acc,
                        'material': 1,
                        'targets': [{'POSITION': morph_acc}],
                    }
                ],
                'weights': [0.0],
                'extras': {'targetNames': ['AccessoryFlex']},
            }
        )

    images: list[dict] = []
    textures: list[dict] = []
    samplers: list[dict] = []
    if include_existing_image:
        bv = add_view(make_png_bytes(2, 2, (100, 120, 140, 255)))
        images.append({'mimeType': 'image/png', 'bufferView': bv})
        samplers.append({'magFilter': 9729, 'minFilter': 9987})
        textures.append({'source': 0, 'sampler': 0})
        materials[0]['pbrMetallicRoughness']['baseColorTexture'] = {'index': 0}

    if external_image_uri is not None:
        images.append({'uri': external_image_uri})

    times_acc = add_accessor(struct.pack('<3f', 0.0, 0.5, 1.0), 5126, 'SCALAR', 3, [0.0], [1.0])
    animations: list[dict] = []
    for clip_name in clips:
        dy = 0.20 if clip_name == 'Walk_Cycle' else 0.02
        hips_t = [(0.0, 0.25, 0.0), (0.0, 0.25 + dy, 0.10), (0.0, 0.25, 0.20)]
        hips_t_acc = add_accessor(
            b''.join(struct.pack('<3f', *v) for v in hips_t),
            5126, 'VEC3', 3,
            [min(c) for c in zip(*hips_t)], [max(c) for c in zip(*hips_t)],
        )
        shared_scale_vals = [(1.0, 1.0, 1.0), (1.05, 1.05, 1.05), (1.0, 1.0, 1.0)]
        shared_scale_acc = add_accessor(
            b''.join(struct.pack('<3f', *v) for v in shared_scale_vals),
            5126, 'VEC3', 3, [1.0, 1.0, 1.0], [1.05, 1.05, 1.05],
        )
        anim_samplers = [
            {'input': times_acc, 'interpolation': 'LINEAR', 'output': hips_t_acc},
            {'input': times_acc, 'interpolation': 'LINEAR', 'output': shared_scale_acc},
        ]
        anim_channels = [{'sampler': 0, 'target': {'node': 0, 'path': 'translation'}}]
        if shared_sampler and len(landmarks) >= 4:
            lh_idx = landmarks.index('left_hand')
            rh_idx = landmarks.index('right_hand')
            anim_channels.append({'sampler': 1, 'target': {'node': lh_idx, 'path': 'scale'}})
            anim_channels.append({'sampler': 1, 'target': {'node': rh_idx, 'path': 'scale'}})
        elif len(landmarks) >= 3:
            anim_channels.append({'sampler': 1, 'target': {'node': 2, 'path': 'scale'}})

        if include_second_mesh:
            w_acc = add_accessor(struct.pack('<3f', 0.0, 0.5, 0.0), 5126, 'SCALAR', 3, [0.0], [0.5])
            anim_samplers.append({'input': times_acc, 'interpolation': 'LINEAR', 'output': w_acc})
            anim_channels.append({'sampler': len(anim_samplers) - 1, 'target': {'node': primary_mesh_node_idx + 1, 'path': 'weights'}})

        animations.append({'name': clip_name, 'samplers': anim_samplers, 'channels': anim_channels})

    buf_entry: dict = {'byteLength': len(blob)}
    if external_buffer_uri is not None:
        buf_entry['uri'] = external_buffer_uri

    doc: dict = {
        'asset': {'version': '2.0', 'generator': 'stimulus-studio-test-fixture'},
        'scene': 0,
        'scenes': [{'nodes': scene_root_nodes}],
        'nodes': nodes,
        'meshes': meshes,
        'materials': materials,
        'skins': [{'inverseBindMatrices': ibm_acc, 'joints': joint_indices}],
        'animations': animations,
        'accessors': accessors,
        'bufferViews': buffer_views,
        'buffers': [buf_entry],
    }
    if images:
        doc['images'] = images
    if textures:
        doc['textures'] = textures
    if samplers:
        doc['samplers'] = samplers

    path.write_bytes(portable._encode_glb_bytes(doc, blob))
    return path


def read_vec3_accessor(doc: dict, blob: bytearray, acc_idx: int) -> list[tuple[float, float, float]]:
    acc = doc['accessors'][acc_idx]
    view = doc['bufferViews'][acc['bufferView']]
    at = view.get('byteOffset', 0) + acc.get('byteOffset', 0)
    stride = view.get('byteStride', 12)
    return [struct.unpack_from('<3f', blob, at + k * stride) for k in range(acc['count'])]
