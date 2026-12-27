# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""One-command selective GitHub Release asset fetcher & local install inspector.

Pure Python 3.11+ standard library. Downloads individual verified environment packs
(E01-E17 / R01-L04 from Release v0.4.0) or cleared neutral character packs (C1, ML1, ML2
from Release v0.5.0), verifies pinned SHA-256 digests and companion .sha256 sidecars,
guards against zip-slip extraction, and validates installed packages offline.
"""
from __future__ import annotations

import copy
import hashlib
import shutil
import ssl
import subprocess
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

from . import characters, environments, portable, rig_map

DEFAULT_RELEASE_REPO = 'brodie-neuro/stimulus-studio'
DEFAULT_GITHUB_DOWNLOAD_BASE = f'https://github.com/{DEFAULT_RELEASE_REPO}/releases/download'

# Pinned SHA-256 catalog for published v0.4.0 environment packages and v0.5.0 cleared character packs.
RELEASE_ASSET_CATALOG: dict[str, dict[str, Any]] = {
    # --- Standalone Editable Blender Environments (Release v0.4.0) ---
    'R01': {
        'asset_id': 'R01',
        'canonical_id': 'E01',
        'kind': 'environment',
        'title': 'Robotics Cleanroom Laboratory',
        'release_tag': 'v0.4.0',
        'zip_name': 'stimulus-studio-env-R01-v0.4.0.zip',
        'zip_mb': 90.51,
        'sha256': '9eb5477db1ab199cc06ed4709e2bb6b91fbcf0d95992bdf2409bb32e74a506b9',
    },
    'R02': {
        'asset_id': 'R02',
        'canonical_id': 'E02',
        'kind': 'environment',
        'title': 'Automated Logistics Bay',
        'release_tag': 'v0.4.0',
        'zip_name': 'stimulus-studio-env-R02-v0.4.0.zip',
        'zip_mb': 129.54,
        'sha256': 'ed66d8ba3ffcbfd531489251c04ce7350d8de961b0d022359ec14de1c4335003',
    },
    'R03': {
        'asset_id': 'R03',
        'canonical_id': 'E03',
        'kind': 'environment',
        'title': 'Orbital Botanical Airlock',
        'release_tag': 'v0.4.0',
        'zip_name': 'stimulus-studio-env-R03-v0.4.0.zip',
        'zip_mb': 180.79,
        'sha256': '387cdd0392aab11b23ff7b661eb0bc0e0166cd24214bcfe6f22813e82d819c8f',
    },
    'H01': {
        'asset_id': 'H01',
        'canonical_id': 'E04',
        'kind': 'environment',
        'title': 'Artisan Coffee Shop and Bakery',
        'release_tag': 'v0.4.0',
        'zip_name': 'stimulus-studio-env-H01-v0.4.0.zip',
        'zip_mb': 637.29,
        'sha256': '8e91836dff7727992e6a679828ac57f141c0a0386a96897fde253b715a6bcdc8',
    },
    'H02': {
        'asset_id': 'H02',
        'canonical_id': 'E05',
        'kind': 'environment',
        'title': 'Heritage Reading Library',
        'release_tag': 'v0.4.0',
        'zip_name': 'stimulus-studio-env-H02-v0.4.0.zip',
        'zip_mb': 525.89,
        'sha256': 'b449c8cf2c3ad4109232b3466e50e4c323b4f1fd6e52a2370c94d6412299160b',
    },
    'K01': {
        'asset_id': 'K01',
        'canonical_id': 'E06',
        'kind': 'environment',
        'title': 'Montessori Playroom',
        'release_tag': 'v0.4.0',
        'zip_name': 'stimulus-studio-env-K01-v0.4.0.zip',
        'zip_mb': 531.19,
        'sha256': '0813644c0a5cd564c3e8fb6372118b84aa08011d4538d93fd60641d8ee8874e7',
    },
    'K02': {
        'asset_id': 'K02',
        'canonical_id': 'E07',
        'kind': 'environment',
        'title': 'Woodland Adventure Playground',
        'release_tag': 'v0.4.0',
        'zip_name': 'stimulus-studio-env-K02-v0.4.0.zip',
        'zip_mb': 619.50,
        'sha256': '61d2fba01e68121ef0ccdc3e81e876ea2da8f77e5309d4aaa07e48ab83e3ce33',
    },
    'K03': {
        'asset_id': 'K03',
        'canonical_id': 'E08',
        'kind': 'environment',
        'title': "Children's Art Treehouse",
        'release_tag': 'v0.4.0',
        'zip_name': 'stimulus-studio-env-K03-v0.4.0.zip',
        'zip_mb': 414.73,
        'sha256': '24f2d7e60b13c738d0a19e02b262bfa1426da3745f238380e59593c91e357fcb',
    },
    'S01': {
        'asset_id': 'S01',
        'canonical_id': 'E09',
        'kind': 'environment',
        'title': 'UK High Street Junction & Crossing',
        'release_tag': 'v0.4.0',
        'zip_name': 'stimulus-studio-env-S01-v0.4.0.zip',
        'zip_mb': 318.17,
        'sha256': '12b0749766defbd6ec5194ae3b029993d217637f8003899d10458bfe9661614d',
    },
    'S02': {
        'asset_id': 'S02',
        'canonical_id': 'E10',
        'kind': 'environment',
        'title': 'Baseball Diamond and Park',
        'release_tag': 'v0.4.0',
        'zip_name': 'stimulus-studio-env-S02-v0.4.0.zip',
        'zip_mb': 484.39,
        'sha256': 'cac5ac57e5ea5c89e96559942aaf71cf693ed0f1965c9f54e027c6d04e06fc2c',
    },
    'S03': {
        'asset_id': 'S03',
        'canonical_id': 'E11',
        'kind': 'environment',
        'title': 'Georgian Townhouse Porch',
        'release_tag': 'v0.4.0',
        'zip_name': 'stimulus-studio-env-S03-v0.4.0.zip',
        'zip_mb': 441.22,
        'sha256': '379f08e179903b06dadb13ba9ec44a769aefb75d3b6e496f224b54a67f762a18',
    },
    'S04': {
        'asset_id': 'S04',
        'canonical_id': 'E12',
        'kind': 'environment',
        'title': 'Astronomical Observatory',
        'release_tag': 'v0.4.0',
        'zip_name': 'stimulus-studio-env-S04-v0.4.0.zip',
        'zip_mb': 218.37,
        'sha256': '2675fc9112eba4f016d48d61f059312bf5cd2ba2d07a0a21b5a23f2c5a2b2059',
    },
    'S05': {
        'asset_id': 'S05',
        'canonical_id': 'E13',
        'kind': 'environment',
        'title': 'Architectural Gallery and Stairwell',
        'release_tag': 'v0.4.0',
        'zip_name': 'stimulus-studio-env-S05-v0.4.0.zip',
        'zip_mb': 149.45,
        'sha256': '4597b95c18fc63b7a54aef868237daab0394b9a9985814facf3aca16a795cf55',
    },
    'L01': {
        'asset_id': 'L01',
        'canonical_id': 'E14',
        'kind': 'environment',
        'title': 'Mayfair Hotel Brass Lift',
        'release_tag': 'v0.4.0',
        'zip_name': 'stimulus-studio-env-L01-v0.4.0.zip',
        'zip_mb': 244.69,
        'sha256': 'cdd309f2b0b3923356e230227cd581dd0c68d6f6142b7e601b584c3873f56e39',
    },
    'L02': {
        'asset_id': 'L02',
        'canonical_id': 'E15',
        'kind': 'environment',
        'title': 'Canary Wharf Steel Lift',
        'release_tag': 'v0.4.0',
        'zip_name': 'stimulus-studio-env-L02-v0.4.0.zip',
        'zip_mb': 258.21,
        'sha256': '65b825d89eeb587ca219b839392fa025ee97d3160714c084d7c64aae036eb4d2',
    },
    'L03': {
        'asset_id': 'L03',
        'canonical_id': 'E16',
        'kind': 'environment',
        'title': 'Kensington Heritage Lift',
        'release_tag': 'v0.4.0',
        'zip_name': 'stimulus-studio-env-L03-v0.4.0.zip',
        'zip_mb': 259.27,
        'sha256': 'a61def201ab103808e516fcf857ad4f8fb76d7bc1d4fd807923749e22dfe5caa',
    },
    'L04': {
        'asset_id': 'L04',
        'canonical_id': 'E17',
        'kind': 'environment',
        'title': 'Nordic Oak Limestone Lift',
        'release_tag': 'v0.4.0',
        'zip_name': 'stimulus-studio-env-L04-v0.4.0.zip',
        'zip_mb': 273.28,
        'sha256': 'ffa087a1e4a74107e5bd7c26c428062a53600fceb91611b36cda7930eed4e8e4',
    },
    # --- Episodic Vehicle & Everyday Routine Suite (Release v0.7.0) ---
    'H03': {
        'asset_id': 'H03',
        'canonical_id': 'E18',
        'kind': 'environment',
        'title': 'Suburban Driveway and Parked Hatchback',
        'release_tag': 'v0.7.0',
        'zip_name': 'stimulus-studio-env-H03-v0.7.0.zip',
        'zip_mb': 751.0,
        'sha256': '209ebdbb47309a00796ff46676ad25d2b7c2a7d84966605842181d30a148681f',
    },
    'H04': {
        'asset_id': 'H04',
        'canonical_id': 'E19',
        'kind': 'environment',
        'title': 'Quiet Surface Car Park and Target Bay',
        'release_tag': 'v0.7.0',
        'zip_name': 'stimulus-studio-env-H04-v0.7.0.zip',
        'zip_mb': 512.13,
        'sha256': '05ae5cbeffd5d190016905a704d7e3eec733bef78ee4bcf41caa9992a8e6c316',
    },
    # --- Cleared Modular Neutral Characters (Release v0.5.0) ---
    'C1': {
        'asset_id': 'C1',
        'canonical_id': 'C1',
        'kind': 'character',
        'title': 'Neutral Adult Character C1 (88 skeletal + 4 scarf accessory controls)',
        'release_tag': 'v0.5.0',
        'zip_name': 'stimulus-studio-char-C1-v0.5.0.zip',
        'zip_mb': 13.69,
        'sha256': '1c79b7c0eca44258f98218961da11b4475237afaa499401b593ad0e0ee13f981',
    },
    'ML1': {
        'asset_id': 'ML1',
        'canonical_id': 'ML1',
        'kind': 'character',
        'title': 'Robotic Character ML1 (Series 3 ceramic white)',
        'release_tag': 'v0.5.0',
        'zip_name': 'stimulus-studio-char-ML1-v0.5.0.zip',
        'zip_mb': 5.07,
        'sha256': 'b0ba7c7240f749f28ecfe4400b6153c76ba587bada585d1c4fba4f8c814df184',
    },
    'ML2': {
        'asset_id': 'ML2',
        'canonical_id': 'ML2',
        'kind': 'character',
        'title': 'Robotic Character ML2 (Series 3 matte dark)',
        'release_tag': 'v0.5.0',
        'zip_name': 'stimulus-studio-char-ML2-v0.5.0.zip',
        'zip_mb': 5.26,
        'sha256': 'f01f6ab1a784a94e480488a915a16872dd071f999372ed3a42c12154712cec80',
    },
}


def resolve_release_asset(identifier: str, *, base_url: str = DEFAULT_GITHUB_DOWNLOAD_BASE) -> dict[str, Any]:
    """Resolve an environment ID (E01-E17 or R01-L04) or cleared character ID (C1, ML1, ML2)."""
    if not isinstance(identifier, str) or not identifier.strip():
        raise ValueError(f'Invalid asset identifier: {identifier!r}')
    raw = identifier.strip()
    key = environments.CANONICAL_ENV_ID_MAP.get(raw, raw)
    if key not in RELEASE_ASSET_CATALOG:
        known = ', '.join(sorted(list(RELEASE_ASSET_CATALOG.keys()) + list(environments.CANONICAL_ENV_ID_MAP.keys())))
        raise KeyError(f'Unknown fetchable release asset {identifier!r}. Known: {known}')
    entry = copy.deepcopy(RELEASE_ASSET_CATALOG[key])
    clean_base = base_url.rstrip('/')
    entry['url'] = f"{clean_base}/{entry['release_tag']}/{entry['zip_name']}"
    entry['sha256_url'] = f"{entry['url']}.sha256"
    entry['fetch_command'] = f"stimulus-studio fetch {entry['canonical_id']}"
    return entry


def list_fetchable_assets(
    *,
    kind: str | None = None,
    base_url: str = DEFAULT_GITHUB_DOWNLOAD_BASE,
) -> list[dict[str, Any]]:
    """Return every fetchable environment and character package record."""
    if kind is not None and kind not in ('environment', 'character'):
        raise ValueError(f'kind must be "environment", "character", or None, got: {kind!r}')
    items: list[dict[str, Any]] = []
    for key in RELEASE_ASSET_CATALOG:
        rec = resolve_release_asset(key, base_url=base_url)
        if kind is not None and rec['kind'] != kind:
            continue
        items.append(rec)
    return items


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _download_file(url: str, dest: Path, *, timeout_s: float = 120.0) -> None:
    """Download a file over HTTPS with standard certificate verification."""
    req = urllib.request.Request(url, headers={'User-Agent': 'stimulus-studio-fetcher/0.6'})
    ctx = ssl.create_default_context()
    tmp = dest.with_suffix(dest.suffix + '.part')
    try:
        with urllib.request.urlopen(req, timeout=timeout_s, context=ctx) as resp, tmp.open('wb') as out:
            shutil.copyfileobj(resp, out, length=1 << 20)
        tmp.replace(dest)
    except Exception:
        if tmp.exists():
            tmp.unlink(missing_ok=True)
        raise


def _download_via_gh(repo: str, tag: str, pattern: str, dest_dir: Path) -> bool:
    """Optional authenticated GitHub CLI fallback when gh is installed."""
    gh = shutil.which('gh')
    if not gh:
        return False
    proc = subprocess.run(
        [gh, 'release', 'download', tag, '--repo', repo, '-p', pattern, '-D', str(dest_dir), '--clobber'],
        capture_output=True,
        text=True,
    )
    return proc.returncode == 0


def _install_character_zip(
    zip_path: Path,
    dest_root: Path,
    *,
    char_id: str,
    verify: bool = True,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Safely extract and checksum/rig-verify a cleared character zip archive."""
    dest_root = Path(dest_root).resolve()
    dest_root.mkdir(parents=True, exist_ok=True)
    target_dir = dest_root / char_id
    if target_dir.exists():
        if not overwrite:
            raise FileExistsError(f'Character already installed at {target_dir}; pass --overwrite to replace')
        shutil.rmtree(target_dir)

    with tempfile.TemporaryDirectory(prefix='stimulus_char_install_') as td:
        stage = Path(td)
        with zipfile.ZipFile(zip_path, 'r') as zf:
            for member in zf.infolist():
                norm = member.filename.replace('\\', '/')
                if norm.startswith('/') or '..' in Path(norm).parts:
                    raise ValueError(f'Unsafe archive member path rejected: {member.filename!r}')
            zf.extractall(stage)
        extracted = stage / char_id
        if not extracted.is_dir():
            raise ValueError(f'Character archive {zip_path.name} missing expected top-level folder {char_id}/')
        shutil.copytree(extracted, target_dir)

    checksum_count = 0
    rig_ok = None
    if verify:
        csum_file = target_dir / 'checksums.sha256'
        cs_rep = environments.verify_checksums(target_dir, csum_file)
        if not cs_rep.get('ok'):
            raise ValueError(f'Character checksum verification failed for {char_id}: {cs_rep}')
        checksum_count = int(cs_rep.get('verified_count', 0))

        glb_path = target_dir / f'{char_id}.glb'
        if not glb_path.is_file():
            raise ValueError(f'Missing {char_id}.glb inside {target_dir}')
        doc, _ = portable.load_glb(glb_path)
        rmap = rig_map.report(doc, strict=True)
        rig_ok = len(rmap.get('missing', [])) == 0
        if not rig_ok:
            raise ValueError(f'Strict rig_map check failed for {char_id}: missing {rmap.get("missing")}')

    return {
        'ok': True,
        'kind': 'character',
        'character_id': char_id,
        'installed_dir': str(target_dir),
        'glb_path': str(target_dir / f'{char_id}.glb'),
        'verified_files': checksum_count,
        'rig_map_ok': rig_ok,
    }


