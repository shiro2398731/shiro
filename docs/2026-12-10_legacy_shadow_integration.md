# Legacy P2 shadow integration — 2026-12-10

## What is connected

P2 now has two paths:

```text
heard text
  ├─ legacy: CognitiveCycle.observe_text → old concern/EXPRESS → l5.expression → P4
  └─ shadow: LegacyAdapter.heard_event
             → CognitiveRuntime.submit/tick
             → OperatorExecutor
             → trace only
```

The shadow path does **not** publish `l5.expression` and does not change P4.
It is an integration probe, not a replacement.

## Adapter

`src/L5_cognition/framework/legacy_adapter.py`:

- `heard_event(text, step)` builds an `InfoState` with provenance `heard`
  and an `OperatorRecord(TRANSFORM, "recode")`;
- event source is `PERCEPTION`;
- payload carries `record + inputs + context`.

## Live evidence

P2 log after sending `你好？`:

```text
[P2] cognitive heard: '你好？'
[P2] shadow: event=gate class=transform ok=True
```

Interpretation: scheduler route for a perception event is `gate`, while the
payload's operator record actually executed is `transform`. The shadow trace
recorded `class=transform, ok=True`; no stderr.

## Tests

- `test_legacy_adapter.py`: 2/2
- runtime execution: 4/4
- old learned-expression/concern tests unaffected

## Limit

- No P4 structured-exit path yet.
- Shadow trace is in-memory and not persisted.
- The old cycle remains the only behavioral path.
