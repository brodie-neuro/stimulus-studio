"""Unit and adversarial tests for stimulus_studio.portable."""
from __future__ import annotations

import base64
import math
from pathlib import Path
import struct

import pytest

from stimulus_studio import portable
from tests.conftest import build_synthetic_glb, make_png_bytes, read_vec3_accessor


def test_malformed_and_truncated_glbs_rejected(tmp_path: Path):
    valid = build_synthetic_glb(tmp_path / 'valid.glb')
    raw = valid.read_bytes()

    for name, payload in (
        ('empty.glb', b''),
        ('short_10.glb', raw[:10]),
        ('short_20.glb', raw[:20]),
        ('bad_magic.glb', b'XXXX' + raw[4:]),
        ('bad_version.glb', raw[:4] + struct.pack('<I', 1) + raw[8:]),
        ('truncated_half.glb', raw[: len(raw) // 2]),
        ('trailing_garbage.glb', raw + b'\x00\x00\x00\x00'),
        ('bad_json_tag.glb', raw[:16] + b'XXXX' + raw[20:]),
    ):
        p = tmp_path / name
        p.write_bytes(payload)
        with pytest.raises(ValueError):
            portable.load_glb(p)

    bad_json = b'{not json   '
    bad_bin = b'\x00\x00\x00\x00'
    bad_pkt = (
        struct.pack('<4sIII4s', b'glTF', 2, 28 + len(bad_json) + len(bad_bin), len(bad_json), b'JSON')
        + bad_json
        + struct.pack('<I4s', len(bad_bin), b'BIN\0')
        + bad_bin
    )
    bad_json_path = tmp_path / 'bad_json.glb'
    bad_json_path.write_bytes(bad_pkt)
    with pytest.raises(ValueError, match='Malformed glTF JSON'):
        portable.load_glb(bad_json_path)


def test_external_resources_rejected(tmp_path: Path):
    ext_buf = build_synthetic_glb(tmp_path / 'ext_buf.glb', external_buffer_uri='external.bin')
    with pytest.raises(ValueError, match='Pack external images and buffers first'):
        portable.load_glb(ext_buf)

    ext_img = build_synthetic_glb(tmp_path / 'ext_img.glb', external_image_uri='https://example.invalid/tex.png')
    with pytest.raises(ValueError, match='Pack external images and buffers first'):
        portable.load_glb(ext_img)

    data_img = build_synthetic_glb(tmp_path / 'data_img.glb', external_image_uri='data:image/png;base64,AAAA')
    with pytest.raises(ValueError, match='Pack external images and buffers first'):
        portable.load_glb(data_img)


def test_missing_landmarks_and_invalid_clip_leave_no_output(tmp_path: Path):
    no_foot = build_synthetic_glb(
        tmp_path / 'missing_foot.glb',
        landmarks=('hips', 'head', 'left_hand', 'right_hand', 'left_foot'),
    )
    out = tmp_path / 'out_missing.glb'
    with pytest.raises(ValueError, match='Map this skeleton'):
        portable.export(no_foot, out, {'clip': 'Walk_Cycle'})
    assert not out.exists()

    valid = build_synthetic_glb(tmp_path / 'valid.glb')
    out2 = tmp_path / 'out_bad_clip.glb'
    with pytest.raises(ValueError, match='Choose an embedded action'):
        portable.export(valid, out2, {'clip': 'NonExistent_Clip'})
    assert not out2.exists()


def test_shared_sampler_cloned_not_mutated(tmp_path: Path):
    src = build_synthetic_glb(tmp_path / 'shared.glb', shared_sampler=True)
    out = tmp_path / 'shared_out.glb'
    portable.export(src, out, {'clip': 'Walk_Cycle', 'scale': {'left_hand': [1.5, 1.5, 1.5]}})

    doc, blob = portable.load_glb(out)
    names = [n.get('name') for n in doc['nodes']]
    lh_idx, rh_idx = names.index('left_hand'), names.index('right_hand')
    walk = next(a for a in doc['animations'] if a['name'] == 'Walk_Cycle')
    lh_ch = next(c for c in walk['channels'] if c['target']['node'] == lh_idx and c['target']['path'] == 'scale')
    rh_ch = next(c for c in walk['channels'] if c['target']['node'] == rh_idx and c['target']['path'] == 'scale')

    assert lh_ch['sampler'] != rh_ch['sampler']
    lh_vals = read_vec3_accessor(doc, blob, walk['samplers'][lh_ch['sampler']]['output'])
    rh_vals = read_vec3_accessor(doc, blob, walk['samplers'][rh_ch['sampler']]['output'])
    assert math.isclose(lh_vals[0][0], 1.5, rel_tol=1e-5)
    assert math.isclose(lh_vals[1][0], 1.575, rel_tol=1e-5)
    assert math.isclose(rh_vals[0][0], 1.0, rel_tol=1e-5)
    assert math.isclose(rh_vals[1][0], 1.05, rel_tol=1e-5)


def test_shared_sampler_distinct_factors_both_joints(tmp_path: Path):
    src = build_synthetic_glb(tmp_path / 'shared2.glb', shared_sampler=True)
    out = tmp_path / 'shared2_out.glb'
    portable.export(
        src,
        out,
        {'clip': 'Walk_Cycle', 'scale': {'left_hand': [1.4, 1.4, 1.4], 'right_hand': [0.7, 0.7, 0.7]}},
    )
    doc, blob = portable.load_glb(out)
    names = [n.get('name') for n in doc['nodes']]
    lh_idx, rh_idx = names.index('left_hand'), names.index('right_hand')
    walk = next(a for a in doc['animations'] if a['name'] == 'Walk_Cycle')
    lh_ch = next(c for c in walk['channels'] if c['target']['node'] == lh_idx and c['target']['path'] == 'scale')
    rh_ch = next(c for c in walk['channels'] if c['target']['node'] == rh_idx and c['target']['path'] == 'scale')
    assert math.isclose(read_vec3_accessor(doc, blob, walk['samplers'][lh_ch['sampler']]['output'])[0][0], 1.4, rel_tol=1e-5)
    assert math.isclose(read_vec3_accessor(doc, blob, walk['samplers'][rh_ch['sampler']]['output'])[0][0], 0.7, rel_tol=1e-5)


def test_colour_only_changes_and_repeated_exports_are_deterministic(tmp_path: Path):
    src = build_synthetic_glb(tmp_path / 'colour_src.glb')
    src_sha = portable.digest(src)
    settings = {
        'clip': 'Idle_Stance',
        'materials': {'0': {'rgb': [0.15, 0.35, 0.75], 'alpha': 1.0, 'roughnessFactor': 0.42, 'metallicFactor': 0.05}},
    }
    out1 = tmp_path / 'out1.glb'
    out2 = tmp_path / 'out2.glb'
    rec1 = portable.export(src, out1, settings)
    rec2 = portable.export(src, out2, settings)

    assert portable.digest(src) == src_sha
    assert rec1['sha256'] == rec2['sha256']
    assert out1.read_bytes() == out2.read_bytes()

    with pytest.raises(FileExistsError):
        portable.export(src, out1, settings)
    assert portable.digest(out1) == rec1['sha256']


def test_embedded_png_map_updates_inventory_cleanly(tmp_path: Path):
    src = build_synthetic_glb(tmp_path / 'img_src.glb', include_existing_image=True)
    png_b64 = base64.b64encode(make_png_bytes(8, 8, (40, 180, 90, 255))).decode('ascii')

    out = tmp_path / 'img_out.glb'
    rec = portable.export(src, out, {'clip': 'Walk_Cycle', 'maps': {'0': png_b64}})
    assert rec['inventory']['images'] == 2
    assert rec['baked_maps'] == ['0']

    src_no_img = build_synthetic_glb(tmp_path / 'no_img.glb', include_existing_image=False)
    out2 = tmp_path / 'no_img_out.glb'
    rec2 = portable.export(src_no_img, out2, {'clip': 'Walk_Cycle', 'maps': {'1': png_b64}})
    assert rec2['inventory']['images'] == 1

    out_bad = tmp_path / 'bad_png.glb'
    with pytest.raises(ValueError, match='embedded PNG'):
        portable.export(src_no_img, out_bad, {'clip': 'Walk_Cycle', 'maps': {'0': base64.b64encode(b'BAD').decode()}})
    assert not out_bad.exists()


def test_validation_guards_bool_nan_negative_hidden_and_matrix(tmp_path: Path):
    src = build_synthetic_glb(tmp_path / 'guards.glb')
    with pytest.raises(ValueError):
        portable.vec([True, 1.0, 1.0])
    with pytest.raises(ValueError):
        portable.vec([float('nan'), 1.0, 1.0])
    with pytest.raises(ValueError):
        portable.vec([float('inf'), 1.0, 1.0])

    with pytest.raises(ValueError, match='Invalid material index'):
        portable.export(src, tmp_path / 'neg_mat.glb', {'clip': 'Idle_Stance', 'materials': {'-1': {'rgb': [1, 1, 1]}}})

    doc, _ = portable.load_glb(src)
    mesh_nodes = [i for i, n in enumerate(doc['nodes']) if 'mesh' in n]
    with pytest.raises(ValueError, match='No visible character'):
        portable.export(src, tmp_path / 'all_hidden.glb', {'clip': 'Idle_Stance', 'hidden': mesh_nodes})
    assert not (tmp_path / 'all_hidden.glb').exists()

    rec = portable.export(src, tmp_path / 'one_hidden.glb', {'clip': 'Idle_Stance', 'hidden': [mesh_nodes[1]]})
    assert rec['hidden_nodes'] == ['Accessory_Mesh']

    mat_src = build_synthetic_glb(tmp_path / 'matrix_node.glb', use_matrix_on_head=True)
    with pytest.raises(ValueError, match='matrix transform'):
        portable.export(mat_src, tmp_path / 'matrix_out.glb', {'clip': 'Idle_Stance', 'scale': {'head': [1.1, 1.1, 1.1]}})
