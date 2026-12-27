# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Canonical registry of Stimulus Studio standalone environments and BYOE extensions."""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any

ENV_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$')
VALID_SUITES = frozenset({'expanded_8', 'original_5', 'lifts_4', 'episodic_vehicles', 'custom'})
VALID_CATEGORIES = frozenset({'robot', 'human', 'child', 'general', 'custom'})

COORDINATE_CONVENTION = {
    'units': 'metres',
    'up_axis': '+Z',
    'forward_axis': '+Y',
    'right_axis': '+X',
    'handedness': 'right_handed',
    'structural_floor_z_m': 0.0,
}

# Stable canonical neutral E01-E19 environment mapping (1-to-1 with suite IDs R01..L04, H03, H04).
CANONICAL_ENV_ID_MAP: dict[str, str] = {
    'E01': 'R01',
    'E02': 'R02',
    'E03': 'R03',
    'E04': 'H01',
    'E05': 'H02',
    'E06': 'K01',
    'E07': 'K02',
    'E08': 'K03',
    'E09': 'S01',
    'E10': 'S02',
    'E11': 'S03',
    'E12': 'S04',
    'E13': 'S05',
    'E14': 'L01',
    'E15': 'L02',
    'E16': 'L03',
    'E17': 'L04',
    'E18': 'H03',
    'E19': 'H04',
}
SUITE_TO_CANONICAL_ID_MAP: dict[str, str] = {v: k for k, v in CANONICAL_ENV_ID_MAP.items()}


def resolve_env_alias(env_id: str) -> str:
    """Resolve either a canonical neutral ID (E01-E17) or suite ID (R01..L04) to the primary registry key."""
    eid = validate_env_id(env_id)
    return CANONICAL_ENV_ID_MAP.get(eid, eid)


