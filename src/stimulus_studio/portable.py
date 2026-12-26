"""Portable GLB 2.0 inspector and writer. Python 3.11+ standard library only (no Blender required)."""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import tempfile
from typing import Any

REQUIRED_LANDMARKS = frozenset({'hips', 'head', 'left_hand', 'right_hand', 'left_foot', 'right_foot'})
MAX_PNG_DIMENSION = 4096
MAX_PNG_BYTES = 32 * 1024 * 1024


def digest(path: str | Path) -> str:
    """Return the lowercase SHA-256 hex digest of a file."""
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def _is_real_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def _parse_nonneg_int_index(raw_key: Any, limit: int, label: str) -> int:
    if isinstance(raw_key, bool):
        raise ValueError(f'Invalid {label} index: {raw_key!r}')
    if isinstance(raw_key, int):
        idx = raw_key
    elif isinstance(raw_key, str) and raw_key.isdigit():
        idx = int(raw_key)
    else:
        raise ValueError(f'Invalid {label} index: {raw_key!r}')
    if idx < 0 or idx >= limit:
        raise ValueError(f'{label.capitalize()} index out of range: {idx}')
    return idx


def load_glb(path: str | Path) -> tuple[dict[str, Any], bytearray]:
    """Load and strictly validate a self-contained binary glTF 2.0 (.glb) file."""
    src = Path(path)
    if not src.is_file():
        raise ValueError(f'GLB file not found: {src}')
    file_size = src.stat().st_size
    if file_size < 28:
        raise ValueError('Expected a complete GLB 2.0 file')

    with src.open('rb') as stream:
        header = stream.read(20)
        if len(header) != 20:
            raise ValueError('Expected a complete GLB 2.0 file')
        magic, version, declared_size, json_len, json_tag = struct.unpack('<4sIII4s', header)
        if (magic, version, json_tag) != (b'glTF', 2, b'JSON') or declared_size != file_size:
            raise ValueError('Expected a complete GLB 2.0 file')
        if json_len == 0 or 20 + json_len + 8 > file_size:
            raise ValueError('Expected a complete GLB 2.0 file')

        json_bytes = stream.read(json_len)
        if len(json_bytes) != json_len:
            raise ValueError('Expected a complete GLB 2.0 file')
        try:
            doc = json.loads(json_bytes.decode('utf-8'))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError('Malformed glTF JSON chunk') from exc
        if not isinstance(doc, dict):
            raise ValueError('Malformed glTF JSON root')

        bin_hdr = stream.read(8)
        if len(bin_hdr) != 8:
            raise ValueError('Expected one embedded binary buffer')
        bin_len, bin_tag = struct.unpack('<I4s', bin_hdr)
        if bin_tag != b'BIN\0' or stream.tell() + bin_len != file_size:
            raise ValueError('Expected one embedded binary buffer')

        buffers = doc.get('buffers')
        images = doc.get('images', [])
        if not isinstance(buffers, list) or len(buffers) != 1 or not isinstance(buffers[0], dict):
            raise ValueError('Pack external images and buffers first')
        if not isinstance(images, list) or any(not isinstance(img, dict) for img in images):
            raise ValueError('Malformed glTF images list')
        if any('uri' in entry for entry in buffers + images):
            raise ValueError('Pack external images and buffers first')

        declared_buf_len = buffers[0].get('byteLength')
        if not isinstance(declared_buf_len, int) or isinstance(declared_buf_len, bool) or declared_buf_len < 0 or declared_buf_len > bin_len:
            raise ValueError('Malformed glTF binary buffer byteLength')

        blob = bytearray(stream.read(bin_len))
        if len(blob) != bin_len:
            raise ValueError('Expected one embedded binary buffer')

        for required_list in ('nodes', 'meshes'):
            if required_list in doc and not isinstance(doc[required_list], list):
                raise ValueError(f'Malformed glTF {required_list} list')
        return doc, blob


