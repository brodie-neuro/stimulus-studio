# Copyright 2027 Stimulus Studio contributors.
# SPDX-License-Identifier: Apache-2.0
"""Plan a counter encounter and audit browser submission times.

This module does not load people, media, or a renderer. All times are
relative to the first visible frame. A submission is a host-side observation.
"""
from __future__ import annotations

from argparse import Namespace
from bisect import bisect_left
import json
import math
from typing import Any

PROTOCOL = 'kiln-counter/1'
CONDITIONS = ('blue', 'coral', 'staffed', 'empty')
_ROUTE = (('start', 0), ('at_counter', 3620), ('depart', 13370), ('end', 24000))
_HANDOVER = (
    ('greeting', 1650), ('order', 3800), ('reply', 6500), ('grip', 6880),
    ('lift', 7260), ('offer', 7940), ('shared_grip', 10040),
    ('release', 10800), ('thanks', 10820),
)


def plan(condition: str) -> dict[str, Any]:
    """Return a fresh, asset-independent schedule for one of two paired contrasts."""
    if condition not in CONDITIONS:
        raise ValueError('Unknown counter condition')
    spoken = condition in ('blue', 'coral')
    events = sorted(_ROUTE + (_HANDOVER if spoken else ()), key=lambda pair: pair[1])
    return {
        'schema': PROTOCOL,
        'condition': condition,
        'contrast': 'object' if spoken else 'presence',
        'attendant': condition != 'empty',
        'requested': 'blue' if spoken else None,
        'delivered': {'blue': 'blue', 'coral': 'terracotta'}.get(condition),
        'speech': spoken,
        'camera': 'counter-follow/1',
        'timing': 'planned',
        'duration_ms': 24000,
        'events': [{'event': name, 'ms': ms} for name, ms in events],
    }


def _number(value: Any, label: str) -> float:
    if (type(value) not in (int, float) or value < 0 or value > 1e12
            or not math.isfinite(value)):
        raise ValueError(f'{label} must be a finite nonnegative millisecond value')
    return float(value)


def _same_json(left: Any, right: Any) -> bool:
    # Python equality alone would silently accept 1 as true, or 0 as false.
    return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(
        right, sort_keys=True, allow_nan=False
    )


def audit(record: dict[str, Any], *, max_gap_ms: float | None = None,
          max_offset_ms: float | None = None) -> dict[str, Any]:
    """Recompute intervals and cue observations from the two raw clock columns.

    Interrupted records are preserved. Missing cues have null observed times.
    Callers decide on any tolerances before the experiment.
    """
    if not isinstance(record, dict) or record.get('schema') != 'scene-lab.observation/1':
        raise ValueError('Expected a browser observation file')
    if record.get('source') != 'browser-submit' or record.get('columns') != ['timeline_ms', 'submit_ms']:
        raise ValueError('Expected browser-submit with timeline_ms and submit_ms columns')
    if record.get('viewport_px') != [1280, 720]:
        raise ValueError('Unexpected presentation resolution for this protocol')
    given = record.get('plan')
    if not isinstance(given, dict):
        raise ValueError('Missing trial plan')
    canonical = plan(given.get('condition'))
    if not _same_json(given, canonical):
        raise ValueError('Trial plan differs from the versioned protocol')
    status = record.get('status')
    if status not in ('completed', 'interrupted', 'focus lost', 'audio suspended', 'setup error'):
        raise ValueError('Unknown trial status')
    rows = record.get('frames')
    if not isinstance(rows, list) or len(rows) > 100_000:
        raise ValueError('Expected a list of at most 100000 browser submissions')
    timeline, submitted = [], []
    for i, row in enumerate(rows):
        if not isinstance(row, list) or len(row) != 2:
            raise ValueError(f'Bad frame at index {i}')
        t, u = _number(row[0], 'timeline'), _number(row[1], 'submission')
        if t > canonical['duration_ms'] or (i and (t < timeline[-1] or u < submitted[-1])):
            raise ValueError('Out-of-order clock or timeline outside the planned interval')
        if i == 0 and (t or u):
            raise ValueError('Both clocks must start at zero')
        timeline.append(t)
        submitted.append(u)
    if status == 'completed' and (not rows or timeline[-1] != canonical['duration_ms'] or submitted[-1] <= 0):
        raise ValueError('Incomplete log marked completed')
    gaps = sorted(b - a for a, b in zip(submitted, submitted[1:]))
    offsets = [u - t for t, u in zip(timeline, submitted)]
    peak = max(map(abs, offsets), default=0.0)
    interval = max(gaps, default=0.0)
    cues = []
    for event in canonical['events']:
        target = event['ms']
        index = bisect_left(timeline, target)
        found = index < len(timeline)
        cues.append({
            'event': event['event'], 'planned_ms': target,
            'first_timeline_ms': timeline[index] if found else None,
            'submit_ms': submitted[index] if found else None,
            'offset_from_plan_ms': round(submitted[index] - target, 3) if found else None,
        })
    issues = []
    if status != 'completed':
        issues.append('interrupted')
    if max_gap_ms is not None and round(interval, 3) > _number(max_gap_ms, 'max_gap_ms'):
        issues.append('gap')
    if max_offset_ms is not None and round(peak, 3) > _number(max_offset_ms, 'max_offset_ms'):
        issues.append('clock_offset')
    return {
        'schema': 'stimulus-studio.counter-audit/1', 'condition': canonical['condition'],
        'status': status, 'basis': 'browser-submit', 'display_onset_measured': False,
        'frames': len(rows), 'elapsed_ms': submitted[-1] if rows else None,
        'end_offset_ms': round(offsets[-1], 3) if rows else None,
        'max_abs_offset_ms': round(peak, 3) if rows else None,
        'max_interval_ms': round(interval, 3) if gaps else None,
        'p95_interval_ms': round(gaps[math.ceil(.95 * len(gaps)) - 1], 3) if gaps else None,
        'limits_ms': {'max_gap': max_gap_ms, 'max_abs_offset': max_offset_ms},
        'issues': issues, 'events': cues,
    }


def command(args: Namespace) -> int:
    """Write only to stdout. Exit 1 for a recorded interruption or missed bound."""
    if args.command == 'counter-plan':
        result = plan(args.condition)
    else:
        if args.log.stat().st_size > 8_000_000:
            raise ValueError('Counter log exceeds 8 MB')
        record = json.loads(args.log.read_text(encoding='utf-8'))
        result = audit(record, max_gap_ms=args.max_gap_ms, max_offset_ms=args.max_offset_ms)
    print(json.dumps(result, indent=2, allow_nan=False))
    return int(bool(result.get('issues')))
