# Copyright 2026 Stimulus Studio contributors.
# Licensed under the Apache License, Version 2.0.
"""Standardised experimental research camera solver and machine-readable metadata.

Preserves existing artistic cameras while providing controlled experimental camera modes:
- Fixed camera distance
- Fixed focal length
- Fixed projected actor height
- Fixed eye-level camera
- Fixed camera orientation
- Full-body, upper-body, wide-context, and close-detail (2.0 m) viewpoints
- Explicit mathematical conflict reporting when simultaneous constraints are incompatible
- Production resolution 3840x2160 and routine HD preview resolution 1440x810
"""
from __future__ import annotations

import math
from typing import Any

PRODUCTION_RESOLUTION: tuple[int, int] = (3840, 2160)
PREVIEW_RESOLUTION: tuple[int, int] = (1440, 810)
CLOSE_DETAIL_DISTANCE_M: float = 2.0
DEFAULT_SENSOR_WIDTH_MM: float = 36.0
DEFAULT_ACTOR_HEIGHT_M: float = 1.78
DEFAULT_CLIP_START_M: float = 0.05
DEFAULT_CLIP_END_M: float = 250.0


class CameraConstraintConflict(ValueError):
    """Raised when fixed distance, focal length, and projected height cannot be satisfied simultaneously."""

    def __init__(self, message: str, details: dict[str, Any]) -> None:
        super().__init__(message)
        self.details = details


def sensor_height_mm_for_resolution(
    resolution: tuple[int, int],
    sensor_width_mm: float = DEFAULT_SENSOR_WIDTH_MM,
) -> float:
    w, h = int(resolution[0]), int(resolution[1])
    if w <= 0 or h <= 0:
        raise ValueError(f'Invalid resolution: {resolution!r}')
    return float(sensor_width_mm) * (float(h) / float(w))


def compute_projected_height_fraction(
    subject_height_m: float,
    distance_m: float,
    focal_length_mm: float,
    sensor_height_mm: float,
) -> float:
    """Exact pinhole vertical frame fraction occupied by a subject of ``subject_height_m`` at ``distance_m``."""
    if subject_height_m <= 0 or distance_m <= 0 or focal_length_mm <= 0 or sensor_height_mm <= 0:
        raise ValueError('subject_height_m, distance_m, focal_length_mm, and sensor_height_mm must be positive')
    vfov_half_tan = (sensor_height_mm * 0.5) / focal_length_mm
    visible_height_m = 2.0 * distance_m * vfov_half_tan
    return subject_height_m / visible_height_m


def _normalize(v: tuple[float, float, float]) -> tuple[float, float, float]:
    mag = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if mag < 1e-12:
        raise ValueError('Cannot normalize zero-length vector')
    return (v[0] / mag, v[1] / mag, v[2] / mag)


