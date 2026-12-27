# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Pure-Python glTF 2.0 (.glb) identifier anonymiser and personal-name leak scanner.

Safely replaces identifying strings in glTF JSON metadata (nodes, meshes, materials,
images, textures, skins, scenes) with neutral researcher identifiers (e.g. ``C1``)
while preserving the entire binary BIN buffer bit-for-bit (vertices, UVs, skin weights,
morph targets, animation keyframes, and embedded image bytes remain untouched) and
preserving all mapped skeletal joint names required by ``stimulus_studio.rig_map``.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

from . import portable

NEUTRAL_CHAR_ID_RE = re.compile(r'^(?:C[1-9]\d*|ML[1-9]\d*)$')


def validate_neutral_character_id(char_id: str) -> str:
    """Validate that a public character identifier follows neutral C1..Cn or ML1..MLn format."""
    if not isinstance(char_id, str) or not NEUTRAL_CHAR_ID_RE.fullmatch(char_id):
        raise ValueError(f'Public character identifier must match C<n> or ML<n>, got: {char_id!r}')
    return char_id


def scan_glb_for_tokens(
    doc: dict[str, Any],
    blocked_tokens: list[str] | tuple[str, ...],
) -> list[dict[str, str]]:
    """Scan all textual fields in a loaded glTF JSON document for blocked identifying substrings."""
    lowered = [t.strip().lower() for t in blocked_tokens if isinstance(t, str) and t.strip()]
    if not lowered:
        return []
    hits: list[dict[str, str]] = []

    def _check(section: str, idx: int, field: str, value: Any) -> None:
        if not isinstance(value, str):
            return
        v_low = value.lower()
        for tok in lowered:
            if tok in v_low:
                hits.append({'section': section, 'index': str(idx), 'field': field, 'value': value, 'token': tok})

    for section in ('scenes', 'nodes', 'meshes', 'materials', 'images', 'textures', 'skins', 'animations'):
        entries = doc.get(section, [])
        if not isinstance(entries, list):
            continue
        for idx, item in enumerate(entries):
            if isinstance(item, dict):
                _check(section, idx, 'name', item.get('name'))
                extras = item.get('extras')
                if isinstance(extras, dict):
                    for ek, ev in extras.items():
                        _check(section, idx, f'extras.{ek}', ev)

    asset = doc.get('asset')
    if isinstance(asset, dict):
        for k, v in asset.items():
            _check('asset', 0, k, v)
    return hits


def _replace_tokens_ci(text: str, patterns: list[re.Pattern[str]], replacement: str) -> str:
    out = text
    for pat in patterns:
        out = pat.sub(replacement, out)
    # Collapse duplicate neutral prefixes such as C1_C1_ -> C1_
    dup = re.compile(rf'(?:{re.escape(replacement)}[_ -]+){{2,}}')
    out = dup.sub(f'{replacement}_', out)
    return out


def anonymize_glb(
    source: str | Path,
    output: str | Path,
    *,
    neutral_id: str,
    redact_tokens: list[str] | tuple[str, ...],
    preserve_skin_joint_names: bool = True,
) -> dict[str, Any]:
    """Create a fresh anonymised copy of a self-contained GLB without modifying geometry or animations.

    The source GLB is opened read-only and never overwritten. The embedded binary BIN buffer
    (meshes, weights, animations, textures) is preserved byte-for-byte.
    """
    cid = validate_neutral_character_id(neutral_id)
    out_path = Path(output)
    if out_path.exists():
        raise FileExistsError(f'Refusing to overwrite existing output GLB: {out_path}')

    clean_tokens = sorted({t.strip() for t in redact_tokens if isinstance(t, str) and t.strip()}, key=len, reverse=True)
    if not clean_tokens:
        raise ValueError('Provide at least one non-empty token to redact')
    patterns = [re.compile(re.escape(tok), re.IGNORECASE) for tok in clean_tokens]

    doc, blob = portable.load_glb(source)
    bin_sha_before = hashlib.sha256(bytes(blob)).hexdigest()
    inv_before = portable.inspect(doc)

    # Identify joint node indices so canonical skeletal bone names remain intact for rig_map/motion-qc
    joint_indices: set[int] = set()
    if preserve_skin_joint_names:
        for skin in doc.get('skins', []):
            if isinstance(skin, dict) and isinstance(skin.get('joints'), list):
                for j in skin['joints']:
                    if isinstance(j, int):
                        joint_indices.add(j)

    renamed: list[dict[str, str]] = []
    for section in ('scenes', 'nodes', 'meshes', 'materials', 'images', 'textures', 'skins'):
        entries = doc.get(section, [])
        if not isinstance(entries, list):
            continue
        for idx, item in enumerate(entries):
            if not isinstance(item, dict):
                continue
            if section == 'nodes' and idx in joint_indices:
                continue
            name = item.get('name')
            if isinstance(name, str) and name:
                new_name = _replace_tokens_ci(name, patterns, cid)
                if new_name != name:
                    item['name'] = new_name
                    renamed.append({'section': section, 'index': str(idx), 'old_len': str(len(name)), 'new_name': new_name})

    # Attach neutral provenance metadata without storing any redacted token
    asset = doc.setdefault('asset', {'version': '2.0'})
    extras = asset.setdefault('extras', {})
    if isinstance(extras, dict):
        extras['stimulus_studio_character_id'] = cid
        extras['stimulus_studio_anonymized'] = True

    remaining = scan_glb_for_tokens(doc, clean_tokens)
    if remaining:
        raise ValueError(f'Anonymisation incomplete; {len(remaining)} blocked token occurrence(s) remain in GLB JSON')

    out_path.parent.mkdir(parents=True, exist_ok=True)
    portable.save_glb(out_path, doc, blob)

    # Re-load and strictly verify binary invariance + structural invariance
    doc_after, blob_after = portable.load_glb(out_path)
    bin_sha_after = hashlib.sha256(bytes(blob_after)).hexdigest()
    inv_after = portable.inspect(doc_after)
    assert bin_sha_after == bin_sha_before, 'Binary BIN buffer changed during anonymisation'
    assert inv_after['bones'] == inv_before['bones'], 'Skeletal bones changed during anonymisation'
    assert inv_after['clips'] == inv_before['clips'], 'Animation clips changed during anonymisation'
    assert inv_after['morphs'] == inv_before['morphs'], 'Morph targets changed during anonymisation'
    assert inv_after['images'] == inv_before['images'], 'Embedded image count changed during anonymisation'

    return {
        'ok': True,
        'character_id': cid,
        'output': str(out_path.resolve()),
        'output_sha256': portable.digest(out_path),
        'bin_buffer_sha256': bin_sha_after,
        'bin_buffer_unchanged': True,
        'renamed_entries': len(renamed),
        'remaining_blocked_tokens': 0,
        'bones_count': len(inv_after['bones']),
        'clips_count': len(inv_after['clips']),
        'images_count': inv_after['images'],
    }
