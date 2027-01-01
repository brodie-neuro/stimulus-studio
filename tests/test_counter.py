# SPDX-License-Identifier: Apache-2.0
"""Synthetic checks for timed scene comparisons. No media or browser required."""
import json
from pathlib import Path
import shutil
import subprocess

import pytest

from stimulus_studio import cli, counter


def example(condition='blue'):
    return dict(schema='scene-lab.observation/1', source='browser-submit',
                columns=['timeline_ms', 'submit_ms'], viewport_px=[1280, 720],
                plan=counter.plan(condition), status='completed',
                frames=[[ms, ms + (2 if ms else 0)] for ms in range(0, 24001, 20)])


def test_two_matched_pairs():
    a, b, c, d = map(counter.plan, counter.CONDITIONS)
    assert a['delivered'] == 'blue' and b['delivered'] == 'terracotta'
    assert a['requested'] == b['requested'] == 'blue'
    assert a['events'] == b['events'] and c['events'] == d['events']
    assert c['attendant'] and not d['attendant']
    for x in [c, d]:
        assert x['requested'] is x['delivered'] is None
        assert not x['speech'] and len(x['events']) == 4
    for x in [a, b, c, d]:
        assert x['timing'] == 'planned' and x['camera'] == a['camera']
        assert [e for e in x['events'] if e['event'] in ('start', 'at_counter', 'depart', 'end')] == c['events']
        assert x['duration_ms'] == x['events'][-1]['ms'] == 24000
    a['events'].clear()
    assert counter.plan('blue')['events']
    with pytest.raises(ValueError):
        counter.plan('other')


@pytest.mark.skipif(not shutil.which('node'), reason='Node.js only needed for cross-runtime parity')
def test_browser_plan_matches_python():
    # This ES module is a copy of the plan generator used in the interactive build.
    folder = Path(__file__).resolve().parents[1] / 'studio/static'
    program = """
    import {trialPlan,CONDITIONS} from './counter_protocol.mjs';
    console.log(JSON.stringify(Object.keys(CONDITIONS).map(trialPlan)));
    """
    result = subprocess.run(['node', '--input-type=module', '-e', program], cwd=folder,
                            text=True, capture_output=True, check=True, timeout=30)
    assert json.loads(result.stdout) == [counter.plan(k) for k in counter.CONDITIONS]


def test_browser_clock_and_planned_time_are_separate():
    record = example()
    record['summary'] = {'count': 7}
    record['events'] = [{'event': 'greeting', 'submit_ms': 0}]
    report = counter.audit(record, max_gap_ms=22, max_offset_ms=2)
    assert report['frames'] == 1201
    assert report['events'][1] == dict(event='greeting', planned_ms=1650,
                                      first_timeline_ms=1660, submit_ms=1662,
                                      offset_from_plan_ms=12)
    assert report['issues'] == []
    assert report['p95_interval_ms'] == 20
    assert report['end_offset_ms'] == 2 and not report['display_onset_measured']
    assert counter.audit(record, max_gap_ms=21, max_offset_ms=1)['issues'] == ['gap', 'clock_offset']


def test_repeated_pose_then_catch_up_does_not_hide_stall():
    record = example()
    record['frames'] = [[0, 0], [1000, 1000], [1000, 1750], [1700, 1780], [24000, 24000]]
    result = counter.audit(record, max_offset_ms=40)
    assert result['end_offset_ms'] == 0
    assert result['max_abs_offset_ms'] == 750
    assert result['events'][1]['submit_ms'] == 1780
    assert result['issues'] == ['clock_offset']


@pytest.mark.parametrize('frames', [[], [[0, 0]], [[0, 0], [100, 102]]])
def test_aborted_run_has_no_fabricated_events(frames):
    record = example('empty')
    record.update(status='focus lost', frames=frames)
    result = counter.audit(record)
    assert result['events'][-1]['submit_ms'] is None
    assert result['issues'] == ['interrupted']
    record['status'] = 'completed'
    with pytest.raises(ValueError):
        counter.audit(record)


@pytest.mark.parametrize('bad', [False, None, -1, float('nan'), float('inf'), '2'])
def test_invalid_values(bad):
    record = example()
    record['frames'][1][1] = bad
    with pytest.raises(ValueError):
        counter.audit(record)


@pytest.mark.parametrize('field,value', [
    ('columns', ['submit_ms', 'timeline_ms']), ('viewport_px', [1920, 1080]),
    ('source', 'display-onset'), ('status', 'unspecified'),
    ('frames', [[0, 0], [2, 3], [1, 4], [24000, 24000]]),
    ('frames', [[0, 0], [1, 4], [2, 3], [24000, 24000]]),
    ('frames', [[100, 0], [24000, 24100]]), ('frames', [[0], [24000, 24000]]),
])
def test_bad_record(field, value):
    with pytest.raises(ValueError):
        counter.audit({**example(), field: value})


def test_plan_is_versioned_and_cannot_be_relabelled():
    record = example('staffed')
    record['plan']['attendant'] = 1
    with pytest.raises(ValueError):
        counter.audit(record)
    record = example()
    record['plan']['events'][1]['ms'] += 1
    with pytest.raises(ValueError):
        counter.audit(record)


def test_cli(tmp_path, capsys):
    assert cli.main(['counter-plan', 'coral']) == 0
    assert json.loads(capsys.readouterr().out) == counter.plan('coral')
    dest = tmp_path / 'trial obs.json'
    original = json.dumps(example())
    dest.write_text(original, encoding='utf-8')
    assert cli.main(['counter-check', str(dest), '--max-gap-ms', '18']) == 1
    assert json.loads(capsys.readouterr().out)['issues'] == ['gap']
    assert dest.read_text(encoding='utf-8') == original
    with pytest.raises(SystemExit) as caught:
        cli.main(['counter-check', str(dest), '--max-gap-ms', 'nan'])
    assert caught.value.code == 2
