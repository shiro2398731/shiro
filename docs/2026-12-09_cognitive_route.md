# Cognitive expression route (2026-12-09)

## Implemented

- P4 publishes heard text on `l6.text.signal`.
- P2 subscribes `l6.text.signal` (whitelist extended) and feeds its own
  `CognitiveCycle.observe_text`.
- P2 runs `cognitive.step()` after each `stream.step()`.
- When the cycle selects EXPRESS, P2 publishes `l5.expression`.
- P4 has no `CognitiveCycle`; it subscribes `l5.expression` and renders.

Why not `l6.expression`: bus publish ownership gives port 5560 to P4 and 5562
to P2. A P2 process cannot publish on the P4 port. `l5.expression` is the
architecture-legal expression output; P4 is the effector.

## Live evidence

- P2 log: `cognitive heard: '妈妈抱抱'`
- P2 log: `cognitive expression: '抱抱抱抱'`
- P4 log: `say: 抱抱抱抱`
- No P2/P4 stderr.

## Tests

- `tests/test_expression_route.py`: 2/2 static route contract.
- `tests/test_learned_expression.py`: 4/4 learned expression unit tests.
- P4 no local CognitiveCycle; P2 is the decision point.
- No preset phrase table in this path.
