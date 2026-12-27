"""Stimulus Studio: portable glTF 2.0 actor exports and non-visual factorial experiment planning."""
from .experiment import (
    DEFAULT_ACTORS,
    DEFAULT_DURATION_S,
    DEFAULT_ENVIRONMENTS,
    DEFAULT_FPS,
    DEFAULT_PROPS,
    DEFAULT_SEED,
    TIMING_BASIS,
    build_presentation_schedule,
    check_assets,
    compute_controlled_differences,
    default_recipe_spec,
    expand_conditions,
    load_recipe_spec,
    render_planned_events_tsv,
    render_trials_csv,
    run_dry_run,
    write_dry_run,
)
from . import environments
from .portable import digest, export, inspect, load_glb, rewrite_transforms, save_glb, vec

__version__ = '0.4.0'

__all__ = [
    '__version__',
    'environments',
    'DEFAULT_ACTORS',
    'DEFAULT_DURATION_S',
    'DEFAULT_ENVIRONMENTS',
    'DEFAULT_FPS',
    'DEFAULT_PROPS',
    'DEFAULT_SEED',
    'TIMING_BASIS',
    'build_presentation_schedule',
    'check_assets',
    'compute_controlled_differences',
    'default_recipe_spec',
    'digest',
    'expand_conditions',
    'export',
    'inspect',
    'load_glb',
    'load_recipe_spec',
    'render_planned_events_tsv',
    'render_trials_csv',
    'rewrite_transforms',
    'run_dry_run',
    'save_glb',
    'vec',
    'write_dry_run',
]