def fetch_assets(
    targets: list[str] | tuple[str, ...],
    dest: str | Path,
    *,
    base_url: str = DEFAULT_GITHUB_DOWNLOAD_BASE,
    source_dir: str | Path | None = None,
    repo: str = DEFAULT_RELEASE_REPO,
    dry_run: bool = False,
    verify: bool = True,
    overwrite: bool = False,
    verify_pinned_sha: bool = True,
    shared_assets_root: str | Path | None = None,
) -> dict[str, Any]:
    """Fetch, SHA-256 verify, and install one or more environment or character release packs.

    Environments are installed to ``<dest>/environments/<suite_id>`` and characters are
    installed to ``<dest>/characters/<character_id>``. Pass ``source_dir`` to install from
    local pre-downloaded archives (ideal for offline laboratories and automated tests).
    """
    if not targets:
        raise ValueError('Provide at least one environment or character identifier (e.g. E01, ML1, C1)')

    dest_root = Path(dest).resolve()
    env_dest = dest_root / 'environments'
    char_dest = dest_root / 'characters'
    local_src = Path(source_dir).resolve() if source_dir is not None else None

    resolved_targets = [resolve_release_asset(t, base_url=base_url) for t in targets]
    total_mb = round(sum(float(r['zip_mb']) for r in resolved_targets), 2)

    if dry_run:
        return {
            'ok': True,
            'dry_run': True,
            'dest': str(dest_root),
            'total_download_mb': total_mb,
            'items': [
                {
                    **rec,
                    'install_dir': str(
                        (env_dest if rec['kind'] == 'environment' else char_dest) / rec['asset_id']
                    ),
                }
                for rec in resolved_targets
            ],
        }

    dest_root.mkdir(parents=True, exist_ok=True)
    installed: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix='stimulus_studio_fetch_') as td:
        dl_dir = Path(td)
        for rec in resolved_targets:
            zip_name = rec['zip_name']
            sha_name = f'{zip_name}.sha256'
            zip_local = dl_dir / zip_name
            sha_local = dl_dir / sha_name

            if local_src is not None:
                cand_zip = local_src / zip_name
                if not cand_zip.is_file():
                    raise FileNotFoundError(f'Archive not found in --source-dir: {cand_zip}')
                shutil.copy2(cand_zip, zip_local)
                cand_sha = local_src / sha_name
                if cand_sha.is_file():
                    shutil.copy2(cand_sha, sha_local)
            else:
                try:
                    _download_file(rec['url'], zip_local)
                    try:
                        _download_file(rec['sha256_url'], sha_local)
                    except urllib.error.URLError:
                        pass
                except (urllib.error.URLError, ssl.SSLError) as dl_err:
                    # Fallback to authenticated `gh release download` when HTTPS cert store fails
                    if not _download_via_gh(repo, rec['release_tag'], f'{zip_name}*', dl_dir):
                        raise OSError(
                            f"Failed to download {rec['url']} ({dl_err}). Check network/TLS certificates "
                            f"or pre-download manually and pass --source-dir <dir>."
                        ) from dl_err

            actual_sha = _sha256_file(zip_local).lower()
            if verify:
                if sha_local.is_file():
                    sidecar_sha = sha_local.read_text(encoding='utf-8').strip().split()[0].lower()
                    if actual_sha != sidecar_sha:
                        raise ValueError(
                            f'SHA-256 sidecar mismatch for {zip_name}: actual {actual_sha} != sidecar {sidecar_sha}'
                        )
                if verify_pinned_sha and actual_sha != rec['sha256'].lower():
                    raise ValueError(
                        f"Pinned SHA-256 mismatch for {zip_name}: actual {actual_sha} != expected {rec['sha256']}"
                    )

            if rec['kind'] == 'environment':
                inst = environments.install_environment(
                    zip_local,
                    env_dest,
                    shared_assets_root=shared_assets_root,
                    verify=verify,
                    overwrite=overwrite,
                )
                installed.append(
                    {
                        'asset_id': rec['asset_id'],
                        'canonical_id': rec['canonical_id'],
                        'kind': 'environment',
                        'release_tag': rec['release_tag'],
                        'zip_sha256': actual_sha,
                        'installed_dir': inst['installed_dir'],
                        'verified': bool(verify),
                    }
                )
            else:
                inst = _install_character_zip(
                    zip_local,
                    char_dest,
                    char_id=rec['asset_id'],
                    verify=verify,
                    overwrite=overwrite,
                )
                installed.append(
                    {
                        'asset_id': rec['asset_id'],
                        'canonical_id': rec['canonical_id'],
                        'kind': 'character',
                        'release_tag': rec['release_tag'],
                        'zip_sha256': actual_sha,
                        'installed_dir': inst['installed_dir'],
                        'glb_path': inst['glb_path'],
                        'rig_map_ok': inst['rig_map_ok'],
                        'verified': bool(verify),
                    }
                )

    return {
        'ok': True,
        'dry_run': False,
        'dest': str(dest_root),
        'count': len(installed),
        'total_download_mb': total_mb,
        'installed': installed,
    }


