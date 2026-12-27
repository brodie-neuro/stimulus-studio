"""Deterministic Cartesian targets for a spherical prop and a fixed palm orientation."""
import math


def transfer(source, destination, home, radius, fps=30, lift=0.12):
    """Table points are below the prop centre. +Y up, metres. Times in seconds."""
    if type(fps) is not int or not 1 <= fps <= 240:
        raise ValueError("Invalid frame rate")
    for point in (source, destination, home):
        if len(point) != 3 or not all(map(math.isfinite, point)):
            raise ValueError("Invalid point")
    if not 0 < radius <= 0.15 or not 0 < lift <= 1:
        raise ValueError("Invalid prop or lift")

    def above(p, h):
        return (p[0], p[1] + h, p[2])

    start, end = above(source, radius), above(destination, radius)
    a, b = above(start, radius), above(end, radius)
    high = max(a[1], b[1]) + lift
    keys = [home, a, a, (a[0], high, a[2]), (b[0], high, b[2]), b, b, home]
    names = ["reach", "grasp", "lift", "carry", "lower", "release", "withdraw"]
    frames = []
    for frame in range(7 * fps + 1):
        phase = min(frame // fps, 6)
        u = frame / fps - phase
        w = u * u * u * (10 - 15 * u + 6 * u * u)
        palm = tuple(x + (y - x) * w for x, y in zip(keys[phase], keys[phase + 1]))
        held = 2 <= phase < 5
        prop = above(palm, -radius) if held else (start if phase < 2 else end)
        grip = w if phase == 1 else 1 - w if phase == 5 else float(held)
        frames.append(
            dict(
                frame=frame,
                phase=names[phase],
                palm=palm,
                prop=prop,
                held=held,
                grip=grip,
            )
        )
    return frames


def solve_arm(shoulder, wrist, pole, upper, lower):
    """Return the elbow nearest the pole plane. Reject unreachable targets."""

    def minus(a, b):
        return [x - y for x, y in zip(a, b)]

    if any(
        len(v) != 3 or not all(map(math.isfinite, v)) for v in (shoulder, wrist, pole)
    ):
        raise ValueError("Expected finite 3D points")
    delta = minus(wrist, shoulder)
    d = math.hypot(*delta)
    if not (
        math.isfinite(upper)
        and math.isfinite(lower)
        and abs(upper - lower) < d <= upper + lower
    ):
        raise ValueError("Unreachable or degenerate wrist target")
    axis = [v / d for v in delta]
    hint = minus(pole, shoulder)
    projection = sum(a * b for a, b in zip(axis, hint))
    normal = minus(hint, [projection * v for v in axis])
    norm = math.hypot(*normal)
    if norm < 1e-9:
        raise ValueError("Collinear elbow pole")
    reach = (upper**2 - lower**2 + d * d) / (2 * d)
    offset = math.sqrt(max(0, upper**2 - reach**2))
    return tuple(
        p + reach * a + offset * b / norm for p, a, b in zip(shoulder, axis, normal)
    )
