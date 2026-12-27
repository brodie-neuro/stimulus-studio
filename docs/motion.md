# Skeleton mapping and motion checks

From a clean directory after installing the package, run the following commands.

```sh
python -m stimulus_studio.demo_motion
stimulus-studio map-rig synthetic.glb --strict
stimulus-studio motion-qc synthetic.glb --speed 0
```

The first command creates a new file exclusively. The example is a generated 16-joint skeleton with a 1 Hz vertical sinusoid of 10 mm amplitude, labelled Walk_Cycle solely to exercise the default command. There is no mesh or actual gait. Expect 180 and 360 samples, about 19.89 mm vertical excursion and a closed loop. Run pytest for the assertions. No downloads or participant data are required after installation.

## Mapping a character

Supply a self-contained GLB. Select a zero-based skin with --skin. The JSON output maps canonical roles to node indices, never skin-array offsets. Use --mapping with a JSON object such as `{"hips":"Pelvis","head":17}` for explicit overrides. Indices refer to the input nodes array. Then VRM 0/1 metadata and finally name heuristics (including common Mixamo conventions) resolve the remaining roles. Check every external rig manually. Unsupported names remain extras. Strict mode requires hips, head and both upper arms, elbows, hands, thighs, knees and feet with ordered ancestry. It does not require fingers, toes, eyes or twists. Clip coverage records targeted joints, even constant tracks. It cannot establish independent degrees of freedom.

Rest matrices are column-major relative to the nearest mapped ancestor, including intermediary transforms. These are default node poses, not verified inverse bind matrices. Head-to-ankle Y extent is an adult plausibility screen in assumed glTF metres. Facing and control independence are unverified. No automatic scale correction or motion transfer is applied.

## Measuring motion

Use --clip to name the in-place cycle and --speed to specify the assumed +Z translation in metres per second. The measurement uses the first skin and automatic mapping, requires both toe bases and accepts dense float LINEAR or STEP gait channels. Three repetitions are sampled deterministically at 30 and 60 Hz. Check endpoint gaps, vertical range and discrete acceleration. Compare acceleration at equal rates because linear key slopes can cause rate-dependent peaks. Toe speed is measured near each toe's own minimum height plus 15 mm. It includes toe roll, and a poor speed assumption can dominate. It cannot prove slipping, floor penetration, perceived realism or actual display timing.

## Prop targets

```python
from stimulus_studio.contact import transfer, solve_arm

for radius in (0.034, 0.045):
    frames = transfer((.15,.8,.25), (.37,.8,.26), (.2,1,.1), radius, fps=60)
    for f in frames:
        elbow = solve_arm((.2,1.34,0), f["palm"], (.7,1,0), .32, .32)
```

The two proxies use equal seven-second schedules with one second each for reaching, closing, lifting, carrying, lowering, releasing and withdrawing. The example approximates wrist by palm. For production, account for wrist offset and orientation, map grip to finger rotations, check collisions and verify actual contact. No physics simulation or automatic character editing occurs.

## Provenance

Original Python implementation and generated test data under the repository Apache-2.0 licence. Codex assisted with implementation, documentation and testing. No third-party motion clips, models or personal assets are included.