def _encode_glb_bytes(doc: dict[str, Any], blob: bytearray) -> bytes:
    padded_blob = bytearray(blob)
    padded_blob.extend(bytes(-len(padded_blob) % 4))
    doc['buffers'][0]['byteLength'] = len(padded_blob)
    header_json = json.dumps(doc, separators=(',', ':'), allow_nan=False).encode('utf-8')
    header_json += b' ' * (-len(header_json) % 4)
    total_size = 28 + len(header_json) + len(padded_blob)
    return (
        struct.pack('<4sIII4s', b'glTF', 2, total_size, len(header_json), b'JSON')
        + header_json
        + struct.pack('<I4s', len(padded_blob), b'BIN\0')
        + bytes(padded_blob)
    )


def save_glb(path: str | Path, doc: dict[str, Any], blob: bytearray) -> None:
    """Write a complete GLB 2.0 file atomically without ever overwriting an existing file."""
    dst = Path(path)
    if dst.exists():
        raise FileExistsError(f'Output file already exists: {dst}')
    payload = _encode_glb_bytes(doc, blob)

    fd, tmp_name = tempfile.mkstemp(prefix='.glb_tmp_', suffix='.glb', dir=str(dst.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, 'wb') as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        try:
            os.link(tmp_path, dst)
        except OSError as exc:
            if dst.exists():
                raise FileExistsError(f'Output file already exists: {dst}') from exc
            with dst.open('xb') as fh:
                fh.write(payload)
    finally:
        try:
            if tmp_path.exists():
                tmp_path.unlink()
        except OSError:
            pass


def inspect(doc: dict[str, Any]) -> dict[str, Any]:
    """Inspect a loaded glTF JSON document and return a deterministic structural inventory."""
    nodes = doc.get('nodes')
    meshes = doc.get('meshes', [])
    if not isinstance(nodes, list):
        raise ValueError('Malformed glTF nodes list')
    if not isinstance(meshes, list):
        raise ValueError('Malformed glTF meshes list')

    names = [n.get('name', '') if isinstance(n, dict) else '' for n in nodes]
    bones: set[str] = set()
    for skin in doc.get('skins', []):
        if not isinstance(skin, dict) or not isinstance(skin.get('joints'), list):
            raise ValueError('Malformed glTF skin entry')
        for j in skin['joints']:
            if not isinstance(j, int) or isinstance(j, bool) or j < 0 or j >= len(names):
                raise ValueError(f'Skin joint index out of range: {j!r}')
            bones.add(names[j])

    targets: set[str] = set()
    for mesh in meshes:
        if isinstance(mesh, dict):
            extras = mesh.get('extras')
            if isinstance(extras, dict):
                for name in extras.get('targetNames', []):
                    if isinstance(name, str):
                        targets.add(name)

    clips = [a.get('name', '') for a in doc.get('animations', []) if isinstance(a, dict)]
    return dict(
        clips=clips,
        bones=sorted(bones),
        morphs=sorted(targets),
        units='metres',
        up='Y',
        missing_landmarks=sorted(REQUIRED_LANDMARKS - bones),
        images=len(doc.get('images', [])),
    )


def vec(data: Any, lower: float = 0.4, upper: float = 2.0) -> list[float]:
    """Validate a finite 3-element numeric vector within [lower, upper], rejecting booleans."""
    if not isinstance(data, (list, tuple)) or len(data) != 3:
        raise ValueError('Invalid transform or colour')
    out: list[float] = []
    for v in data:
        if not _is_real_number(v):
            raise ValueError('Invalid transform or colour')
        fv = float(v)
        if not (lower <= fv <= upper):
            raise ValueError('Invalid transform or colour')
        out.append(fv)
    return out


def _unit_float(value: Any, label: str) -> float:
    if not _is_real_number(value):
        raise ValueError(f'Invalid {label}: {value!r}')
    return max(0.0, min(1.0, float(value)))


def append_view(doc: dict[str, Any], blob: bytearray, data: bytes) -> int:
    """Append 4-byte-aligned binary data to the embedded buffer and register a new bufferView."""
    blob.extend(bytes(-len(blob) % 4))
    views = doc.setdefault('bufferViews', [])
    views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(data)))
    blob.extend(data)
    return len(views) - 1


