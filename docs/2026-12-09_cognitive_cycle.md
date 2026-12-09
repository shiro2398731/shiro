# Cognitive cycle (2026-12-09, updated 2026-12-10)

This layer is a collection of information-processing (mental) actions, not a
prompt pipeline and not the P4 speech gate.

## Implemented

`src/L5_cognition/cognitive_cycle.py`:

- working memory (`WorkingMemory`) with decay/capacity;
- coalition workspace (`CoalitionWorkspace` export);
- mental actions: ATTEND, ENCODE, RETRIEVE, APPRAISE, SIMULATE, INHIBIT,
  MONITOR, RECONCILE, and learned EXPRESS;
- action selection uses `ActionValues`; consequences include workspace
  uncertainty and unresolved-concern tension, not external reward;
- actions operate on the coalition broadcast, not only a single top item;
- learned expression samples tokens from `LanguageLearner`; no phrase table;
- state can be saved/loaded (`data/state/cognitive_cycle.json`).

`Stream` has an optional `use_cognitive_cycle` sidecar (default off). It adds
the current region to the cycle and runs one mental action; it does not change
L5 action selection and renders no language.

P4 no longer owns a `CognitiveCycle`; it renders `l5.expression` and publishes
heard text on `l6.text.signal`. P2 owns the cycle and decides.

## Concern lifecycle (2026-12-10)

- A concern is created only when a prediction for the same key disagrees with
  the observed state (`observe_prediction`).
- A correct prediction for that key auto-resolves the concern.
- `RECONCILE` is a mental action: it accepts the observed state for the
  highest-tension concern.
- EXPRESS is available only while at least one concern is unresolved.
- Concerns are persisted; a resolved concern closes the expression gate.
- Concern pool is bounded (`concern_capacity`, default 16); resolved and
  low-tension entries are trimmed first.

## Tests

- observation alone does not create output;
- no support / no concern means EXPRESS is unavailable;
- repeated observation changes the WM item;
- mental actions compete, not a fixed sequence;
- cycle broadcasts a coalition;
- MONITOR is read-only;
- prediction conflicts create concerns; correct predictions resolve them;
- concern state survives reload;
- RECONCILE resolves the highest-tension concern;
- P2/P4 route test: P4 only renders, P2 decides.

## Limits

- Concerns are currently keyed by region prediction errors; this is a scaffold,
  not semantic understanding.
- Concern capacity/forgetting is not implemented yet; watch accumulation.
- Learned output is babble, not an answer.
- The cycle is not proof of self or consciousness.
