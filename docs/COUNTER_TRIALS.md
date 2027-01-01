# Counter encounters and timing checks

A customer is already walking on the first visible frame, stops at a counter and then leaves. Pick one comparison per research question. Each condition has the same 24 s planned timeline, approach, departure and camera path.

| Comparison | Command argument | What happens |
|---|---|---|
| Object | `blue` | The customer requests a blue travel mug and receives blue. |
| Object | `coral` | The same request and reply accompany delivery of the terracotta mug. |
| Presence | `staffed` | The customer waits at a staffed counter. Neither person speaks. |
| Presence | `empty` | The customer waits at an unattended counter. There is no speech. |

The object comparison changes the selected object and the attendant’s reach. Both mugs are visible before the exchange. Their positions and the direction of the reach can give early cues. Counterbalance those features before attributing a response solely to colour. The presence comparison has no handover. Comparing across pairs changes speech and action as well.

## Run the public software

After installing the package, print a plan with Python, or import the matching browser module from a checkout. Both implementations return the same JSON structure. They need no graphics hardware or media.

```sh
python -m stimulus_studio counter-plan coral
node --input-type=module -e "import {trialPlan} from './studio/static/counter_protocol.mjs'; console.log(trialPlan('coral'))"
```

All planned times are milliseconds from the first visible frame. The customer reaches the counter at 3,620 ms and starts leaving at 13,370 ms. In spoken trials the order begins at 3,800 ms, both actors hold the mug at 10,040 ms, and the attendant releases it at 10,800 ms. These cues describe the plan. They do not establish when a display, loudspeaker or participant received a stimulus.

## Check an observation

A compatible interactive build exports a JSON log. Another renderer can implement the same contract. Supply the unmodified output of `counter-plan` as `plan`, use `schema` = `scene-lab.observation/1`, `source` = `browser-submit`, `viewport_px` = `[1280, 720]` and `columns` = `["timeline_ms", "submit_ms"]`. Each row in `frames` gives the simulated time and the time the browser submitted that draw, both relative to the first row `[0, 0]`. Preserve repeated times. Set `status` to `completed` only after the last planned frame. An interrupted trial can use `interrupted`, `focus lost`, `audio suspended` or `setup error`.

```sh
python -m stimulus_studio counter-check trial.json
python -m stimulus_studio counter-check trial.json --max-gap-ms 50 --max-offset-ms 40
```

The numbers in the second command illustrate user-defined limits. Choose defensible limits for the study in advance. The checker recomputes results from raw rows and ignores any supplied summary. It returns exit code 0 for a complete log within the supplied bounds, 1 for an interruption or exceeded bound, and 2 for invalid input. Without bounds, a complete log can still have poor timing.

- **Interval** measures the gap between consecutive browser submissions. The 95th percentile uses nearest rank.
- **Clock offset** compares submission time with the simulated timeline on each row. A stalled audio clock may repeat the same pose despite regular draws.
- **Event offset** compares the first submission at or after a planned cue with the planned time. An unreached event has a null observation. A skipped pose cannot be recovered from the log.

## Hardware and delivery

These observations come from a local, asset-bearing development build on **one** Windows machine with a Core i5-1240P, 16 GB shared system RAM, Intel Iris Xe graphics and hardware-accelerated Edge. They describe the two-actor café preview. They do not establish a hardware minimum, cross-platform support, or a validated display rate.

| Rehearsal measure | Separate actor load | Reused actor |
|---|---:|---:|
| Local response bodies, including repeated requests | 215.22 MB | 137.53 MB |
| Peak browser private working set | 4.39 GB | 3.13 GB |
| Peak browser private committed memory | 4.52 GB | 4.18 GB |
| Peak shared GPU allocation | 2.43 GB | 2.39 GB |
| 1920 × 1080 window, browser updates/s | 29.7 | 14.5 |
| 1280 × 720 window, warm updates/s | 41.3 | 23.3 |

The two local rehearsals used isolated headless Edge sessions with the Intel adapter, a 13.45 s handover and adaptive graphics resolution. The drawing buffer fell to 1248 × 702 in the larger window and 832 × 468 in the smaller one. Available system memory fell as low as 0.18 GB on the second run. Device load differed, so these are individual observations and cannot isolate a speed effect. GPU allocations and working memory may overlap. Do not add the columns or memory categories. See [aggregate measurements](../benchmarks/counter_preview.json).

The mapped files occupy approximately **137.63 MB** in decimal units across 140 files. The two models account for 120.96 MB, the room for 7.16 MB, speech and facial control data for 3.31 MB and player files for 6.19 MB. This excludes the browser, interpreter, authoring tools, optional library, source assets, caches and rendered outputs. These files were measured locally and the character and scene assets are outside the public package.

In a separate fixed 1280 × 720 presentation test, a planned 24 s spoken visit took **25.45 s** between the first and last browser submissions. The longest gap reached **377 ms**. A completed run alone is insufficient evidence of stimulus timing. For interactive authoring, try a WebGL 2 browser with acceleration enabled, allow memory headroom, and rehearse on each target machine. A 32 GB system with dedicated graphics is a suggested evaluation target for heavier editing. It has not been benchmarked here. For time-critical delivery prefer pre-rendered stimuli, validate audiovisual onsets with the actual display and audio path, and preserve the trial log. Browser submission times do not measure physical onsets.

## Reproducibility

The plan and audit code use the standard library. With pytest, run `python -m pytest tests/test_counter.py`. Node.js enables the cross-runtime parity test. All fixtures are synthetic. Local private models, voices, recordings, file paths and per-frame logs are excluded. AI assistance was used for implementation, documentation and test preparation.