def inspect_installed_assets(
    assets_root: str | Path | None = None,
    *,
    base_url: str = DEFAULT_GITHUB_DOWNLOAD_BASE,
) -> dict[str, Any]:
    """Inspect which environments (E01-E17) and cleared characters (C1, ML1, ML2) are installed locally."""
    root = Path(assets_root).resolve() if assets_root is not None else None
    env_dirs = [root / 'environments', root] if root is not None else []
    char_dirs = [root / 'characters', root] if root is not None else []

    env_records: list[dict[str, Any]] = []
    char_records: list[dict[str, Any]] = []

    for rec in list_fetchable_assets(base_url=base_url):
        installed_path: Path | None = None
        previews: list[str] = []
        if rec['kind'] == 'environment':
            for base in env_dirs:
                for cand_name in (rec['asset_id'], rec['canonical_id']):
                    cand = base / cand_name
                    if (cand / 'environment.json').is_file() and (cand / 'environment.blend').is_file():
                        installed_path = cand
                        prev_dir = cand / 'previews'
                        if prev_dir.is_dir():
                            previews = sorted(p.name for p in prev_dir.iterdir() if p.is_file() and p.suffix.lower() == '.png')
                        break
                if installed_path is not None:
                    break
            env_records.append(
                {
                    **rec,
                    'installed': installed_path is not None,
                    'installed_dir': str(installed_path) if installed_path is not None else None,
                    'previews': previews,
                }
            )
        else:
            for base in char_dirs:
                cand = base / rec['asset_id']
                if (cand / f"{rec['asset_id']}.glb").is_file():
                    installed_path = cand
                    break
            char_records.append(
                {
                    **rec,
                    'installed': installed_path is not None,
                    'installed_dir': str(installed_path) if installed_path is not None else None,
                    'glb_path': str(installed_path / f"{rec['asset_id']}.glb") if installed_path is not None else None,
                }
            )

    return {
        'assets_root': str(root) if root is not None else None,
        'environments_installed': sum(1 for e in env_records if e['installed']),
        'environments_total': len(env_records),
        'characters_installed': sum(1 for c in char_records if c['installed']),
        'characters_total': len(char_records),
        'environments': env_records,
        'characters': char_records,
    }
