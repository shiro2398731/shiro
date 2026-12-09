# Learned expression plan (2026-12-09)

No preset phrase table in the runtime.

## Why

`TAG_WORDS -> phrase` is a lookup; it is not her expression. The current P4
runtime has `expression disabled: no learned expression yet`.

## Minimal learned model

1. Hearing encodes utterances as token sequences (the existing tokenizer is a
   caregiver seed, not a response table).
2. Learn token transition counts and tag-conditioned token counts online.
3. EXPRESS becomes a mental action; it is available only if the model has
   support for the current content.
4. Output is sampled from learned token counts (short, one phrase), not chosen
   from a fixed phrase map.
5. P4 is an effector: it renders the selected expression and has no speech
   gate of its own.

## Validation

- input alone produces no output;
- no fixed phrase table is consulted;
- output tokens are drawn from heard/token model;
- silence when the model has no support;
- the same context can yield different short outputs (sampling), but not
  externally scored for "correctness".

## Status

Implemented scaffold:

- `src/L6_expression/learned.py`: token unigram/bigram from heard text only;
  no response table;
- `CognitiveCycle.observe_text()` learns tokens;
- EXPRESS is available only with support and after a refractory period;
- P4 runs an independent cognitive tick; it renders `last_output` and does not
  use SpeechGate/TAG_WORDS;
- live output from `妈妈抱抱` was `妈抱抱抱` / `抱抱抱抱` (babble, learned
  tokens). The speech is short and not semantic; P4 is an effector.