def _cross(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def look_at_matrix_4x4(
    eye: tuple[float, float, float],
    target: tuple[float, float, float],
    up_hint: tuple[float, float, float] = (0.0, 0.0, 1.0),
) -> list[list[float]]:
    """Build a right-handed Blender-convention camera-to-world 4x4 matrix (-Z forward, +Y up, +X right)."""
    forward_to_target = _normalize((target[0] - eye[0], target[1] - eye[1], target[2] - eye[2]))
    z_axis = (-forward_to_target[0], -forward_to_target[1], -forward_to_target[2])
    x_axis = _normalize(_cross(forward_to_target, up_hint))
    y_axis = _cross(z_axis, x_axis)
    return [
        [round(x_axis[0], 6), round(y_axis[0], 6), round(z_axis[0], 6), round(eye[0], 6)],
        [round(x_axis[1], 6), round(y_axis[1], 6), round(z_axis[1], 6), round(eye[1], 6)],
        [round(x_axis[2], 6), round(y_axis[2], 6), round(z_axis[2], 6), round(eye[2], 6)],
        [0.0, 0.0, 0.0, 1.0],
    ]


def intrinsics_matrix_3x3(
    focal_length_mm: float,
    sensor_width_mm: float,
    resolution: tuple[int, int],
) -> list[list[float]]:
    """Compute standard pinhole 3x3 camera intrinsics matrix K in pixel units."""
    w, h = int(resolution[0]), int(resolution[1])
    sh = sensor_height_mm_for_resolution((w, h), sensor_width_mm)
    fx = (focal_length_mm / sensor_width_mm) * w
    fy = (focal_length_mm / sh) * h
    cx = w * 0.5
    cy = h * 0.5
    return [
        [round(fx, 4), 0.0, round(cx, 4)],
        [0.0, round(fy, 4), round(cy, 4)],
        [0.0, 0.0, 1.0],
    ]


def solve_research_camera(
    *,
    camera_id: str = 'CAMERA_STANDARD',
    actor_spawn_m: tuple[float, float, float] | list[float] = (0.0, 0.0, 0.0),
    actor_height_m: float = DEFAULT_ACTOR_HEIGHT_M,
    framing_mode: str = 'full_body',
    distance_m: float | None = None,
    focal_length_mm: float | None = None,
    target_projected_height_fraction: float | None = None,
    azimuth_deg: float = 0.0,
    elevation_deg: float = 0.0,
    eye_level_m: float | None = None,
    resolution: tuple[int, int] = PRODUCTION_RESOLUTION,
    sensor_width_mm: float = DEFAULT_SENSOR_WIDTH_MM,
    clip_start_m: float = DEFAULT_CLIP_START_M,
    clip_end_m: float = DEFAULT_CLIP_END_M,
    exposure_ev: float = 0.0,
    tolerance_fraction: float = 0.015,
    strict_conflicts: bool = True,
) -> dict[str, Any]:
    """Solve camera placement and lens settings under explicit geometric constraints.

    Constraint solver behavior:
    - If ``distance_m`` and ``focal_length_mm`` are given without ``target_projected_height_fraction``,
      computes exact resulting projected height.
    - If ``distance_m`` and ``target_projected_height_fraction`` are given without ``focal_length_mm``,
      solves exact ``focal_length_mm``.
    - If ``focal_length_mm`` and ``target_projected_height_fraction`` are given without ``distance_m``,
      solves exact ``distance_m``.
    - If ALL THREE are specified simultaneously and disagree beyond ``tolerance_fraction``,
      explicitly reports the conflict (raising ``CameraConstraintConflict`` when ``strict_conflicts=True``
      or returning ``conflict`` metadata when ``strict_conflicts=False``).
    """
    if framing_mode not in ('full_body', 'upper_body', 'close_detail', 'wide_context'):
        raise ValueError(f'Unsupported framing_mode: {framing_mode!r}')

    w, h = int(resolution[0]), int(resolution[1])
    if w <= 0 or h <= 0:
        raise ValueError(f'Invalid resolution: {resolution!r}')
    sh_mm = sensor_height_mm_for_resolution((w, h), sensor_width_mm)

    # Effective subject vertical span targeted in frame
    if framing_mode == 'upper_body':
        subject_span_m = actor_height_m * 0.48
        target_z_offset = actor_height_m * 0.76
    elif framing_mode == 'close_detail':
        subject_span_m = actor_height_m * 0.42
        target_z_offset = actor_height_m * 0.80
    else:
        subject_span_m = actor_height_m
        target_z_offset = actor_height_m * 0.52

    conflict_report: dict[str, Any] | None = None

    if distance_m is not None and focal_length_mm is not None and target_projected_height_fraction is not None:
        actual_frac = compute_projected_height_fraction(subject_span_m, distance_m, focal_length_mm, sh_mm)
        if abs(actual_frac - target_projected_height_fraction) > tolerance_fraction:
            req_dist = (subject_span_m * focal_length_mm) / (target_projected_height_fraction * sh_mm)
            req_focal = (target_projected_height_fraction * distance_m * sh_mm) / subject_span_m
            conflict_report = {
                'conflict': True,
                'requested_distance_m': round(float(distance_m), 4),
                'requested_focal_length_mm': round(float(focal_length_mm), 3),
                'requested_projected_height_fraction': round(float(target_projected_height_fraction), 4),
                'actual_projected_height_fraction': round(actual_frac, 4),
                'discrepancy_fraction': round(actual_frac - target_projected_height_fraction, 4),
                'required_distance_m_for_requested_focal': round(req_dist, 4),
                'required_focal_mm_for_requested_distance': round(req_focal, 3),
                'message': (
                    f'Camera constraint conflict on {camera_id}: distance={distance_m:.3f} m and '
                    f'focal={focal_length_mm:.2f} mm project subject to {actual_frac:.3f} of frame height, '
                    f'conflicting with requested {target_projected_height_fraction:.3f}. '
                    f'Either set distance={req_dist:.3f} m or focal={req_focal:.2f} mm.'
                ),
            }
            if strict_conflicts:
                raise CameraConstraintConflict(conflict_report['message'], conflict_report)
        solved_dist = float(distance_m)
        solved_focal = float(focal_length_mm)
    elif distance_m is not None and target_projected_height_fraction is not None:
        solved_dist = float(distance_m)
        solved_focal = (float(target_projected_height_fraction) * solved_dist * sh_mm) / subject_span_m
    elif focal_length_mm is not None and target_projected_height_fraction is not None:
        solved_focal = float(focal_length_mm)
        solved_dist = (subject_span_m * solved_focal) / (float(target_projected_height_fraction) * sh_mm)
    elif distance_m is not None and focal_length_mm is not None:
        solved_dist = float(distance_m)
        solved_focal = float(focal_length_mm)
    elif distance_m is not None:
        solved_dist = float(distance_m)
        solved_focal = 35.0
    elif focal_length_mm is not None:
        solved_focal = float(focal_length_mm)
        solved_dist = 3.5
    else:
        solved_dist = 3.5
        solved_focal = (0.62 * solved_dist * sh_mm) / subject_span_m

    if solved_dist <= 0.1 or solved_focal <= 4.0:
        raise ValueError(f'Solved camera parameters out of physical bounds: distance={solved_dist}, focal={solved_focal}')

    sx, sy, sz = float(actor_spawn_m[0]), float(actor_spawn_m[1]), float(actor_spawn_m[2])
    target_pt = (sx, sy, sz + target_z_offset)

    # Azimuth 0 deg places camera on -Y looking toward +Y (standard studio front view).
    # Azimuth 180 deg places camera on +Y looking toward -Y (e.g. lift lobbies & Georgian porch).
    az_rad = math.radians(azimuth_deg)
    el_rad = math.radians(elevation_deg)
    horiz_d = solved_dist * math.cos(el_rad)
    cam_x = sx + math.sin(az_rad) * horiz_d
    cam_y = sy - math.cos(az_rad) * horiz_d
    if eye_level_m is not None:
        cam_z = sz + float(eye_level_m)
    else:
        cam_z = target_pt[2] + solved_dist * math.sin(el_rad)

    eye_pt = (cam_x, cam_y, cam_z)
    actual_dist = math.sqrt(
        (eye_pt[0] - target_pt[0]) ** 2
        + (eye_pt[1] - target_pt[1]) ** 2
        + (eye_pt[2] - target_pt[2]) ** 2
    )
    proj_subject_frac = compute_projected_height_fraction(subject_span_m, actual_dist, solved_focal, sh_mm)
    proj_full_actor_frac = compute_projected_height_fraction(actor_height_m, actual_dist, solved_focal, sh_mm)
    vfov_deg = math.degrees(2.0 * math.atan((sh_mm * 0.5) / solved_focal))
    hfov_deg = math.degrees(2.0 * math.atan((sensor_width_mm * 0.5) / solved_focal))

    return {
        'id': camera_id,
        'framing_mode': framing_mode,
        'resolution': [w, h],
        'aspect_ratio': round(w / float(h), 4),
        'location_m': [round(eye_pt[0], 4), round(eye_pt[1], 4), round(eye_pt[2], 4)],
        'target_m': [round(target_pt[0], 4), round(target_pt[1], 4), round(target_pt[2], 4)],
        'distance_m': round(actual_dist, 4),
        'azimuth_deg': round(float(azimuth_deg), 3),
        'elevation_deg': round(float(elevation_deg), 3),
        'lens_mm': round(solved_focal, 3),
        'sensor_width_mm': round(float(sensor_width_mm), 3),
        'sensor_height_mm': round(sh_mm, 3),
        'fov_vertical_deg': round(vfov_deg, 3),
        'fov_horizontal_deg': round(hfov_deg, 3),
        'clip_start_m': float(clip_start_m),
        'clip_end_m': float(clip_end_m),
        'exposure_ev': float(exposure_ev),
        'actor_height_reference_m': round(float(actor_height_m), 4),
        'projected_subject_height_fraction': round(proj_subject_frac, 4),
        'projected_actor_height_fraction': round(proj_full_actor_frac, 4),
        'projected_actor_height_px': round(proj_full_actor_frac * h, 1),
        'camera_to_world_4x4': look_at_matrix_4x4(eye_pt, target_pt),
        'intrinsics_3x3': intrinsics_matrix_3x3(solved_focal, sensor_width_mm, (w, h)),
        'conflict_report': conflict_report,
    }


def build_standard_camera_rig(
    actor_spawn_m: tuple[float, float, float] | list[float],
    *,
    actor_height_m: float = DEFAULT_ACTOR_HEIGHT_M,
    azimuth_deg: float = 0.0,
    resolution: tuple[int, int] = PRODUCTION_RESOLUTION,
    exposure_ev: float = 0.0,
) -> dict[str, dict[str, Any]]:
    """Build the four canonical experimental research cameras around ``actor_spawn_m``.

    Guarantees consistent projected actor size across all environments:
    - ``CAMERA_STANDARD``: 3.5 m full-body, fixed projected actor height 62% of frame.
    - ``CAMERA_WIDE``: 4.8 m full-body contextual view, fixed projected actor height 45%.
    - ``CAMERA_MEDIUM``: 2.6 m upper-body view at eye level.
    - ``CAMERA_CLOSE``: exact 2.0 m close-detail evaluation view at eye level.
    """
    eye_h = round(actor_height_m * 0.91, 3)  # ~1.62 m for 1.78 m adult; ~1.11 m for 1.22 m child
    return {
        'CAMERA_STANDARD': solve_research_camera(
            camera_id='CAMERA_STANDARD',
            actor_spawn_m=actor_spawn_m,
            actor_height_m=actor_height_m,
            framing_mode='full_body',
            distance_m=3.5,
            target_projected_height_fraction=0.62,
            azimuth_deg=azimuth_deg,
            eye_level_m=round(actor_height_m * 0.78, 3),
            resolution=resolution,
            exposure_ev=exposure_ev,
        ),
        'CAMERA_WIDE': solve_research_camera(
            camera_id='CAMERA_WIDE',
            actor_spawn_m=actor_spawn_m,
            actor_height_m=actor_height_m,
            framing_mode='wide_context',
            distance_m=4.6,
            target_projected_height_fraction=0.45,
            azimuth_deg=azimuth_deg,
            eye_level_m=round(actor_height_m * 0.82, 3),
            resolution=resolution,
            exposure_ev=exposure_ev,
        ),
        'CAMERA_MEDIUM': solve_research_camera(
            camera_id='CAMERA_MEDIUM',
            actor_spawn_m=actor_spawn_m,
            actor_height_m=actor_height_m,
            framing_mode='upper_body',
            distance_m=2.6,
            target_projected_height_fraction=0.72,
            azimuth_deg=azimuth_deg,
            eye_level_m=eye_h,
            resolution=resolution,
            exposure_ev=exposure_ev,
        ),
        'CAMERA_CLOSE': solve_research_camera(
            camera_id='CAMERA_CLOSE',
            actor_spawn_m=actor_spawn_m,
            actor_height_m=actor_height_m,
            framing_mode='close_detail',
            distance_m=CLOSE_DETAIL_DISTANCE_M,
            target_projected_height_fraction=0.72,
            azimuth_deg=azimuth_deg,
            eye_level_m=eye_h,
            resolution=resolution,
            exposure_ev=exposure_ev,
        ),
    }
