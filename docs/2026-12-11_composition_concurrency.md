# Operator composition & layer concurrency contract (2026-12-11)

## 1. Operator composition

Two levels exist:

1. **Dependent DAG**: `CompositionRunner` executes a topological order.
   Nodes still run serially. `edges` express dependency, not parallelism.
2. **Independent lanes**: `ParallelCompositionRunner` runs separate
   `Composition`s concurrently, each lane gets its own `OperatorExecutor`
   and `EpisodicStore`.

Rules:

- lanes must not share mutable `EpisodicStore` / `StateStore`;
- lane results are returned in input order, regardless of completion order;
- one lane failing does not roll back or corrupt another lane;
- `merge_episodic()` merges by lane order after all lanes finish;
- same handle with different content is a **conflict**, never silently
  overwritten;
- a shared-state fork/join inside a lane is still not implemented.

`independent_lanes()` splits a DAG into weakly connected components (components sorted by smallest step index); a composition without edges is treated as one linear chain. Tests: `tests/test_parallel_composition.py` 7/7, including a barrier test that proves two lanes overlap (serial execution would break the barrier).

## 1b. Merge semantics

`ParallelResult.merge_episodic()`:

```text
lane 0 snapshot
lane 1 snapshot
→ merge by lane index
→ same handle + same signature: one entry
→ same handle + different content: conflict list, ok=false
→ failed lanes are not merged
```

This is **merge after isolation**, not concurrent sharing. No lane sees another
lane's mutable state while running.

## 2. Layer concurrency

The six framework layers are contracts, not six threads:

```text
representation → operators → events → scheduler → meta → exit
                         ↘ runtime
```

Inside one `CognitiveRuntime`:

- one arbitration per tick;
- executor writes through its own store;
- `MetaLayer` only observes and may enqueue `META_REQUEST`;
- `ExitLayer` only queues `ExitRequest`;
- no layer reads another layer's private mutable state.

Across processes (P1–P4) concurrency is the ZeroMQ bus:

- P1 publishes state; P2/P3/P4 consume independently;
- no synchronous barrier;
- latest/queue buffer policy per topic;
- a slow consumer drops per the contract, not by blocking the producer.

## 3. Cooperation without sharing

- **Dataflow**: events carry immutable payloads; results enter `outbox` or
  `ExitLayer`.
- **Ownership**: `StateStore` enforces one owner per handle; a layer cannot
  write another owner's handle.
- **Read-only observation**: meta sees `Arbitration`; exit sees
  `ExitRequest`; neither mutates cognitive `InfoState`.
- **Failure isolation**: lane failure is reported per lane; runtime
  `execute_error` records and does not execute mismatched records.

## 3b. Meta boundary

- `MetaLayer` is one level only: it observes `Arbitration` and can enqueue
  `META_REQUEST` at a high-water mark (`pending/capacity >= 0.8`).
- There is **no second meta layer** observing the meta layer in-process.
- The external process watchdog is `tools/keeper.py` (heartbeat/process
  restart), not a cognitive layer.
- "Who watches the meta layer" is therefore an external engineering process,
  not another in-framework recursion.

This is a boundary, not a quality proof: meta metrics and thresholds are still
minimal.

## 4. What is deliberately not claimed

- no shared-state fork/join composition;
- no parallel execution of dependent DAG nodes;
- no preemptive layer scheduler;
- no distributed transaction/rollback across P1–P4;
- no proof that the six layers are exhaustive.

## 5. Next boundary

If shared-state parallelism is needed, it must be explicit:

1. declare merge points and conflict rules;
2. snapshot per lane;
3. deterministic merge order;
4. rollback/partial-commit semantics across lanes.

Until then, parallel lanes are isolated work units, not a shared workspace.
