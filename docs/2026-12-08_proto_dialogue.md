# Proto-dialogue v0 (2026-12-08)

This is a newborn-level proto-dialogue, not full language understanding and
not an LLM persona.

## What it does

- P4 reads text from its terminal or `data/input/inbox.txt`.
- Hearing maps tokens to grounded semantic tags through a small caregiver
  seed lexicon; it updates associations and leaves an optional pending
  expression.
- Expression is consumed only in a later stream cycle when the speech gate
  allows it. Input never calls speech directly; silence is valid.
- Unknown tokens that co-occur with known meaning receive provisional
  associations (fast mapping). Associations persist in
  `data/state/grounded_language.json`.

## Observed interaction

- input: `妈妈在吗` -> output: `我在`
- input: `你是谁` -> output: `小灯`
- input: `妈妈抱抱` -> output: `妈妈`
- then input: `抱抱` (unknown at first) -> output: `妈妈`
- output rows: `data/output/utterances-20261208.jsonl`

A single inbox line can race with previously queued lines; clear
`data/input/inbox.txt` before a clean test. The expression is consumed on a
later stream cycle, so a pending line can be overwritten if many inputs arrive
faster than the stream gate opens.

## Seed vocabulary (v0.2)

presence / identity / caregiver / return / greeting / farewell / thanks /
apology / night / morning / fatigue / hunger / food / liking / disliking /
assent / dissent / hearing.

The speech gate may suppress a response even when the input was understood;
this is intentional (optional expression, not a chatbot callback).


- Seed vocabulary is small; this is not general comprehension.
- Expression is short and tag-selected; no grammar or free generation.
- The speech gate can suppress expressions; no guaranteed reply.
- No LLM and no prompt-based translator.

## Where to interact

- Double-click `chat.bat` in the project root; a window titled
  `小灯｜和她说话` opens.
- Type there; the UI appends to `data/input/inbox.txt` and tails
  `data/output/utterances-YYYYMMDD.jsonl`.
- The four P1-P4 black windows are background logs; do not type in them.

