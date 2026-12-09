# Cognitive cycle scaffold (2026-12-09)

This layer is a collection of information-processing (mental) actions, not a
prompt pipeline and not the P4 speech gate.

## Implemented

`src/L5_cognition/cognitive_cycle.py`:

- working memory (`WorkingMemory`) with decay/capacity;
- coalition workspace (`CoalitionWorkspace` export);
- mental actions: ATTEND, ENCODE, RETRIEVE, APPRAISE, SIMULATE, INHIBIT,
  MONITOR; EXPRESS is defined but unavailable: there is no learned expression
  mechanism yet;
- action selection uses `ActionValues`; the consequence is the change in
  workspace uncertainty (no external reward);
- mental actions operate on the coalition broadcast from
  `CoalitionWorkspace`, not only a single top item;
- no text output; silence is valid.

`Stream` has an optional `use_cognitive_cycle` sidecar (default off). It adds
the current region to the cycle and runs one mental action; it does not change
L5 action selection and renders no language.

The P4 preset phrase table is disabled in the runtime: `expression disabled:
no learned expression yet`. P4 is an effector, not a speech gate.

## Tests

- observation alone does not create output;
- EXPRESS is unavailable;
- repeated observation changes the WM item;
- mental actions compete, not a fixed sequence;
- the Stream sidecar advances without changing L5 action;
- last_output stays None.

## Limits

- This scaffold does not yet control L5 action selection or language.
- A 500-step sidecar probe still selected ATTEND 438/500; the action values
  are not yet a meaningful attention policy. Softmax selection and
  precondition/processing-cost changes reduced but did not remove the skew.
- EXPRESS must later be a learned mental action; a fixed phrase table is not
  her expression.
- The cycle is a sidecar, not a claimed self or consciousness.

## Next step

Make expression an action with learned content and let P4 be an effector, not
a decision gate. Until then, keep the preset phrase table out of the runtime.