def rewrite_transforms(doc: dict[str, Any], blob: bytearray, settings: dict[str, Any]) -> None:
    """Apply rest-pose and animation-channel joint scale/length transforms without mutating shared samplers."""
    nodes = doc['nodes']
    scales = settings.get('scale', {})
    offsets = settings.get('length', {})
    if not isinstance(scales, dict) or not isinstance(offsets, dict):
        raise ValueError('Transform settings scale and length must be mappings')

    changes: dict[tuple[int, str], list[float]] = {}
    for i, node in enumerate(nodes):
        if not isinstance(node, dict):
            continue
        name = node.get('name', '')
        for path, source, default in (('translation', offsets, [0.0, 0.0, 0.0]), ('scale', scales, [1.0, 1.0, 1.0])):
            if name not in source:
                continue
            if 'matrix' in node:
                raise ValueError(f'Node {name!r} uses a matrix transform; TRS transform required')
            factor = vec(source[name])
            base = node.get(path, default)
            if not isinstance(base, list) or len(base) != 3 or not all(_is_real_number(v) for v in base):
                raise ValueError(f'Malformed node {path} on {name!r}')
            node[path] = [float(v) * t for v, t in zip(base, factor)]
            changes[(i, path)] = factor

    accessors = doc.setdefault('accessors', [])
    buffer_views = doc.setdefault('bufferViews', [])
    copies: dict[tuple[int, tuple[float, float, float]], int] = {}

    for clip in doc.get('animations', []):
        if not isinstance(clip, dict):
            raise ValueError('Malformed glTF animation entry')
        channels = clip.get('channels', [])
        samplers = clip.get('samplers', [])
        if not isinstance(channels, list) or not isinstance(samplers, list):
            raise ValueError('Malformed glTF animation channels or samplers')

        sampler_ref_counts: dict[int, int] = {}
        for channel in channels:
            if not isinstance(channel, dict) or 'sampler' not in channel:
                raise ValueError('Malformed glTF animation channel')
            s_idx = channel['sampler']
            if not isinstance(s_idx, int) or isinstance(s_idx, bool) or s_idx < 0 or s_idx >= len(samplers):
                raise ValueError(f'Animation sampler index out of range: {s_idx!r}')
            sampler_ref_counts[s_idx] = sampler_ref_counts.get(s_idx, 0) + 1

        cloned_samplers: dict[tuple[int, int], int] = {}

        for channel in channels:
            target = channel.get('target')
            if not isinstance(target, dict):
                raise ValueError('Malformed glTF animation target')
            key = (target.get('node'), target.get('path'))
            if key not in changes:
                continue

            orig_sampler_idx = channel['sampler']
            sampler = samplers[orig_sampler_idx]
            if not isinstance(sampler, dict) or 'output' not in sampler:
                raise ValueError('Malformed glTF animation sampler')
            orig_output = sampler['output']
            if not isinstance(orig_output, int) or isinstance(orig_output, bool) or orig_output < 0 or orig_output >= len(accessors):
                raise ValueError(f'Animation output accessor out of range: {orig_output!r}')

            factor_tuple = tuple(changes[key])
            code = (orig_output, factor_tuple)
            if code not in copies:
                acc = accessors[orig_output]
                if not isinstance(acc, dict) or acc.get('type') != 'VEC3' or acc.get('componentType') != 5126 or 'sparse' in acc:
                    raise ValueError('Unsupported joint accessor')
                count = acc.get('count', 0)
                if not isinstance(count, int) or isinstance(count, bool) or count <= 0:
                    raise ValueError('Unsupported empty joint accessor')
                bv_idx = acc.get('bufferView')
                if not isinstance(bv_idx, int) or isinstance(bv_idx, bool) or bv_idx < 0 or bv_idx >= len(buffer_views):
                    raise ValueError('Malformed accessor bufferView index')
                view = buffer_views[bv_idx]
                at = view.get('byteOffset', 0) + acc.get('byteOffset', 0)
                stride = view.get('byteStride', 12)
                if at < 0 or stride < 12 or at + (count - 1) * stride + 12 > len(blob):
                    raise ValueError('Corrupted or truncated joint accessor bufferView')

                values = []
                for k in range(count):
                    raw_xyz = struct.unpack_from('<3f', blob, at + k * stride)
                    if not all(math.isfinite(x) for x in raw_xyz):
                        raise ValueError('Non-finite value in joint animation accessor')
                    values.append(tuple(a * b for a, b in zip(raw_xyz, factor_tuple)))

                raw = b''.join(struct.pack('<3f', *value) for value in values)
                copies[code] = len(accessors)
                accessors.append(
                    dict(
                        bufferView=append_view(doc, blob, raw),
                        count=len(values),
                        componentType=5126,
                        type='VEC3',
                        min=list(map(min, zip(*values))),
                        max=list(map(max, zip(*values))),
                    )
                )

            new_acc_idx = copies[code]
            if sampler_ref_counts[orig_sampler_idx] > 1:
                clone_key = (orig_sampler_idx, new_acc_idx)
                if clone_key not in cloned_samplers:
                    new_sampler = dict(sampler)
                    new_sampler['output'] = new_acc_idx
                    cloned_samplers[clone_key] = len(samplers)
                    samplers.append(new_sampler)
                channel['sampler'] = cloned_samplers[clone_key]
            else:
                sampler['output'] = new_acc_idx

    root_scale = vec(settings.get('root', [1.0, 1.0, 1.0]), 0.35, 2.5)
    origin_offset = vec(settings.get('origin', [0.0, 0.0, 0.0]), -0.5, 0.5)
    for scene in doc.get('scenes', []):
        if not isinstance(scene, dict):
            raise ValueError('Malformed glTF scene entry')
        scene_nodes = scene.get('nodes', [])
        if not isinstance(scene_nodes, list):
            raise ValueError('Malformed glTF scene nodes list')
        wrapper = dict(
            name='Profile_Root',
            children=list(scene_nodes),
            scale=root_scale,
            translation=origin_offset,
        )
        scene['nodes'] = [len(nodes)]
        nodes.append(wrapper)


