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

P2 now submits a framework `OUTPUT language` event for a **candidate**, not the
raw heard text:

```text
heard text
→ DialogueMemory previous-turn candidate (or CognitiveCycle candidate)
→ OutputGate (2s silence/merge window)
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

Live evidence (2026-12-10, after three-loop integration):

```text
[P2] cognitive heard: '妈妈抱抱'
[P2] candidate: '抱抱抱' ready=True
[P2] framework expression: '抱抱抱'
[P4] say: 抱抱抱
[P2] cognitive heard: '小灯乖乖'
[P2] candidate: '抱抱抱' ready=False
```

This is live framework output, but it is **token sampling, not semantic
understanding**. The second candidate was gated (`ready=False`) and duplicate
suppressed. Output reads candidate/memory, not the shadow transform result.
