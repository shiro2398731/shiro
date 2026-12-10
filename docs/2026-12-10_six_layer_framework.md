# Six-layer cognitive framework — 2026-12-10

This is the framework skeleton from `cognitive.txt`, not a live replacement.

## Layers

| Layer | File | Contract |
|---|---|---|
| representation | `framework/state.py` | `InfoState`: content, handle, confidence, valence, salience, provenance, context, destination, time position |
| operators | `operators.py` + `framework/composition.py` | nine `OperatorClass`; `OperatorRecord` five-tuple; `Composition` for tasks |
| trigger/event | `framework/events.py` | six `EventSource`s |
| scheduler | `framework/scheduler.py` | priority arbitration, one `Arbitration` per tick, workspace owner |
| meta | `framework/meta.py` | observes arbitrations, can issue `META_REQUEST` interrupt |
| exit | `framework/exit.py` | structured `ExitRequest`; renderer/LLM is external |
| runtime | `framework/runtime.py` | connects events → scheduler → meta → trace |

## Nine classes

I gate, II maintain, III transform, IV associate, V assign, VI generate,
VII consolidate/retrieve, VIII output, IX meta.

Concrete tasks are **compositions** of operator records; the memory
remember/recall/maintain plans are validation examples, not a memory module.

## Tests

`tests/test_cognitive_framework.py` — 6/6:

- all six event sources route;
- highest-priority arbitration wins; lower-priority remains pending;
- meta observes and can request an interrupt;
- exit is a structured request; renderer is external;
- InfoState has the required factors;
- recall is a Composition of operator classes.

## Not done

- Framework is not connected to the live P2/P4 path.
- Operators are declarative records; they do not yet execute the old
  `MentalAction` implementations.
- The three closures (operation/event/scheduling) are not proven; only
  interfaces and a vertical slice exist.
- No LLM is present in the framework.