# Canonical 17 standalone editable Blender environments (zero characters or robots included).
BUILTIN_ENVIRONMENTS: tuple[dict[str, Any], ...] = (
    # --- Expanded 8 (priority newly created suite) ---
    {
        'env_id': 'R01',
        'slug': 'R01_Robotics_Cleanroom_Lab',
        'title': 'Robotics Cleanroom Laboratory',
        'suite': 'expanded_8',
        'category': 'robot',
        'native_fps': 24,
        'source_blend': 'Environments_HyperReal/Expanded_Suite/R01_Robotics_Cleanroom_Lab.blend',
        'preview_image': 'Environments_HyperReal/Expanded_Suite/R01_Robotics_Cleanroom_Lab_HD.png',
        'primary_spawn_m': [0.0, 0.0, 0.0],
        'floor_elevation_m': 0.0,
        'description': 'Precision ISO-style robotics cleanroom and calibration bay with central open floor.',
    },
    {
        'env_id': 'R02',
        'slug': 'R02_Automated_Logistics_Bay',
        'title': 'Automated Logistics Bay',
        'suite': 'expanded_8',
        'category': 'robot',
        'native_fps': 24,
        'source_blend': 'Environments_HyperReal/Expanded_Suite/R02_Automated_Logistics_Bay.blend',
        'preview_image': 'Environments_HyperReal/Expanded_Suite/R02_Automated_Logistics_Bay_HD.png',
        'primary_spawn_m': [0.0, 0.0, 0.0],
        'floor_elevation_m': 0.0,
        'description': 'Modern automated fulfillment and cobot logistics bay with shelving, pallets, and conveyors.',
    },
    {
        'env_id': 'R03',
        'slug': 'R03_Orbital_Botanical_Airlock',
        'title': 'Orbital Botanical Airlock',
        'suite': 'expanded_8',
        'category': 'robot',
        'native_fps': 24,
        'source_blend': 'Environments_HyperReal/Expanded_Suite/R03_Orbital_Botanical_Airlock.blend',
        'preview_image': 'Environments_HyperReal/Expanded_Suite/R03_Orbital_Botanical_Airlock_HD.png',
        'primary_spawn_m': [0.0, 0.0, 0.0],
        'floor_elevation_m': 0.0,
        'description': 'Modular orbital research habitat airlock with hydroponic bays and specimen workbench.',
    },
    {
        'env_id': 'H01',
        'slug': 'H01_Artisan_Coffee_Shop',
        'title': 'Artisan Coffee Shop and Bakery',
        'suite': 'expanded_8',
        'category': 'human',
        'native_fps': 24,
        'source_blend': 'Environments_HyperReal/Expanded_Suite/H01_Artisan_Coffee_Shop.blend',
        'preview_image': 'Environments_HyperReal/Expanded_Suite/H01_Artisan_Coffee_Shop_HD.png',
        'primary_spawn_m': [0.0, 0.0, 0.0],
        'floor_elevation_m': 0.0,
        'description': 'Sunlit British artisan coffee shop and bakery counter with café seating and open foreground.',
    },
    {
        'env_id': 'H02',
        'slug': 'H02_Heritage_Reading_Library',
        'title': 'Heritage Reading Library',
        'suite': 'expanded_8',
        'category': 'human',
        'native_fps': 24,
        'source_blend': 'Environments_HyperReal/Expanded_Suite/H02_Heritage_Reading_Library.blend',
        'preview_image': 'Environments_HyperReal/Expanded_Suite/H02_Heritage_Reading_Library_HD.png',
        'primary_spawn_m': [0.0, -1.0, 0.0],
        'floor_elevation_m': 0.0,
        'surface_notes': 'Nominal origin (0,0) is occupied by the reading table (~0.76 m) over a 12 mm woven rug; clear standing spawn is offset to (0.0, -1.0, 0.0).',
        'description': 'Quiet university heritage reading room with oak bookshelves, central study table, and tall windows.',
    },
    {
        'env_id': 'K01',
        'slug': 'K01_Montessori_Playroom',
        'title': 'Montessori Playroom',
        'suite': 'expanded_8',
        'category': 'child',
        'native_fps': 24,
        'source_blend': 'Environments_HyperReal/Expanded_Suite/K01_Montessori_Playroom.blend',
        'preview_image': 'Environments_HyperReal/Expanded_Suite/K01_Montessori_Playroom_HD.png',
        'primary_spawn_m': [0.0, -0.45, 0.013],
        'floor_elevation_m': 0.013,
        'surface_notes': 'Nominal origin (0,0) is occupied by a play stool (~0.292 m); independent foot-area validation refined candidate (0,-0.5) (rug edge seam) to flat rug center (0.0, -0.45, 0.013).',
        'description': 'Sunlit Montessori wooden playroom with reading nook, open toy shelves, and craft table.',
    },
    {
        'env_id': 'K02',
        'slug': 'K02_Woodland_Adventure_Playground',
        'title': 'Woodland Adventure Playground',
        'suite': 'expanded_8',
        'category': 'child',
        'native_fps': 24,
        'source_blend': 'Environments_HyperReal/Expanded_Suite/K02_Woodland_Adventure_Playground.blend',
        'preview_image': 'Environments_HyperReal/Expanded_Suite/K02_Woodland_Adventure_Playground_HD.png',
        'primary_spawn_m': [0.0, 0.0, 0.0],
        'floor_elevation_m': 0.0,
        'description': 'Natural timber woodland park playground with climbing frames, sandpit, and forest backdrop.',
    },
    {
        'env_id': 'K03',
        'slug': 'K03_Childrens_Art_Treehouse',
        'title': "Children's Art Treehouse",
        'suite': 'expanded_8',
        'category': 'child',
        'native_fps': 24,
        'source_blend': 'Environments_HyperReal/Expanded_Suite/K03_Childrens_Art_Treehouse.blend',
        'preview_image': 'Environments_HyperReal/Expanded_Suite/K03_Childrens_Art_Treehouse_HD.png',
        'primary_spawn_m': [0.0, 0.0, 0.0],
        'floor_elevation_m': 0.0,
        'description': 'Sunlit wooden backyard treehouse craft studio with easel, art table, and leafy canopy.',
    },
    # --- Original Five ---
    {
        'env_id': 'S01',
        'slug': '01_Junction_UK_HighStreet_HyperReal',
        'title': 'UK High Street Junction and Pedestrian Crossing',
        'suite': 'original_5',
        'category': 'general',
        'native_fps': 24,
        'source_blend': 'Environments_HyperReal/01_Junction_UK_HighStreet_HyperReal.blend',
        'preview_image': 'Environments_HyperReal/01_Junction_UK_HighStreet_HD.png',
        'primary_spawn_m': [0.0, -4.95, 0.009],
        'floor_elevation_m': 0.009,
        'surface_notes': 'Nominal origin (0,0) lies in the roadway occupied by a parked vehicle; pedestrian crossing spawn is at (0.0, -4.95, 0.009).',
        'description': 'UK high-street urban junction with zebra crossing, stone paving, brick facades, and street furniture.',
    },
    {
        'env_id': 'S02',
        'slug': '02_Baseball_Field_Park_HyperReal',
        'title': 'Baseball Diamond and Park',
        'suite': 'original_5',
        'category': 'general',
        'native_fps': 24,
        'source_blend': 'Environments_HyperReal/02_Baseball_Field_Park_HyperReal.blend',
        'preview_image': 'Environments_HyperReal/02_Baseball_Field_Park_HD.png',
        'primary_spawn_m': [0.0, 0.0, 0.0],
        'floor_elevation_m': 0.0,
        'description': 'Community practice baseball diamond and woodland park with clay infield, turf, benches, and fencing.',
    },
    {
        'env_id': 'S03',
        'slug': '03_Postman_Georgian_Porch_HyperReal',
        'title': 'Georgian Townhouse Porch',
        'suite': 'original_5',
        'category': 'general',
        'native_fps': 24,
        'source_blend': 'Environments_HyperReal/03_Postman_Georgian_Porch_HyperReal.blend',
        'preview_image': 'Environments_HyperReal/03_Postman_Georgian_Porch_HD.png',
        'primary_spawn_m': [0.0, 1.5, 0.0],
        'floor_elevation_m': 0.0,
        'surface_notes': 'Nominal origin (0,0) lies at the doorway threshold; clear garden path spawn is at (0.0, 1.5, 0.0) and doorstep at (0.0, 0.50, 0.18).',
        'description': 'UK Georgian brick townhouse front porch, glazed sash windows, Portland stone steps, and front garden.',
    },
    {
        'env_id': 'S04',
        'slug': '04_Observatory_Dome_HyperReal',
        'title': 'Astronomical Observatory',
        'suite': 'original_5',
        'category': 'general',
        'native_fps': 24,
        'source_blend': 'Environments_HyperReal/04_Observatory_Dome_HyperReal.blend',
        'preview_image': 'Environments_HyperReal/04_Observatory_Dome_HD.png',
        'primary_spawn_m': [0.0, -1.6, 0.0],
        'floor_elevation_m': 0.0,
        'description': 'Night-time astronomical observatory dome with brass refractor telescope, parquet floor, and Milky Way sky.',
    },
    {
        'env_id': 'S05',
        'slug': '05_Architectural_Gallery_Stairwell_HyperReal',
        'title': 'Architectural Gallery and Stairwell',
        'suite': 'original_5',
        'category': 'general',
        'native_fps': 24,
        'source_blend': 'Environments_HyperReal/05_Architectural_Gallery_Stairwell_HyperReal.blend',
        'preview_image': 'Environments_HyperReal/05_Architectural_Gallery_Stairwell_HD.png',
        'primary_spawn_m': [0.0, 0.0, 0.0],
        'floor_elevation_m': 0.0,
        'description': 'Contemporary dark architectural gallery hall with basalt flooring, concrete walls, and walnut stairwell.',
    },
    # --- Four Lift Interiors ---
    {
        'env_id': 'L01',
        'slug': 'Lift_01_Mayfair_Hotel_Brass',
        'title': 'Mayfair Hotel Brass Lift',
        'suite': 'lifts_4',
        'category': 'general',
        'native_fps': 24,
        'source_blend': 'Lift_HyperReal/Lift_01_Mayfair_Hotel_Brass.blend',
        'preview_image': 'Lift_HyperReal/01_Mayfair_Hotel_Brass_HD.png',
        'primary_spawn_m': [0.0, 0.0, 0.0],
        'floor_elevation_m': 0.0,
        'description': 'Warm boutique hotel lift lobby and cab interior in travertine, fluted walnut, and champagne brass.',
    },
    {
        'env_id': 'L02',
        'slug': 'Lift_02_Canary_Wharf_Steel',
        'title': 'Canary Wharf Steel Lift',
        'suite': 'lifts_4',
        'category': 'general',
        'native_fps': 24,
        'source_blend': 'Lift_HyperReal/Lift_02_Canary_Wharf_Steel.blend',
        'preview_image': 'Lift_HyperReal/02_Canary_Wharf_Steel_HD.png',
        'primary_spawn_m': [0.0, 0.0, 0.0],
        'floor_elevation_m': 0.0,
        'description': 'Contemporary corporate tower lift lobby and cab interior in terrazzo, architectural concrete, and brushed steel.',
    },
    {
        'env_id': 'L03',
        'slug': 'Lift_03_Kensington_Heritage',
        'title': 'Kensington Heritage Lift',
        'suite': 'lifts_4',
        'category': 'general',
        'native_fps': 24,
        'source_blend': 'Lift_HyperReal/Lift_03_Kensington_Heritage.blend',
        'preview_image': 'Lift_HyperReal/03_Kensington_Heritage_HD.png',
        'primary_spawn_m': [0.0, 0.0, 0.0],
        'floor_elevation_m': 0.0,
        'description': 'Classic London mansion block lift lobby and cab interior with Carrara marble, wainscoting, and antique bronze dial.',
    },
    {
        'env_id': 'L04',
        'slug': 'Lift_04_Nordic_Oak_Limestone',
        'title': 'Nordic Oak Limestone Lift',
        'suite': 'lifts_4',
        'category': 'general',
        'native_fps': 24,
        'source_blend': 'Lift_HyperReal/Lift_04_Nordic_Oak_Limestone.blend',
        'preview_image': 'Lift_HyperReal/04_Nordic_Oak_Limestone_HD.png',
        'primary_spawn_m': [0.0, 0.0, 0.0],
        'floor_elevation_m': 0.0,
        'description': 'Sunlit Nordic architectural apartment lift lobby and cab interior in pale limestone, white-oak slats, and limewash plaster.',
    },
    # --- Episodic Vehicle & Everyday Routine Suite (E18-E19) ---
    {
        'env_id': 'H03',
        'slug': 'H03_Suburban_Driveway',
        'title': 'Suburban Driveway and Parked Hatchback',
        'suite': 'episodic_vehicles',
        'category': 'human',
        'native_fps': 24,
        'source_blend': 'Environments_HyperReal/Expanded_Suite/H03_Suburban_Driveway.blend',
        'preview_image': 'Environments_HyperReal/Expanded_Suite/H03_Suburban_Driveway_HD.png',
        'primary_spawn_m': [0.0, 0.0, 0.0],
        'floor_elevation_m': 0.0,
        'description': 'Mundane British suburban residential morning driveway with brick-and-render facade, hinged front door, parked 5-door hatchback (hinged driver door, boot, bonnet, reverse corridor), and enclosed quiet street.',
    },
    {
        'env_id': 'H04',
        'slug': 'H04_Surface_Car_Park',
        'title': 'Quiet Surface Car Park and Target Bay',
        'suite': 'episodic_vehicles',
        'category': 'human',
        'native_fps': 24,
        'source_blend': 'Environments_HyperReal/Expanded_Suite/H04_Surface_Car_Park.blend',
        'preview_image': 'Environments_HyperReal/Expanded_Suite/H04_Surface_Car_Park_HD.png',
        'primary_spawn_m': [0.0, 0.0, 0.0],
        'floor_elevation_m': 0.0,
        'description': 'Low-salience weathered tarmac surface car park with stenciled bays, open flanking bays around target hatchback (hinged door/boot/bonnet + reverse lane), movable shopping trolley, pedestrian walkway, and neutral retail facade.',
    },
)


