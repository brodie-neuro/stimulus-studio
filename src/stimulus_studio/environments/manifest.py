# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Asset provenance manifest, license-separation validator, and SHA-256 checksum utilities."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from pathlib import Path
from typing import Any

from .loader import normalize_rel_posix, safe_resolve_under

SHA256_RE = re.compile(r'^[0-9a-f]{64}$')
MANIFEST_SCHEMA_VERSION = 1
ENV_METADATA_SCHEMA_VERSION = 1

# Third-party assets must keep their original licence (never relicensed as Apache-2.0).
THIRD_PARTY_ALLOWED_LICENSES = frozenset({'CC0-1.0', 'CC-BY-4.0', 'Public-Domain'})
ORIGINAL_ALLOWED_LICENSES = frozenset({'Apache-2.0', 'CC0-1.0'})


def sha256_file(path: str | Path) -> str:
    """Compute lowercase SHA-256 hex digest of a file using streaming reads."""
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def parse_checksums_text(text: str) -> dict[str, str]:
    """Parse standard ``<sha256>  <relative_posix_path>`` checksums text."""
    entries: dict[str, str] = {}
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith('#'):
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            raise ValueError(f'Malformed checksum line {line_no}: {raw_line!r}')
        digest, rel_raw = parts[0].lower(), parts[1].strip()
        if rel_raw.startswith('*'):
            rel_raw = rel_raw[1:]
        if not SHA256_RE.fullmatch(digest):
            raise ValueError(f'Invalid SHA-256 digest on line {line_no}: {digest!r}')
        rel = normalize_rel_posix(rel_raw)
        if rel in entries:
            raise ValueError(f'Duplicate checksum entry for {rel!r}')
        entries[rel] = digest
    return entries


def format_checksums_text(entries: dict[str, str]) -> str:
    """Serialize ``{rel_posix_path: sha256}`` deterministically in sorted path order."""
    lines: list[str] = []
    for rel in sorted(entries):
        clean_rel = normalize_rel_posix(rel)
        digest = entries[rel].lower()
        if not SHA256_RE.fullmatch(digest):
            raise ValueError(f'Invalid SHA-256 digest for {clean_rel!r}: {digest!r}')
        lines.append(f'{digest}  {clean_rel}')
    return '\n'.join(lines) + ('\n' if lines else '')


def compute_directory_checksums(
    root_dir: str | Path,
    *,
    exclude_names: frozenset[str] = frozenset({'checksums.sha256'}),
) -> dict[str, str]:
    """Hash every regular file beneath ``root_dir`` with clean POSIX relative keys."""
    root = Path(root_dir).expanduser().resolve()
    out: dict[str, str] = {}
    for p in sorted(root.rglob('*')):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if rel in exclude_names or p.name in exclude_names:
            continue
        out[rel] = sha256_file(p)
    return out


def verify_checksums(
    root_dir: str | Path,
    checksums_path: str | Path | None = None,
) -> dict[str, Any]:
    """Verify all files listed in ``checksums.sha256`` under ``root_dir``."""
    root = Path(root_dir).expanduser().resolve()
    cs_path = Path(checksums_path).resolve() if checksums_path is not None else (root / 'checksums.sha256')
    if not cs_path.is_file():
        return {
            'ok': False,
            'checksums_file': str(cs_path),
            'verified_count': 0,
            'missing': ['checksums.sha256'],
            'mismatched': [],
            'error': 'checksums.sha256 not found',
        }

    expected = parse_checksums_text(cs_path.read_text(encoding='utf-8'))
    verified = 0
    missing: list[str] = []
    mismatched: list[dict[str, str]] = []

    for rel, exp_hash in expected.items():
        fp = safe_resolve_under(root, rel)
        if not fp.is_file():
            missing.append(rel)
            continue
        actual = sha256_file(fp)
        if actual != exp_hash:
            mismatched.append({'path': rel, 'expected': exp_hash, 'actual': actual})
        else:
            verified += 1

    return {
        'ok': (len(missing) == 0 and len(mismatched) == 0 and verified == len(expected)),
        'checksums_file': str(cs_path),
        'expected_count': len(expected),
        'verified_count': verified,
        'missing': missing,
        'mismatched': mismatched,
    }


