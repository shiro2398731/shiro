Latest real-memory acceptance after adding archived heard->said pairs:

```text
non_silent = 20/20
non_prefix = 12/20
prefix_echo = 8/20
silent = 0/20
```

Improvement from 10 to 12 non-prefix, still below the 16 target.
## Test isolation

Live P2/P4 write `data/state` while read-only tests inspect it, which previously
caused intermittent `test_show.py` / `test_show_progress.py` failures.
`run_suite.py` now holds `data/state/suite.lock`; the production P2 memory
instance (`respect_suite_lock=True`) skips archive appends while the lock
exists. A full run with P2/P4 still live then passed **147/147** (312 s);
`keeper.hold` and `suite.lock` were both removed afterward, and all P1–P4
heartbeats stayed green.

## Session/turn reset

`l5.expression` also carries a P2 `session` id. P4 keeps the last session and
resets its turn high-water mark when the id changes. Live check: after only P2
was restarted, P4 logged `session changed ...; turn reset` and accepted the new
`reply t1` instead of dropping it as stale.

## Turn correlation

`l5.expression` now carries `turn`; P4 prints `tN`, stores `turn_id`, and drops
an expression whose turn is older than the largest already seen (logged as
`[P4] stale turn dropped`). A live run produced `reply t1` /
`"turn_id": 1`, and a spontaneous line was `t0`.

## Edge inputs

Live run with empty input, a 120×`超长` line, and `#probe#边界探针`:
P2 stayed up, `output_errors=0`; the long line is now capped at 500 chars (`input_truncated` counts it) and produced a truncated candidate
and the probe input wrote no dialogue/language state.

## Layer state

`dialogue_status.json` now exposes a compact L3/L4/L8 view:

```json
"layer_state": {
  "viability": {"n": 2312, "frac_below": 0.97, "median_ratio": 0.65},
  "tensions": {"n": 1316, "max": 38.4, "sum": 5618.5},
  "identity_edges": 0,
  "recall_strength": 0.0
}
```

`identity_edges=0` immediately after restart used to be a **warm-up artifact**:
L8 observes every 64 steps and `_last` was not serialized. As of build r84,
restart rebuilds the core from the restored graph:

```text
[P2] identity warmup: 1121 core edges
"identity_edges": 1121
"identity_last_edges": 1121
"graph_edges": 11215
```

So L8 does form a core; the earlier zero was a sampling/serialization artifact.

## Restart recovery

P2 restarted at build r75: `dialogue resumed: turns=256`, `evicted=175`,
archive 5533 bytes; next input `晚上好` produced `晚安` at 93.65 ms with
`output_errors=0`. The eviction archive is on disk, not just in memory.

`dialogue_status.json` now carries `shadow_sources`, counted over the live run.
Observed sample:

```json
{
  "perception": 1,
  "internal_time": 162,
  "memory_activation": 2,
  "goal_tension": 12
}
```

`conflict_signal` and `meta_request` remain zero in this sample: their live
conditions were not met, and paths exist in tests.


`dialogue_status.json` now records `last_latency_ms` (input -> framework
expression) and `last_origin` (`reply` / `spontaneous`).

Five-turn sample (2026-12-11, build r59):

```text
晚上好   -> 晚上    reply   1850.91 ms
今天累吗 -> 今天    reply   1734.07 ms
抱抱     -> (silent; status may retain the previous latency)
晚安     -> 晚上好  reply   1958.33 ms
妈妈在吗 -> 妈妈    reply      9.74 ms (one unusually fast sample)
```

These are P2-to-expression measurements, not P4 playback latency.

P4 also logs its receive segment and writes `receive_latency_ms` into the
utterance:

```text
[P4] say (reply +0.45ms): 晚安
{"note": "framework-exit:reply", "receive_latency_ms": 0.45}
```

The two numbers measure different legs: P2 input→expression (~1.7–2.0s) and
P2 publish→P4 receive (~0.45ms). There is no audio playback measurement.


1. Candidates are token samples, not semantic responses. Examples can be
   unnatural (`压力10`, `妈抱`).
2. Spontaneous output can be off-topic.
3. The 12-input stress produced 12 candidates but only 6 framework expressions
   because duplicate outputs were merged; no errors/drops.
4. Scheduler has aging/TTL/cancel, but no preemption, quota, or priority
   inversion handling.
5. Meta boundary has only a high-water policy; no external watchdog / quality
   criterion.
6. L3/L4/L8 are wired in `Stream` and have minimal behavior tests, not full
   behavioral validation.
7. No LLM output is in the framework, but no test injects a real LLM output
   through P4 and checks a full state hash.
8. Test count semantics: `run_suite.py` counts **test files**, not cases.

## Safe resume

```powershell
.\.venv\Scripts\python.exe tools\live_status.py
.\.venv\Scripts\python.exe tools\run_suite.py
```

If P2 is restarted, verify:

```text
[P2] build=2026-12-11-r63
[P2] dialogue resumed: turns=...
```

Do not quote a live claim without checking build and heartbeat.

## Current build notes (r99)

- P4 duplicate suppression is scoped to the same turn: the same input seen twice
  now produces `reply t1` and `reply t2`; different turns are not deduped.
- Full suite: 147/147 with live P2/P4 and suite lock.
- Interaction acceptance: real-memory 20 prompts gave 20 non-silent, 10 non-prefix,
  10 prefix echo, 0 silent. This is not a chat-interaction pass.
- Reflex layer experiment was rolled back; no `reflexes.py` in the committed build.

