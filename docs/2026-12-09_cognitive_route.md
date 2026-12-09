# Cognitive expression route (2026-12-09)

## Implemented

- P4 publishes heard text on `l3.heard.text` (and keeps `l6.text.signal`).
- P2 subscribes `l3.heard.text`, learns tokens in its own `CognitiveCycle`.
- P2 runs `cognitive.step()` after each `stream.step()`.
- When the cycle selects EXPRESS, P2 publishes `l6.expression`.
- P4 has no `CognitiveCycle`; it subscribes `l6.expression` and renders the
  text. SpeechGate/TAG_WORDS are not in this path.

## Verified

- P2/P4 compile and static route tests pass.
- Learned expression unit tests pass (4/4).

## Not verified

- Live end-to-end after a clean restart: P2 stopped advancing (`steps` did not
  increase) and P4 did not show a new `in` line. The old P2 log still contains
  ArchitectureViolation tracebacks from prior processes; they are not proof
  that the new `l3` route is reached.
- Do not claim live speech in this build.