def _decode_png_map(png_b64: Any) -> bytes:
    if not isinstance(png_b64, str) or not png_b64:
        raise ValueError('Expected an embedded PNG up to 4096 px')
    try:
        data = base64.b64decode(png_b64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError('Expected an embedded PNG up to 4096 px') from exc
    if len(data) < 24 or len(data) > MAX_PNG_BYTES:
        raise ValueError('Expected an embedded PNG up to 4096 px')
    if data[:8] != b'\x89PNG\r\n\x1a\n' or data[12:16] != b'IHDR':
        raise ValueError('Expected an embedded PNG up to 4096 px')
    width, height = struct.unpack_from('>II', data, 16)
    if not (1 <= width <= MAX_PNG_DIMENSION and 1 <= height <= MAX_PNG_DIMENSION):
        raise ValueError('Expected an embedded PNG up to 4096 px')
    return data


def export(source: str | Path, output: str | Path, settings: dict[str, Any]) -> dict[str, Any]:
    """Bake validated proportion, visibility, material and PNG map changes into a new portable GLB."""
    if not isinstance(settings, dict):
        raise ValueError('Export settings must be a mapping')
    out_path = Path(output)
    if out_path.exists():
        raise FileExistsError(f'Output file already exists: {out_path}')

    doc, blob = load_glb(source)
    original = inspect(doc)
    if original['missing_landmarks']:
        raise ValueError('Map this skeleton before applying profile transforms')

    clip = settings.get('clip')
    if not isinstance(clip, str) or not clip or clip not in original['clips']:
        raise ValueError('Choose an embedded action')

    raw_hidden = settings.get('hidden', [])
    if not isinstance(raw_hidden, (list, set, tuple)):
        raise ValueError('Hidden node list must be a sequence of node indices')
    node_count = len(doc['nodes'])
    hidden = {_parse_nonneg_int_index(i, node_count, 'node') for i in raw_hidden}

    materials_cfg = settings.get('materials', {})
    maps_cfg = settings.get('maps', {})
    if not isinstance(materials_cfg, dict) or not isinstance(maps_cfg, dict):
        raise ValueError('Material and map overrides must be mappings')

    warnings_list = settings.get('warnings', [])
    if not isinstance(warnings_list, list) or any(not isinstance(w, str) for w in warnings_list):
        raise ValueError('Warnings must be a list of strings')

    rewrite_transforms(doc, blob, settings)

    removed: set[int] = set()
    for i, node in enumerate(doc['nodes']):
        if i in hidden and isinstance(node, dict) and 'mesh' in node:
            for k in ('mesh', 'skin', 'weights'):
                node.pop(k, None)
            removed.add(i)

    if removed:
        for anim in doc.get('animations', []):
            if isinstance(anim, dict) and isinstance(anim.get('channels'), list):
                anim['channels'] = [
                    ch
                    for ch in anim['channels']
                    if not (ch.get('target', {}).get('node') in removed and ch.get('target', {}).get('path') == 'weights')
                ]

    if not any(isinstance(n, dict) and 'mesh' in n for n in doc['nodes']):
        raise ValueError('No visible character')

    materials = doc.get('materials', [])
    if not isinstance(materials, list):
        raise ValueError('Malformed glTF materials list')

    baked_materials: list[str] = []
    for key, values in materials_cfg.items():
        idx = _parse_nonneg_int_index(key, len(materials), 'material')
        if not isinstance(values, dict) or 'rgb' not in values:
            raise ValueError('Invalid transform or colour')
        mat = materials[idx]
        pbr = mat.setdefault('pbrMetallicRoughness', {})
        col = vec(values['rgb'], 0.0, 1.0)
        alpha = _unit_float(values.get('alpha', 1.0), 'alpha')
        pbr['baseColorFactor'] = col + [alpha]
        for field in ('metallicFactor', 'roughnessFactor'):
            if field in values:
                pbr[field] = _unit_float(values[field], field)
        baked_materials.append(str(key))

    baked_maps: list[str] = []
    if maps_cfg:
        images = doc.setdefault('images', [])
        textures = doc.setdefault('textures', [])
        for key, png_b64 in maps_cfg.items():
            idx = _parse_nonneg_int_index(key, len(materials), 'material')
            data = _decode_png_map(png_b64)
            pbr = materials[idx].setdefault('pbrMetallicRoughness', {})
            tx = pbr.setdefault('baseColorTexture', {})
            orig_tex = textures[tx['index']] if ('index' in tx and 0 <= tx['index'] < len(textures)) else {}
            new_tex: dict[str, Any] = dict(source=len(images))
            if isinstance(orig_tex, dict) and 'sampler' in orig_tex:
                new_tex['sampler'] = orig_tex['sampler']
            images.append(dict(mimeType='image/png', bufferView=append_view(doc, blob, data)))
            tx['index'] = len(textures)
            textures.append(new_tex)
            baked_maps.append(str(key))

    summary = inspect(doc)
    expected_images = original['images'] + len(baked_maps)
    orig_struct = {k: v for k, v in original.items() if k != 'images'}
    new_struct = {k: v for k, v in summary.items() if k != 'images'}
    if new_struct != orig_struct or summary['images'] != expected_images:
        raise ValueError('Rig or clip inventory changed')

    save_glb(out_path, doc, blob)

    return dict(
        schema=1,
        base=Path(source).name,
        base_sha256=digest(source),
        sha256=digest(out_path),
        profile=settings.get('profile', {}),
        clip=clip,
        inventory=summary,
        hidden_nodes=[doc['nodes'][i].get('name') for i in sorted(removed)],
        transforms={k: settings.get(k) for k in ('scale', 'length', 'origin', 'root')},
        baked_materials=baked_materials,
        baked_maps=baked_maps,
        limitations=list(warnings_list),
        rights='Working portable export. Check upstream source rights before redistribution.',
    )
