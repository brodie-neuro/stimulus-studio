# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Isolated lighting controls: colour temperature (Kelvin), intensity, and time-of-day presets."""
from __future__ import annotations

import math
from typing import Any

TIME_OF_DAY_PRESETS: dict[str, dict[str, Any]] = {
    'standard': {
        'preset': 'standard',
        'temperature_k': 5500,
        'intensity_scale': 1.0,
        'sun_elevation_deg': 38.0,
        'sun_azimuth_deg': 145.0,
        'exposure_ev': 0.0,
    },
    'morning': {
        'preset': 'morning',
        'temperature_k': 4600,
        'intensity_scale': 0.90,
        'sun_elevation_deg': 20.0,
        'sun_azimuth_deg': 105.0,
        'exposure_ev': -0.05,
    },
    'midday': {
        'preset': 'midday',
        'temperature_k': 5800,
        'intensity_scale': 1.15,
        'sun_elevation_deg': 60.0,
        'sun_azimuth_deg': 180.0,
        'exposure_ev': -0.10,
    },
    'golden_hour': {
        'preset': 'golden_hour',
        'temperature_k': 3400,
        'intensity_scale': 0.80,
        'sun_elevation_deg': 10.0,
        'sun_azimuth_deg': 250.0,
        'exposure_ev': 0.05,
    },
    'overcast': {
        'preset': 'overcast',
        'temperature_k': 6500,
        'intensity_scale': 0.78,
        'sun_elevation_deg': 42.0,
        'sun_azimuth_deg': 160.0,
        'exposure_ev': 0.10,
    },
    'dusk': {
        'preset': 'dusk',
        'temperature_k': 3800,
        'intensity_scale': 0.45,
        'sun_elevation_deg': 3.0,
        'sun_azimuth_deg': 272.0,
        'exposure_ev': 0.25,
    },
    'night': {
        'preset': 'night',
        'temperature_k': 4200,
        'intensity_scale': 0.30,
        'sun_elevation_deg': -18.0,
        'sun_azimuth_deg': 310.0,
        'exposure_ev': 0.35,
    },
}


def kelvin_to_rgb(kelvin: float) -> list[float]:
    """Approximate correlated colour temperature ``[1800 K, 12000 K]`` as normalized RGB ``[0..1]``."""
    if not isinstance(kelvin, (int, float)) or isinstance(kelvin, bool) or not math.isfinite(float(kelvin)):
        raise ValueError(f'Colour temperature must be finite: {kelvin!r}')
    k = float(kelvin)
    if not (1800.0 <= k <= 12000.0):
        raise ValueError(f'Colour temperature out of supported range [1800, 12000] K: {k}')

    temp = k / 100.0
    if temp <= 66.0:
        r = 255.0
        g = 99.4708025861 * math.log(temp) - 161.1195681661
        b = 0.0 if temp <= 19.0 else (138.5177312231 * math.log(temp - 10.0) - 305.0447927307)
    else:
        r = 329.698727446 * ((temp - 60.0) ** -0.1332047592)
        g = 288.1221695283 * ((temp - 60.0) ** -0.0755148492)
        b = 255.0

    rgb = [max(0.0, min(255.0, c)) / 255.0 for c in (r, g, b)]
    return [round(c, 4) for c in rgb]


def resolve_lighting_condition(lighting_cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    """Resolve lighting configuration while preserving independent variable isolation."""
    cfg = dict(lighting_cfg or {})
    preset_name = str(cfg.get('time_of_day') or cfg.get('preset') or 'standard')
    if preset_name not in TIME_OF_DAY_PRESETS:
        known = ', '.join(sorted(TIME_OF_DAY_PRESETS))
        raise ValueError(f'Unknown lighting/time_of_day preset {preset_name!r}. Available: {known}')

    base = dict(TIME_OF_DAY_PRESETS[preset_name])

    temp_k = float(cfg.get('temperature_k', base['temperature_k']))
    rgb = kelvin_to_rgb(temp_k)

    intensity = float(cfg.get('intensity_scale', base['intensity_scale']))
    if not math.isfinite(intensity) or not (0.0 <= intensity <= 10.0):
        raise ValueError(f'lighting.intensity_scale out of range [0.0, 10.0]: {intensity!r}')

    exposure = float(cfg.get('exposure_ev', base['exposure_ev']))
    if not math.isfinite(exposure) or not (-6.0 <= exposure <= 6.0):
        raise ValueError(f'lighting.exposure_ev out of range [-6.0, 6.0]: {exposure!r}')

    sun_el = float(cfg.get('sun_elevation_deg', base['sun_elevation_deg']))
    sun_az = float(cfg.get('sun_azimuth_deg', base['sun_azimuth_deg']))
    if not math.isfinite(sun_el) or not (-90.0 <= sun_el <= 90.0):
        raise ValueError(f'lighting.sun_elevation_deg out of range [-90, 90]: {sun_el!r}')
    if not math.isfinite(sun_az):
        raise ValueError(f'lighting.sun_azimuth_deg must be finite: {sun_az!r}')

    return {
        'preset': preset_name,
        'time_of_day': preset_name,
        'temperature_k': round(temp_k, 1),
        'color_rgb': rgb,
        'intensity_scale': round(intensity, 4),
        'exposure_ev': round(exposure, 4),
        'sun_elevation_deg': round(sun_el, 3),
        'sun_azimuth_deg': round(sun_az % 360.0, 3),
    }