def validate_env_id(env_id: Any) -> str:
    """Validate an environment identifier string."""
    if not isinstance(env_id, str) or not ENV_ID_RE.fullmatch(env_id) or '..' in env_id:
        raise ValueError(f'Invalid environment identifier: {env_id!r}')
    return env_id


def validate_unique_env_ids(records: list[dict[str, Any]] | tuple[dict[str, Any], ...]) -> list[str]:
    """Validate all environment records have valid, unique identifiers."""
    seen: set[str] = set()
    ordered: list[str] = []
    for rec in records:
        if not isinstance(rec, dict):
            raise ValueError('Environment registry record must be a mapping')
        eid = validate_env_id(rec.get('env_id'))
        if eid in seen:
            raise ValueError(f'Duplicate environment identifier: {eid!r}')
        seen.add(eid)
        ordered.append(eid)
    return ordered


class EnvironmentRegistry:
    """In-memory registry supporting built-in and user-supplied (BYOE) environments."""

    def __init__(self, records: list[dict[str, Any]] | tuple[dict[str, Any], ...] = BUILTIN_ENVIRONMENTS) -> None:
        validate_unique_env_ids(records)
        self._records: dict[str, dict[str, Any]] = {}
        for rec in records:
            self.register(rec)

    def register(self, record: dict[str, Any], *, allow_override: bool = False) -> dict[str, Any]:
        if not isinstance(record, dict):
            raise ValueError('Environment record must be a mapping')
        eid = validate_env_id(record.get('env_id'))
        if eid in self._records and not allow_override:
            raise ValueError(f'Duplicate environment identifier: {eid!r}')
        fps = record.get('native_fps', 24)
        if not isinstance(fps, int) or isinstance(fps, bool) or not (1 <= fps <= 240):
            raise ValueError(f'Invalid native_fps for {eid}: {fps!r}')
        suite = record.get('suite', 'custom')
        if suite not in VALID_SUITES:
            raise ValueError(f'Invalid suite {suite!r} for {eid}; expected one of {sorted(VALID_SUITES)}')
        category = record.get('category', 'custom')
        if category not in VALID_CATEGORIES:
            raise ValueError(f'Invalid category {category!r} for {eid}; expected one of {sorted(VALID_CATEGORIES)}')

        entry = copy.deepcopy(record)
        entry.setdefault('slug', eid)
        entry.setdefault('title', eid)
        entry.setdefault('canonical_id', SUITE_TO_CANONICAL_ID_MAP.get(eid, eid))
        entry.setdefault('suite', suite)
        entry.setdefault('category', category)
        entry.setdefault('native_fps', fps)
        entry.setdefault('coordinate_convention', copy.deepcopy(COORDINATE_CONVENTION))
        self._records[eid] = entry
        return copy.deepcopy(entry)

    def get(self, env_id: str) -> dict[str, Any]:
        eid = resolve_env_alias(env_id)
        if eid not in self._records:
            known = ', '.join(sorted(self._records))
            raise KeyError(f'Unknown environment identifier {env_id!r}. Known environments: {known}')
        return copy.deepcopy(self._records[eid])

    def has(self, env_id: str) -> bool:
        if not isinstance(env_id, str):
            return False
        try:
            eid = resolve_env_alias(env_id)
        except ValueError:
            return False
        return eid in self._records

    def list_environments(
        self,
        *,
        suite: str | None = None,
        category: str | None = None,
    ) -> list[dict[str, Any]]:
        if suite is not None and suite not in VALID_SUITES:
            raise ValueError(f'Unknown suite filter: {suite!r}')
        if category is not None and category not in VALID_CATEGORIES:
            raise ValueError(f'Unknown category filter: {category!r}')
        out: list[dict[str, Any]] = []
        for rec in self._records.values():
            if suite is not None and rec.get('suite') != suite:
                continue
            if category is not None and rec.get('category') != category:
                continue
            out.append(copy.deepcopy(rec))
        return out

    def load_custom_file(self, path: str | Path, *, allow_override: bool = False) -> list[str]:
        """Load additional BYOE environment entries from a JSON file."""
        raw = json.loads(Path(path).read_text(encoding='utf-8'))
        entries = raw.get('environments') if isinstance(raw, dict) else raw
        if not isinstance(entries, list):
            raise ValueError('Custom registry JSON must be a list or an object containing an "environments" list')
        added: list[str] = []
        for item in entries:
            rec = self.register(item, allow_override=allow_override)
            added.append(rec['env_id'])
        return added


def default_registry() -> EnvironmentRegistry:
    """Return a fresh registry populated with all 17 canonical standalone environments."""
    return EnvironmentRegistry(BUILTIN_ENVIRONMENTS)
