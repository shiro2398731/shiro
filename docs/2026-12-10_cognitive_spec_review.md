# Cognitive spec vs current code — 2026-12-10

Source: `C:\Users\杨\Desktop\开发组vp\cognitive.txt` (195 lines).
This is a conformance review, not an implementation claim.

## The spec in one line

- nine operator classes describe how information state can change;
- six runtime layers make those changes triggerable, schedulable, observable
  and exportable;
- LLM only at the exit layer; never in the first five layers.

## Spec mapping

| Spec layer | Current implementation | Status |
|---|---|---|
| 1 representation | `WorkingMemory`, `ContentNode`, `episodes`, `concerns`, `self_model` | partial, flat |
| 2 operators | `MentalAction` enum + hand-written preconditions | partial; not nine classes |
| 3 trigger/event | P2 loop, stream step, `observe_text`, timer unknown | partial; not a routed event queue |
| 4 scheduling/resources | `ActionValues` + softmax + concern gate | partial; no arbitration token, preemption or workspace ownership |
| 5 meta | `MONITOR`, `RECONCILE`, self_model | partial; not an independent layer |
| 6 exit | P4 renders `l5.expression` | structured result missing; pure text only |

## Operator conformance

The spec's nine classes do not match our eight mental action names directly:

- I gate: ATTEND / INHIBIT (partial)
- II maintain: no explicit refresh/rehearse/protect (missing)
- III transform: no abstract/decompose/recode (missing)
- IV associate: no compare/bind/sort/causal link (missing)
- V assign: APPRAISE (only a tag, not confidence/valence/provenance)
- VI generate: SIMULATE (currently a no-op copy)
- VII consolidate: ENCODE / RETRIEVE (present, lightly used)
- VIII output/drive: EXPRESS only; no decision/plan/intention formation
- IX meta: MONITOR / RECONCILE (partial)

Our action names mix **operator classes** and **specific strategies**. The spec
explicitly forbids expanding the list by phenomenon names; this code does not
yet satisfy that.

## Three closures

- operation closure: not demonstrated; no coverage matrix.
- event closure: not demonstrated; no event source table or router.
- scheduling closure: not demonstrated; no conflict arbitration record.

## Next step (recommended)

Do not add more action names. Build in this order:

1. `InfoState` contract (representation, handle, confidence, valence,
   provenance, destination);
2. operator interface with the nine classes and five-tuple record;
3. event queue with the six required sources, including internal clock;
4. scheduler with priority/preemption/workspace ownership;
5. independent meta layer;
6. structured exit result, LLM renderer optional.
