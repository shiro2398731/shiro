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

- `test_legacy_adapter.py`: 4/4（2 个旧 adapter 用例 + output bridge + output event）
- runtime execution: 4/4
- old learned-expression/concern tests unaffected

## Output bridge (new)

P2 now submits a framework `OUTPUT language` event for every heard text:

```text
incoming text
→ CognitiveEvent(PERCEPTION, record=OUTPUT language)
→ CognitiveRuntime.tick()
→ OperatorExecutor
→ structured ExitRequest
→ P2 publishes ExitRequest payload as l5.expression
→ P4
```

The old cycle no longer publishes `l5.expression` directly.

Unit evidence: `test_legacy_adapter.py` 4/4, including
`framework output event -> ExitRequest: 你好？`.

Live evidence (2026-12-10):

```text
[P2] cognitive heard: '你好？'
[P2] framework expression: '你好？'
[P4] in (hash) [7]: 你好？
[P4] say: 你好？
```

This is live framework output. Content is currently echo/scaffold, not learned
language; the semantic quality is not claimed.

Consistency contract: shadow and output use **separate CognitiveRuntime
instances and separate stores**; they do not share InfoState. Shadow is
trace-only. Output reads the original input, not the shadow transform result.
This is a deliberate migration boundary, not two views of one state.
