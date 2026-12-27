# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Environment registry, provenance manifests, portable loader, validator, and packager."""
from .loader import (
    detect_blender,
    load_environment_config,
    normalize_rel_posix,
    resolve_asset_root,
    resolve_dependency_file,
    resolve_environment_package_dir,
    resolve_environment_root,
    safe_resolve_under,
)
from .manifest import (
    ENV_METADATA_SCHEMA_VERSION,
    MANIFEST_SCHEMA_VERSION,
    compute_directory_checksums,
    format_checksums_text,
    load_asset_manifest,
    parse_checksums_text,
    render_asset_manifest_csv,
    sha256_file,
    validate_asset_manifest,
    verify_checksums,
)
from .packaging import install_environment, package_environment
from .registry import (
    BUILTIN_ENVIRONMENTS,
    COORDINATE_CONVENTION,
    EnvironmentRegistry,
    default_registry,
    validate_env_id,
    validate_unique_env_ids,
)
from .validation import (
    VALID_FPS_POLICIES,
    check_fps_consistency,
    validate_all_packages,
    validate_environment_package,
)

__all__ = [
    'BUILTIN_ENVIRONMENTS',
    'COORDINATE_CONVENTION',
    'ENV_METADATA_SCHEMA_VERSION',
    'EnvironmentRegistry',
    'MANIFEST_SCHEMA_VERSION',
    'VALID_FPS_POLICIES',
    'check_fps_consistency',
    'compute_directory_checksums',
    'default_registry',
    'detect_blender',
    'format_checksums_text',
    'install_environment',
    'load_asset_manifest',
    'load_environment_config',
    'normalize_rel_posix',
    'package_environment',
    'parse_checksums_text',
    'render_asset_manifest_csv',
    'resolve_asset_root',
    'resolve_dependency_file',
    'resolve_environment_package_dir',
    'resolve_environment_root',
    'safe_resolve_under',
    'sha256_file',
    'validate_all_packages',
    'validate_asset_manifest',
    'validate_env_id',
    'validate_environment_package',
    'validate_unique_env_ids',
    'verify_checksums',
]
