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
[P2] shadow: event=gate operator=transform class=transform ok=True
```

`event=gate` 是事件源路由建议；`operator=transform` 是 payload record 的
实际类。Runtime 会检查两者不能矛盾：payload 有 record 时，operator 以
record 为准，并防御性拒绝不一致。

旧路径仍输出；no stderr.

## Tests

- `test_legacy_adapter.py`: 2/2
- runtime execution: 4/4
- old learned-expression/concern tests unaffected

## Output bridge (new)

`FrameworkOutputBridge` now runs:

```text
legacy candidate text
→ TRANSFORM recode
→ OUTPUT language
→ structured ExitRequest
→ P2 publishes ExitRequest payload as l5.expression
```

If the bridge fails, P2 does not publish a bypass expression.

Unit evidence: `test_legacy_adapter.py` 3/3 (`framework output bridge produced: 你好？`).

Live status: P2 was restarted with this code, but the old cycle produced no
candidate within the observation window; no live bridge output was observed.
This is not a claim that P4 is already consuming framework output in live.