def validate_asset_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    """Validate an ``ASSET_MANIFEST.json`` structure and license-separation invariants."""
    errors: list[str] = []
    if not isinstance(manifest, dict):
        return {'ok': False, 'errors': ['Manifest root must be a JSON object']}

    if manifest.get('schema_version') != MANIFEST_SCHEMA_VERSION:
        errors.append(f'Unsupported schema_version: {manifest.get("schema_version")!r}')
    if manifest.get('software_license') != 'Apache-2.0':
        errors.append(f'Expected software_license == "Apache-2.0", found {manifest.get("software_license")!r}')

    assets = manifest.get('assets')
    if not isinstance(assets, list):
        errors.append('Manifest "assets" must be a list')
        return {'ok': False, 'errors': errors}

    seen_ids: set[str] = set()
    file_count = 0
    for idx, entry in enumerate(assets):
        if not isinstance(entry, dict):
            errors.append(f'assets[{idx}] must be an object')
            continue
        aid = entry.get('asset_id')
        if not isinstance(aid, str) or not aid.strip():
            errors.append(f'assets[{idx}] missing valid asset_id')
            continue
        if aid in seen_ids:
            errors.append(f'Duplicate asset_id in manifest: {aid!r}')
        seen_ids.add(aid)

        origin = entry.get('origin')
        lic = entry.get('license')
        if origin == 'third_party':
            if lic == 'Apache-2.0':
                errors.append(f'Third-party asset {aid!r} must NOT be relicensed as Apache-2.0')
            elif lic not in THIRD_PARTY_ALLOWED_LICENSES:
                errors.append(f'Third-party asset {aid!r} has unverified/disallowed license: {lic!r}')
            if not isinstance(entry.get('source_url'), str) or not entry['source_url'].startswith('https://'):
                errors.append(f'Third-party asset {aid!r} missing verified https:// source_url')
        elif origin == 'original_procedural':
            if lic not in ORIGINAL_ALLOWED_LICENSES:
                errors.append(f'Original procedural asset {aid!r} has unexpected license: {lic!r}')
        else:
            errors.append(f'Asset {aid!r} has invalid origin: {origin!r}')

        files = entry.get('files', [])
        if not isinstance(files, list) or not files:
            errors.append(f'Asset {aid!r} must declare at least one file entry')
            continue
        for f_ent in files:
            if not isinstance(f_ent, dict):
                errors.append(f'Asset {aid!r} contains non-object file entry')
                continue
            file_count += 1
            try:
                normalize_rel_posix(f_ent.get('relative_path', ''))
            except ValueError as exc:
                errors.append(f'Asset {aid!r} invalid file path: {exc}')
            digest = f_ent.get('sha256', '')
            if not isinstance(digest, str) or not SHA256_RE.fullmatch(digest.lower()):
                errors.append(f'Asset {aid!r} file {f_ent.get("relative_path")!r} has invalid sha256')
            size = f_ent.get('size_bytes')
            if not isinstance(size, int) or isinstance(size, bool) or size < 0:
                errors.append(f'Asset {aid!r} file {f_ent.get("relative_path")!r} has invalid size_bytes')

    return {
        'ok': len(errors) == 0,
        'asset_count': len(assets),
        'file_count': file_count,
        'errors': errors,
    }


def load_asset_manifest(path: str | Path) -> dict[str, Any]:
    """Load and validate an ``ASSET_MANIFEST.json`` file."""
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    report = validate_asset_manifest(data)
    if not report['ok']:
        raise ValueError('Invalid ASSET_MANIFEST.json: ' + '; '.join(report['errors'][:5]))
    return data


MANIFEST_CSV_COLUMNS = (
    'asset_id',
    'category',
    'origin',
    'provider',
    'license',
    'license_url',
    'source_url',
    'authors',
    'relative_path',
    'size_bytes',
    'sha256',
    'used_by_environments',
)


def render_asset_manifest_csv(manifest: dict[str, Any]) -> str:
    """Render validated ``ASSET_MANIFEST.json`` into flat deterministic UTF-8 CSV."""
    report = validate_asset_manifest(manifest)
    if not report['ok']:
        raise ValueError('Cannot export invalid asset manifest: ' + '; '.join(report['errors'][:5]))

    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(MANIFEST_CSV_COLUMNS), lineterminator='\n')
    writer.writeheader()
    for asset in sorted(manifest['assets'], key=lambda a: a['asset_id']):
        used_by = ';'.join(sorted(asset.get('used_by_environments', [])))
        authors = ';'.join(asset.get('authors', [])) if isinstance(asset.get('authors'), list) else str(asset.get('authors', ''))
        for f_ent in sorted(asset.get('files', []), key=lambda f: f['relative_path']):
            writer.writerow(
                {
                    'asset_id': asset['asset_id'],
                    'category': asset.get('category', ''),
                    'origin': asset.get('origin', ''),
                    'provider': asset.get('provider', ''),
                    'license': asset.get('license', ''),
                    'license_url': asset.get('license_url', ''),
                    'source_url': asset.get('source_url', ''),
                    'authors': authors,
                    'relative_path': f_ent['relative_path'],
                    'size_bytes': f_ent['size_bytes'],
                    'sha256': f_ent['sha256'],
                    'used_by_environments': used_by,
                }
            )
    return buf.getvalue()
